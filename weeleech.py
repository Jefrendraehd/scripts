import os
import subprocess
import json
import weechat

#To Do:
#implement checking channel for fileserver before requesting		DONE
#implement grab by requesters nick								DONE
#implement listing constraints
	#list command should start at startpos						DONE
	#notice of remaining entries at end of list if not 0		DONE
	#implement adjustable constraints to list view				DONE
#better comparison routines
	#remove (epub) and such before compare		in process
	#remove file extension before compare		in process


SCRIPT_NAME = "WeeLeech"
SCRIPT_AUTHOR = "Jefren"
SCRIPT_VERSION = "1.0"
SCRIPT_LICENSE = "GPL3"
SCRIPT_DESC = "DCC downloading utility"

COMM_CMD = "wl"
COMM_DESC = "DCC downloading utility"
COMM_ARGS = "[add [command] | del [index] | new [list] | dellist [list] | list | clear | req | listview]"
COMM_COMPL = "add|del|list|req|new|listview|dellist"

weechat.register("weeleech.py", "jefrendraehd@gmail.com", "1.0", "GPL3", "DCC downloading utility", "", "")


CHAN = 0
CMND = 1
auto_request = 0
auto_req_pos = 0
auto_req_timer = 15		# 10 seconds
#timed_save_timer = 300		# 5 minutes
verbose = False

Request_Stack = []
cmdlist_is_empty = True
stack_is_empty = True
buffer_name = "WeeLeech"

basepath = weechat.info_get("weechat_data_dir","")
leechdir = basepath + "/python/weeleech/weeleechdata/"
stack_file = leechdir + "weeleech.req"
stack_store_file = leechdir + "weeleech.str"
history_file = leechdir + "weeleech.hst"
fixed_hist_file = leechdir + "weeleech.hst.fix"
find_list_file = leechdir + "findlist.lst"
format_list = ["(epub)", "(mobi)", "(lit)", "(pdb)", "(pdf)", "(retail)"]
extension_list = [".epub", ".mobi", ".lit", ".pdb", ".pdf", ".zip", ".rar"]

#remote access setup

# remote cmnd = /msg <this_nick> grab | search | start | set_var  <keywords>

def green(a_string, bg_color=None):
	if bg_color:
		return weechat.color("green,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("green") + a_string + weechat.color("chat")

def lgreen(a_string, bg_color=None):
	if bg_color:
		return weechat.color("lightgreen,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("lightgreen") + a_string + weechat.color("chat")

def blue(a_string, bg_color=None):
	if bg_color:
		return weechat.color("blue,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("blue") + a_string + weechat.color("chat")

def lblue(a_string, bg_color=None):
	if bg_color:
		return weechat.color("lightblue,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("lightblue") + a_string + weechat.color("chat")

def cyan(a_string, bg_color=None):
	if bg_color:
		return weechat.color("cyan,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("cyan") + a_string + weechat.color("chat")

def lcyan(a_string, bg_color=None):
	if bg_color:
		return weechat.color("lightcyan,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("lightcyan") + a_string + weechat.color("chat")

def yellow(a_string, bg_color=None):
	if bg_color:
		return weechat.color("yellow,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("yellow") + a_string + weechat.color("chat")

def magenta(a_string, bg_color=None):
	if bg_color:
		return weechat.color("magenta,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("magenta") + a_string + weechat.color("chat")

def lmagenta(a_string, bg_color=None):
	if bg_color:
		return weechat.color("lmagenta,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("lmagenta") + a_string + weechat.color("chat")

def white(a_string, bg_color=None):
	if bg_color:
		return weechat.color("white,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("white") + a_string + weechat.color("chat")

def brown(a_string, bg_color=None):
	if bg_color:
		return weechat.color("brown,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("brown") + a_string + weechat.color("chat")

def red(a_string, bg_color=None):
	if bg_color:
		return weechat.color("red,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("red") + a_string + weechat.color("chat")

def lred(a_string, bg_color=None):
	if bg_color:
		return weechat.color("lightred,"+bg_color) + a_string + weechat.color("chat")
	else:
		return weechat.color("lightred") + a_string + weechat.color("chat")

class Stack():

	def __init__(self):
		self.req_stack = []			# [ [channel, command],  [channel, command],  [channel, command] ]
		self.req_stack_filename = stack_file
		self.req_stack_store = []		#same format as req_stack
		self.find_list = []   #list to hold find results
		self.find_list_processing = True
		self.current_stack_name = ""
		self.current_request_file = "weeleech.req"
		self.entry = []						# [channel, command]  adds to current stack
		self.buffer_name = buffer_name
		self.file_in_process = []		#same format as req_stack. one entry only
		self.history = []
		self.check_history = True
		self.check_nick = True
		self.auto_request = False
		self.auto_req_timer = 15
		self.start_pos = 0
		self.list_limit = 25
		self.list_limit_toggle = True
		self.save_counter = 0
		self.save_timer = 10
		self.re_view = False     #re list stack after an operation
		self.crap_counter = 0
		self.OpenRequestFile()
		#self.LoadStack()
		self.LoadStore()
		self.LoadHistory()
		self.wait_for = []   #[nick, channel]
		if not FindBuffer(self.buffer_name):
			OpenBuffer(self.buffer_name)
		self.Status()

	def SaveStack(self):
		if self.req_stack:
			SayToBuffer(blue("Saving %d entries") %(len(self.req_stack)))
		else:
			SayToBuffer(blue("Saving empty command stack."))
		with open(self.req_stack_filename, 'w') as outfile:
			json.dump(self.req_stack, outfile)
			outfile.close()
		#self.SaveFindList()
		
	def OpenRequestFile(self, filename = "weeleech.req"):
		the_filename = leechdir + filename
		if self.req_stack:
			self.SaveStack()
		if os.path.isfile((the_filename)):
			self.req_stack_filename = the_filename
			with open(the_filename, 'r') as infile:
				new_stack = json.load(infile)
				self.current_request_file = filename
			self.req_stack = self.CleanList(new_stack)
			SayToBuffer("WeeLeech: Loaded %d entries." %(len(self.req_stack)))
			cmdlist_is_empty = False
			stack_is_empty = False
			self.find_list = []
			self.start_pos = 0
			self.list_limit = self.start_pos + 25
			self.list_limit_toggle = True
		else:
			SayToBuffer("No Stack file found. It will be created when you add something")

	def SaveStore(self):
		if self.req_stack_store:
			SayToBuffer("Saving %d stored entries" %(len(self.req_stack_store)))
		else:
			SayToBuffer("Saving empty storage stack.")
		with open(stack_store_file, 'w') as outfile:
			json.dump(self.req_stack_store, outfile)
			outfile.close()

	def CleanList(self, the_list):		#removes blank entries from a list
		rvalue = []
		for entry in the_list:
			if entry:
				rvalue.append(entry)
		return rvalue

	def LoadStore(self):
		if os.path.isfile((stack_store_file)):
			with open(stack_store_file, 'r') as infile:
				self.req_stack_store = json.load(infile)
				infile.close()
				self.req_stack_store = self.CleanList(self.req_stack_store)
		#	SayToBuffer("WeeLeech: Loaded %d stored entries." %(len(self.req_stack_store)))

	def LoadStack(self):
		if os.path.isfile((stack_file)):
			with open(stack_file, 'r') as infile:
				self.req_stack = json.load(infile)
				infile.close()
				self.req_stack = self.CleanList(self.req_stack)
			#SayToBuffer("WeeLeech: Loaded %d entries." %(len(self.req_stack)))
			cmdlist_is_empty = False
			stack_is_empty = False
		else:
			SayToBuffer("No Stack file found.")
			self.current_stack_name = "Default"
			cmdlist_is_empty = True
			stack_is_empty = True

	def LoadHistory(self):
		if os.path.isfile((history_file)):
			with open(history_file, 'r') as infile:
				self.history = json.load(infile)
				infile.close()
			#SayToBuffer("Request History: Loaded %d entries." %(len(self.history)))

	def SaveHistory(self):
		with open(history_file, 'w') as outfile:
			json.dump(self.history, outfile)
			outfile.close()

	def SetStart(self, startpos):		#applies to list and req
		if startpos < (len(self.req_stack)-1):
			self.start_pos = startpos
			SayToBuffer("Start position set to %d" %(startpos))
			#self.list_limit = self.start_pos + 20
		else:
			SayToBuffer("Start position not set to %d. Out of range." %(startpos))

	def StackSearch(self, search_term):
		search_term = self.RemoveRequestCommand(search_term)
		for entry in self.req_stack:
			book_title = self.RemoveRequestCommand(entry[1])
			if search_term == book_title:
				return True
		return False

	def RemoveRequestCommand(self, book_entry):
		trash = book_entry.split()
		trash = trash[1:]
		book_title = ' '.join(trash)
		return book_title

	def HistorySearch(self, search_term):
		#search_term = self.RemoveExtension(search_term)
		#search_term = self.RemoveFormatTags(search_term)
		for entry in self.history:
			hist_entry = entry.replace("_", " ")
			#hist_entry = entry
			#hist_entry = self.RemoveExtension(hist_entry)
			#hist_entry = self.RemoveFormatTags(hist_entry)
			if search_term.strip() == hist_entry.strip():
#				SayToBuffer(self.buffer_name, "Search term = %s" %(search_term))
#				SayToBuffer(self.buffer_name, "History entry = %s" %(hist_entry))
				return True
		return False
		
	def ExtractAuthorTitle(self, the_book):
		pass

	def RemoveExtension(self, the_filename):
		extension_list = [".epub", ".mobi", ".lit", ".pdb", ".pdf", ".zip", ".rar"]
		for entry in extension_list:
			if the_filename[:-4] == entry:
				rvalue = the_filename[0:-4]
				break
		if rvalue:
			return rvalue
		else:
			return None

	def RemoveFormatTags(self, book_title):
		format_list = ["(epub)", "(mobi)", "(lit)", "(pdb)", "(pdf)", "(retail)"]
		rvalue = []
		#working_list = book_title.split(" ")
		for entry in format_list:
			if entry in book_title:
				rvalue = book_title.replace(entry, "")
		return rvalue

	def UpdateHistory(self, file_name):
		file_name = file_name.replace("_", " ")
		self.history.append(file_name)
		self.SaveHistory()

	def StripGarbage(self, line_to_strip):
		return_line = line_to_strip
		if "::INFO::" in line_to_strip:
			to_pos = line_to_strip.find('::INFO::')
			return_line = line_to_strip[:to_pos]
		return return_line.strip()

	def SetNickCheck(self):
		if self.check_nick:
			self.check_nick = False
			SayToBuffer("Nick check disabled.")
		else:
			self.check_nick = True
			SayToBuffer("Nick check enabled.")

	def SetHistCheck(self):
		if self.check_history:
			self.check_history = False
			SayToBuffer("History check disabled.")
		else:
			self.check_history = True
			SayToBuffer("History check enabled.")

	def AddRequest(self, rqst):
#		print(rqst)
		rqst[1] = self.StripGarbage(rqst[1])
		if self.StackSearch(rqst[1]):
			SayToBuffer("%s: %s is already in the Stack. Rejected." %(red("AddRequest"),rqst[1]))
			return False
		if self.check_history:
			if self.HistorySearch(self.RemoveRequestCommand(rqst[1])):
				SayToBuffer("%s: %s is already in the History. Rejected." %(red("AddRequest"),rqst[1]))
				return False
		self.req_stack.append(rqst)
		SayToBuffer("%s: Added %s to request list." %(green("AddRequest"), rqst[1]))
		return True

	def DelRequest(self, stack_pos):
		if not stack_pos:
			stack_pos = str(self.start_pos)
		if "-" in stack_pos:
			block = stack_pos
			SayToBuffer("DelRequest: Block mode detected.")
			the_range = block.split("-")
			start = int(the_range[0])
			end = int(the_range[1])
			the_count = 0
			the_target = (end - start) + 1
			while the_count < the_target:
				junk = self.req_stack.pop(start)
				the_count += 1
				SayToBuffer("WeeLeech: Removed: %s" %(junk[1]))
			self.ViewStack()
			return
		stack_pos = int(stack_pos)
		if stack_pos > len(self.req_stack)-1:
			SayToBuffer("DelRequest: Entry out of range.")
			return
		junk = self.req_stack.pop(stack_pos)
		if junk[1].startswith('!'):
			self.UpdateHistory(self.RemoveRequestCommand(junk[1]))
		else:
			self.UpdateHistory(junk[1])
		SayToBuffer("WeeLeech: Removed to History : %s" %(junk[1]))

	def DeleteBlock(self, block):
		if not "-" in block:
			SayToBuffer("WeeLeech: Block malformed")
			return
		the_range = block.split("-")
		start = int(the_range[0])
		end = int(the_range[1])
		the_count = 0
		the_target = (end - start) + 1
		while the_count < the_target:
			junk = self.req_stack.pop(start)
			the_count += 1
			SayToBuffer("WeeLeech: Removed: %s" %(junk[1]))
		self.ViewStack()

	def DelStore(self, stack_pos):
		junk = self.req_stack_store.pop(stack_pos)
		if junk[1].startswith('!'):
			self.UpdateHistory(self.RemoveRequestCommand(junk[1]))
		else:
			self.UpdateHistory(junk[1])
		#SayToBuffer("WeeLeech: Unstored to Request Stack : %s" %(junk[1]))
		return junk

	def UnStoreAll(self):
		for entry in self.req_stack_store:
			self.req_stack.append(entry)
		self.req_stack_store = []
		self.SaveStore()
		SayToBuffer("WeeLeech: Storage cleared to request stack")
		return

	def SortStack(self):
		SayToBuffer("Sorting request stack.")
		#self.req_stack = 
		self.req_stack.sort()

	def ViewStack(self):
		if not self.req_stack:
			SayToBuffer("Request stack empty.")
			return
		for counter, entry in enumerate(self.req_stack):
			if counter >= self.start_pos:
				if self.list_limit_toggle:
					if counter <= (self.start_pos + self.list_limit):
						line = str(counter) + ". " + entry[CMND] + " :: " + entry[CHAN]
						SayToBuffer(line)
				else:
					line = str(counter) + ". " + entry[CMND] + " :: " + entry[CHAN]
					SayToBuffer(line)

	def ClearStack(self):
		self.req_stack = []
		self.start_pos = 0
		self.list_limit = 0
		SayToBuffer("Request stack cleared.")

	def StripExtension(self, the_ext):
		new_list = []
		count_new = count_old = 0
		if the_ext:
			for entry in self.req_stack:
				count_old += 1
				if not entry[CMND].endswith(the_ext):
					count_new += 1
					new_list.append(entry)
			if new_list:
				self.req_stack = new_list
				if self.re_view:
					self.ViewStack()
				SayToBuffer("%d entries removed." %(count_old-count_new))

	def StripTerm(self, searchterm):
		new_list = []
		count_new = count_old = 0
		if type(searchterm) == list:
			searchterm = " ".join(searchterm)
		if searchterm:
			for entry in self.req_stack:
				count_old += 1
				if not searchterm in entry[CMND]:
					count_new += 1
					new_list.append(entry)
			if new_list:
				self.req_stack = new_list
				if self.re_view:
					self.ViewStack()
				SayToBuffer("%d entries removed." %(count_old-count_new))

	def NotStripTerm(self, searchterm):
		new_list = []
		count_new = count_old = 0
		if type(searchterm) == list:
			searchterm = " ".join(searchterm)
		if searchterm:
			searchterm = searchterm.lower()
			for entry in self.req_stack:
				count_old += 1
				temp = entry[CMND]
				if searchterm in temp.lower():
					count_new += 1
					new_list.append(entry)
			if new_list:
				self.req_stack = new_list
				self.ViewStack()
		SayToBuffer("%d entries removed." %(count_old-count_new))

	def ReqCmnd(self, ndex=None):
		
		if ndex == None:
			ndex = self.start_pos
		if self.file_in_process:
			SayToBuffer("File already processing.")
			return
		if len(self.req_stack) < 1:
			SayToBuffer("Request stack empty.")
			self.auto_request = False
			self.SaveStack()
			return
		if ndex > (len(self.req_stack) - 1):
			SayToBuffer("Request stack limit = %d" %(len(self.req_stack)-1))
			self.start_pos = 0
			self.auto_request = False
			self.SaveStack()
			return
		if self.find_list_processing == True and self.find_list:
			ndex = self.find_list.pop()
			#ndex = file_to_request[0]
		too_far = 20
		running = True
		chan_data = self.req_stack[ndex][CHAN].replace(":", ".")
		server, chan_name = chan_data.split(".")
		cmnd_out = self.req_stack[ndex][CMND].strip()
		a_list = cmnd_out.split(" ")
		fileserver_nick = a_list[0][1:]
		if self.check_nick:
			if not self.FileServerIsInChannel(chan_data, fileserver_nick):
				self.CycleReqList(ndex)
				if self.auto_request == False:
					return
				self.crap_counter += 1
				if self.crap_counter < too_far:
					pause_hook = weechat.hook_timer(1000, 0, 1, "JunkFunction", "")
				return
		self.crap_counter = 0
		cmnd_chan = weechat.buffer_search("", chan_data)
		weechat.command(cmnd_chan, cmnd_out)
		self.file_in_process = self.req_stack.pop(ndex)
		if self.save_counter == self.save_timer:
			self.save_counter = 0
			self.SaveStack()
		else:
			self.save_counter += 1
		if self.auto_request:
			SayToBuffer("%s: %s" %(green("Requested"), cmnd_out))
		else:
			SayToBuffer("%s: %s" %(lred("Requested"), cmnd_out))

	def FileServerIsInChannel(self, chan_data, fileserver_nick):
		if fileserver_nick.lower() == "tnw-new":
			fileserver_nick = "TNW"
		user_list = []
		server, channel = chan_data.split(".")
		nick_infolist = weechat.infolist_get('irc_nick', '', '%s,%s' %(server, channel))
		while weechat.infolist_next(nick_infolist):
			a_user = weechat.infolist_string(nick_infolist, "name")
			user_list.append(a_user.lower())
		if fileserver_nick.lower() in user_list:
			rvalue = True
		else:
			rvalue = False
			SayToBuffer("fileserver %s is not in channel %s." %(fileserver_nick, channel))
		weechat.infolist_free(nick_infolist)
		return rvalue

	def CycleReqList(self, ndex):
		holding = self.req_stack.pop(ndex)
		self.req_stack.append(holding)
		SayToBuffer("%s moved to end of request list." %(holding[1]))

	def ReCycleReq(self):
		cmnd_out = self.file_in_process[CMND].strip()
		chan_name = self.file_in_process[CHAN].replace(":", ".")
		a_list = cmnd_out.split(" ")
		fileserver_nick = a_list[0][1:]
		if self.check_nick:
			if not self.FileServerIsInChannel(chan_name, fileserver_nick):
				return
		cmnd_chan = weechat.buffer_search("", chan_name)
		weechat.command(cmnd_chan, cmnd_out)
		SayToBuffer("Re-Requested: %s" %(cmnd_out))

	def ReQueue(self):
		if self.file_in_process:
			self.req_stack_store.append(self.file_in_process)
			self.SaveStore()
			SayToBuffer("WeeLeech: " + self.file_in_process[CMND] + " moved to holding list.")
			self.file_in_process = []

	def Export(self, searchterm):
		temp_list = rvalue = []
		counter = 0
		if type(searchterm) == list:
			searchterm = " ".join(searchterm)
		searchterm = searchterm.lower()
		for entry in self.req_stack:
			the_title = entry[CMND].lower()
			if searchterm in the_title:
				#temp_list.append(self.req_stack.pop(counter))
				temp_list.append([counter, entry])
			counter += 1
		if temp_list:
			for entry in temp_list:
				self.req_stack[entry[0]].pop()
				rvalue.append(entry[1])
			return rvalue
		else:
			SayToBuffer("Export: Nothing found")

	def FindInList(self, stuff_to_find):
		temp_list = []
		counter = 0
		if type(stuff_to_find) == list:
			stuff_to_find = " ".join(stuff_to_find)
			stuff_to_find = stuff_to_find.lower()
		for entry in self.req_stack:
			the_title = entry[CMND].lower()
			if stuff_to_find in the_title:
				temp_list.append(counter)
			counter += 1
		if temp_list:
			self.find_list = temp_list
			self.ShowFindList()
		else:
			SayToBuffer("Nothing found")

	def NotFindInList(self, stuff_to_find):
		temp_list = []
		counter = 0
		if type(stuff_to_find) == list:
			stuff_to_find = " ".join(stuff_to_find)
			stuff_to_find = stuff_to_find.lower()
		for entry in self.req_stack:
			the_title = entry[CMND].lower()
			if stuff_to_find in the_title:
				pass
			else:
				temp_list.append(counter)
			counter += 1
		if temp_list:
			self.find_list = temp_list
			self.ShowFindList()
		else:
			SayToBuffer("Nothing found")


	def FindListClear(self):
		self.find_list = []

	def ShowFindList(self):
		for entry in self.find_list:
			tempvar = self.req_stack[entry]
			line = blue(str(entry)) + " - " + tempvar[CMND] + blue(" on ") + tempvar[CHAN]
			SayToBuffer(line)
		msg = "Found " + str(len(self.find_list)) + " items"
		SayToBuffer(msg)

	def ViewFindList(self):
		SayToBuffer("Currently unused.")
		return
		counter = 0
		if os.path.isfile(find_list_file):
			with open(find_list_file, 'r') as infile:
				temp_list = json.load(infile)
			for entry in temp_list:
				counter += 1
				line = str(counter) +". " + entry[CMND] + " :: " + entry[CHAN]
				SayToBuffer(line)
			msg = str(len(temp_list)) + " items in saved findlist."
			SayToBuffer(msg)

	def SaveFindList(self, filename):
		in_list = []
		if not self.find_list:
			return
		if not filename:
			SayToBuffer("SaveFindList: Filename without extension must be supplied")
			return
		filename = filename + ".req"
		for entry in self.find_list:
			in_list.append(self.req_stack[entry])
		with open(filename, 'w') as outfile:
			json.dump(in_list, outfile)
		for entry in reversed(self.find_list):
			self.DelRequest(int(entry[0]))
		self.find_list = []
		self.ViewStack()
		
	def SaveBlock(self, the_block, filename):
		block_list = []
		if not "-" in the_block:
			SayToBuffer("SaveBlock: Block malformed")
			return
		if not filename:
			SayToBuffer("SaveBlock: Filename without extension must be supplied")
			return
		the_range = the_block.split("-")
		start = int(the_range[0])
		end = int(the_range[1])
		the_count = 0
		the_target = (end - start) + 1
		while the_count < the_target:
			block_list.append(self.req_stack.pop(start))
			the_count += 1
		blockfile = filename + ".req"
		with open(blockfile, 'w') as outfile:
			json.dump(block_list, outfile)
		self.ViewStack()

	def LoadFindList(self):
		SayToBuffer("Currently unused.")
		return
		if os.path.isfile(find_list_file):
			with open(find_list_file, 'r') as infile:
				self.find_list = json.load(infile)
			infile.close()
			SayToBuffer("Find List: Loaded %d entries." %(len(self.find_list)))

	def Files(self):
		reqlist, liblist, misclist = [], [], []
		#SayToBuffer("Scanning files...")
		list_of_files = os.listdir(leechdir)
		for entry in list_of_files:
			if entry.endswith(".py") or entry.endswith("__"):
				list_of_files.remove(entry)
		for entry in list_of_files:
			if entry.endswith("clean.lst"):
				liblist.append(entry)
			elif entry.endswith(".req"):
				reqlist.append(entry)
			else:
				misclist.append(entry)
		SayToBuffer("File lists:")
		for entry in liblist:
			SayToBuffer("   %s -  %s entries" %(entry.ljust(25), self.RecordCount(entry)))
		SayToBuffer("Request lists:")
		for entry in reqlist:
			SayToBuffer("   %s -  %s entries" %(entry.ljust(25), self.RecordCount(entry)))
		SayToBuffer("Misc lists:")
		for entry in misclist:
			SayToBuffer("   %s -  %s entries" %(entry.ljust(25), self.RecordCount(entry)))

	def RecordCount(self, filename):
		the_filename = leechdir + filename
		if os.path.isfile((the_filename)):
			with open(the_filename, 'r') as infile:
				if filename.endswith(".lst"):
					new_stack = infile.readlines()
				else:
					new_stack = json.load(infile)
			rvalue = str(len(new_stack))
			return rvalue.rjust(7)

	def Status(self):
		SayToBuffer(lred("-------") + yellow("WeeLeech Status") + lred("-------"))
		SayToBuffer(lblue("Current list:       ") + lgreen(self.current_request_file))
		SayToBuffer(lblue("Stack Size:         ") + lgreen(str(len(self.req_stack))))
		if self.file_in_process:
			SayToBuffer(lblue("File in process:    ") + lgreen(self.file_in_process))
		else:
			SayToBuffer(lblue("File in process:    ") + lred("None"))
		if self.find_list:
			SayToBuffer(lblue("Find list:          ") + lgreen("Active"))
			SayToBuffer(lblue("Find list size:     ") + lgreen(str(len(self.find_list))))
		else:
			SayToBuffer(lblue("Find list:          ") + lred("Inactive"))
		if self.check_history:
			SayToBuffer(lblue("Check history:      ") + lgreen("Enabled"))
		else:
			SayToBuffer(lblue("Check history:      ") + lred("Disabled"))
		SayToBuffer(lblue("History size:       ") + lred(str(len(self.history))))
		if self.check_nick:
			SayToBuffer(lblue("Check for fileserver:   ") + lgreen("Enabled"))
		else:
			SayToBuffer(lblue("Check for fileserver:   ") + lred("Disabled"))
		if self.auto_request:
			SayToBuffer(lblue("Auto request:       ") + lgreen("Enabled"))
		else:
			SayToBuffer(lblue("Auto request:       ") + lred("Disabled"))
		SayToBuffer(lblue("Auto request delay: ") + lgreen(str(self.auto_req_timer)))
		SayToBuffer(lblue("Start position:     ") + lgreen(str(self.start_pos)))
		SayToBuffer(lblue("Storage list size:  ") + lgreen(str(len(self.req_stack_store))))
		if self.wait_for:
			SayToBuffer(lblue("Wait for:           ") + lgreen(self.wait_for[0]) +"in"+ lgreen(self.wait_for[1]))
		if self.re_view:
			SayToBuffer(lblue("Re-list:            ") + lgreen("Enabled"))
		else:
			SayToBuffer(lblue("Re-list:            ") + lred("Disabled"))
		if self.list_limit_toggle:
			SayToBuffer(lblue("List limiting:      ") + lgreen("Enabled"))
			SayToBuffer(lblue("Limit:              ") + lgreen(str(self.list_limit)))
		else:
			SayToBuffer(lblue("List limiting:      ") + lred("Disabled"))
		SayToBuffer(lred("-------") + yellow("WeeLeech Status") + lred("-------"))

def SayToBuffer(stufftosay):
	if stufftosay == None:
		return
	the_buffer_handle = FindBuffer("WeeLeech")
	if not the_buffer_handle:
		the_buffer_handle = OpenBuffer("WeeLeech")
	weechat.prnt(the_buffer_handle, stufftosay)
	return

def FindBuffer(the_buffer_name):
	result = weechat.buffer_search("python", the_buffer_name)
	if result is None:
		return False
	return result

def OpenBuffer(the_buffer_name):
	result = weechat.buffer_new(the_buffer_name,"Input_cb","","WeeLeechClose_cb","")
	return result

def rejoin(data, delimiter=" "):
	""" Rejoins a split string """
	tmpString = ""
	for each in data:
		tmpString += each + delimiter
	tmpString = tmpString.strip()
	return tmpString

#**********************help routines*********************
def ShowHelp():
	SayToBuffer("Command Stack Help")
	SayToBuffer(lgreen("<required>   [optional]"))
	SayToBuffer(yellow("/wl add <!server> <filename>"))
	SayToBuffer("    Add a file to the queue. MUST be used in server's channel.")
	SayToBuffer("    /wl add !fileserver this_is_the_file.txt")

	SayToBuffer(yellow("/wl del [0]"))
	SayToBuffer("    Deletes entry at [position] in stack")
	SayToBuffer("    [position] is optional. Defaults to record at startpos")
	SayToBuffer("    del [start-stop] will delete a range of records.")
	SayToBuffer("    note the lack of spaces around the hyphen")

	SayToBuffer(yellow("/wl delblock <0-0>"))
	SayToBuffer("    I forgot I had already written this into the del command")
	
	SayToBuffer(yellow("/wl saveblock <0-0> <filename>"))
	SayToBuffer("    Moves a range of records <0-0> to a request file <filename>")
	SayToBuffer("    note the lack of spaces around the hyphen")

	SayToBuffer(yellow("/wl list"))
	SayToBuffer("    List requests in the stack from startpos to limit")

	SayToBuffer(yellow("/wl limit [x]"))
	SayToBuffer("    [x] is the number of records to list from startpos.")
	SayToBuffer("    limit alone toggles list limiting on or off.")

	SayToBuffer(yellow("/wl clearstack"))
	SayToBuffer("    Clear the current stack.")
	SayToBuffer(lred("    There is no undo! There is no backup!"))

	SayToBuffer(yellow("/wl req [0]"))
	SayToBuffer("    Request an entry from the stack")
	SayToBuffer("    req alone requests record at startpos")
	SayToBuffer("    entering the record # will request that record.")
	SayToBuffer("    If find has been used, the findlist will be processed first.")
	SayToBuffer("    This behavior can be cancelled with unfind.")
	SayToBuffer("    The request list is saved every 10th request.")

	SayToBuffer(yellow("/wl open <filename>"))
	SayToBuffer("    Open request file <filename.req>")
	SayToBuffer(yellow("/wl save"))
	SayToBuffer("    Save current request stack to disk")
	SayToBuffer(yellow("/wl autoreq"))
	SayToBuffer("    Enable/disable auto-requesting")
	SayToBuffer(yellow("/wl auto"))
	SayToBuffer("    Enable/disable auto-requesting")
	SayToBuffer(yellow("/wl files"))
	SayToBuffer("    List of library and request files")
	SayToBuffer("    Be patient. Library entries can number in the millions")
	SayToBuffer("    This operation can take a few moments")

	SayToBuffer(yellow("/wl startpos [0]"))
	SayToBuffer("    Start position for auto request")
	SayToBuffer("    list will also start here.")

	SayToBuffer(yellow("/wl resetq"))
	SayToBuffer("    Moves stuck request to storage list")

	SayToBuffer(yellow("/wl cycle"))
	SayToBuffer("    Moves current request to bottom of list")

	SayToBuffer(yellow("/wl recycle"))
	SayToBuffer("    Re-issues current request")

	SayToBuffer(yellow("/wl find <searchterm>"))
	SayToBuffer("    Find matches in current request list")
	SayToBuffer("    This list is record numbers of found items.")
	SayToBuffer("    it is processed lifo and overrides record numbers")
	SayToBuffer("    and startpos unless unfind is used to empty findlist")
	SayToBuffer("    You can del members of findlist, but must re-issue find")
	SayToBuffer("    command each time to refresdh the list")

	SayToBuffer(yellow("/wl notfind"))
	SayToBuffer("    Find entries in list not containing searchterm")
	SayToBuffer(yellow("/wl unfind"))
	SayToBuffer("    Clear find list")
#	SayToBuffer(yellow("/wl [sf] showfind"))
#	SayToBuffer("    Show find list")
#	SayToBuffer(yellow("/wl [vf] viewfind"))
#	SayToBuffer("    Show saved find list")
	SayToBuffer(yellow("/wl savefind <filename>"))
	SayToBuffer("    Move find list entries to a request file <filename>")

	SayToBuffer(yellow("/wl fixhist"))
	SayToBuffer("    Convert '_' to ' ' in history file filenames")
	SayToBuffer("    Disabled by default, read script, line 360")

	SayToBuffer(yellow("/wl chkhist"))
	SayToBuffer("    Toggle checking of the history file")
	SayToBuffer("    exact matches only right now. Need to convert to re(). lazy shit")

	SayToBuffer(yellow("/wl chknick"))
	SayToBuffer("    Toggle checking of the fileserver present in channel")
	SayToBuffer("    off is only useful if !trigger and owner nick are different")

	SayToBuffer(yellow("/wl waitfor <nick>"))
	SayToBuffer("    Wait for a fileserver to join the channel before starting requests")
	SayToBuffer("    Not working!! Fix this shit!")

	SayToBuffer(yellow("/wl store [0]"))
	SayToBuffer("    Transfers record [x] or record at startpos to the storage list")

	SayToBuffer(yellow("/wl storelist"))
	SayToBuffer("    Show contents of storage list")
	SayToBuffer("    sl can also be used")

	SayToBuffer(yellow("/wl [un] unstore [0]"))
	SayToBuffer("    Return record [x] of storage list to request list")
	SayToBuffer("    unstore end will return last stored entry to request list")
	SayToBuffer("    unstore all will return everything to the request list")
	SayToBuffer("    un can also be used")
	
	SayToBuffer(yellow("/wl [sp] storepaste [0]"))
	SayToBuffer("    Paste stored request into buffer input line")
	SayToBuffer("    Request is removed from storage.")
	SayToBuffer("    Script auto switches to channel.")
	SayToBuffer("    sp can also be used")

	SayToBuffer(yellow("/wl storeclear"))
	SayToBuffer("    Clear storage list.")
	SayToBuffer(lred("    There is no undo! There is no backup!"))

	SayToBuffer(yellow("/wl import <file> <ircserver.channel>"))
	SayToBuffer("    Import <file.ext> into request list for <ircserver.channel>")
	SayToBuffer("    Line Format: !fileservername file_being_requested.ext")
	SayToBuffer("    mostly used for downloaded search results")
	SayToBuffer("    no blank lines")

	SayToBuffer(yellow("/wl export <file> <searchterm>"))
	SayToBuffer("    Export all entries matching <searchterm> to <file>")
	SayToBuffer("    Entries are removed from request list")
	SayToBuffer("    Do not specify an extension .req will be added")

	SayToBuffer(yellow("/wl listbuild <fileserver> <ircserver.#channel>"))
	SayToBuffer(lred("    Do Not Use. Non-working. Use script in leechdir"))
	SayToBuffer("    Build search list for a fileserver.")
	SayToBuffer("    Download and unarchive fileservers filelist. Rename file to <fileserver>.lst")
	SayToBuffer("    Move file to weeleechdata directory and issue command")
	SayToBuffer("    This runs an external script")
	SayToBuffer("    lb can also be used")


	SayToBuffer(yellow("/wl listsearch <fileserver> <searchterm>"))
	SayToBuffer(lred("    Do Not Use. Non-working. Use script in leechdir"))
	SayToBuffer("    Search <fileserver> list for <searchterm>.")
	SayToBuffer("    This runs an external search script and adds results to request list")
	SayToBuffer("    <fileserver> can be <all> to search all lists.")
	SayToBuffer("    Duplicates are skipped. History check can be disabled")
	SayToBuffer("    ls can also be used")

	SayToBuffer(yellow("/wl [ll] listlists"))
	SayToBuffer("    List the libraries in weeleechdir")

	SayToBuffer(yellow("/wl delay <n>"))
	SayToBuffer("    Delay n seconds between requests.")

	SayToBuffer(yellow("/wl strip <searchterm>"))
	SayToBuffer("    Remove entries matching searchterm. Case sensitive")
	
	SayToBuffer(yellow("/wl nostrip <searchterm>"))
	SayToBuffer("    Strip all except searchterm")

	SayToBuffer(yellow("/wl review"))
	SayToBuffer("    Re-list entries after an operation")
	SayToBuffer("In the WeeLeech buffer /wl is optional")
	
	SayToBuffer(" ")
	SayToBuffer(yellow("Building and searching libraries:"))
	SayToBuffer("    Use the two scripts located in " + leechdir)
	SayToBuffer(" ")
	SayToBuffer("    Usage: python -m searcher <fileserver> <searchterm_with_underscores>")
	SayToBuffer("           This will list results in a request file you can then open")
	SayToBuffer("    Usage: python -m builder <fileserver> <network.#channel>")
	return


#*******************grabber routines************************
def Grabber_cb(data, buffer, args):
	"""Callback for /grab command."""
	new_items = 0
	working_list = []
	search_term = args
	own_lines = weechat.hdata_pointer(weechat.hdata_get('buffer'), buffer, 'own_lines')
	if own_lines:
		line = weechat.hdata_pointer(weechat.hdata_get('lines'), own_lines, 'first_line')
		hdata_line = weechat.hdata_get('line')
		hdata_line_data = weechat.hdata_get('line_data')
		while line:
			data = weechat.hdata_pointer(hdata_line, line, 'data')
			if data:
				msg = cstrip(weechat.hdata_string(hdata_line_data, data, 'message'))
				msg = msg.strip()
				if msg.startswith('!'):
					temp = msg.lower()
					if search_term.lower() in temp:
						working_list.append(msg)
			line = weechat.hdata_move(hdata_line, line, 1)
	if working_list:
		the_buff = weechat.current_buffer()
		buf_name = weechat.buffer_get_string(the_buff, 'name')
		for entry in working_list:
			entry = entry.strip()
			if not "/" in entry:
				if RequestStack.AddRequest([buf_name, entry.strip()]):
					new_items = new_items + 1
	weechat.prnt(buffer, "Grabber: %d entries found.  %d entries added" %(len(working_list),new_items))
	return weechat.WEECHAT_RC_OK

def NickGrabber_cb(data, buffer, args):
	"""Callback for /gbnick command."""
	new_items = 0
	working_list = []
	search_nick = args
	own_lines = weechat.hdata_pointer(weechat.hdata_get('buffer'), buffer, 'own_lines')
	if own_lines:
		line = weechat.hdata_pointer(weechat.hdata_get('lines'), own_lines, 'first_line')
		hdata_line = weechat.hdata_get('line')
		hdata_line_data = weechat.hdata_get('line_data')
		while line:
			data = weechat.hdata_pointer(hdata_line, line, 'data')
			if data:
				nick = cstrip(weechat.hdata_string(hdata_line_data, data, 'prefix'))
				if nick.lower() == search_nick.lower():
					msg = cstrip(weechat.hdata_string(hdata_line_data, data, 'message'))
					msg = msg.strip()
					if msg.startswith('!'):
						working_list.append(msg)
			line = weechat.hdata_move(hdata_line, line, 1)
	if working_list:
		the_buff = weechat.current_buffer()
		buf_name = weechat.buffer_get_string(the_buff, 'name')
		for entry in working_list:
			entry = entry.strip()
			if not "/" in entry:
				if RequestStack.AddRequest([buf_name, entry.strip()]):
					new_items = new_items + 1
	weechat.prnt(buffer, "NickGrabber: %d entries found.  %d entries added" %(len(working_list),new_items))
	return weechat.WEECHAT_RC_OK

def cstrip(text):
	"""Use weechat color strip on text."""
	return weechat.string_remove_color(text, '')

def JunkFunction(blah, blahblah):
	RequestStack.ReqCmnd(None)
	return weechat.WEECHAT_RC_OK

def ResetQueue():
	RequestStack.ReQueue()
	

#**************************callback routines**************************
def FileRecv_cb(data, signal, signal_data):
	weechat.infolist_next(signal_data)
	status = weechat.infolist_string(signal_data, 'status_string')
	filename = weechat.infolist_string(signal_data, 'filename')
	local_filename = weechat.infolist_string(signal_data, 'local_filename')
	size = weechat.infolist_string(signal_data, 'size')
	remote_nick = weechat.infolist_string(signal_data, 'remote_nick')
	direction = weechat.infolist_string(signal_data, 'type_string')
	if direction == "file_recv_active":
		if status == "failed":
			if RequestStack.file_in_process:
				RequestStack.ReQueue()
		if status == "done":
			RequestStack.UpdateHistory(filename)
			if RequestStack.auto_request:
				SayToBuffer("%s: %s" %(lgreen("Recieved"), filename))
			else:
				SayToBuffer("%s: %s" %(lred("Recieved"), filename))
			RequestStack.file_in_process = []
			if RequestStack.auto_request:
				pause_hook = weechat.hook_timer(1000 * auto_req_timer, 0, 1, "JunkFunction", "")
			else:
				SayToBuffer("Autoreq is disabled.")
	return weechat.WEECHAT_RC_OK

def ExternSearch_cb(data: str, command: str, return_code: int, out: str, err: str) -> int:
	if return_code == weechat.WEECHAT_HOOK_PROCESS_ERROR:
		weechat.prnt("", "Error with command '%s'" % command)
		return weechat.WEECHAT_RC_OK
	if return_code >= 0:
		weechat.prnt("", "return_code = %d" % return_code)
	if out:
		weechat.prnt("", "stdout: %s" % out)
	if err:
		weechat.prnt("", "stderr: %s" % err)
	return weechat.WEECHAT_RC_OK
#hook = weechat.hook_process("ls", 5000, "ExternSearch_cb", "")

def WeeLeech_cb(data, buffer, args):
	argument_list = args.split()
	CommandProcess(buffer, argument_list)
	return weechat.WEECHAT_RC_OK

def Input_cb(data, buffer, input_data):
	argument_list = input_data.split()
	CommandProcess(buffer, argument_list)
	return weechat.WEECHAT_RC_OK

def WeeLeechClose_cb(data, buffer):
	#weechat.unhook(mainhook)
	#weechat.unhook(grabhook)
	#weechat.unhook(xferhook)
	#weechat.unhook(ngrabhook)
	#weechat.buffer_close(buffer)
	return weechat.WEECHAT_RC_OK

def CommandProcess(buffer, command_line):
	global auto_req_timer
	valid_args = ["add", "del", "delblock", "list", "clearstack", "req", "save", "auto", "strip",
				"sort", "import", "startpos", "autoreq", "chkhist", "chknick", "notfind",
				"resetq", "status", "stat", "store", "unstore", "us", "storelist", 
				"sl", "storepaste", "sp", "limit", "listbuild", "lb", "listsearch",
				"ls", "listlists", "ll", "recycle", "cycle", "find", "findoff", "nostrip", 
				"storeclear", "sc", "showfind", "sf", "savefind", "viewfind", "vf", "files",
				"saveblock", "sb", "delay", "waitfor", "export", "review", "unfind", "open"]
	if command_line[0].isnumeric():
		RequestStack.ReqCmnd(int(command_line[0]))
		return weechat.WEECHAT_RC_OK
	command = command_line[0].lower()
	if not command in valid_args:
		ShowHelp()
		SayToBuffer("WeeLeech: Not a valid command: {0}".format(command))
		return weechat.WEECHAT_RC_OK
	if command == "add" and len(command_line) > 1:
		junk = str(rejoin(command_line[1:]))
		the_buff = weechat.current_buffer()
		buf_name = weechat.buffer_get_string(the_buff, 'name')
		RequestStack.AddRequest([buf_name, junk])
	elif command == "del":       #and len(command_line) > 1:
		if len(command_line) > 1:
			RequestStack.DelRequest(command_line[1])
		else:
			RequestStack.DelRequest(RequestStack.start_pos)
	elif command == "delblock" and len(command_line) > 1:
		RequestStack.DeleteBlock(command_line[1])
	elif command == "saveblock" or command == "sb" and len(command_line) > 1:
		RequestStack.SaveBlock(command_line[1])
	elif command == "clearstack":
		RequestStack.ClearStack()
	elif command == "autoreq" or command == "auto":
		if RequestStack.auto_request == False:
			RequestStack.auto_request = True
			SayToBuffer("WeeLeech: Autoreq enabled")
		else:
			RequestStack.auto_request = False
			SayToBuffer("WeeLeech: Autoreq disabled")
	elif command == "review":
		if RequestStack.re_view:
			RequestStack.re_view = False
		else:
			RequestStack.re_view = True
	elif command == "chkhist":
		RequestStack.SetHistCheck()
	elif command == "chknick":
		RequestStack.SetNickCheck()
	elif command == "status" or command == "stat":
		RequestStack.Status()
	elif command == "cycle":
		if len(command_line) > 1:
			trash = command_line[1]
		else:
			trash = RequestStack.start_pos
		RequestStack.CycleReqList(trash)
	elif command == "recycle":
		RequestStack.ReCycleReq()
	elif command == "notfind" and len(command_line) > 1:
		the_search_term = command_line[1:]
		RequestStack.NotFindInList(the_search_term)
	elif command == "find" and len(command_line) > 1:
		the_search_term = command_line[1:]
		RequestStack.FindInList(the_search_term)
	elif command == "findoff" or command == "unfind":
		RequestStack.FindListClear()
		
	elif command == "files":
		SayToBuffer("Scanning files...")
		RequestStack.Files()
		
	elif command == "open":
		if len(command_line) > 1:
			RequestStack.OpenRequestFile(command_line[1])
	elif command == "delay":
		pauselength = 15
		if len(command_line) > 1:
			pauselength = int(command_line[1])
			auto_req_timer = pauselength
	elif command== "nostrip":                         
		if len(command_line) < 1:
			SayToBuffer("WeeLeech: Nostrip requires 1 argument.")
			SayToBuffer("WeeLeech: extension to keep")
			return
		RequestStack.NotStripTerm(command_line[1])
	elif command== "strip":
		if len(command_line) < 1:
			SayToBuffer("WeeLeech: Strip requires 1 argument.")
			SayToBuffer("WeeLeech: extension to strip")
			return
		if command_line[1].startswith("."):
			RequestStack.StripExtension(command_line[1])
		else:
			RequestStack.StripTerm(command_line[1:])
	elif command == "import":
		if len(command_line) < 2:
			SayToBuffer("WeeLeech: Import requires 2 arguments.")
			SayToBuffer("WeeLeech: 1: file to open  2: channel to use (server.#channel)")
			return
		else:
			file_to_open = leechdir + command_line[1]
			the_chan = command_line[2].lower()
		if os.path.isfile((file_to_open)):
			SayToBuffer("WeeLeech: File was found.")
			with open(file_to_open, 'r', encoding='utf-8', errors='ignore') as infile:
				book_list = infile.readlines()
				infile.close()
			for entry in book_list:
				if entry.startswith("!"):
					RequestStack.AddRequest([the_chan, entry.strip()])
			SayToBuffer("WeeLeech: Imported %d entries." %(len(book_list)))
		else:
			SayToBuffer("WeeLeech: File was not found.")
			SayToBuffer("Unzip/unrar file first. Rename file for ease.")
			SayToBuffer("Move file to /weechat/python/weeleechdata directory.")
	elif command == "export":
		if len(command_line) < 2:
			SayToBuffer("WeeLeech: Export requires 2 arguments.")
			SayToBuffer("WeeLeech: 1: filename to use (no extension)  2: searchterm")
			return
		file_to_open = leechdir + command_line[1] + ".req"
		searchterm = command_line[2:]
		book_list = RequestStack.Export(searchterm)
		if book_list:
			with open(file_to_open, 'a') as outfile:
				json.dump(book_list, outfile)
			SayToBuffer("WeeLeech: Exported %d entries." %(len(book_list)))
			
	elif command == "startpos":
		which_one = 0
		if len(command_line) == 2 and command_line[1].isdecimal():
			which_one = int(command_line[1])
		RequestStack.SetStart(which_one)
		
#def is_digit(variable):
#	if variable.isdecimal():
#		return True
#	return False

	elif command == 'limit':
		if len(command_line) == 2:
			which_one = int(command_line[1])
			RequestStack.list_limit = which_one
			RequestStack.list_limit_toggle = True
		else:
			if RequestStack.list_limit_toggle:
				RequestStack.list_limit_toggle = False
			else:
				RequestStack.list_limit_toggle = True
	elif command == "sort":
		RequestStack.SortStack()
	elif command == "list":
		RequestStack.ViewStack()
	elif command == "req":
		if len(command_line) == 2 and command_line[1].isnumeric():
			which_one = int(command_line[1])
		else:
			which_one = RequestStack.start_pos
		RequestStack.ReqCmnd(which_one)
	elif command == "save":
		RequestStack.SaveStack()
	elif command == "savefind":
		RequestStack.SaveFindList()
	elif command == "viewfind":
		RequestStack.ViewFindList()
	elif command == "showfind":
		RequestStack.ShowFindList()
	elif command == "resetq":
		RequestStack.ReQueue()
	elif command == "waitfor":
		if len(command_line) == 3:
			for_who = command_line[1]
			the_chan = command_line[2]
			RequestStack.wait_for = [for_who, the_chan]
		else:
			SayToBuffer("WeeLeech: waitfor requires 2 arguments.")
			SayToBuffer("WeeLeech: the nick to wait for.")
			SayToBuffer("WeeLeech: the channel.")
			return

	elif command == "storepaste" or command == "sp":
		if RequestStack.req_stack_store:
			which_one = 0
			if len(command_line) == 2:
				if command_line[1] == "end":
					which_one = len(RequestStack.req_stack_store) - 1
				else:
					which_one = int(command_line[1])
			to_paste = RequestStack.req_stack_store.pop(which_one)
			if ':' in to_paste[0]:
				temp = to_paste[0].split(":")
				chan_name = ".".join(temp)
			else:
				chan_name = to_paste[0]
			cmnd_chan = weechat.buffer_search("", chan_name)
			SayToBuffer("Store: Pasting %s.to %s" %(to_paste[1],chan_name))
			weechat.command(cmnd_chan, "/input insert " + to_paste[1])
			weechat.command(cmnd_chan, "/buffer " + chan_name)
		else:
			SayToBuffer("Storage is empty.")

	elif command == "storelist" or command == "sl":
		SayToBuffer("Storage: List of %d stored entries." %(len(RequestStack.req_stack_store)))
		if RequestStack.req_stack_store:
			for counter, entry in enumerate(RequestStack.req_stack_store):
				if entry:
					SayToBuffer("Stored: (%d) - %s." %(counter, entry[1]))
		else:
			SayToBuffer("Storage is empty.")

	elif command == "store":
		which_one = 0
		if len(command_line) == 2:
			which_one = int(command_line[1])
			if not RequestStack.req_stack:
				SayToBuffer("Request stack empty.")
			elif which_one > len(RequestStack.req_stack):
				SayToBuffer("Request out of range.")
			else:
				the_item = RequestStack.req_stack.pop(which_one)
				SayToBuffer("Store: %s moved to storage list." %(the_item[1]))
				RequestStack.req_stack_store.append(the_item)
				RequestStack.SaveStore()

	elif command == "unstore":
		if not RequestStack.req_stack_store:
			SayToBuffer("Store: Storage list is empty.")
			return
		which_one = 0
		if len(command_line) == 2:
			if command_line[1] == "end":
				which_one = len(RequestStack.req_stack_store) - 1
			elif command_line[1] == "all":
				the_item = RequestStack.UnStoreAll()
			else:
				which_one = int(command_line[1])
		the_item = RequestStack.DelStore(which_one)
		SayToBuffer("Unstore: %s returned to main Queue." %(the_item[1]))
		RequestStack.req_stack.append(the_item)
		RequestStack.SaveStore()

	elif command == "listsearch" or command == "ls":
		SayToBuffer("Does not work. Use external scripts in leechdir")
		return
		if len(command_line) > 2:
			searchterm = "_".join(command_line[2:])
			list2srch = command_line[1] + "_clean.lst"
#			ListSearch2(list2srch, searchterm)
			current_cwd = os.getcwd()
			
			basedir = basepath + "/python/weeleech/"
			os.chdir(basedir)
			extern_cmnd = basedir + "python -m searcher " + list2srch + " " + searchterm
			os.chdir(current_cwd)
		#	leechdir = basepath + "/python/weeleech/weeleechdata/"
			#extern_cmnd = "python -m searcher " + list2srch + " " + searchterm
			weechat.hook_process(extern_cmnd, 60000, "ListSearch_cb", "")

	elif command == "listlists" or command == "ll":
		list_of_lists = []
		list_of_files = os.listdir(leechdir)
		if list_of_files:
			SayToBuffer("Filelists found:")
			for entry in list_of_files:
				if "_clean.lst" in entry:
					list_of_lists.append(entry)
			list_of_lists = sorted(list_of_lists)
			for entry in list_of_lists:
				SayToBuffer(entry)
		else:
			SayToBuffer("No list files found. Request and download some.")
			SayToBuffer("Unzip/unrar file fist. Rename file for ease.")
			SayToBuffer("Move file to /weechat/python/weeleechdata directory.")
			SayToBuffer("Use listbuild command.")

	elif command == "listbuild" or command == "lb":
		SayToBuffer("Does not work. Use external scripts in leechdir")
		return
		if len(command_line) == 3:
			base_name = command_line[1]
			the_chan = command_line[2]
			weechat.hook_process(leechdir+"python -m builder base_name the_chan", 
								0, "ListBuild_cb", "")
		#	ListBuild(command_line[1], command_line[2])
	else:
		SayToBuffer("Command not documented. Fix this shit.")
	return weechat.WEECHAT_RC_OK


#These do not work well. use external utilities in leechdir
def ListBuild_cb(data, command, return_code, out, err):
	return
	
	if return_code == weechat.WEECHAT_HOOK_PROCESS_ERROR:
		SayToBuffer("Error with command '%s'" %(command))
		
		return weechat.WEECHAT_RC_OK
	if return_code == weechat.WEECHAT_HOOK_PROCESS_RUNNING:
		SayToBuffer("Processing....")
	if return_code >= 0:
		if return_code == 0:
			with open(leechdir+"search.results", "r") as incoming:
				search_data = json.load(incoming)
			search_blurb = search_data[0]
			data = search_data[1]
			for entry in data:
				RequestStack.AddRequest(entry)
			SayToBuffer(search_blurb)
		elif return_code == 1:
			SayToBuffer("Searcher: Improper argument count.")
		elif return_code == 2:
			SayToBuffer("Searcher: No entries found")
		elif return_code == 3:
			SayToBuffer("Searcher: No list found")
	if err:
		SayToBuffer("ListSearch: %s" %(err))
	return weechat.WEECHAT_RC_OK

def ListSearch_cb(data, command, return_code, out, err):
	return
	if return_code == weechat.WEECHAT_HOOK_PROCESS_ERROR:
		SayToBuffer("Error with command '%s'" %(command))
		SayToBuffer("hello")
		print(weechat.WEECHAT_HOOK_PROCESS_ERROR)

		return weechat.WEECHAT_RC_OK
	if return_code == weechat.WEECHAT_HOOK_PROCESS_RUNNING:
		SayToBuffer("Processing....")
	if return_code >= 10:
		SayToBuffer("Return Code: %d" %(return_code))

		if return_code == 0:
			with open(leechdir+"search.results", "r") as incoming:
				search_data = json.load(incoming)
			search_blurb = search_data[0]
			data = search_data[1]
			for entry in data:
				RequestStack.AddRequest(entry)
			SayToBuffer(search_blurb)
		elif return_code == 10:
			SayToBuffer("Searcher: Improper argument count.")
		elif return_code == 20:
			SayToBuffer("Searcher: No entries found")
		elif return_code == 30:
			SayToBuffer("Searcher: No list found")
	if err:
		SayToBuffer("ListSearch: %s" %(err))
	return weechat.WEECHAT_RC_OK


def Join_cb(data, signal, signal_data):
	the_nick = weechat.info_get("irc_nick_from_host", signal_data)
	crap = signal_data.split()
	if crap[1] == 'JOIN':
		the_chan = crap[2]
	else:
		the_chan = crap[3]
	if RequestStack.wait_for:
		if the_nick.lower() == RequestStack.wait_for[0].lower():
			if the_chan.lower() == RequestStack.wait_for[1].lower():
				print("turning shit on")
				RequestStack.auto_request = True
				weechat.hook_timer(1000 * auto_req_timer, 0, 1, "JunkFunction", "")
	return weechat.WEECHAT_RC_OK

def RemoteControl_cb(data, signal, signal_data):
	weechat.infolist_next(signal_data)
	the_message = weechat.infolist_string(signal_data, 'message')
	the_sender = weechat.infolist_string(signal_data, 'nick')
	trash = the_message.split()
	password = trash[0]
	
	if password != "fuckoffanddie":
		return weechat.WEECHAT_EAT_ALL
	command = trash[1]
	if len(trash) > 2:
		argument = ' '.join(trash[2:])
	if command == "grab" and argument:
		command_out = '/gb ' + argument
		weechat.command("#ebooks", command_out)
	elif command == "chan" and argument:
		command_out = '/buffer ' + argument
		weechat.command("", command_out)
	return weechat.WEECHAT_RC_OK

RequestStack = Stack()

mainhook = weechat.hook_command("wl", "", "", "", "", "WeeLeech_cb", "")
grabhook = weechat.hook_command("gb", "", "", "", "", "Grabber_cb", "")
ngrabhook = weechat.hook_command("gbnick", "", "", "", "", "NickGrabber_cb", "")
xferhook = weechat.hook_signal("xfer_ended", "FileRecv_cb", "")
joinhook = weechat.hook_signal("*,irc_in_join", "Join_cb", "")

#weechat.hook_signal("irc_pv", "RemoteControl_cb", "")
def storage():
	while running:
		chan_data = self.req_stack[ndex][CHAN].replace(":", ".")
		server, chan_name = chan_data.split(".")
		cmnd_out = self.req_stack[ndex][CMND].strip()
		a_list = cmnd_out.split(" ")
		fileserver_nick = a_list[0][1:]
		if self.check_nick:
			if not self.FileServerIsInChannel(chan_data, fileserver_nick):
				self.CycleReqList(ndex)
				crap_counter += 1
				if crap_counter >= too_far:
					self.auto_request = False
					running = False
				else:
					continue
			else:
				running = False

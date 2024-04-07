import os
import json
import weechat

weechat.register("whitelist.py", "jefrendraehd@gmail.com", "1.0", "GPL3", "PV notice blocker", "", "")
perm_list_file = "mywhitelist.json"

#whitelist "Permanent" is loaded from file
#on channel join, get lists of ops and half-ops
#add all to  whitelist "Master"
#both lists = [nick, hostmask]

class WhiteList():
	def __init__(self):
		self.master_list = []
		self.perm_list = []
		self.chan_list = []
		self.notice_level = 1
		self.buffer_name = "WeeWhiteList"
		self.buffer_handle = ''
		self.OpenBuffer()
		self.LoadList()
		self.BuildMasterList()
#		print(self.master_list)
		self.SayToBuffer("Whitelist entries: %d" %(len(self.master_list)))
		
	def BuildMasterList(self):
		self.master_list = []
		self.master_list += self.perm_list
		self.ScanChannels()			#[buffname, handle, oplist, hoplist]

	def SaveList(self):
		with open(perm_list_file, 'w') as outfile:
			json.dump(self.perm_list, outfile)
		outfile.close()
		self.SayToBuffer("WhiteList: Saved %d entries." %(len(self.perm_list)))

	def LoadList(self):
		if os.path.isfile((perm_list_file)):
			with open(perm_list_file, 'r') as infile:
				self.perm_list = json.load(infile)
				infile.close()
			self.SayToBuffer("WhiteList: Loaded %d entries." %(len(self.perm_list)))
		else:
			self.SayToBuffer("WhiteList: Permanent list file not found.")

	def ScanChannels(self):
		buffer_list = self.GetChannelBuffers()		#buffer_list entry = [buffer_name, op_list, hop_list]
		for entry in buffer_list:
			for chan_op in entry[1]:
				if chan_op not in self.master_list:
					self.master_list.append(chan_op)
			if self.notice_level == 2:
				self.SayToBuffer("WhiteList: Added %d chan-ops from %s." %(len(entry[1]), entry[0]))
			for half_op in entry[2]:
				if half_op not in self.master_list:
					self.master_list.append(half_op)
			if self.notice_level == 2:
				self.SayToBuffer("WhiteList: Added %d half-ops from %s." %(len(entry[2]), entry[0]))

	def ListManage(self, args):
		command_line = args.split()
		operation = command_line[0]
		if len(command_line) > 1:
			data = command_line[1]
		if operation == "add":
			if data not in self.master_list:
				self.master_list.append(data)
				self.SayToBuffer("WhiteList: Entry %s added to whitelist." %(data))
			else:
				self.SayToBuffer("WhiteList: Entry %s already whitelisted." %(data))
		if operation == "addperm":
			if data not in self.perm_list:
				self.perm_list.append(data)
				self.SayToBuffer("WhiteList: Entry %s added to permlist." %(data))
				self.SaveList()
			else:
				self.SayToBuffer("WhiteList: Entry %s already in permlist." %(data))
		elif operation == "del":
			if data in self.master_list:
				result = self.master_list.remove(data)
				self.SayToBuffer("WhiteList: Entry %s deleted." %(data))
				self.SaveList()
			else:
				self.SayToBuffer("WhiteList: Entry %s not found." %(data))
		elif operation == "list":
			the_list = "<" + ">--<".join(self.master_list) + ">"
			self.SayToBuffer(the_list)
		elif operation == "buffer":
			if not self.FindBuffer():
				self.OpenBuffer()
		elif operation == "level":
			pass

	def SayToBuffer(self, stuff_to_say):
		if self.FindBuffer():
			weechat.prnt(self.buffer_handle, stuff_to_say)
		else:
			weechat.prnt("", stuff_to_say)

	def FindBuffer(self):
		if weechat.buffer_search("python", self.buffer_name):
			return True
		return False

	def OpenBuffer(self):
		self.buffer_handle = weechat.buffer_new(self.buffer_name,"","","","")
		self.ShowHelp()

	def GetChannelBuffers(self):
		rvalue = []
		infolist = weechat.infolist_get('buffer', '', '')
		while weechat.infolist_next(infolist):
			if weechat.infolist_string(infolist, 'plugin_name') == "irc":
				a_channel = weechat.infolist_string(infolist, 'name')
				server, channel = a_channel.split(".")
				if weechat.info_get('irc_is_channel', channel):
					op_list, half_list = self.GetAllNicks(server, channel)
					rvalue.append([a_channel, op_list, half_list])
#					op_list = half_list = []
		weechat.infolist_free(infolist)
		return rvalue			#buffers =[[channel, [oplist], [hoplist]],....]

	def GetAllNicks(self, server, channel):
		op_list = []
		hop_list = []
		nick_infolist = weechat.infolist_get('irc_nick', '', '%s,%s' %(server, channel))
		while weechat.infolist_next(nick_infolist):
			prefix = weechat.infolist_string(nick_infolist, "prefix")
			thenick = weechat.infolist_string(nick_infolist, "name")
			if prefix == '@': 		# in prefix:
				if self.notice_level == 2:
					self.SayToBuffer("WhiteList: Adding OP: %s." %(thenick))	
				op_list.append(thenick)
			if prefix == '&':
				if self.notice_level == 2:
					self.SayToBuffer("WhiteList: Adding HalfOp: %s." %(thenick))
				hop_list.append(thenick)
		weechat.infolist_free(nick_infolist)
		return op_list, hop_list

	def ShowHelp(self):
		self.SayToBuffer("WhiteList Help:")
		self.SayToBuffer("")
		self.SayToBuffer("Permanent list is loaded into the Master List from disk on startup. ")
		self.SayToBuffer("Active channels are scanned. Ops and Half-Ops are added to Master List.")
		self.SayToBuffer("Additions are not permanent unless added with /whitelist addperm [nick].")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist add [nick]        Add [nick] to Master whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist addperm [nick]    Add [nick] to Permanent whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist del [nick]        Delete [nick] from Master whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist delperm [nick]    Delete [nick] from Permanent whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist buffer            Open whitelist buffer.")
		self.SayToBuffer("")
		self.SayToBuffer("/whitelist list              List Masterlist contents.")
		self.SayToBuffer("")
#		self.SayToBuffer("/whitelist level             Change whitelist notifications.")
#		self.SayToBuffer("                                 0 = minimal to Weechat/WhiteList buffer.")
#		self.SayToBuffer("                                 1 = normal to Weechat/WhiteList buffer.")
#		self.SayToBuffer("                                 2 = Level 1 and alert to current buffer.")
#		self.SayToBuffer("")
		self.SayToBuffer("This buffer is opened on script load. If it is left open, WhiteList will")
		self.SayToBuffer("use it for notifications. Otherwise the main Weechat buffer will be used.")
		self.SayToBuffer("If closed, you can re-open this buffer with /whitelist buffer.")
#		self.SayToBuffer("")
#		self.SayToBuffer("")
		return

WL = WhiteList()

def WhiteList_cb(data, buffer, args):
	if args:
		WL.ListManage(args)
	else:
		ShowHelp()
	return weechat.WEECHAT_RC_OK

def ChannelScan_cb(data, remaining_calls):
	WL.ScanChannels()
	return weechat.WEECHAT_RC_OK

def PVmessage_cb(data, signal, signal_data):
	if weechat.buffer_get_string(signal_data, 'plugin') == 'irc':
		the_sender = weechat.buffer_get_string(signal_data, 'localvar_channel')
		if weechat.info_get('irc_is_nick', the_sender) == '1':
			if the_sender in WL.master_list:
				WL.SayToBuffer("WhiteList: PV Allowed. User: %s" %(the_sender))
				return weechat.WEECHAT_RC_OK
			else:
				WL.SayToBuffer("WhiteList: PV Blocked!  User: %s" %(the_sender))
				weechat.buffer_close(signal_data)
				return weechat.WEECHAT_RC_OK_EAT
	return weechat.WEECHAT_RC_OK

rescan_hook = weechat.hook_timer(1000 * 600, 0, 0, "ChannelScan_cb", "")
weechat.hook_command("whitelist", "", "", "", "", "WhiteList_cb", "")
weechat.hook_signal("irc_pv_opened", "PVmessage_cb", "")
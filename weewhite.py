import os
import json
import weechat

weechat.register("weewhite.py", "jefrendraehd@gmail.com", "1.0", "GPL3", "PV notice blocker", "", "")
perm_list_file = "mywhitelist.json"
open_buffer_start = False



#whitelist "Permanent" is loaded from file
#on channel join, get lists of ops and half-ops and voices
#add all to  whitelist "Master"

class WhiteList():
	def __init__(self):
		self.master_list = []
		self.perm_list = []
		self.chan_list = []
		self.notice_level = 1
		self.buffer_name = "WeeWhite"
		self.buffer_handle = ''
		self.paused = False
		if open_buffer_start:
			self.OpenBuffer()
		self.LoadList()
		self.master_list += self.perm_list
		self.SayToBuffer("WeeWhite entries: %d" %(len(self.master_list)))

	def SaveList(self):
		with open(perm_list_file, 'w') as outfile:
			json.dump(self.perm_list, outfile)
		outfile.close()
		self.SayToBuffer("WeeWhite: Saved %d permanent entries." %(len(self.perm_list)))

	def LoadList(self):
		if os.path.isfile((perm_list_file)):
			with open(perm_list_file, 'r') as infile:
				self.perm_list = json.load(infile)
				infile.close()
			self.SayToBuffer("WeeWhite: Loaded %d permanent entries." %(len(self.perm_list)))
		else:
			self.SayToBuffer("WeeWhite: Permanent list file not found.")

	def ScanChannels(self):
		counter = 0
		self.SayToBuffer("WeeWhite: Performing channel scan.")
		buffer_list = self.GetChannelBuffers()
		for entry in buffer_list:    ##entry = [buffer_name, op_list]
			for chan_op in entry[1]:
				if chan_op[0] not in self.master_list:
					self.master_list.append(chan_op[0])
					counter += 1
			if counter:
				if self.FindBuffer():
					self.SayToBuffer("WeeWhite: Added %d from %s." %(counter, entry[0]))
				counter = 0

	def ListManage(self, args):
		command_line = args.split()
		operation = command_line[0]
		if len(command_line) > 1:
			data = command_line[1]
		if operation == "add":
			if data not in self.master_list:
				self.master_list.append(data)
				self.SayToBuffer("WeeWhite: Entry %s added to WeeWhite." %(data))
			else:
				self.SayToBuffer("WeeWhite: Entry %s already whitelisted." %(data))
		if operation == "addperm":
			if data not in self.perm_list:
				self.perm_list.append(data)
				self.SayToBuffer("WeeWhite: Entry %s added to permlist." %(data))
				self.SaveList()
			else:
				self.SayToBuffer("WeeWhite: Entry %s already in permlist." %(data))
		elif operation == "del":
			if data in self.master_list:
				result = self.master_list.remove(data)
				self.SayToBuffer("WeeWhite: Entry %s deleted." %(data))
				self.SaveList()
			else:
				self.SayToBuffer("WeeWhite: Entry %s not found." %(data))
		elif operation == "list":
			the_list = "<" + ">--<".join(self.master_list) + ">"
			self.SayToBuffer(the_list)
		elif operation == "buffer":
			if not self.FindBuffer():
				self.OpenBuffer()
		elif operation == "level":
			pass
		elif operation == "pause":
			if self.paused:
				self.paused = False
				self.SayToBuffer("WeeWhite un-paused")
			else:
				self.paused = True
				self.SayToBuffer("WeeWhite paused")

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
					if self.FindBuffer():
						self.SayToBuffer("Scanning channel %s." %(channel))
					op_list = self.GetAllNicks(server, channel)
					rvalue.append([a_channel, op_list])
		weechat.infolist_free(infolist)
		return rvalue			#rvalue = [channel, [oplist]]

	def GetAllNicks(self, server, channel):
		op_list = []
		prefixes = ["@","&","+"]
		nick_infolist = weechat.infolist_get('irc_nick', '', '%s,%s' %(server, channel))
		while weechat.infolist_next(nick_infolist):
			prefix = weechat.infolist_string(nick_infolist, "prefix")
			thenick = weechat.infolist_string(nick_infolist, "name")
			if prefix in prefixes:
				op_list.append([thenick, prefix])
		weechat.infolist_free(nick_infolist)
		return op_list

	def ShowHelp(self):
		self.SayToBuffer("WeeWhite Help:")
		self.SayToBuffer("")
		self.SayToBuffer("Permanent list is loaded into the Master List from disk on startup. ")
		self.SayToBuffer("Active channels are scanned. Ops and Half-Ops are added to Master List.")
		self.SayToBuffer("Additions are not permanent unless added with /ww addperm [nick].")
		self.SayToBuffer("")
		self.SayToBuffer("/ww add [nick]        Add [nick] to Master whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww addperm [nick]    Add [nick] to Permanent whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww del [nick]        Delete [nick] from Master whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww delperm [nick]    Delete [nick] from Permanent whitelist.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww buffer            Open WeeWhite buffer.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww list              List Masterlist contents.")
		self.SayToBuffer("")
		self.SayToBuffer("/ww pause             Pause WeeWhite.")
		self.SayToBuffer("")
		self.SayToBuffer("This buffer is opened on script load. If it is left open, WeeWhite will")
		self.SayToBuffer("use it for notifications. Otherwise the main Weechat buffer will be used.")
		self.SayToBuffer("If closed, you can re-open this buffer with /ww buffer.")
		return

WW = WhiteList()

def JunkFunction(blah, blahblah):
	weechat.hook_signal("irc_channel_opened", "ChannelScan_cb", "")
	WW.ScanChannels()
	return weechat.WEECHAT_RC_OK

def WeeWhite_cb(data, buffer, args):
	if args:
		WW.ListManage(args)
	else:
		WW.ShowHelp()
	return weechat.WEECHAT_RC_OK

def ChannelScan_cb(data, signal, signal_data):
	WW.ScanChannels()
	return weechat.WEECHAT_RC_OK

def TimerScan_cb(data, signal):
	WW.ScanChannels()
	return weechat.WEECHAT_RC_OK

def PVmessage_cb(data, signal, signal_data):
	if WW.paused:
		return weechat.WEECHAT_RC_OK
	if weechat.buffer_get_string(signal_data, 'plugin') == 'irc':
		the_sender = weechat.buffer_get_string(signal_data, 'localvar_channel')
		if weechat.info_get('irc_is_nick', the_sender) == '1':
			if the_sender in WW.master_list:
				WW.SayToBuffer("WeeWhite: PV Allowed. User: %s" %(the_sender))
				return weechat.WEECHAT_RC_OK
			else:
				WW.SayToBuffer("WeeWhite: PV Blocked!  User: %s" %(the_sender))
				weechat.buffer_close(signal_data)
				return weechat.WEECHAT_RC_OK_EAT
	return weechat.WEECHAT_RC_OK
	

weechat.command("", "/alias del ww")


part_hook = weechat.hook_signal("irc_channel_closed", "ChannelScan_cb", "")
dlay_hook = weechat.hook_timer(1000 * 30, 0, 1, "JunkFunction", "")
priv_hook = weechat.hook_signal("irc_pv_opened", "PVmessage_cb", "")
scan_hook = weechat.hook_timer(1000 * 600, 0, 0, "TimerScan_cb", "")
cmnd_hook = weechat.hook_command("ww", "", "", "", "", "WeeWhite_cb", "")

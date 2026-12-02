import weechat

#                channel      nick        command to run
JOIN_ACTIONS = {"#rpg-idle": ["Jefren", "/msg rpgidle login Shinjo foxykat1"],}

def join_cb(data, signal, signal_data):
    server = signal.split(",")[0]
    parsed = weechat.info_get_hashtable("irc_message_parse", {"message": signal_data})

    nick = parsed.get("nick", "")
    channel = parsed.get("channel", "").lower()
    my_nick = weechat.info_get("irc_nick", server)

    if channel in JOIN_ACTIONS:
        if not JOIN_ACTIONS[channel][0]:
            JOIN_ACTIONS[channel][0] = my_nick
        if nick == JOIN_ACTIONS[channel][0]:
            buf = weechat.info_get("irc_buffer", f"{server},{channel}")
            weechat.command(buf, JOIN_ACTIONS[channel][1])
    return weechat.WEECHAT_RC_OK

if weechat.register("OnJoin", "JefrenDraehd", "1.0", "GPL3", "Run action on join", "", ""):
    weechat.hook_signal("*,irc_in2_JOIN", "join_cb", "")

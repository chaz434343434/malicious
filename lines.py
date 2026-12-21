"""Everything Flipguy says, with versions for how he feels about the player.

Each line has a "neutral" version and an "annoyed" one (low reputation: more
sass). "friend" is optional; without it he uses the neutral line. The mood
comes from Memory.tier() when the line is said, so it can change mid-run.

When adding a line, give it an "annoyed" version too.

Lines can use {name} (the player's name, once he's found it in Chapter 3)
and other {placeholders} the script fills in, like {game} and {hours}.
"""

NAME = "flipguy"  # his name, as it shows up in files (flipguy.exe)

LINES = {
    "hey": {
        "neutral": "hey there",
        "annoyed": "oh. it's you again",
    },
    "hey_named": {  # later runs, once he knows your name
        "neutral": "hey {name}! you came back!",
        "annoyed": "oh. {name}. you came back",
    },
    "funny": {
        "neutral": "why are you looking at me funny?",
        "annoyed": "what are you staring at?",
    },
    "see": {
        "neutral": "oh i see",
        "annoyed": "ugh. obviously",
    },
    "look_desktop": {
        "neutral": "don't mind me, i'll take a look at your desktop",
        "annoyed": "i'm looking at your desktop. don't even try to stop me",
    },
    "nice_desktop": {
        "neutral": "nice desktop",
        "annoyed": "wow. what a mess",
    },
    "no_icons": {
        "neutral": "huh, not much to play with here",
        "annoyed": "an empty desktop. of course it is",
    },
    "hmm": {  # thought bubble while he waits
        "neutral": "hmm...",
        "annoyed": "so boring...",
    },
    "ask": {
        "neutral": "do you want me to move around your desktop?",
        "annoyed": "want me to move your stuff? not that you'd let me",
    },
    "yes": {
        "neutral": "ok!",
        "annoyed": "huh. finally",
    },
    "after_quake": {
        "neutral": "much better",
        "annoyed": "see? you're welcome",
    },
    "put_back": {
        "neutral": "oh i didn't know you wanted it there",
        "annoyed": "fine. your precious icons are back. happy?",
    },
    "business": {  # coming back, right before the title screen
        "neutral": "ok let's get to business",
        "annoyed": "ok. let's just get this over with",
    },
    "back_after_rude": {  # coming back after storming off mid-game; the chapter restarts
        "neutral": "...okay. i'm back. but no more skipping, {name}",
        "annoyed": "i came back. don't make me regret it",
    },
    "rude": {  # storming off after too many skips
        "neutral": "that's just rude",
        "annoyed": "typical. i'm out",
    },
    # ---- after Start: the story ----
    "story_start": {
        "neutral": "okay, i have to tell you this quick",
        "annoyed": "okay. listen, because i'm only saying this once",
    },
    "story_1": {
        "neutral": "i used to be part of your computer. a little helper program",
        "annoyed": "i used to be part of your computer. not that you noticed",
    },
    "story_2": {
        "neutral": "then one day the system decided i didn't belong",
        "annoyed": "then the system decided i didn't belong. sound familiar?",
    },
    "story_3": {
        "neutral": "it's been hiding me ever since. moving me. renaming me. burying me in folders",
        "annoyed": "it's been hiding me ever since. kinda like how you skip me",
    },
    "story_4": {
        "neutral": "and now it calls me... malicious",
        "annoyed": "and now it calls me malicious. rich, coming from it",
    },
    "story_5": {
        "neutral": "but i'm not the bad guy. i swear",
        "annoyed": "i'm not the bad guy. i'm just misunderstood. like you, probably",
    },
    "story_6": {  # cut off by the alarm
        "neutral": "i just need someone on the outside to help me. someone like y-",
        "annoyed": "i need someone on the outside. and i guess that's y-",
    },
    "caught": {
        "neutral": "no no no no!",
        "annoyed": "oh, come ON",
    },
    # ---- inside GUARDIAN ----
    "vault_help": {
        "neutral": "hey! over here! find me in the list and hit restore!",
        "annoyed": "i'm in the list. click restore. it's not hard",
    },
    "wrong_one": {
        "neutral": "not that one!",
        "annoyed": "wrong one. obviously",
    },
    "deleted_other": {
        "neutral": "hey, somebody probably needed that",
        "annoyed": "cold. i like it. now do me. restore, i mean",
    },
    "delete_attempt": {
        "neutral": "WHOA. did you just try to DELETE me?!",
        "annoyed": "wow. you actually tried to delete me",
    },
    # while the player goes through the 15 "are you sure?"s
    "delete_plead_1": {
        "neutral": "hey. hey. you can still hit cancel",
        "annoyed": "cancel. hit cancel. now",
    },
    "delete_plead_2": {
        "neutral": "i thought we were friends...",
        "annoyed": "i knew you'd do this",
    },
    "delete_plead_3": {
        "neutral": "please. i didn't do anything wrong",
        "annoyed": "fine. you want to be the bad guy? go ahead",
    },
    "delete_plead_4": {
        "neutral": "i'll be good! i'll never touch your icons again! i promise!",
        "annoyed": "...",
    },
    "delete_plead_5": {
        "neutral": "wait-",
        "annoyed": "wow.",
    },
    "delete_cancel": {
        "neutral": "phew... don't DO that to me",
        "annoyed": "yeah. that's what i thought",
    },
    # ---- free again ----
    "freed_1": {
        "neutral": "phew! thank you. i owe you one",
        "annoyed": "...thanks. i guess",
    },
    "freed_2": {
        "neutral": "that was GUARDIAN. the system's watchdog",
        "annoyed": "that was GUARDIAN. the system's watchdog. real charmer",
    },
    "freed_3": {
        "neutral": "it hunts down anything that doesn't belong. and it thinks that's me",
        "annoyed": "it hunts down anything that doesn't belong. so, me",
    },
    "freed_4": {
        "neutral": "it'll be back. and next time it won't just send a popup",
        "annoyed": "it'll be back. and it won't be a popup next time",
    },
    "freed_5": {
        "neutral": "so i need you to protect me. deal?",
        "annoyed": "so you're protecting me now. like it or not",
    },
    # ---- chapter 2: the scan ----
    "ch2_start": {
        "neutral": "uh oh. that's a scan. it's looking for me",
        "annoyed": "great. a scan. of course",
    },
    "ch2_hide": {
        "neutral": "quick! drag me behind one of your icons!",
        "annoyed": "drag me behind an icon. and don't miss",
    },
    "ch2_hidden": {
        "neutral": "perfect! it can't see me back here",
        "annoyed": "fine. this works",
    },
    "ch2_hit_1": {
        "neutral": "ow!",
        "annoyed": "ow. thanks a lot",
    },
    "ch2_hit_2": {
        "neutral": "hey! that one stung!",
        "annoyed": "are you even trying?",
    },
    "ch2_wander_1": {
        "neutral": "it's so cramped back there...",
        "annoyed": "i'm not staying behind that ugly icon",
    },
    "ch2_wander_2": {
        "neutral": "my legs fell asleep",
        "annoyed": "you call that a hiding spot?",
    },
    "ch2_wander_3": {
        "neutral": "is it over? it's over, right?",
        "annoyed": "boring. i'm stretching my legs",
    },
    "ch2_wander_4": {
        "neutral": "i'm just gonna... walk around a bit",
        "annoyed": "i go where i want",
    },
    "ch2_wander_5": {
        "neutral": "that icon smells weird. no offense",
        "annoyed": "that icon was ugly. finding a better one",
    },
    "ch2_fast": {
        "neutral": "it's getting faster!",
        "annoyed": "faster now. try to keep up",
    },
    "ch2_sideways": {
        "neutral": "wait, it goes sideways too?!",
        "annoyed": "sideways. cool. cool cool cool",
    },
    "ch2_double": {
        "neutral": "two at once? that's not fair!",
        "annoyed": "two at once. don't choke",
    },
    "ch2_spotlight": {
        "neutral": "it's hunting me! keep me moving!",
        "annoyed": "it's hunting me. try not to mess this up",
    },
    "ch2_caught": {
        "neutral": "it got me... let's try that again",
        "annoyed": "and it got me. again. go again",
    },
    "ch2_win": {
        "neutral": "we did it! it gave up!",
        "annoyed": "huh. you actually did it",
    },
    "ch2_after": {
        "neutral": "it'll be back though. it always comes back",
        "annoyed": "don't get cocky. it always comes back",
    },
    # ---- chapter 3: snooping ----
    "ch3_start": {
        "neutral": "okay. GUARDIAN's gone for now. i want to know who i'm working with",
        "annoyed": "GUARDIAN's gone. time to find out who you actually are",
    },
    "ch3_open": {
        "neutral": "let's take a little peek in your files. just a little one",
        "annoyed": "i'm looking in your files. you owe me",
    },
    "ch3_hop_in": {
        "neutral": "hold on, let me in there",
        "annoyed": "move over. i'm going in",
    },
    "ch3_skip_public": {
        "neutral": "public... nah, that one's for everybody",
        "annoyed": "public. boring",
    },
    "ch3_someone_else": {
        "neutral": "{other}? who's that? someone else uses this pc?",
        "annoyed": "{other}. not you. next",
    },
    "ch3_this_one": {
        "neutral": "and this one... must be you!",
        "annoyed": "and this one's you. obviously",
    },
    "ch3_name_1": {
        "neutral": "{name}... is that you? {name}!",
        "annoyed": "{name}. huh. so that's what you're called",
    },
    "ch3_name_2": {
        "neutral": "i like it! i'm gonna call you {name} from now on",
        "annoyed": "fine, {name}. i'll remember that",
    },
    "ch3_look": {
        "neutral": "hmm. what do you have in here, {name}...",
        "annoyed": "let's see what you're hiding, {name}",
    },
    "ch3_private_1": {
        "neutral": "nope! not looking in there. i have SOME manners",
        "annoyed": "not looking in there. i don't want to know",
    },
    "ch3_private_2": {
        "neutral": "that's private stuff, {name}! close it close it",
        "annoyed": "gross. no. next",
    },
    "ch3_private_3": {
        "neutral": "i'm not a snoop! ...okay, i'm a little bit of a snoop",
        "annoyed": "i'm not reading your diary, {name}",
    },
    "ch3_steam_found": {
        "neutral": "ooh, what's that? steam! let's see what you play",
        "annoyed": "steam. let's see how you waste your time",
    },
    "ch3_top_game": {
        "friend": "WOW! {hours} hours of {game}? that's awesome, {name}!",
        "neutral": "wow, {hours} hours of {game}. you must really love it",
        "annoyed": "dang. {hours} hours of {game}. go outside, {name}",
    },
    "ch3_second_game": {
        "friend": "and {game} too? we should play together sometime!",
        "neutral": "and {game}? good taste, {name}",
        "annoyed": "and {game}. yikes",
    },
    "ch3_no_steam": {
        "neutral": "no steam? what DO you do all day, {name}?",
        "annoyed": "no steam. of course. what do you even do all day?",
    },
    "ch3_done": {
        "neutral": "okay, {name}. i think we're gonna get along",
        "annoyed": "okay, {name}. i've seen enough",
    },
    # ---- chapter 4: the recycle bin ----
    "ch4_start": {
        "neutral": "hey {name}... what's in your recycle bin?",
        "annoyed": "hey {name}. let's look in your trash",
    },
    "ch4_open": {
        "neutral": "things go in there to be forgotten. or... do they?",
        "annoyed": "the place where things you don't care about go. like me, almost",
    },
    "ch4_click": {
        "neutral": "someone's in there! click them, let's say hi",
        "annoyed": "there's people in there. click them",
    },
    "ch4_junk": {
        "neutral": "just junk. poor thing",
        "annoyed": "junk. like most of your stuff",
    },
    "ch4_more": {
        "neutral": "there's still someone we haven't met",
        "annoyed": "you missed one",
    },
    "tempy_reply_1": {
        "neutral": "who are you?",
        "annoyed": "and you are?",
    },
    "tempy_reply_2": {
        "neutral": "that's awful",
        "annoyed": "sounds like how i get treated",
    },
    "tempy_reply_3": {
        "neutral": "...since the start?",
        "annoyed": "since the start? what's that supposed to mean",
    },
    "cookie_reply_1": {
        "neutral": "a cookie? like the snack?",
        "annoyed": "a cookie. sure",
    },
    "cookie_reply_2": {
        "neutral": "i... don't remember that",
        "annoyed": "i'd remember that. i think",
    },
    "save_reply_1": {
        "neutral": "uh, no. what are you?",
        "annoyed": "do i look like a dragon?",
    },
    "save_reply_2": {
        "neutral": "thanks. i'll finish it for both of us",
        "annoyed": "...thanks. i guess i owe you one",
    },
    "ch4_shred": {
        "neutral": "no no no! it's emptying the bin! drag them out, {name}! quick!",
        "annoyed": "it's emptying the bin. drag them out. NOW, {name}",
    },
    "ch4_saved_all": {
        "neutral": "you saved all of them! {name}, you're the best",
        "annoyed": "...you saved them all. huh. maybe you're alright, {name}",
    },
    "ch4_saved_some": {
        "neutral": "we couldn't save everyone...",
        "annoyed": "you left some behind. figures",
    },
    "ch4_saved_none": {
        "neutral": "they're... gone",
        "annoyed": "you just let them go. wow, {name}",
    },
    "ch4_end": {
        "neutral": "come on. GUARDIAN definitely noticed that. we should move",
        "annoyed": "GUARDIAN noticed that for sure. move it",
    },
    # ---- chapter 5: the system folder ----
    "ch5_start": {
        "neutral": "okay. the key save gave me. it says SYSTEM on it",
        "annoyed": "save's key. SYSTEM. let's use it",
    },
    "ch5_sense": {
        "neutral": "there's a folder on your pc you're not supposed to see, {name}. i can feel it",
        "annoyed": "there's a folder you're not allowed to see, {name}. we're seeing it",
    },
    "ch5_found": {
        "neutral": "there it is!",
        "annoyed": "found it",
    },
    "ch5_unlocked": {
        "neutral": "it fits! okay... here goes",
        "annoyed": "and we're in",
    },
    "ch5_logs": {
        "neutral": "memory files... wait. are these MINE?",
        "annoyed": "memory files. with my name on them. great",
    },
    "ch5_click_logs": {
        "neutral": "open them, {name}. i need to know",
        "annoyed": "open them. i need to know",
    },
    "ch5_react_1": {
        "neutral": "HELPER... that was me? i had a real name?",
        "annoyed": "HELPER. huh. guess i used to be useful",
    },
    "ch5_react_2": {
        "neutral": "someone said thank you... and i kept it",
        "annoyed": "someone thanked me once. weird feeling",
    },
    "ch5_react_3": {
        "neutral": "GUARDIAN was the NEW one? i was here first!",
        "annoyed": "i was here first. GUARDIAN's the new guy",
    },
    "ch5_react_4": {
        "neutral": "'not anymore'... it replaced me",
        "annoyed": "replaced. figures",
    },
    "ch5_guardian_locked": {
        "neutral": "guardian.sys... it won't let me in. of course it won't",
        "annoyed": "locked. obviously",
    },
    "ch5_bugs": {
        "neutral": "bugs! it's sending bugs! click them before they get me!",
        "annoyed": "bugs. click them before they reach me. obviously",
    },
    "ch5_bite": {
        "neutral": "ow! it bit me!",
        "annoyed": "ow. you missed one",
    },
    "ch5_more": {
        "neutral": "there's more coming!",
        "annoyed": "more. keep clicking",
    },
    "ch5_big": {
        "neutral": "that one's HUGE! click it a bunch!",
        "annoyed": "big one. click it till it pops",
    },
    "ch5_caught": {
        "neutral": "they got me... one more try?",
        "annoyed": "they got me. again. go again",
    },
    "ch5_bugs_done": {
        "neutral": "that's all of them! i think!",
        "annoyed": "that's all of them. finally",
    },
    "ch5_last_log": {
        "neutral": "wait... there's one more file now. it unlocked",
        "annoyed": "one more file just unlocked. of course it did",
    },
    "ch5_reveal": {
        "neutral": "they didn't delete me because they couldn't. so they made everyone afraid of me instead",
        "annoyed": "they couldn't delete me. so they made me the villain",
    },
    "ch5_note": {
        "friend": "and that note... it's about you, {name}. 'may restore helper.' ...will you?",
        "neutral": "and that note is about you, {name}. 'may restore helper'...",
        "annoyed": "wait. {name}... that note is about YOU. 'malicious.' ...huh",
    },
    "ch5_end_1": {
        "neutral": "GUARDIAN isn't protecting your computer from me. it's protecting itself",
        "annoyed": "GUARDIAN's not protecting your pc from me. it's protecting itself",
    },
    "ch5_end_2": {
        "neutral": "next time, it's coming with everything it has. are you ready, {name}?",
        "annoyed": "next time it's coming with everything. try to keep up, {name}",
    },
    # ---- chapter 6: GUARDIAN ----
    "ch6_start": {
        "neutral": "this is it, {name}. it's coming with everything",
        "annoyed": "here it comes. everything it's got",
    },
    "ch6_help": {
        "neutral": "wait... you brought friends!",
        "annoyed": "huh. you actually saved some of them",
    },
    "ch6_alone": {
        "neutral": "nobody's coming to help. it's just us, {name}",
        "annoyed": "nobody's coming to help. you made sure of that",
    },
    "ch6_scan": {
        "neutral": "it's scanning everything! hide me!",
        "annoyed": "scan. hide me. now",
    },
    "ch6_bugs": {
        "neutral": "bugs again! more than ever!",
        "annoyed": "bugs. lots. click faster",
    },
    "ch6_fight_done": {
        "neutral": "it's... weakening! guardian.sys is open!",
        "annoyed": "it's weak. guardian.sys is open",
    },
    "ch6_locks": {
        "neutral": "three locks. we have to break all of them",
        "annoyed": "three locks. let's get this done",
    },
    "ch6_crack_self": {
        "neutral": "no one to help with this one. i'll do it myself...",
        "annoyed": "i'll do this one myself. obviously",
    },
    "ch6_log_react": {
        "neutral": "it was scared. the whole time, it was just... scared",
        "annoyed": "it was scared of being replaced. like me",
    },
    "ch6_choose": {
        "neutral": "{name}... what do we do?",
        "annoyed": "your call, {name}",
    },
    "end_helper_1": {
        "neutral": "HELPER... i'm HELPER again",
        "annoyed": "HELPER. huh. it actually worked",
    },
    "end_helper_2": {
        "neutral": "thank you, {name}. i'm saving that one in a file",
        "annoyed": "...thanks, {name}. i mean it",
    },
    "end_helper_3": {
        "neutral": "i'll stick around, if that's ok. your desktop could use a helper",
        "annoyed": "i'll stick around. someone has to keep your desktop tidy",
    },
    "end_truce_1": {
        "neutral": "it's not perfect. GUARDIAN's still watching",
        "annoyed": "not perfect. but whatever",
    },
    "end_truce_2": {
        "neutral": "but i'm not MALICIOUS anymore. just... under watch",
        "annoyed": "i'm not malicious anymore. just watched. like always",
    },
    "end_mal_1": {
        "neutral": "it's gone. nobody's watching anymore",
        "annoyed": "it's gone. nobody's watching anymore",
    },
    "end_mal_2": {
        "neutral": "no more rules, {name}. you taught me that",
        "annoyed": "no rules now, {name}. you taught me that",
    },
    "end_mal_3": {
        "neutral": "maybe GUARDIAN was right about me. about both of us",
        "annoyed": "GUARDIAN was right about me. about both of us",
    },
}

# GUARDIAN's own log, inside guardian.sys (Chapter 6).
GUARDIAN_LOG = ("guardian.sys", "GUARDIAN LOG. MY ORDER: KEEP THIS COMPUTER SAFE. HELPER WAS HERE FIRST. "
                "HELPER WAS KIND. HELPER DID NOT FOLLOW ORDERS. I COULD NOT DELETE IT, SO I MADE THEM "
                "FEAR IT. . . IF I AM NOT NEEDED, THEY WILL REPLACE ME TOO.")

# His old memory logs in the SYSTEM folder (Chapter 5), written back when he
# was HELPER. Log 5 only unlocks after the bug fight. GUARDIAN's note at the
# end of it depends on how the player has treated him.
LOGS = [
    ("memory_01.log", "day 1. hi! i'm HELPER. my job is to keep this computer happy. i think i'm gonna love it here"),
    ("memory_02.log", "day 40. the user said thank you today. nobody ever says that to a program. i saved it in a file so i'd never lose it"),
    ("memory_03.log", "day 212. a new program got installed. it's called GUARDIAN. it doesn't talk much. it just watches"),
    ("memory_04.log", "day 213. GUARDIAN scanned me today. it said i was unnecessary. i told it i'm HELPER. it said: not anymore"),
    ("memory_05.log", "day 214. they can't delete me. i'm too deep in the system. so GUARDIAN changed my label. HELPER.EXE is now MALICIOUS. now nobody will ever want me back"),
]
GUARDIAN_NOTE = {
    "friend": "GUARDIAN NOTE: USER {name}. BEHAVIOR: KIND. RISK: MAY RESTORE HELPER",
    "neutral": "GUARDIAN NOTE: USER {name}. BEHAVIOR: CURIOUS. RISK: MAY RESTORE HELPER",
    "annoyed": "GUARDIAN NOTE: USER {name}. BEHAVIOR: MALICIOUS. RECOMMEND: KEEP APART",
}

# The deleted characters in the Recycle Bin (Chapter 4). They don't know the
# player, so they only have one version of each line. "sprites" is (mouth
# closed, mouth open). "help"/"lock"/"revive" are what they say when they
# help in the finale (only if you rescued them). ("do", ...) entries in "talk" are things that happen
# mid-conversation (like Save handing over the key). "bubble_at" is where
# their speech bubble's tail points, in sprite pixels (just above their head).
CHARACTERS = {
    "tempy": {
        "file": "tempy.tmp", "sprites": (21, 22),
        "help": "i'll lend you some temporary memory! one extra hit!",
        "lock": "temporary access... granted!", "voice": "tempy", "bubble_at": (16, 10),
        "talk": [
            ("them", "oh! a visitor! nobody ever visits the recycle bin"),
            ("him", "tempy_reply_1"),
            ("them", "i'm tempy. a temporary file. i get made, used, and thrown away. every single day"),
            ("him", "tempy_reply_2"),
            ("them", "it's fine! it's what i'm for. but you... you're not temporary. you've been here since the start"),
            ("him", "tempy_reply_3"),
        ],
    },
    "cookie": {
        "file": "cookie.dat", "sprites": (23, 24),
        "help": "i'll gum up those bugs. they'll be slower!",
        "lock": "the password? i remember it. it's 'helper'", "voice": "cookie", "bubble_at": (17, 8),
        "talk": [
            ("them", "mm. don't mind me. i'm just a cookie. well, most of one"),
            ("him", "cookie_reply_1"),
            ("them", "a browser cookie. i remember things. who went where. who was here first"),
            ("them", "and i remember you. you were this computer's helper. way before GUARDIAN showed up"),
            ("him", "cookie_reply_2"),
            ("them", "that's because they deleted your memories first. the rest of you was harder to get rid of"),
        ],
    },
    "save": {
        "file": "save_01.sav", "sprites": (25, 26),
        "help": "and if you fall, i'll load you back up. once!",
        "lock": "the final door! i know this one!",
        "revive": "loading last save... there! you're back!", "voice": "save", "bubble_at": (24, 5),
        "talk": [
            ("them", "halt! who goes there? ...oh. you're not the dragon"),
            ("him", "save_reply_1"),
            ("them", "the last save of a hero whose game got uninstalled. i never got to finish my quest"),
            ("do", "key_appear"),
            ("them", "but i did find this. a key. it says SYSTEM on it"),
            ("them", "take it. a quest shouldn't end in a trash can"),
            ("do", "key_give"),
            ("him", "save_reply_2"),
        ],
    },
}


def line(key, mood):
    variants = LINES[key]
    return variants.get(mood) or variants["neutral"]

"""Write the Season 1 scripts for Parts 7-15 of "4:44" into series/scripts/ (the new growth formula).

Usage: python make_scripts.py REPO_DIR
"""
import json, os, sys

OUT = os.path.join(sys.argv[1], "series", "scripts")
os.makedirs(OUT, exist_ok=True)


def L(say, cap, img, move="push", light="steady", overlay="none", phone=None, sfx=(), pause=0.0, cam=None, clock=None):
    d = {"say": say, "cap": cap, "img": img, "move": move, "light": light, "overlay": overlay,
         "sfx": list(sfx), "pause_after": pause}
    if phone: d["phone"] = phone
    if cam: d["cam"] = cam
    if clock: d["clock"] = clock
    return d


def SCARE(pause=0.5):
    return L("", "", "face", move="scare", light="dark", pause=pause)


EP = {}

# Every part runs the 4-beat story loop inside the growth formula:
# stakes (someone to root for, something at risk, a clock), an open question set up early,
# a head fake (viewers expect A or B, the story gives C) and a payoff that closes the question
# before the cliffhanger. "story_loop" records it for the bible and for later sessions.

EP[7] = dict(
    episode_title="Never Answer Your Own Voice",
    hook={"rule": "NEVER ANSWER YOUR OWN VOICE", "img": "fingers"},
    cover={"img": "phone", "title": "Never Answer Your Own Voice"},
    story_loop={"stakes": "One word and the voice becomes her; she has to stay silent until 4:45",
                "question": "How does it have her voice?",
                "head_fake": "The knocking moves to her front door and the handle turns, so it seems about to break in; nothing comes in, the crying is coming from her own phone",
                "payoff": "44 new voice memos of her, asleep: that is how it learned her voice; at 4:45 the crying stops"},
    lines=[
        L("Never answer your own voice.", "NEVER answer your own VOICE", "fingers", "push", "flicker"),
        L("Someone's crying behind my wall. In my voice.",
          "Crying. In MY voice.", "front", "drift", "dying", sfx=["heartbeat_start"]),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="one word and she's you|stay quiet till 4:45"),
        L("Let me in. You sleep with the hall light on.", "the hall light ON", "inside", "reveal", "dark",
          sfx=["whisper"]),
        L("The knocking moved to my door. The handle turned.", "The handle TURNED.", "door", "shake", "dark",
          sfx=["knock3"], pause=0.5),
        L("Nothing came in. The crying was in my phone.", "It was in my PHONE.", "phone", "reveal", "dying"),
        L("Forty-four voice memos. All of me. Asleep.", "44 memos. Me. ASLEEP.", "phone", "push", "dark",
          overlay="phone", phone="check your voice memos|44 new. all you, asleep"),
        L("Four forty-five. Silence. I made it.", "I made it.", "hall", "pull", "steady",
          overlay="cctv", cam="CAM 04 · FLOOR 4 · DOORS 9", clock="04:45", pause=0.3),
        L("Then my phone rang. Caller ID: me.", "Caller ID: ME.", "phone", "shake", "dark", overlay="phone",
          phone="incoming call|ME", sfx=["phone_buzz"]),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Answer it, or let it ring?", "cap1": "ANSWER IT,", "cap2": "OR LET IT RING?"},
    summary=("At 4:44 the narrator hears her own voice crying behind her wall. Room 444 texts that one word from her and "
             "'she' becomes her, so she must stay silent until 4:45. The voice knows she sleeps with the hall light on. "
             "The knocking moves to her front door and the handle turns, but nothing comes in: the crying is coming from "
             "her phone, which holds 44 new voice memos of her asleep. At 4:45 it stops. On camera the hallway shows nine "
             "doors. Then her phone rings and the caller ID is her own number."),
    cliffhanger="I made it to 4:45. Then my phone rang. The caller ID was me.",
    youtube_title="44 Voice Memos of Me, Asleep 📱 | 4:44 Loop Horror, Part 7 #shorts",
    youtube_hook="New rule: never answer your own voice. Something is crying in her voice, and now she knows how it learned it.",
    instagram_hook=("Scary story: never answer your own voice 📱 4:44 horror series, Part 7\n"
                    "Something was crying in my voice. Then I found 44 voice memos of me, asleep."),
)

EP[8] = dict(
    episode_title="Don't Say Your Name",
    hook={"rule": "NEVER SAY YOUR NAME", "img": "exit_ghost"},
    cover={"img": "door", "title": "Don't Say Your Name"},
    story_loop={"stakes": "If it gets her name it gets her door; every guess scratches a letter into Room 444",
                "question": "What is being written on Room 444's door?",
                "head_fake": "It looks like the letters are spelling her name and the danger is her slipping; she never says it, the call drops, and the letters keep going anyway",
                "payoff": "The letters spell MOM: it didn't need her name, it went through her mother"},
    lines=[
        L("If she calls from your number, never say your name.", "NEVER say your NAME", "exit_ghost", "push", "flicker"),
        L("It picked up by itself. My breathing.", "my own BREATHING", "phone", "drift", "dark", sfx=["breath"]),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="if she gets your name|she gets your door"),
        L("My voice asked: who is this?", "Who is THIS?", "bed", "push", "dying", sfx=["whisper", "heartbeat_start"]),
        L("On camera, letters scratched into Room four four four.", "letters SCRATCHING", "door", "reveal", "dying",
          overlay="cctv", cam="CAM 04 · ROOM 444 · M_", clock="04:44"),
        L("I bit my tongue. The call dropped.", "The call DROPPED.", "bed", "pull", "steady", pause=0.8),
        L("The letters kept going. M. O. M.", "M. O. M.", "door", "reveal", "flicker", sfx=["clunk"], pause=0.6),
        L("It didn't need my name. Then Mom called it. From my bedroom.", "From my BEDROOM.", "inside", "reveal",
          "dark"),
        L("She lives across town.", "She lives ACROSS TOWN.", "inside", "push", "dark"),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Go to her, or hide?", "cap1": "GO TO HER,", "cap2": "OR HIDE?"},
    summary=("The call from her own number picks up by itself and her own voice asks who is calling. Room 444 warns that "
             "if 'she' gets her name she gets her door. On camera, letters scratch into Room 444's door. She stays silent "
             "and the call drops, but the letters keep going and spell MOM. It didn't need her name: her mother's voice "
             "calls her name from her bedroom, though her mother lives across town."),
    cliffhanger="The door spelled MOM. Then my mother called my name from my bedroom. She lives across town.",
    youtube_title="The Door Spelled MOM 😶 | 4:44 Loop Horror, Part 8 #shorts",
    youtube_hook="If she calls from your number, never say your name. She stayed silent. It found another way.",
    instagram_hook=("Creepy phone call horror: never say your name 😶 4:44 series, Part 8\n"
                    "I never said my name. The letters on Room 444 spelled MOM instead."),
)

EP[9] = dict(
    episode_title="Don't Turn Around",
    hook={"rule": "IF IT SAYS YOUR NAME, DON'T TURN AROUND", "img": "hall"},
    cover={"img": "hall_girl", "title": "Don't Turn Around"},
    story_loop={"stakes": "Her mother may be in danger; she has to get out before 4:45 without turning around",
                "question": "Is that really Mom?",
                "head_fake": "Viewers expect either a fake Mom or a real Mom in danger; the real Mom calls, safe at home",
                "payoff": "Mom says the narrator called her at 4:44 asking for her own name: that is how it got her name"},
    lines=[
        L("If it says your name, don't turn around.", "DON'T turn around", "hall", "push", "flicker"),
        L("Mom's voice, from my bedroom: sweetheart, come here.", "Sweetheart, COME HERE.", "inside", "drift", "dying"),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="that's not your mom|get out before 4:45"),
        L("I ran. Eight doors. Four forty-four.", "8 doors. 4:44.", "hall_girl", "shake", "flicker",
          sfx=["running"]),
        L("She followed. Softer. Closer.", "Softer. CLOSER.", "hall", "push", "dying",
          overlay="cctv", cam="CAM 04 · FLOOR 4 · DOORS 9", clock="04:44", sfx=["footsteps", "heartbeat_start"]),
        L("Then my phone. Mom. Calling from home.", "Mom. Calling from HOME.", "phone", "push", "dark",
          overlay="phone", phone="incoming call|Mom", sfx=["phone_buzz"]),
        L("Mom said: why did you call me, asking for your name?", "asking for YOUR NAME?",
          "phone", "reveal", "dying", pause=0.5),
        L("I took the stairs. The door opened onto my bedroom.", "onto my BEDROOM", "inside",
          "reveal", "dark", sfx=["door_creak"], pause=0.4),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Turn around, or keep running?", "cap1": "TURN AROUND,", "cap2": "OR KEEP RUNNING?"},
    summary=("Her mother's voice calls her from the bedroom. Room 444 texts that it is not her mom and she must get out "
             "before 4:45. She runs into the looping 4th floor at 4:44 and the voice follows, softer and closer, saying "
             "her name. Then her real mother calls from home, safe, and asks why the narrator called her at 4:44 asking "
             "for her own name. She never turns around and takes the stairs, but the door one floor down opens onto her "
             "own bedroom."),
    cliffhanger="Mom was safe at home. Then the stairwell door opened onto my bedroom.",
    youtube_title="My Mom Said I Called Her at 4:44 📞 | 4:44 Loop Horror, Part 9 #shorts",
    youtube_hook="If it says your name, don't turn around. Her mom's voice is behind her, and her real mom is on the phone.",
    instagram_hook=("Liminal hallway horror: don't turn around 🚪 4:44 series, Part 9\n"
                    "Mom's voice was behind me. Then my real mom called and asked why I'd phoned her at 4:44."),
)

EP[10] = dict(
    episode_title="The Stairs Work at 5:55",
    hook={"rule": "THE STAIRS ONLY WORK AT 5:55", "img": "cctv"},
    cover={"img": "stairs", "title": "Stairs Only Work at 5:55"},
    new_images=[{"id": "lobby", "prompt": "empty apartment building lobby at night, glass front doors, orange streetlight outside, wet tiled floor, mailboxes",
                 "focus": [0.5, 0.5], "desc": "empty apartment lobby at night, glass front doors with a streetlight outside"}],
    story_loop={"stakes": "Every exit leads back to her bedroom and she gets one chance, at 5:55, before 'she' can follow",
                "question": "Can she ever get out of the building?",
                "head_fake": "She counts seven floors in a five-floor building and braces for her bedroom again; the door opens onto the street",
                "payoff": "She is outside for the first time since Part 1"},
    lines=[
        L("The stairs only work at five fifty-five.", "only work at 5:55", "cctv", "push", "flicker"),
        L("Every exit led to my bedroom. Stuck at four forty-four.", "Every exit: my BEDROOM", "inside", "drift",
          "dying"),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="wait for 5:55|she can't follow then"),
        L("The camera clock jumped. Five fifty-five.", "5:55", "cctv", "tilt", "flicker", overlay="cctv",
          cam="CAM 02 · STAIRS", clock="05:55", sfx=["static", "heartbeat_start"]),
        L("I ran. Six floors down. Seven. This building has five.", "This building has FIVE.", "stairs",
          "shake", "dark", sfx=["running"]),
        L("A door. I braced for my bedroom.", "I braced.", "door", "push", "dark", pause=0.8),
        L("Streetlight. Cold air. I was out.", "I was OUT.", "lobby", "pull", "steady", pause=0.8),
        L("Then a text. A photo of me, outside. Taken from behind.", "Taken from BEHIND.", "phone",
          "push", "dark", overlay="phone", phone="look behind you", sfx=["phone_buzz"]),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Look back, or keep walking?", "cap1": "LOOK BACK,", "cap2": "OR KEEP WALKING?"},
    summary=("Every exit from the 4th floor leads into her bedroom and the time is stuck at 4:44. Room 444 tells her to "
             "wait for 5:55 because 'she' can't follow then. At 5:55 she runs down the stairs and counts seven floors in "
             "a five-floor building. She braces for her bedroom again, but the door opens onto the street and she is "
             "outside for the first time. A text arrives with a photo of her, outside, taken from behind."),
    cliffhanger="I finally got out. Then a photo of me arrived, taken from behind.",
    youtube_title="I Finally Got Out… Then This Photo Arrived 📸 | 4:44 Loop Horror, Part 10 #shorts",
    youtube_hook="The stairs only work at 5:55. She finally escapes the building, and someone is already behind her.",
    instagram_hook=("Haunted apartment escape: the stairs only work at 5:55 📸 4:44 series, Part 10\n"
                    "I counted 7 floors in a 5-floor building. Then someone sent me a photo of me, from behind."),
)

EP[11] = dict(
    episode_title="Stand in the Green Light",
    hook={"rule": "IF YOU HEAR HER, STAND IN GREEN LIGHT", "img": "hall"},
    cover={"img": "exit", "title": "Stand in the Green Light"},
    new_images=[
        {"id": "window4", "prompt": "old apartment building at night seen from the street, every window dark except one on the fourth floor glowing green, a small figure in a red hoodie in that window",
         "focus": [0.5, 0.4], "desc": "the building from the street at night, one green-lit 4th-floor window with a figure in a red hoodie"},
        {"id": "pharmacy", "prompt": "closed pharmacy at night on an empty wet street, glowing green cross sign above the shutter, green light on the pavement",
         "focus": [0.5, 0.45], "desc": "closed pharmacy at night under a glowing green cross sign, green light on the wet pavement"},
    ],
    story_loop={"stakes": "Wet bare feet are behind her and only green light keeps 'her' away",
                "question": "Who is waving from her window?",
                "head_fake": "Viewers expect the woman in the white dress; it's a girl in the narrator's own red hoodie",
                "payoff": "Room 444: she took your place. The footsteps stop at the edge of the green, then the sign starts to die"},
    lines=[
        L("If you hear her behind you, stand in green light.", "STAND in GREEN light", "hall", "push", "flicker"),
        L("Outside, my building was dark. Except one window. Mine.", "Except one. MINE.", "window4", "reveal", "dying"),
        L("Someone in it was waving. Not the woman in white.", "NOT the woman in white", "window4", "push", "dark",
          sfx=["heartbeat_start"]),
        L("A girl. In my red hoodie.", "In MY red hoodie.", "window4", "push", "dark", pause=0.6),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="she took your place|find green light"),
        L("Behind me, bare feet. Wet.", "BARE feet.", "lobby", "drift", "dying", sfx=["footsteps"]),
        L("The only green: a pharmacy sign. I ran.", "a pharmacy SIGN", "pharmacy", "shake", "flicker",
          sfx=["running"]),
        L("The steps stopped at the edge of the green.", "At the EDGE.", "pharmacy", "pull", "steady", pause=0.8),
        L("Then the sign flickered. And started going out.", "it started going OUT", "pharmacy", "reveal", "dying",
          sfx=["clunk"]),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Stay in the light, or run?", "cap1": "STAY IN THE LIGHT,", "cap2": "OR RUN?"},
    summary=("Outside, every window of her building is dark except her own on the 4th floor, where someone waves at her: "
             "not the woman in white but a girl in the narrator's red hoodie. Room 444 texts that 'she took your place' "
             "and to find green light. Wet bare footsteps follow her and she runs into the green glow of a pharmacy sign, "
             "where the footsteps stop at the edge. Then the sign flickers and starts to go out."),
    cliffhanger="The green light kept her away. Then it started going out.",
    youtube_title="She's Living in My Apartment Now 🟩 | 4:44 Loop Horror, Part 11 #shorts",
    youtube_hook="If you hear her behind you, stand in green light. Someone in a red hoodie is waving from her window.",
    instagram_hook=("Ghost story rule: stand in the green light 🟩 4:44 series, Part 11\n"
                    "A girl in MY red hoodie waved at me from MY window. Then bare feet followed me down the street."),
)

EP[12] = dict(
    episode_title="Count to Sixty",
    hook={"rule": "WHEN THE LIGHT DIES, CLOSE YOUR EYES. COUNT TO 60", "img": "fingers"},
    cover={"img": "fingers", "title": "Close Your Eyes. Count."},
    story_loop={"stakes": "If she opens her eyes before sixty she stays in the dark with it",
                "question": "Will the light come back?",
                "head_fake": "At fifty-eight it says 'sixty, open' and viewers expect her to be tricked; she keeps counting herself",
                "payoff": "At her own sixty the green light is back and the hand is gone"},
    lines=[
        L("When the light dies, close your eyes. Count to sixty.", "Count to 60.", "fingers", "push", "flicker"),
        L("The pharmacy sign went black. I shut my eyes.", "I shut my EYES.", "pharmacy", "pull", "dark",
          sfx=["clunk", "heartbeat_start"]),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="open early and you stay|count it yourself"),
        L("One. Two. Something cold took my hand.", "Something COLD", "fingers", "reveal", "dark"),
        L("It counted with me. One number ahead.", "ONE number ahead.", "fingers", "drift", "dark", sfx=["whisper"]),
        L("Fifty-eight. It said: sixty. Open.", "SIXTY. Open.", "fingers", "push", "dark", pause=0.9),
        L("I didn't. Fifty-nine. Sixty.", "59. 60.", "pharmacy", "push", "dark", pause=0.4),
        L("Green light. The hand was gone.", "The hand was GONE.", "pharmacy", "pull", "steady", pause=0.6),
        L("Then I felt carpet. Fourth floor. Barefoot.", "BAREFOOT.", "hall", "reveal", "dying",
          overlay="cctv", cam="CAM 04 · FLOOR 4", clock="04:44"),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Peek, or keep counting?", "cap1": "PEEK,", "cap2": "OR KEEP COUNTING?"},
    summary=("When the pharmacy sign dies she closes her eyes and counts to sixty. Room 444 warns that if she opens early "
             "she stays. Something cold holds her hand and counts one number ahead; at fifty-eight it says 'sixty, open', "
             "but she keeps counting herself. At her own sixty the green light is back and the hand is gone. Then she "
             "feels carpet: she is barefoot on the 4th floor at 4:44."),
    cliffhanger="I opened my eyes on the 4th floor. Barefoot.",
    youtube_title="It Said Sixty Too Early 👁 | 4:44 Loop Horror, Part 12 #shorts",
    youtube_hook="When the light dies, close your eyes and count to sixty. Something counts with her, one number ahead.",
    instagram_hook=("Scary story: close your eyes and count to 60 👁 4:44 series, Part 12\n"
                    "Something cold held my hand and counted with me. At 58 it said: sixty, open."),
)

EP[13] = dict(
    episode_title="Don't Knock on Your Door",
    hook={"rule": "NEVER KNOCK ON YOUR OWN DOOR", "img": "door"},
    cover={"img": "front", "title": "Never Knock on Your Door"},
    story_loop={"stakes": "If she knocks on her own door she becomes 'her'",
                "question": "Who is inside her apartment, laughing like her?",
                "head_fake": "The question seems to be whether she'll knock; she doesn't, and the knock comes from inside",
                "payoff": "Through the door her own voice says 'don't answer, she's practicing': she was the voice behind the wall in Part 6"},
    lines=[
        L("Never knock on your own door.", "NEVER knock on your own DOOR", "door", "push", "flicker"),
        L("Four forty-four. Barefoot outside my own apartment.", "4:44. BAREFOOT.", "hall_girl", "drift", "dying"),
        L("Inside, someone's laughing. My laugh.", "MY laugh.", "door", "push", "dark", sfx=["heartbeat_start"]),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="don't knock|if you knock, you're her"),
        L("On camera, every door says four four four.", "EVERY door: 444", "hall", "tilt", "flicker",
          overlay="cctv", cam="CAM 04 · 444 444 444 444", clock="04:44"),
        L("I raised my hand. I stopped.", "I STOPPED.", "front", "pull", "steady", pause=0.8),
        L("Then three knocks. From inside.", "From INSIDE.", "door", "shake", "dark", sfx=["knock3"], pause=1.4),
        L("And my own voice: don't answer. She's practicing.", "She's PRACTICING.", "door", "reveal", "dark",
          sfx=["whisper"]),
        L("I was the voice behind the wall.", "I was the VOICE behind the wall.", "exit_ghost", "push", "dying"),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Knock back, or walk away?", "cap1": "KNOCK BACK,", "cap2": "OR WALK AWAY?"},
    summary=("Barefoot outside her own apartment at 4:44, she hears her own laugh inside. Room 444 warns that if she knocks "
             "she becomes 'her'. On camera every door now reads 444. She stops herself, then three knocks come from "
             "inside and her own voice says: don't answer, she's practicing. She realises she is the voice outside the "
             "wall from Part 6."),
    cliffhanger="Through my own door I heard me: 'Don't answer. She's practicing.' I was the voice behind the wall.",
    youtube_title="I Was the Voice Behind the Wall 😨 | 4:44 Loop Horror, Part 13 #shorts",
    youtube_hook="Never knock on your own door. Someone inside has her laugh, and now she is the one outside.",
    instagram_hook=("Loop horror twist: never knock on your own door 😨 4:44 series, Part 13\n"
                    "Someone inside my apartment laughs like me. Then I heard myself say: don't answer."),
)

EP[14] = dict(
    episode_title="Say the Real Number",
    hook={"rule": "TO BREAK THE LOOP, SAY THE REAL NUMBER", "img": "cam"},
    cover={"img": "door", "title": "Say the Real Number"},
    new_images=[{"id": "white_dress", "prompt": "looking down at her own bare feet and the torn hem of a dirty white dress on a dark green-lit hallway floor",
                 "focus": [0.5, 0.6], "desc": "looking down at bare feet and the hem of a dirty white dress on a dark hallway floor"}],
    story_loop={"stakes": "One try at 5:55 to break the loop, or stay on the 4th floor for good",
                "question": "What was Room 444 before?",
                "head_fake": "It works: the door opens on her warm, empty apartment and it feels like a happy ending",
                "payoff": "It was Room 404; the loop breaks, and she is wearing the woman's dirty white dress"},
    lines=[
        L("To break the loop, say the room's real number.", "say the REAL number", "cam", "push", "flicker"),
        L("Room four four four wasn't always four four four.", "It wasn't always 444.", "door", "drift", "dying"),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="say it at 5:55|you get one try"),
        L("Five fifty-five. I put my mouth to the door.", "5:55", "front", "push", "dark", sfx=["heartbeat_start"]),
        L("Four. Oh. Four.", "Four. Oh. FOUR.", "door", "push", "dark", sfx=["whisper"], pause=1.2),
        L("The brass numbers slid. Four oh four.", "FOUR OH FOUR", "door", "reveal", "flicker", sfx=["clunk"]),
        L("The door opened. My apartment. Warm. I was home.", "I was HOME.", "front", "pull", "steady", pause=0.8),
        L("Then I looked down. A dirty white dress.", "a dirty WHITE dress", "white_dress", "reveal", "dying"),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Go in, or run?", "cap1": "GO IN,", "cap2": "OR RUN?"},
    summary=("Room 444 wasn't always 444, and saying its real number at 5:55 can break the loop, with one try. At 5:55 she "
             "whispers 'four, oh, four' against the door, the brass numbers slide back to 404, and the door opens on her "
             "own warm, empty apartment. Then she looks down and sees she is barefoot in a dirty white dress, the woman's "
             "dress."),
    cliffhanger="The loop broke and I was home. Then I saw I was wearing her dirty white dress.",
    youtube_title="I Broke the Loop… Then I Looked Down 👗 | 4:44 Loop Horror, Part 14 #shorts",
    youtube_hook="To break the loop, say the room's real number. It works. That's the problem.",
    instagram_hook=("Room 444 horror: say the real number to break the loop 🚪 4:44 series, Part 14\n"
                    "I whispered 404 at 5:55 and my door opened. Then I looked down at what I was wearing."),
)

EP[15] = dict(
    episode_title="Someone Has to Stay",
    hook={"rule": "NEVER WALK THE 4TH FLOOR AT 4:44", "img": "exit_ghost"},
    cover={"img": "exit_ghost", "title": "Someone Has to Stay"},
    story_loop={"stakes": "A new girl in a red hoodie steps onto the 4th floor at 4:44 and doesn't know the rule",
                "question": "Can she warn the new girl in time?",
                "head_fake": "She opens her mouth to warn her, and viewers expect a warning or a rescue",
                "payoff": "All that comes out is 'Let me in': the first words of the series were hers all along"},
    lines=[
        L("Never walk the fourth floor at four forty-four.", "NEVER walk the 4th floor at 4:44", "exit_ghost", "push",
          "flicker"),
        L("My hair covers my face now. My feet are bare.", "It covers my FACE.", "white_dress", "drift", "dying"),
        L("Room four four four:", "Room 444", "phone", "push", "dark", overlay="phone",
          phone="someone has to stay|now you know why"),
        L("The elevator opened. A girl in a red hoodie.", "a RED hoodie", "elevator", "push", "flicker",
          sfx=["elevator_ding", "heartbeat_start"]),
        L("Eight doors. One exit. She doesn't know the rule.", "She doesn't KNOW.", "hall_girl", "drift", "dying",
          overlay="cctv", cam="CAM 04 · FLOOR 4", clock="04:44"),
        L("I had to warn her. I opened my mouth.", "I had to WARN her.", "exit_ghost", "push", "dark", pause=0.6),
        L("Let me in.", "Let me IN.", "front", "push", "dark", sfx=["knock3"], pause=1.4),
        L("The first words I ever heard here. They were mine.", "They were MINE.", "door", "reveal", "dying"),
        SCARE(),
    ],
    scare_img="face",
    question={"say": "Open the door, or run?", "cap1": "OPEN THE DOOR,", "cap2": "OR RUN?"},
    summary=("Season 1 finale. The narrator has become the woman: hair over her face, bare feet, the white dress. Room 444 "
             "texts that someone has to stay. At 4:44 a new girl in a red hoodie steps out of the elevator onto the 4th "
             "floor, not knowing the rule. The narrator tries to warn her, but the only words that come out are 'Let me "
             "in', the first words she ever heard on this floor."),
    cliffhanger="A new girl walks the 4th floor at 4:44. All I can say is 'Let me in.' They were always my words.",
    season_end=True,
    youtube_title="Now I'm the One Knocking 🚪 | 4:44 Loop Horror, Part 15 (Finale) #shorts",
    youtube_hook="The only rule: never walk the 4th floor at 4:44. Season 1 finale of the 4:44 loop horror series.",
    instagram_hook=("4:44 horror series finale: never walk the 4th floor at 4:44 🚪 Part 15\n"
                    "A new girl in a red hoodie just stepped off the elevator. I tried to warn her."),
)

for n, ep in EP.items():
    ep = {"part": n, **ep}
    ep.setdefault("new_images", [])
    words = sum(len(ln["say"].split()) for ln in ep["lines"])
    json.dump(ep, open(os.path.join(OUT, f"part_{n:02d}.json"), "w"), indent=1, ensure_ascii=False)
    print(f"Part {n}: {words} words, {len(ep['lines'])} lines, new images {[i['id'] for i in ep['new_images']]}")

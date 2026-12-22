"""Get the next part of the series as JSON the renderer understands.

A ready script in series/scripts/part_NN.json is used first. Only when there is none is the part written with Claude.

Usage: python pipeline/write.py SLOT OUT.json     (SLOT is 444, 555 or 944)
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slots as S  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.environ.get("SERIES_MODEL", "claude-sonnet-5-5")
MOVES = ["push", "pull", "drift", "shake", "tilt", "peephole", "reveal", "scare"]
LIGHTS = ["steady", "flicker", "dying", "dark"]
OVERLAYS = ["none", "cctv", "phone"]
SFX = ["knock3", "knock1", "door_creak", "floor_creak", "footsteps", "running", "phone_buzz", "whisper", "breath",
       "static", "whoosh", "clunk", "scratch", "elevator_ding", "door_slam", "heartbeat_start", "drip", "giggle"]

SCHEMA = """Return ONLY one JSON object, no prose, in this shape:
{
 "episode_title": "3-5 word name of this part, also the cover title",
 "hook": {"rule": "this part's one rule, in CAPS, 3-8 words, e.g. NEVER ANSWER YOUR OWN VOICE", "img": "same id as line 1's img"},
 "cover": {"img": "library id of the one object for the cover", "title": "3-5 word cover title"},
 "new_images": [  // 0 to 3 NEW images, only for places/moments the library lacks. Each takes a minute to make.
   {"id": "snake_case_id", "prompt": "what the picture shows (no style words, those are added)",
    "focus": [x, y], "desc": "one line for the library"}
 ],
 "lines": [  // 7-9 story lines, 55-75 spoken words in all. Do NOT include the ending question or next part: they are added for you.
   {"say": "what the voice says; numbers and times spelled as spoken, e.g. four forty-four, room four four four",
    "cap": "the on-screen beat, not a transcript: the 2-6 words of this line that hit hardest, taken word for word from say so they land as they are spoken; digits for numbers and times (4:44, Room 444), 1-2 key words in CAPS",
    "img": "a library id or one of your new_images ids",
    "move": "push|pull|drift|shake|tilt|peephole|reveal|scare",
    "light": "steady|flicker|dying|dark",
    "overlay": "none|cctv|phone",
    "phone": "only with overlay phone: the message text, lowercase, max 28 chars; two messages split by |",
    "sfx": ["names from the list, played as the line starts"],
    "pause_after": 0.0   // seconds of silence after the line for a sound beat (knocks, a reveal); 0 to 2.6
   }
 ],
 "scare_img": "library or new image id for the one jump scare (an extreme close-up of her)",
 "question": {"say": "one binary choice as spoken, e.g. Answer it, or let it ring?", "cap1": "FIRST CHOICE,", "cap2": "OR SECOND?"},
 "summary": "3-5 sentences: everything that happened in this part, for continuity",
 "cliffhanger": "one line",
 "youtube_title": "curiosity title under 70 chars with one emoji, ends with ' | 4:44 Loop Horror, Part N #shorts'",
 "youtube_hook": "1-2 sentence description opening",
 "instagram_hook": "2 lines, no hashtags, no question: line 1 is keyword-rich (scary story / horror series words, the rule, '4:44 series, Part N'); line 2 teases the part"
}
Rules for shots:
- Match each line to the image that best shows it. Reuse library images freely; vary the move so reuse doesn't feel static.
- "peephole" only for looking through a door viewer. "tilt" = the camera turning by itself. "reveal" = slow push that ends close on something wrong.
- Line 1 says this part's rule and its danger (it is shown huge on screen from the first frame). No recap, no backstory.
- Escalate in 3 beats, give one small payoff, then the cliffhanger and the scare. One rule, one scare, one decision.
- Inside those beats run the story loop: stakes (someone to root for, something at risk, a clock), an open question set up in the first 10 seconds, a head fake (lead viewers to expect A or B, then give C), and a payoff that answers the open question before the cliffhanger.
- Use "scare" for exactly one line in the last third. The jump scare image appears there with a loud hit, so that line can be very short or "say": "".
- An empty "say" with pause_after 1.5-2.6 makes a silent visual beat.
- Use overlay "cctv" for camera footage, "phone" when a message arrives (the ping sound is automatic).
- 2-5 sfx in the whole part, where they matter. heartbeat_start runs a heartbeat until the scare.
"""


def library():
    return json.load(open(os.path.join(ROOT, "assets", "lib", "library.json")))


def prompt(slot, state):
    part = state["next_part"]
    lib = library()
    story = "\n".join(f"Part {e['part']}: {e['summary']}\n  Cliffhanger: {e['cliffhanger']}" for e in state["episodes"][-8:])
    when = S.label(slot)
    ns, nw = S.next_of(slot)
    nxt = f"{nw} at {S.label(ns)}"
    user = (f"Write Part {part}. It goes live at {when}; Part {part + 1} comes {nxt}.\n\n"
            f"STORY SO FAR\n{story}\n\nIMAGE LIBRARY (id: what it shows)\n"
            + "\n".join(f"- {k}: {v['desc']}" for k, v in lib.items())
            + f"\n\nSOUND EFFECTS\n{', '.join(SFX)}\n\n{SCHEMA}")
    system = open(os.path.join(ROOT, "series", "bible.md")).read()
    return system, user


def call(system, user):
    import anthropic
    c = anthropic.Anthropic()
    with c.messages.stream(model=MODEL, max_tokens=16000, system=system,
                           messages=[{"role": "user", "content": user}]) as st:
        msg = st.get_final_message()
    return next(b.text for b in msg.content if b.type == "text")   # skip thinking blocks


def parse(text):
    text = re.sub(r"^```(json)?|```$", "", text.strip(), flags=re.M).strip()
    text = text[text.index("{"): text.rindex("}") + 1]
    text = re.sub(r"//[^\n\"]*\n", "\n", text)
    return json.loads(text)


def check(ep):
    """Repair what can be repaired, fail on what can't."""
    lib = library()
    ids = set(lib) | {n["id"] for n in ep.get("new_images", [])[:3]}
    ep["new_images"] = ep.get("new_images", [])[:3]
    lines = ep["lines"]
    if not 6 <= len(lines) <= 16:
        raise ValueError(f"{len(lines)} lines")
    for ln in lines:
        if ln.get("img") not in ids:
            ln["img"] = "hall"
        ln["move"] = ln.get("move") if ln.get("move") in MOVES else "push"
        ln["light"] = ln.get("light") if ln.get("light") in LIGHTS else "steady"
        ln["overlay"] = ln.get("overlay") if ln.get("overlay") in OVERLAYS else "none"
        ln["sfx"] = [s for s in ln.get("sfx", []) if s in SFX]
        ln["pause_after"] = max(0.0, min(2.6, float(ln.get("pause_after", 0))))
        ln.setdefault("say", ""); ln.setdefault("cap", ln["say"])
    scares = [i for i, ln in enumerate(lines) if ln["move"] == "scare"]
    for i in scares[1:]:
        lines[i]["move"] = "shake"
    if not scares:
        lines[-2]["move"] = "scare"
    if ep.get("scare_img") not in ids:
        ep["scare_img"] = "face"
    if ep.get("hook"):
        ep["hook"]["img"] = lines[0]["img"]
    if (ep.get("cover") or {}).get("img") not in ids:
        ep["cover"] = {**(ep.get("cover") or {}), "img": lines[0]["img"]}
    words = sum(len(ln["say"].split()) for ln in lines)
    if not 45 <= words <= 175:
        raise ValueError(f"{words} spoken words")
    return ep


def ready(part):
    """The pre-written script for this part, if there is one."""
    path = os.path.join(ROOT, "series", "scripts", f"part_{part:02d}.json")
    return json.load(open(path)) if os.path.exists(path) else None


def main():
    slot, out = sys.argv[1], sys.argv[2]
    state = json.load(open(os.path.join(ROOT, "series", "state.json")))
    ep = ready(state["next_part"])
    if ep:
        ep = check(ep); ep["part"] = state["next_part"]; ep["slot"] = slot
        json.dump(ep, open(out, "w"), indent=1, ensure_ascii=False)
        print(f"Part {ep['part']}: {ep['episode_title']} (ready script, {len(ep['new_images'])} new images)")
        return
    system, user = prompt(slot, state)
    err = None
    for attempt in range(3):
        try:
            ep = check(parse(call(system, user if not err else user + f"\n\nYour last answer was rejected: {err}. Fix it.")))
            break
        except Exception as e:  # noqa: BLE001
            err = str(e)[:300]; print("retry:", err)
    else:
        sys.exit("could not write a valid episode")
    ep["part"] = state["next_part"]; ep["slot"] = slot
    json.dump(ep, open(out, "w"), indent=1, ensure_ascii=False)
    print(f"Part {ep['part']}: {ep['episode_title']} ({len(ep['lines'])} lines, {len(ep['new_images'])} new images)")


if __name__ == "__main__":
    main()

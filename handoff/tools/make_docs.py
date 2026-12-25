"""Rebuild captions.md and scripts.md for Parts 7-15. Usage: START=YYYY-MM-DD python make_docs.py [OUT_DIR/]"""
import json, os, sys, datetime as dt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline"))
import write
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(REPO, "pipeline"))
import publish
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "handoff", "444-season1") + "/"
start = dt.date(*map(int, os.environ.get("START", "2026-12-22").split("-")))  # first slot day
eps = [write.check(json.load(open(os.path.join(REPO, "series", "scripts", f"part_{n:02d}.json")))) for n in range(7, 16)]
cap = ["# 4:44 Season 1, Parts 7-15: titles and captions", "",
       "Planned slots if the daily job is switched on today, Tue 22 Dec, before 4:44 PM IST (4:44 PM and 9:44 PM IST).",
       "Each day it starts later moves every part, and the finale, one day later.",
       "The job posts these captions itself; they are here to read or to post by hand.", ""]
scr = ["# 4:44 Season 1, Parts 7-15: scripts", "",
       "Each part runs the story loop: stakes, an open question, a head fake, and a payoff before the cliffhanger.", ""]
for i, ep in enumerate(eps):
    ep["slot"] = "444" if i % 2 == 0 else "944"
    day = start + dt.timedelta(days=i // 2)
    when = f"{day.strftime('%a %d %b')}, {'4:44' if ep['slot']=='444' else '9:44'} PM IST"
    lp = ep["story_loop"]
    cap += [f"## Part {ep['part']}: {ep['episode_title']}", f"- **Goes out:** {when}",
            f"- **Rule on screen:** {ep['hook']['rule']}", f"- **Question:** {ep['question']['say']}",
            f"- **YouTube title:** {ep['youtube_title']}", "", "Instagram caption:", "```", publish.caption(ep), "```", ""]
    scr += [f"## Part {ep['part']}: {ep['episode_title']}", f"Rule: {ep['hook']['rule']}", "",
            f"- **Stakes:** {lp['stakes']}", f"- **Open question:** {lp['question']}",
            f"- **Head fake:** {lp['head_fake']}", f"- **Payoff:** {lp['payoff']}", ""]
    for ln in ep["lines"]:
        if ln["move"] == "scare":
            scr.append("- [JUMP SCARE: her face]"); continue
        extra = f"  (text from Room 444: {ln['phone'].replace('|', ' / ')})" if ln.get("phone") else ""
        if ln.get("cam"): extra += f"  (camera: {ln['cam']}, {ln.get('clock','04:44')})"
        scr.append(f"- {ln['say']}{extra}")
    scr += [f"- Question: {ep['question']['say']}", "", f"Cliffhanger: {ep['cliffhanger']}", ""]
open(OUT + "captions.md", "w").write("\n".join(cap))
open(OUT + "scripts.md", "w").write("\n".join(scr))
print("ok")

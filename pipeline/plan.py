"""Decide which slots this run should make, and whether Claude is needed to write any of them.

Scheduled runs come every two hours, and GitHub often starts them late (by up to six hours in Dec 2026),
so a run makes a slot only when it is due soon enough to wait for: from 90 minutes late to 300 minutes ahead.
A run can wait at most ~5.8 hours, so 4:44 PM and 9:44 PM are made by different runs.

Usage: python pipeline/plan.py EVENT [WANTED]     (EVENT: schedule or anything else; WANTED: e.g. 444,944)
Prints lines for $GITHUB_OUTPUT: slots=... and claude=yes|no
"""
import datetime as dt, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import slots as S  # noqa: E402

ROOT = S.ROOT
EARLY, LATE = 300, -90          # minutes before / after a slot's time in which a run may make it


def main():
    event = sys.argv[1]
    wanted = [s for s in (sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else "").split(",") if s in S.TIMES]
    state = json.load(open(os.path.join(ROOT, "series", "state.json")))
    now = dt.datetime.now(S.IST)
    today = now.date().isoformat()
    done = {e["slot"] for e in state["episodes"] if e.get("date") == today}
    print(f"Now {now:%Y-%m-%d %H:%M} IST. Live today: {sorted(done) or 'none'}. Daily slots: {S.daily()}", file=sys.stderr)

    if event == "schedule":
        make = []
        skip = os.path.join(ROOT, "series", "skip_dates.txt")
        if os.path.exists(skip) and today in open(skip).read().split():
            print(f"{today} is in series/skip_dates.txt, so this run makes nothing", file=sys.stderr)
        elif state["episodes"] and state["episodes"][-1].get("season_end"):
            print("The season has ended (last part has season_end), so this run makes nothing", file=sys.stderr)
        else:
            for s in S.daily():
                lead = (S.at(s, today) - now).total_seconds() / 60
                if s not in done and LATE <= lead <= EARLY:
                    make.append(s)
                    print(f"  {s}: due in {lead:.0f} min, making it", file=sys.stderr)
                elif s not in done:
                    print(f"  {s}: due in {lead:.0f} min, outside this run's window", file=sys.stderr)
    else:
        make = wanted or S.daily()                     # a manual run makes what you ask for
    make = sorted(make, key=lambda s: S.TIMES[s])

    # Claude is needed only for a part that has no ready script
    claude = any(not os.path.exists(os.path.join(ROOT, "series", "scripts", f"part_{state['next_part'] + i:02d}.json"))
                 for i in range(len(make)))
    print(f"slots={','.join(make)}")
    print(f"claude={'yes' if claude else 'no'}")


if __name__ == "__main__":
    main()

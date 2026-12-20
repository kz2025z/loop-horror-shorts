"""Posting slots: when each part goes live, and how the end card and captions name the next one.

A slot is named by its clock time in India: 444 = 4:44 PM, 555 = 5:55 PM, 944 = 9:44 PM.
Which slots run every day is set in series/schedule.json ("daily").
"""
import datetime as dt, json, os
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IST = ZoneInfo("Asia/Kolkata")
TIMES = {"444": (16, 44), "555": (17, 55), "944": (21, 44)}
SPOKEN = {"444": "four forty-four", "555": "five fifty-five", "944": "nine forty-four"}


def daily():
    try:
        d = json.load(open(os.path.join(ROOT, "series", "schedule.json")))["daily"]
    except (OSError, KeyError, ValueError):
        d = ["444", "944"]
    return sorted((s for s in d if s in TIMES), key=lambda s: TIMES[s])


def label(slot):
    h, m = TIMES[slot]
    return f"{(h - 1) % 12 + 1}:{m:02d} PM" if h >= 12 else f"{h}:{m:02d} AM"


def at(slot, date):
    h, m = TIMES[slot]
    d = dt.date.fromisoformat(date)
    return dt.datetime(d.year, d.month, d.day, h, m, tzinfo=IST)


def next_of(slot):
    """The slot the next part goes out in, and whether that is today ("today"/"tonight") or tomorrow."""
    order = daily()
    later = [s for s in order if TIMES[s] > TIMES[slot]]
    if later:
        s = later[0]
        return s, "tonight" if TIMES[s][0] >= 19 else "today"
    return (order[0] if order else slot), "tomorrow"


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    if n < 20:
        return ONES[n]
    return TENS[n // 10] + ("-" + ONES[n % 10] if n % 10 else "") if n < 100 else str(n)


def next_text(ep):
    """('Part 8 tonight, 9:44 PM', 'Part eight. Tonight, at nine forty-four.', 'PART 8 · TONIGHT 9:44 PM')"""
    n = ep["part"] + 1
    if ep.get("season_end"):
        return ("Season 2 is coming", "Season two. Coming soon.", "SEASON 2 · COMING SOON")
    s, when = next_of(ep["slot"])
    return (f"Part {n} {when}, {label(s)} IST",
            f"Part {words(n)}. {when.capitalize()}, at {SPOKEN[s]}.",
            f"PART {n} · {when.upper()} {label(s)}")

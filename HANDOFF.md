# Kept Awake Tales: handoff (25 Dec 2026)

This note is for whoever picks this up next, in any Claude account or none. It covers where things stand,
what each branch holds, and what is still waiting on a decision. It holds no keys, tokens or passwords.

## What Kept Awake Tales is

- A horror short-video channel on Instagram and YouTube, handle **@keptawaketales**.
- The current series is **"4:44"** (also called Room 444 in the story): one narrator, a looping 4th floor,
  rules that appear on screen, the green EXIT light, door counts, and texts from "Room 444".
- Episodes are 35-45 s vertical videos (1080x1920, 30 fps), made and posted automatically by this repo,
  kz2025z/loop-horror-shorts (public, chosen for the free Actions minutes).
- An earlier series on the channel, Room 13, was made in the private repo kz2025z/tinyfables and ended at Part 15.
- On 22 Dec 2026 the owner said they were setting Kept Awake Tales aside for now to focus on Tiny Fables.

## How the pipeline works (this repo)

1. `.github/workflows/daily.yml` runs on a timer and decides which slots are due (`pipeline/plan.py`).
2. `pipeline/write.py` takes the next part's ready script from `series/scripts/part_NN.json`;
   only if there is none does it ask the Claude API to write one.
3. `pipeline/images.py` makes any new shots with SDXL-Turbo on CPU; the shot library is `assets/lib/`.
4. `pipeline/render.py` voices the script with Kokoro (voice af_nicole), adds captions, sound, the rule card,
   the end card and the cover, and renders the video.
5. `pipeline/publish.py` uploads to YouTube (private, then made public at the slot time) and posts the
   Instagram Reel through Buffer at the slot time. `series/state.json` is updated only after a part is live.

The story bible is `series/bible.md`. The schedule is `series/schedule.json`. Days to skip are in `series/skip_dates.txt`.

## Where things stand on 25 Dec 2026

- **Nothing has posted since Part 6 (18 Dec).** Every scheduled run since 19 Dec, the latest on 24 Dec,
  stopped at the step "Check the secrets are set in this repo": the repo has none of its secrets.
- Parts 1-6 are live. Their YouTube links are in `series/state.json`. Parts 3-6 were made and posted from the
  tinyfables repo (its `kat/` folder; branches `kat-pilot-444`, `kat-ep-444_ep2`, `kat444-p3p4`, `kat444-p5p6`),
  then recorded here.
- `main` still posts at 4:44 PM and 5:55 PM IST with the old formula. The new setup is on `growth/formula-v2`
  and is **not merged**. No pull request has been opened.

## Secrets the repo needs (names only)

Add these under Settings > Secrets and variables > Actions in kz2025z/loop-horror-shorts:

- `BUFFER_API_KEY` (Instagram posting through Buffer)
- `KAT_YT_CLIENT_ID`, `KAT_YT_CLIENT_SECRET`, `KAT_YT_REFRESH_TOKEN` (Kept Awake Tales YouTube uploads)
- `ANTHROPIC_API_KEY` is optional on `growth/formula-v2`: Parts 7-15 are pre-written, so it is needed only
  after Part 15. On `main` it is still required.

## Branches

| Branch | State | What it holds |
|---|---|---|
| `main` | live default | Parts 1-6 recorded; next_part 7; 4:44 + 5:55 PM IST; old formula |
| `growth/formula-v2` | 4 commits ahead of main, not merged | Growth formula, story loop, Parts 7-15 scripts, 4:44 + 9:44 PM IST slots, 2-hourly timer |
| `handoff/2026-12-25` | this branch = growth/formula-v2 + this note | `HANDOFF.md`, `handoff/444-season1/` (captions, scripts, covers), `handoff/tools/` |
| `fix/caption-sync`, `fix/daily-schedule-backups`, `fix/setup-python-cache`, `sound/impact` | already merged into main | nothing left on them; safe to delete later |

### What `growth/formula-v2` changes

- `series/scripts/part_07.json` ... `part_15.json`: Season 1 scripts, used before the Claude API is called.
- `pipeline/slots.py` + `series/schedule.json`: posting slots. Daily is `["444", "944"]` (4:44 PM and 9:44 PM IST).
  9:44 PM replaced 5:55 PM as a test; put `"555"` back in the list to return to it.
- `pipeline/plan.py`: GitHub starts timed runs hours late, so the timer runs every 2 hours and each run makes only
  the slots due in the next few hours that aren't live yet. A manual "Run workflow" makes the slot you name.
- `pipeline/render.py`: rule card on screen from the first frame, end card with a binary question and the next
  part's time, a cut back to the opening frame so the Reel loops, and a poster-style cover.
- `pipeline/publish.py`: captions with a keyword-rich first line, the question, the next part's time and 5 hashtags.
- `pipeline/write.py` and `series/bible.md`: the growth formula and the story loop for any later parts.
- The job stops after Part 15 (`season_end`).

## The formula (from Part 7)

- The rule and the scare are huge on screen in the first 2 seconds. Each part works on its own.
- 35-45 s, one rule, one scare, one decision, escalation in 3 beats, a small payoff, then a cliffhanger.
- One "spot the change" detail (a door count, a camera label). Burned-in captions.
- End: 2 s hold on the scariest frame, one binary question plus the next part's time, then loop to frame one.
- No "comment a word" or "tag a friend". At most 5 hashtags.
- **Story loop** in every part: stakes (someone to root for, something at risk, a clock), an open question
  set up in the first 10 seconds, a head fake (lead viewers to expect A or B, then give C), and a payoff
  that answers the question before the cliffhanger. Each script records it under `story_loop`.

## Parts 7-15 (Season 1 of 4:44)

| Part | Title | Open question | Head fake | Payoff | Length |
|---|---|---|---|---|---|
| 7 | Never Answer Your Own Voice | How does it have her voice? | The door handle turns, nothing comes in | 44 voice memos of her, asleep | 43.5 s |
| 8 | Don't Say Your Name | What is being scratched into Room 444's door? | Looks like her name; she never says it | The letters spell MOM | 42.7 s |
| 9 | Don't Turn Around | Is that really Mom? | The real Mom calls, safe at home | "You" called Mom asking for your own name | 41.5 s |
| 10 | The Stairs Work at 5:55 | Can she get out of the building? | 7 floors in a 5-floor building, braces for her bedroom | She is outside | 44.8 s |
| 11 | Stand in the Green Light | Who is waving from her window? | Not the woman in white | A girl in her red hoodie took her place | 43.5 s |
| 12 | Count to Sixty | Will the light come back? | It says "sixty, open" at 58 | Her own sixty: light back, hand gone | 44.7 s |
| 13 | Don't Knock on Your Door | Who is inside, laughing like her? | She doesn't knock; the knock comes from inside | She was the voice behind the wall (Part 6) | 40.6 s |
| 14 | Say the Real Number | What was Room 444 before? | The door opens on her warm home | Room 404, and she wears the white dress | 40.8 s |
| 15 | Someone Has to Stay (finale) | Can she warn the new girl? | She opens her mouth to warn her | Only "Let me in" comes out: it was always her line | 39.0 s |

Full lines, stakes, phone texts and cliffhangers: `handoff/444-season1/scripts.md`.
Instagram captions and YouTube titles: `handoff/444-season1/captions.md`. Covers: `handoff/444-season1/cover_NN.jpg`.

Parts 10, 11 and 14 ask for new shots (lobby, window4, pharmacy, white_dress) that CI makes on the day;
nobody has seen those yet. Parts 11, 12 and 15 reuse shots made by earlier parts' runs.

## Dates

The dates in `captions.md` assume the job was switched on by 4:44 PM IST on 22 Dec, which didn't happen.
At two parts a day, Part 15 goes out 4 days after Part 7. Example: switched on before 4:44 PM on day D,
Part 7 at 4:44 PM on D and the finale at 4:44 PM on D+4. To rebuild the docs for a new start day:

```
cd pipeline && START=2026-12-27 python ../handoff/tools/make_docs.py
```

## Rendered previews

Parts 7, 8 and 9 were rendered as previews (about 33 MB each). They are not in git because this repo doesn't
keep renders, and CI renders each part itself on its posting day. On 25 Dec they sat in the Claude project
"kept-awake-tales", in its files under `kept-awake-tales/444-season1/` (`part07.mp4`, `part08.mp4`, `part09.mp4`).
To make one again locally (needs the Kokoro model files in `KOKORO_DIR` and the Special Elite font):

```
cd pipeline && python -c "import json,write; ep=write.check(json.load(open('../series/scripts/part_07.json'))); ep['part']=7; ep['slot']='444'; json.dump(ep, open('/tmp/p7.json','w'))"
KOKORO_DIR=/path/to/kokoro python render.py /tmp/p7.json part07.mp4
python render.py /tmp/p7.json cover_07.jpg cover
```

`handoff/tools/make_scripts.py` regenerates `series/scripts/part_07..15.json`; edit it and run
`python handoff/tools/make_scripts.py .` from the repo root. `handoff/tools/timing.py` prints lengths without a render.

## Open decisions (all the owner's)

1. Open a pull request from `growth/formula-v2` to `main`, and merge it. Nothing has been opened or merged.
2. Keep 9:44 PM as the second slot, or go back to 5:55 PM (`series/schedule.json`).
3. Add the 4 secrets above. Without them nothing posts, on either branch.
4. Whether to restart the channel at all for now (it was set aside on 22 Dec in favour of Tiny Fables).

## Next steps once the owner says go

1. Add the secrets. 2. Merge `growth/formula-v2`. 3. Press "Run workflow" once for the first slot, because the
timer can start hours late. 4. Check Part 7 on Instagram and YouTube. 5. Watch skip rate and follows for Parts 7-9
before Season 2 is planned.

## Links

- Repo: https://github.com/kz2025z/loop-horror-shorts
- New setup: https://github.com/kz2025z/loop-horror-shorts/tree/growth/formula-v2
- This note: https://github.com/kz2025z/loop-horror-shorts/tree/handoff/2026-12-25
- Actions runs: https://github.com/kz2025z/loop-horror-shorts/actions
- Earlier parts (private): https://github.com/kz2025z/tinyfables

## Where the work lives

All of this was built in cloud sessions, not on the owner's computers. No local copy on their PCs is known.
Everything needed to carry on is in this repo; the only things outside it are the three preview videos above
and the channel's accounts themselves.

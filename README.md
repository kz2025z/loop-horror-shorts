# loop-horror-shorts

Automated one-minute horror micro-series ("4:44") for Kept Awake Tales.
Every two hours GitHub Actions checks which daily slot is due (series/schedule.json: 4:44 PM and 9:44 PM IST).
For a due slot it takes the next ready script from series/scripts/ (or writes one with Claude if there is none),
makes any new images with SDXL-Turbo, narrates (Kokoro), renders the Reel and its cover, uploads to YouTube as private,
and at the slot time makes it public and posts the Reel to Instagram through Buffer.

- `series/` — the series guide, the story so far (updated only after a part is live), ready scripts and the daily slots
- `pipeline/` — write, images, render, sfx, publish
- `assets/lib/` — the reusable image library
- `docs/` — the channel's homepage and privacy policy (GitHub Pages)

# loop-horror-shorts

Automated one-minute horror micro-series ("4:44") for Kept Awake Tales.
Every day at 12:30 IST, GitHub Actions writes two new parts with Claude, makes any new images with SDXL-Turbo,
narrates them (Kokoro), renders them, schedules them on YouTube and posts them as Instagram Reels at 4:44 PM and 5:55 PM IST.

- `series/` — the series guide and the story so far (updated only after a part is live)
- `pipeline/` — write, images, render, sfx, publish
- `assets/lib/` — the reusable image library
- `docs/` — the channel's homepage and privacy policy (GitHub Pages)

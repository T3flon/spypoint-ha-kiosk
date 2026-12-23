---
name: Bug report
about: Something does not work on your setup
labels: bug
---

**Before you start:** integration users, please read "Good to know" in the README. If you use the script, skim the Known pitfalls in docs/manual-setup.md.

## What happened

What did you expect, and what happened instead?

## Where it breaks

Which part of the chain fails? Tick what applies:

- [ ] Installing or signing in to the integration fails
- [ ] The integration shows no photos or old photos
- [ ] The script does not download anything
- [ ] The script downloads, but the files never appear in Home Assistant
- [ ] The camera entities stay unavailable or show an old photo
- [ ] The push notification does not arrive, or arrives without an image
- [ ] The dashboard view does not render
- [ ] Something else

## Setup

- Integration or manual setup with the script:
- Home Assistant version:
- How Home Assistant runs (Docker / HAOS / supervised / core):
- SpyPoint camera model:
- Script only - where the download script runs (same host as HA / separate machine):
- Script only - how the photo folder reaches Home Assistant (Docker volume / network share / other):
- Script only - operating system of the machine running the script:

## Output

Integration: lines with "spypoint_photos" from Settings -> System -> Logs.

Script: what does it print when you run it by hand? If the problem only happens on the schedule and not by hand, please also check journalctl -u cron - a failing job often leaves no other trace.

**Please remove your SpyPoint username, password and any photo URLs before pasting.** Photo URLs contain signed access tokens that grant access to your images.

## Anything else

Screenshots of the Home Assistant side (entity state, logbook, automation trace) are often more useful than a description.

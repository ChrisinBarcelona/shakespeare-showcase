# The Passion of Shakespeare

The website for the show: [shakespeareshow.actor](https://shakespeareshow.actor)

| Path | What it is |
|---|---|
| `index.html` | The audience page. Built: don't edit it by hand. |
| `company.html` | The login for the cast and for theatres. |
| `vault/` | The company site, the theatre pages and the working files, all encrypted. |
| `tools/site.py` | Unlocks the working files and builds the site. |
| `posters/social/` | The posters, from the Figma file "The Power of Shakespeare — Poster" (page "Thursday 10 2026"). `web/` is the slider on the audience page, `thumb/` the company site. |
| `posters/art-*.svg` | The crown, the king and queen, and the grass from the Passion poster. |
| `posters/source/` | The old poster generator. Only its silhouettes are still used. |

## Making a change

1. `git pull`, then set `SS_CAST` and `SS_THEATRE` (each `username:password`). Ask Chris for them. Never write them in this repo.
2. `python3 tools/site.py open` puts the working files in `private/`, which git ignores.
3. Edit `private/app.html` (cast, bios, scenes, scripts, pitch) or `private/public.html` (audience page).
4. `python3 tools/site.py build`, then commit and push.

The audience page takes its cast, roles, photos, dates and prices from `private/app.html`, so a casting change is made once. Vacant parts never show to the public.
Photos on the audience page come from `headshots/`. A photo uploaded in My panel shows in the company site only.

To change a password, build with the new one: everyone is logged out and signs in again.
The site as it was before 29 December 2026 is in the branch `backup/company-site-2026-12-29`.

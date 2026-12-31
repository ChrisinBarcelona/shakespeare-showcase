# The Passion of Shakespeare

The website for the show: [shakespeareshow.actor](https://shakespeareshow.actor)

| Path | What it is |
|---|---|
| `index.html` | The audience page. Built: don't edit it by hand. |
| `company.html` | The login for the cast and for theatres. |
| `vault/` | The company site, the theatre pages and the working files, all encrypted. |
| `tools/site.py` | Unlocks the working files and builds the site. |
| `posters/` | Posters and the generator that draws them. |

## Making a change

1. `git pull`, then set `SS_CAST` and `SS_THEATRE` (each `username:password`). Ask Chris for them. Never write them in this repo.
2. `python3 tools/site.py open` puts the working files in `private/`, which git ignores.
3. Edit `private/app.html` (cast, bios, scenes, scripts, pitch), `private/mise.html` (the Mise en scène logic page, cast login only) or `private/public.html` (audience page).
4. `python3 tools/site.py build`, then commit and push.

The audience page takes its cast, roles, photos, dates and prices from `private/app.html`, so a casting change is made once. Vacant parts never show to the public.
Photos on the audience page come from `headshots/`. A photo uploaded in Profile shows in the company site only.

To change a password, build with the new one: everyone is logged out and signs in again.
The site as it was before 29 December 2026 is in the branch `backup/company-site-2026-12-29`.

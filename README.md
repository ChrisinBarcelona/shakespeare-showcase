# The Passion of Shakespeare

**A CHRIS KELLY PRODUCTION** · The BCN Studio, C/ d'Elkano 26, 1A, Poble-sec, Barcelona · Opens Saturday 24 April 2027 (the Sant Jordi weekend), then Saturdays & Sundays to 9 May (15–16 May TBC) · Doors 19:30 · Curtain 20:00

**Every feeling Shakespeare ever wrote, in one night.** The production site for an evening of scenes from eight Shakespeare plays: the running order, the scripts, the company, Saturday rehearsals, rehearsal booking, the marketing materials and the pitch for theatres (`#pitch`).

Live at [shakespeareshow.actor](https://shakespeareshow.actor) (and chrisinbarcelona.github.io/shakespeare-showcase).

## Names

| Where | Name |
|---|---|
| Official title (tickets, venue listing, press, programme) | **The Passion of Shakespeare** |
| Campaign titles (posters, social) | **The Love / The Power / The Madness / The Hate of Shakespeare** |

Themes by play: Love = Midsummer, Shrew, As You Like It · Power = Macbeth, Richard III · Madness = Hamlet (and Lady Macbeth) · Hate = Coriolanus (and Richard III).

## What's here

| Path | Contents |
|---|---|
| `index.html` | The site: a single file with no build step. |
| `posters/social/` | Everything for the run at The BCN Studio: the 8-piece Instagram set (posts 1080×1350, stories 1080×1920), the ticket, the share image and the casting workshop posters; `thumb/` holds the small versions. Built by `posters/source/social.py` and `gen.py`. |
| `posters/source/` | The poster generator (`gen.py`) and renderer (`shoot.js`, Playwright). Same emblems and colours as before; type and layout match the website (Inter Tight / Inter, left-aligned two-tone titles, colour tags). Run: `python3 gen.py <fonts dir> build && node shoot.js build`. Fonts: Inter and Inter Tight from @fontsource. |
| `supabase/setup.sql` | Database tables, access rules and activity log (the director code is set privately). |
| `scripts/scenes.json` | Text of every scene used, from **The Folger Shakespeare** (Folger Shakespeare Library, ed. Mowat & Werstine, CC BY-NC), our text of record. Each scene carries its Folger line range and a link to the scene on folger.edu. |
| `scripts/extract.py` | Extracts those scenes from the Folger TEI files (as packaged by DraCor: `git clone https://github.com/dracor-org/shakedracor`, then `python3 extract.py shakedracor/tei scenes.json`). Excerpts (Hamlet 3.1, Romeo and Juliet 1.1) and cut speeches are set at the top of the file. |

## Key details

- **Shows:** The BCN Studio, C/ d'Elkano 26, 1A, Poble-sec (production plan 27-008_2027). Sat & Sun 24–25 April, 1–2 May, 8–9 May; 15–16 May pending. Arrive 18:00, warm-up 18:30, doors 19:30, curtain 20:00, end 21:30 (90 min with a 10-min interval). €15 online / €17 at the door, 50 seats. Venue rehearsals Thu 22 & Fri 23 April, 10:00–13:00. Contact: Annie O'Callaghan (annie@thebcnstudio.com); ticketing/event page Rebeca (coordinator@thebcnstudio.com).
- **Saturday rehearsals:** Centre Cultural Albareda, Carrer d'Albareda 22–24, 08004 Barcelona. 09:00–11:30, every Saturday 7 Nov 2026 – 17 Apr 2027 (breaks 26 Dec, 2 Jan, 27 Mar). Sat 28 Nov 2026 is at Barcelona Code School, Carrer de París 157 (ground floor, black door), 09:30–12:00. Full run-throughs on 3, 10 and 17 April.
- **Weekday sessions:** Barcelona Code School, Carrer de París 157, 08036 Barcelona. Mon–Fri 15:30–19:30.

## Saving

Accepting parts and roles, bookings, attendance and director's notes are saved in Supabase.

The director-only **To do** page (`#todo`) saves to the `todos` collection through the director code; run `supabase/todos-private.sql` once so the list is hidden from everyone else. Everyone picks their name in My panel; editing notes and settings needs the director code.

The **Open Day** page (`#openday`) holds everything for the workshop on 19 December 2026 and is open to everyone. Visitors see attendees as first name and initial (`content` / `openday-names`) and their ticks stay on their own device. Full names and shared ticks need the director code (`todos` / `openday-20261219`). No names are kept in this repo.

# Cloudbase Poster v3 (free, no card, no computer)

Phone -> Google Drive folder -> GitHub job edits the Reel/slides -> you approve on a web page -> posts to
Instagram (+ Facebook Page, + Google Business when approved).

| Part | Where it runs | Cost |
|---|---|---|
| Job (editing, posting) | GitHub Actions, every 15 min and on demand | free (public repo) |
| Queue, media, login | Supabase | free |
| Approval page | GitHub Pages (`docs/` folder) | free |

Files: `job.py` (entry), `prep_content.py`, `publish_due.py`, `supabase_setup.sql`, `docs/index.html`,
`.github/workflows/run.yml`. Brand facts, prices and caption templates: `CLAUDE.md`.

Setup order: 1 Supabase SQL + login user -> 2 GitHub repo + secrets -> 3 GitHub Pages -> 4 Google Drive -> 5 test.
Full line-by-line steps are given in the chat.

Notes
- Scheduled posts go out within ~15-30 minutes after their time (GitHub cron can start late). Post now starts the job straight away.
- Keep the repo public so minutes are unlimited. Secrets stay private in GitHub settings.
- Slot times use a fixed UTC offset from your TIMEZONE (fine for Nepal, which has no daylight saving).

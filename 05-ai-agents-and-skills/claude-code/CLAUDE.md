# CLAUDE.md (template)

## Project
<one line on what this repo is and who it is for (US audience)>

## You may
- Edit files under `src/`, `public/`, `content/` on a feature branch.
- Add or fix: titles, meta descriptions, canonical tags, `llms.txt`, JSON-LD.
- Write scripts under `scripts/` with a usage line at the top.

## You must not
- Deploy, push to main, force-push or rewrite history.
- Commit `.env`, keys, exports or any customer data.
- Invent facts, stats, reviews or prices in page copy. Leave a clearly marked placeholder for review instead.

## Verify before "done"
- `npm run build` (or the project's test command) passes, and you paste the tail of the output.
- Validate JSON-LD with a schema validator and list the types you added.
- Summarize the diff in 3 to 5 bullets for review.

## Style
- Plain, active voice. "Local business" or "owner-operated", never generic labels.

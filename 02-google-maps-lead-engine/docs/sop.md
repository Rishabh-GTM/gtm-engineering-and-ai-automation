# Lead-capture SOP (v1.0)

I wrote this SOP so any operator, human or agent, could run a Google Maps pull and hand back a list that is clean, deduplicated and ready for enrichment. The code in `src/lead_engine` implements it step by step.

## 1. Scope
- **Audience:** owner-operated local businesses in the US.
- **Targets:** one search centre per town or principal city, with a radius sized to the place (5–7 km for towns, 15 km for metro cities).
- **Look-alikes:** every town gets a reject list of neighbouring ZIPs and same-name towns in other states, because Maps happily returns them.

## 2. Scraper settings (every job)
Language `en` · Fast mode **off** · Fetch emails **on** · Zoom 14 · Depth 10–20 · Max job time 10–45 min. See `config/job_defaults.yaml`.

## 3. Filter order
1. **Geofence.** ZIP allow-list and reject list for towns; county point-in-polygon for metros.
2. **Reputation.** Rating ≤ 4.4 is the target bucket (room to grow reviews and visibility). Ratings ≥ 4.5 are dropped, or kept and tagged on metro runs. No rating, or fewer than 3 reviews, goes to a separate **Visibility** list.
3. **Chains.** National chain and franchise denylist (`config/chain_denylist.txt`), plus a manual-review flag at 5,000+ reviews.
4. **Dedupe.** `place_id` first, then normalised name + phone digits. Keep the most complete row. Remove from Visibility anything already on the main list. Drop any name found at 3+ addresses.
5. **Priority.** Hot = target rating, 20+ reviews and a website. Everything else on the main list is Warm.

## 4. Output schema
`business_name, industry_vertical, category, city, state, zip, county, phone, website, email, google_rating, review_count, rating_bucket, priority, full_address, latitude, longitude, google_maps_url, place_id, headcount, headcount_source, lead_status, source_city_query, scrape_date, notes`

## 5. Second-pass QA (before anything is called "ready")
- ZIP allow-list, reject list and city↔ZIP all clean.
- No rating ≥ 4.5 in the target bucket.
- No `place_id` or name + phone duplicates, no 3+ location names.
- Chain bleed check: every franchise found in QA goes into the denylist, so the next run catches it automatically.
- Coverage of phone, website and email reported per run.

## 6. Hand-off
The clean master goes to enrichment (headcount, owner and ICP contacts, verified email). Lists never go to outreach without my approval, and every paid lookup runs under a credit cap set before the batch starts.

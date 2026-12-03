# Claygents (Clay AI research agents)

I used Claygents as research columns in the Companies table: each one reads the company's public web presence and returns a short, structured answer that a downstream column or the scoring service can use. The prompts below are rewritten for this repo. The working versions lived inside the Clay workspace.

Every Claygent follows the same rules:
- Answer only from what it finds on public pages and give the source URL. Otherwise answer `unknown`. Never guess.
- Return JSON with fixed keys, so the next column can map it without parsing prose.
- Keep the answer short, because reps read it in the CRM task.

## 1. Ownership check (owner-operated vs chain)
> Visit {{domain}} and its About / Locations pages. Is {{company_name}} an independent, owner-operated business, or part of a franchise, chain or multi-location group? Return `{"ownership": "independent|franchise|chain|unknown", "locations": <int or null>, "evidence_url": "..."}`.

Feeds the chain denylist. Anything that comes back franchise or chain drops before enrichment credits are spent.

## 2. Decision-maker finder
> From {{domain}} (About, Team, Contact pages) find the owner, founder, general manager or practice manager. Return `{"name": "...", "title": "...", "evidence_url": "..."}` or `unknown`.

Seeds the People waterfall when the business has no LinkedIn company page.

## 3. Hiring and growth scan
> Check {{domain}}/careers, job boards and recent posts for open roles at {{company_name}} in the last 30 days. Return `{"open_roles": ["..."], "hiring_front_office": true|false, "evidence_url": "..."}`.

Fills `open_roles`, which fires the **hiring** signal.

## 4. News and funding scan
> Search recent news for {{company_name}} ({{domain}}): funding, new location, acquisition, award, leadership change, last 90 days. Return `{"event": "...", "date": "YYYY-MM-DD", "evidence_url": "..."}` or `unknown`.

Fills `recent_funding` / `recent_news`, which fires **funding_news**.

## 5. Digital presence gaps (technographic)
> Inspect {{domain}}: booking or online ordering, review widget, live chat, a CRM or marketing pixel, schema markup, a site builder. Return `{"flags": ["no_crm_detected", "basic_website_builder", "no_review_tool", ...]}`.

Fills `technographic_flags`, used by the fit score.

## 6. Personalisation line (human-reviewed)
> Using only the evidence in the columns above, write one sentence a rep could open with that references a specific, verifiable fact about {{company_name}}. No flattery, no claims about results. Return `{"line": "...", "fact_source": "..."}`.

This one never goes into a sequence automatically. It lands in the CRM task for the rep to approve or edit.

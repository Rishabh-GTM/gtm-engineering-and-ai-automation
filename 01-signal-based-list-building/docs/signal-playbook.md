# Signal playbook

Each signal type maps to one play. Reps see the play name and the score reasons on the CRM task, so they know why the account is in front of them and what to do first.

| Signal | Captured from | Play | First touch |
|---|---|---|---|
| Intent spike | Clay intent column, website visit webhook | `intent_followup` | Reference the topic, offer the relevant resource |
| Job change | Clay job-change column, LinkedIn | `new_decision_maker` | Congratulate, ask about priorities in the first 90 days |
| Hiring | Claygent hiring scan, careers-page monitor | `hiring_signal` | Tie the open role to the work an agent or automation can take off their plate |
| Funding / news | Claygent news scan, news webhook | `funding_or_news` | Reference the event; growth means new process gaps |
| Web engagement | Website form, free AI visibility check, email click | `engaged_visitor` | Inbound SLA: the SDR calls or emails within minutes |
| Technographic change | Clay tech-stack column, Claygent presence-gap scan | `stack_change` | Name the gap you can see on their site |
| Reputation gap | Google Maps scrape (rating ≤ 4.4) | `reputation_gap` | Reviews and local visibility angle |
| Lapsed opportunity re-engaged | CRM activity webhook | `reopen_opportunity` | Back to the previous owner, with the prior context |

## Keeping signals honest
- **Decay.** Each signal has a half-life in `config/signals.yaml`. A two-month-old hiring post should not outrank yesterday's demo request.
- **One per type.** Only the freshest signal of each type counts, so a noisy source cannot stack points.
- **Retire what does not predict meetings.** Signal types are reviewed against meetings booked and pipeline created. A type that does not move either goes to `retired:` and stops scoring.
- **Explainable.** Every point carries a reason string written into the CRM.

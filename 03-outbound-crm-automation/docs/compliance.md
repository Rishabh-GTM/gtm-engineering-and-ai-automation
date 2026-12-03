# Outbound privacy and anti-spam compliance

Compliance came before volume. These rules are enforced in code (`src/outbound/compliance.py`) rather than left to whoever runs the campaign.

## Email (CAN-SPAM)
- Accurate From name and sending domain. No `RE:` / `FW:` subject tricks.
- A working opt-out in every message, honored at once and across every channel.
- A physical postal address in every message.
- One link at most, on the sending domain. A link domain that differs from the From domain was one cause I found when a seed test landed in spam.
- Plain-text signature: no images, links or repeated email address.
- Verified emails only. Unknown and catch-all results do not go in.
- Sends only on weekdays, 9 to 5 in the **recipient's** time zone, with a low per-mailbox daily cap spread across several mailboxes.
- Seed and placement test before the first real send. If it lands in spam, the campaign pauses until the fix list is done.

## LinkedIn (HeyReach)
- Approved lists only, paced daily and weekly per sender account.
- A LinkedIn security checkpoint pauses that account. Sends do not resume until a person clears it.

## SMS (TCPA, A2P 10DLC)
- **Opt-in first.** Scraped or cold numbers are never texted. I declined to text a scraped list and built an opt-in flow instead.
- Consent is stored with a timestamp and the version of the consent language.
- Confirm message, then up to three touches, quiet hours 9 AM to 7 PM recipient local time.
- STOP / UNSUBSCRIBE / CANCEL / END / QUIT suppress at once; HELP answers; YES confirms.
- A2P 10DLC brand and campaign registration before any production traffic.

## Direct mail (USPS)
- Mail proofs are held for a person's approval before any print-and-mail order is paid.

## Data and privacy
- Business contact data only, for B2B outreach to US businesses.
- A suppression list (emails, phones, domains) is checked before every enqueue on every channel.
- Lead data never goes into git. This repository has no lists, exports or samples.
- Channel tools export into the CRM. They never write into each other.

# Outbound agents (email and LinkedIn)

**Email.** Owns lists, verifier passes, sequences and send settings. Sends on weekdays inside the recipient's 9-to-5 window, across several mailboxes with a low daily cap each. Runs a seed or placement test first and pauses on spam placement until the fix list is done.

**LinkedIn.** Runs only the LinkedIn steps on lists the email agent owns. Paces invites, pauses on any security checkpoint, and sends nothing without an explicit yes.

**Both.** Approved lists only. Opt-outs suppress across every channel. Every touch is exported to the CRM agent.

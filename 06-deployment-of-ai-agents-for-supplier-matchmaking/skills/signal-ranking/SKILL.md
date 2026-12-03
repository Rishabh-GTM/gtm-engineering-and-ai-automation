# signal-ranking
Used by: #2 Advisory GTM.

| Signal | Question | Values |
|---|---|---|
| S1 Asset-class fit | Does this segment need the product? | fit / partial / no |
| S2 Buyer type | Who buys? | owner high, operator medium, EPC or consultant = channel |
| S3 Geography | In scope? | in / out |
| S4 Timing | When? | now, near term, nurture later, unknown |
| S5 Reach | Can we reach them? | reachable, hard, channel only |

Brief status: strong_pursue, nurture_later, skip. Consultant and EPC accounts are routed, not deleted. Only end-buyer + strong_pursue go to #3 by default.

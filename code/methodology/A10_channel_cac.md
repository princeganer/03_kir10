# A10. The next marketing rupee

**Answer: Google ₹224.82 · Meta ₹181.06 · Referral ₹115.74 · Influencer ₹3,711.42. Cheapest: referral. Most expensive: influencer.**

## Method

1. From `marketing_spend.csv`, add up October 2026 spend for each channel. Dates are already in IST.
2. From `customers.csv`, remove `QA` accounts and convert sign-up time to IST.
3. Count October 2026 sign-ups by `acquisition_channel`.
4. Divide spend by sign-ups to get customer acquisition cost (CAC).

| Channel | October spend | Sign-ups | CAC |
|---|---|---|---|
| Referral | ₹229,637.61 | 1,984 | ₹115.74 |
| Meta ads | ₹431,818.65 | 2,385 | ₹181.06 |
| Google ads | ₹641,183.22 | 2,852 | ₹224.82 |
| Influencer | ₹961,257.68 | 259 | ₹3,711.42 |

## Limits

- CAC counts sign-ups, not orders or margin, so a cheap channel is not automatically a profitable one.
- It relies on the marketing team's channel labels. If influencer campaigns bring in people who are recorded under another channel, influencer CAC is overstated.

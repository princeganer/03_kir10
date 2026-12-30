# A6. The broken store

**Answer: B03 · 2026-09-07**

## Method

1. Start from clean delivered orders ([steps](00_data_cleaning.md)) and mark each as late if `delivered_minutes > promised_minutes + 5`.
2. For November 2026 (IST), calculate late orders ÷ delivered orders for each store and take the highest.
3. For that store, calculate the late share for each week, with weeks starting on Monday (IST).
4. Take the first week above 25%.

## Result

| Store | Late share, November |
|---|---|
| B03 | 68.60% |
| J02 | 6.73% |
| H04 | 6.51% |

B03's weekly late share was 2.98% in the week of 31 August and 55.70% in the week of 7 September. It has stayed above 50% since.

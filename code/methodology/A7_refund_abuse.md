# A7. "Just noise"?

**Answer: RD1598, RD6214, RD8567, RD9255 · 126 accounts · ₹2,064,098**

## Method

1. Join refunds to clean delivered orders ([steps](00_data_cleaning.md)).
2. Compare refund rates by store and month. H02 and H03 in Hyderabad rise from about 3% to about 14–17% from September. Other stores stay low.
3. Count refunded orders for each customer. Accounts with 10 or more form the group.
4. Calculate the refund rate for each rider. Riders above 15% are the ones involved.
5. Add up all refunds to the 126 accounts over the whole period.

## Why the group is clear

- **Accounts:** no account outside the group has more than 5 refunded orders. Using a cut-off of 6, 8 or 10 gives the same 126 accounts and the same total.
- **Riders:** the four riders have refund rates of 27% to 30%. The next highest rider is at about 5%.
- **Devices:** the 126 accounts were created on just 9 phones, and no other account uses those phones. Devices were not used to pick the group, so this is separate evidence.

The data shows a strong pattern, not proof of intent. The riders and accounts should be investigated before any action is taken.

# Glossary

| Term | Meaning |
| --- | --- |
| Budget | The boundary for one owner's accounts, envelopes, categories and income sources in the MVP. |
| Budget time zone | The time zone used to determine [today](BUSINESS_LOGIC.md#budget-calendar), initially Europe/Moscow. |
| Budget revision | A counter that advances once per committed budget change. It helps detect [stale submissions](BLOCK_4_DESIGN.md#budget-revision). |
| Account movement | A dated entry in an account's balance history, including its opening entry. |
| Account creation key | A unique identifier for one creation request, reused when retrying that request to avoid duplicate accounts. |
| Category archive batch | The categories archived together by one action. Restoration leaves previously archived children untouched. |
| Account | A place where actual money is held, such as a bank account or cash wallet. |
| Total funds in accounts | Money held in accounts selected for the headline balance. Envelope balances describe the same funds by purpose. |
| Opening balance | The starting amount recorded when an account is created. |
| Balance adjustment | A reconciliation entry that corrects the difference between recorded and observed balances. |
| Budget period | The time interval covered by a plan. The default is a calendar month. |
| Income source | A grouping for expected and received income, such as salary or cashback. |
| Category | A reporting and planning label for a transaction. Subcategories provide finer detail. |
| Plan | Expected income, intended spending and intended savings contributions for a period. |
| Actual spending | Recorded purchases and payments attributed to the period. |
| Envelope | Money assigned to a purpose across accounts. Its balance can be negative after overspending. |
| Envelope version | The name, type, target and deadline saved at a particular [budget revision](ENVELOPE_DESIGN.md#version-history). |
| Allocation | Assignment of received funds to an envelope. |
| Reallocation | Movement of assigned funds between envelopes or from an envelope back to unallocated funds. |
| Unallocated funds | Received money that has yet to be assigned to an envelope. |
| Transfer | Movement of money between the user's accounts. |
| Expense line | A portion of one expense assigned to a category and funding source. |
| Tag | A reusable label for grouping expenses, individual expense lines and envelopes across categories. |
| Scheduled occurrence | A dated event awaiting confirmation before it affects actual balances. |
| Net spending | Gross spending less refunds received in the selected period. |
| Spending variance | Planned spending less actual spending. A negative value indicates overspending against the plan. |
| Daily allowance | A single recommended spending amount for the day across eligible funds. |
| Commitment | A required payment with an amount, due date and recurrence. |
| Savings goal | A target amount attached to a savings envelope, optionally with a deadline. |
| Emergency fund | A reserve with a fixed target or a target based on months of total spending. |

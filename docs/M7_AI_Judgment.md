# M7 — AI use, validation and judgment

AI use

I used AI to help with SQL query design (timestamps, duplicate IDs, refunds), statistical test selection, DAX troubleshooting and documentation. The project uses my SQL Server and Power BI workflow. AI also independently checked the supplied CSV files.

A mistake I found in the AI's work

I found that an AI-suggested post-launch store-night calendar included 23 November 2026. The study ends on 22 November, and 23 November is only the exclusive end date. This gave 228 store-nights per city (4 stores × 57 nights). My SQL validation showed 4 stores × 56 nights, which is 224 store-nights and ₹515,200 per city. The corrected total is 896 store-nights and ₹2,060,800, which avoids a ₹36,800 overstatement.

Margin

The dashboard's variable contribution of ₹86.32 is already refund-adjusted, so I did not deduct refunds again. It differs from fully loaded contribution, which also includes fixed store costs. I treat refund-adjusted margin as a separate sensitivity.

Data checks

Raw rows: 340,249. After removing duplicates: 336,547. After removing test orders: 335,647. Delivered orders: 316,981. There were 3,702 excess duplicate rows (7,404 rows involved) and 102,224 raw UTC rows. I also checked refund linkage to the original orders, experiment group sizes and delivery-fee adherence. The AI's independent results for Q6, Q7 and Q9 matched my SQL outputs.

Interpretation

Orders per assigned user include users who did not order. Buyer-only AOV tests and customer-cluster ratio tests measure different things, and neither shows a statistically detectable change in AOV. The fading early effect does not prove a lasting habit. Shared store costs are an accounting allocation, not extra costs caused by the experiment.

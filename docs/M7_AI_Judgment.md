# M7 — AI Judgment and Validation

## AI use

I used AI to help with SQL query design (timestamps, duplicate IDs, refunds), statistical test selection, DAX troubleshooting and documentation. The project uses my SQL Server and Power BI workflow. AI also independently checked the supplied CSV files.

## A mistake I found in the AI's work

I found that an AI-suggested post-launch store-night calendar included 23 November 2026. The study ends on 22 November, and 23 November is only the exclusive end date. This gave 228 store-nights per city (4 stores × 57 nights). My SQL validation showed 4 stores × 56 nights, which is 224 store-nights and ₹515,200 per city. The corrected total is 896 store-nights and ₹2,060,800, which avoids a ₹36,800 overstatement.

## Margin

The original SQL dashboard view's `variable_contribution` already deducts 22% of refunded GMV, so I do not deduct the refund effect again when using that field. Variable contribution excludes fixed store costs. The final dashboard's ₹86.32 per order is the base fully loaded contribution across all 16 weeks, including allocated night store costs but before the refund-margin adjustment. The refund-adjusted fully loaded margin is ₹83.98 per order, shown separately as a sensitivity.

## Data checks

Raw rows: 340,249. After removing duplicates: 336,547. After removing test orders: 335,647. Delivered orders: 316,981. There were 3,702 excess duplicate rows (7,404 rows involved) and 102,224 raw UTC rows. I also checked refund linkage to the original orders, experiment group sizes and delivery-fee adherence. The AI's independent results for Q6, Q7 and Q9 matched my SQL outputs. Independent CSV checks do not substitute for execution of the revised scripts against my SQL Server.

## Interpretation

Orders per assigned user include users who did not order. Buyer-only AOV tests and customer-cluster ratio tests measure different things, and neither shows a statistically detectable change in AOV. The fading early effect does not prove a lasting habit. Shared store costs are an accounting allocation, not extra costs caused by the experiment.

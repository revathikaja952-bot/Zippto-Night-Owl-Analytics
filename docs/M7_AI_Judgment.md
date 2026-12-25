# M7 — AI use, validation and judgment

AI assisted with SQL query design (timestamps, duplicate IDs, refunds), statistical test selection, DAX troubleshooting and documentation. The project uses the user's SQL Server and Power BI workflow. AI also independently checked the supplied CSVs. The revised local SQL/Python scripts should be re-executed before submission; an independent audit is not a local database test.

**Specific AI-assisted mistake:** an earlier suggested post-launch store-night calendar included 23 November 2026. The delivered study ends on 22 November; 23 November is the exclusive end date. The incorrect result was 228 store-nights per city (4 stores × 57 nights). The project-owner SQL validation subsequently returned four stores × 56 nights and ₹515,200 per city, confirming 224 store-nights/city. Corrected total: 896 store-nights and ₹2,060,800, avoiding ₹36,800 overstatement.

The original dashboard's variable contribution (already refund-adjusted) also differs from fully loaded contribution. Compare the actual dashboard margin ₹86.32 with the base contribution calculation after fixed store costs. Keep refund-adjusted margin as separate sensitivity, not another deduction from an already adjusted measure.

Other checks: raw 340,249 → deduplicated 336,547 → 335,647 non-test → 316,981 delivered; 3,702 excess duplicates versus 7,404 rows involved; 102,224 raw UTC rows; original-order refund linkage; assignment sample sizes and delivery-fee adherence. Independently computed Q6/Q7/Q9 matched the user's supplied SQL outputs.

**Interpretation:** orders per *assigned* user include users who did not order. Buyer-only AOV tests and customer-cluster ratio tests have different meanings; neither shows a statistically detectable AOV change. The observed novelty decay is not proof of a lasting habit. Shared store costs are accounting allocated costs, not causal incremental experiment costs.

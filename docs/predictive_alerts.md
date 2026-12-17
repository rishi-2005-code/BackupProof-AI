# Step 54 — predictive planning alerts

Uses the same real forecast inputs and illustrative capacity model as the live monitor. No additional external fetch or paid AWS resource. Supported in Lucknow, Delhi, Shimla and Mumbai, in local and Vercel editions.

Threshold policy v1: critical <50% modeled baseline coverage; high <70%; watch <90%; otherwise no modeled breach only with complete data. These thresholds are uncalibrated planning choices. Consecutive future/active operating hours of equal severity are grouped, with minimum baseline and optimized coverage, lead time and input threshold flags. Expired hours are excluded. Critical or high within six hours triggers an urgent review recommendation; high or watch within twelve hours triggers prioritized review. No external notifications, clinical triage or dispatch. Stale/missing/expired data cannot yield an all-clear. Missing inputs with an identified breach are explicitly labeled incomplete; the model can understate risk.

Stable window IDs support transition deduplication. Browser-local storage retains up to 100 transitions across reloads, isolated by city, with local acknowledgment and JSON export. This is not centralized or durable server-side incident storage; different devices do not share records. Clearing browser data deletes history. Vercel remains request-driven and does not send background alerts when nobody visits; local host worker remains unchanged. No SMS/email, paid SNS, database or cron service is enabled.

Tests use fixtures for threshold boundaries, grouping, lead time, deduplication, stale/incomplete behavior and four-city API access. Live production validation is required separately.

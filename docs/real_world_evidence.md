# Hospital evidence and pilot protocol

## Published external evidence (not BackupProof performance)

- CAG Report 8 of 2024, Uttar Pradesh, table 3.1: 104 reporting district hospitals in March 2017 and 106 in March 2022. OPD: 104 and 106; emergency: 101 and 104; operating theatre: 100 and 103; imaging: 86 and 89; pathology: 102 and 105. Calculate each proportion with its own denominator. The populations differ, so this is not a paired comparison or a time series of daily outages. Section 3.2.1.5 reports historical registration workload in Balrampur Hospital, Lucknow, 1,452 patients/day/counter vs 587 for seven sampled district male hospitals. Workload is not capacity or demand for a specific outpatient service. Source: https://cag.gov.in/en/audit-report/details/120811
- NHS England HES 2024–25 outpatient activity summary: hospital cancellations 8.7% (2019–20), 9.9% (2023–24), 9.2% (2024–25). These are observed external operational statistics; no causal attribution to BackupProof or assumption that the rates transfer to India. Source: https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity/2024-25/summary-reports

## Replace assumptions with locally verified evidence

Ask the authorized operations reviewer for non-identifying aggregate capacity by service and provider, actual available slots, hours of operation, requested and completed appointments, outage duration and affected resources, backup contractual limits, actual procurement cost and implementation lead time. Ask for range, units, period and provenance for each estimate. Do not infer these from attendance or facility availability. Download the blank input calibration register in the Real-world pilot evidence tab, record verified vs estimated vs unknown inputs, then use only authorized values in the editable plan. No automatic substitution of external national averages.

## Independent review and pilot

1. Invite a real operations administrator through an institutional channel. Obtain consent and check professional role via the official reply or institutional confirmation, without publicly sharing their identity or reply unless authorized.
2. Ask for critique of assumptions, usability and operational feasibility. Record actual role, date, feedback, changes made and permission to quote. A self-reported form is not independent verification by itself.
3. With institutional approval, evaluate a non-clinical planning change prospectively. Predeclare baseline and follow-up periods (at least 7 days each, ideally several weeks), inclusion criteria, completion fraction and disruption minutes. Keep patient-facing decisions under qualified staff control. Use matched weekdays and similar demand/disruption conditions where feasible; record changes in staffing and other interventions; consider a comparison facility and interrupted time series for stronger inference.
4. Download the blank pilot CSV from the dashboard. Only daily aggregate counts: day,phase,requested,completed,disruption_minutes. No names or private clinical records. Browser-local analysis calculates volume-weighted completion fraction and mean daily disruption minutes; reports association only, not causality.
5. For prediction validation separately use Historical outcome validation with predictions fixed before held-out data inspection. Report errors, missingness and comparator performance even if unfavorable.

No completed pilot, independently verified reviewer response, or actual causal improvement is claimed. Synthetic CI fixtures test arithmetic and do not constitute real outcomes.

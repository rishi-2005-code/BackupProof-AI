# Third-party attribution and source/terms register

Audited application release: `7f0e383650fa1051b144122064c50dc35a63d244`; 19 December 2026. This register is not a legal clearance certificate or a license for Himweft. Preserve upstream copyright, LICENSE and NOTICE files when distributing libraries or bundled code. The [dependency inventory](dependency_inventory.csv) records every pinned Python requirement and every npm lock entry. npm licenses are lockfile metadata; selected Python labels are upstream project licenses, not exact wheel audits.

## Software and services

| Credit | Function | License / reference |
|---|---|---|
| AWS Strands Agents SDK contributors | Specialist tool execution, optional local agents | Apache-2.0, [LICENSE](https://github.com/strands-agents/harness-sdk/blob/main/strands-py/LICENSE); retain NOTICE |
| AWS SAM CLI | Local serverless adapter | Apache-2.0, https://github.com/aws/aws-sam-cli/blob/develop/LICENSE |
| AWS DynamoDB Local; boto3/botocore | Local storage and SDK | [AWS local terms](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/DynamoDBLocal.html), SDKs Apache-2.0, https://github.com/boto/boto3 |
| Google OR-Tools | CP-SAT | Apache-2.0, https://github.com/google/or-tools/blob/stable/LICENSE |
| NetworkX, NumPy, pandas | Graphs, numerical computing, datasets | BSD-3-Clause project licenses; https://github.com/networkx/networkx, https://github.com/numpy/numpy, https://github.com/pandas-dev/pandas |
| FastAPI, Pydantic; Starlette, HTTPX, Uvicorn | API and validation | MIT; BSD-3-Clause respectively; upstream project licenses in dependency inventory |
| pypdf, ReportLab | PDF ingestion/export | BSD-style project terms; https://github.com/py-pdf/pypdf and https://pypi.org/project/reportlab/ |
| React, React DOM, Vite, Tailwind, React Flow, Axios, Recharts | UI | MIT lock declarations |
| Lucide React; TypeScript | Icons; type checking | ISC and Apache-2.0 lock declarations |
| pytest, Playwright | Tests | MIT, Apache-2.0; browser binaries have separate notices |
| Ollama / Ollama Python | Optional runtime | MIT, https://github.com/ollama/ollama/blob/main/LICENSE, https://github.com/ollama/ollama-python |
| Qwen Team Qwen3-4B | Optional local model | Apache-2.0 upstream https://huggingface.co/Qwen/Qwen3-4B/blob/main/LICENSE; verify actual quantized tag if redistributed |
| GitHub Actions and Vercel | CI and public hosting | Provider terms; no paid service activated |
| Demo media and system fonts | Project browser captures, diagrams, synthesized voice | Credit project contributors and ChatGPT assistance; system fonts rendered rather than redistributed. Confirm exact voice software and any additional media rights. |

## Data sources

| Source | Role and reuse conditions |
|---|---|
| Surat Municipal Corporation / SMIMER | [Overall](https://www.suratmunicipal.gov.in/smimer/Hospital/SHOverallStatistics), [OPD](https://www.suratmunicipal.gov.in/smimer/Hospital/SHOPDStatistics), [IPD](https://www.suratmunicipal.gov.in/smimer/Hospital/SHIPDStatistics), [layout](https://www.suratmunicipal.gov.in/smimer/Hospital/HospitalLayout). 66 overall outpatient months / 65 chest months, 18 inpatient months, overlapping original cohorts; transformed/transcribed aggregate data. [SMC copyright statement](https://www.suratmunicipal.gov.in/home/copyrightstatement) allows accurate, attributed reproduction excluding misleading use and third-party content. SMIMER-specific policy located but full text not retrieved. |
| Delhi DDU Hospital | [2024 bulletin](https://dduh.delhi.gov.in/sites/default/files/dduh/generic_multiple_files/annual_bulletin_2024_pdf_4_compressed_1.pdf#page=10), 12 chest clinic months/17,802 visits. [Copyright policy](https://dduh.delhi.gov.in/en/dduh/copyright-policy) located; full text not accessible. Attribute aggregate facts; verify source-specific terms before copying documents. |
| Career Institute Lucknow | [Clinical material](https://www.careermedical.in/detail-clinical-material.aspx), six daily-average observations. Explicit reuse license not verified; use attributed factual aggregates, not copied reports. |
| Lok Nayak and Sanjay Gandhi hospitals | [2025 report](https://lnjp.delhi.gov.in/lnjp/annual-report-opd-jan-2025-dec-2025), [hospital statistics](https://sgmh.delhi.gov.in/sgmh/hospital-statistics). Lok Nayak 217,349 casualty visits across 12 months; Sanjay Gandhi annual contextual figures. [Delhi government policy](https://delhi.gov.in/page/copyright-policy) allows accurately attributed reproduction of its own material; source-specific terms not confirmed. |
| CDC/NHSN FluSight | [Observed targets](https://github.com/cdcepi/FluSight-forecast-hub/tree/main/target-data), 288 US weekly rows. [MIT repository license](https://github.com/cdcepi/FluSight-forecast-hub/blob/main/LICENSE) covers software/docs; [CDC materials policy](https://www.cdc.gov/other/agencymaterials.html) explains public domain and exceptions. Credit CDC/NHSN, no endorsement. Verify dataset-specific terms; do not assume all contributed files MIT. |
| HHS HealthData.gov | [Inpatient capacity](https://healthdata.gov/Hospital/COVID-19-Reported-Patient-Impact-and-Hospital-Capa/sgxm-t72h) optional US occupancy benchmark, verify dataset-specific terms before redistribution. |
| Open-Meteo, ECMWF, Copernicus ERA5/C3S and CAMS | Forecasts, reanalysis, model visibility/air quality; derived severity and monthly summaries. [Data license](https://open-meteo.com/en/licence) CC BY 4.0; [API terms](https://open-meteo.com/en/terms) free noncommercial use/rate limits. Credit upstream providers, mark transformations; no CPCB measurement claim. |
| IMD, PIB/CAQM | [IMD Lucknow observations](https://internal.imd.gov.in/press_release/20240114_pr_2751.pdf#page=3), [Delhi release](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2074114&lang=2&reg=48). [PIB terms](https://www.pib.gov.in/ContentPage.aspx?lang=2&menuid=19&reg=48); credit limited observed facts, source-specific IMD rights not verified. |
| MoHFW/NHM IPHS and CAG UP | [IPHS 2022](https://nhm.gov.in/images/pdf/guidelines/iphs/iphs-revised-guidlines-2022/01-SDH_DH_IPHS_Guidelines-2022.pdf#page=80), [CAG report](https://cag.gov.in/en/audit-report/details/120811), [UP CAG copyright policy](https://cag.gov.in/en/pages/single/6105). Reference norms and audit facts, not compliance certification. |
| NHS England | [HES outpatient statistics](https://digital.nhs.uk/data-and-information/publications/statistical/hospital-outpatient-activity/2024-25/summary-reports), external proportions only. Credit NHS England; verify publication-specific terms. |
| OpenStreetMap contributors / FOSSGIS OSRM | Route and map data, ODbL https://www.openstreetmap.org/copyright; tiles https://operations.osmfoundation.org/policies/tiles/; service https://routing.openstreetmap.de/about.html. Keep visible credit, obey separate usage policies. |
| District and institutional directories | Approximate public facility references, https://lucknow.nic.in/public-utility-category/hospitals/ and https://lucknow.nic.in/health/; per-record sources in geography engine. No real referral agreements or verified capacities. |

Additional source details are in [historical datasets](historical_datasets.md), [winter impact](winter_impact.md), [north India OPD](north_india_opd.md), [additional validation](additional_temporal_validation.md) and [hospital operations](hospital_operations.md). Bundled fictional sample plan, assumed scenarios and test fixtures are not hospital observations. Check original authorship of sample PDF/template and media. Review exact dependency notices, unresolved publisher terms and copied snippets before redistribution; link to sources rather than copy restricted documents. The repository has no detected project license; do not apply one without rights-holder authorization. No source endorses Himweft.

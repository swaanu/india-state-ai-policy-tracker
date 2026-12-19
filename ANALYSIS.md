# State AI actions in 2025

Of 43 reviewed articles, 40 cover **22 distinct actions in 7 states**. The [source log](data/reports.csv) records the reasons for 3 exclusions.

## Pipeline funnel by state

| State | RSS leads | Dedup clusters | Reviewed | Excluded | Included (RSS-linked) | Actions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Assam | 48 | 44 | 4 | 0 | 4 (1) | 2 |
| Bihar | 49 | 48 | 6 | 0 | 6 (0) | 3 |
| Madhya Pradesh | 50 | 46 | 3 | 0 | 3 (0) | 2 |
| Maharashtra | 51 | 37 | 10 | 0 | 10 (5) | 5 |
| Odisha | 45 | 37 | 9 | 2 | 7 (3) | 4 |
| Tamil Nadu | 54 | 49 | 8 | 1 | 7 (3) | 4 |
| Uttar Pradesh | 54 | 49 | 3 | 0 | 3 (0) | 2 |
| **Total** | **351** | **310** | **43** | **3** | **40 (12)** | **22** |

Automated blocking (`dedup.py`) collapsed **41** duplicate RSS headlines and achieved **P=1.000, R=0.947** (`TP=18, FP=0, FN=1`) on reviewed pairs.

## Coverage by state

| State | Included reports | Actions | Actions with one report |
| --- | ---: | ---: | ---: |
| Assam | 4 | 2 | 0 |
| Bihar | 6 | 3 | 0 |
| Madhya Pradesh | 3 | 2 | 1 |
| Maharashtra | 10 | 5 | 1 |
| Odisha | 7 | 4 | 1 |
| Tamil Nadu | 7 | 4 | 1 |
| Uttar Pradesh | 3 | 2 | 1 |
| **Total** | **40** | **22** | **5** |

Reports count distinct publisher URLs. Two outlets may carry the same wire story. Search effort and language coverage vary by state, so the totals cannot rank states.

## Actions by category and stage

| Category | Announced | Approved | Initiated | Pilot | Operational | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Oversight | 0 | 2 | 1 | 0 | 0 | 3 |
| Policy | 0 | 3 | 0 | 0 | 0 | 3 |
| Budget | 0 | 0 | 0 | 0 | 0 | 0 |
| MoU | 0 | 0 | 3 | 0 | 0 | 3 |
| Infrastructure | 2 | 0 | 2 | 0 | 0 | 4 |
| Deployment | 1 | 0 | 2 | 2 | 4 | 9 |
| Total | 3 | 5 | 8 | 2 | 4 | 22 |

Each action has one primary category and the highest stage its sources support. An approved policy can include funding. Only a separate funding decision counts as Budget.

## Actions with a single source

These entries are priorities for follow-up. Each link opens the report used for the action.

- Tamil Nadu (2025-12-23) — [Tamil Nadu launches TiNAI to map changes in land use](https://www.newindianexpress.com/states/tamil-nadu/2025/Dec/23/tamil-nadu-launches-new-csr-andai-led-land-use-data-platforms)
- Uttar Pradesh (2025-05-21) — [Uttar Pradesh begins AI Pragya training for officials](https://timesofindia.indiatimes.com/city/lucknow/up-govt-kicks-off-ai-pragya-training-for-joint-secys/articleshow/121300415.cms)
- Madhya Pradesh (2025-04-29) — [Madhya Pradesh tests forest alerts in five divisions](https://www.business-standard.com/india-news/mp-first-state-to-launch-ai-based-real-time-forest-alert-system-officials-125042900640_1.html)
- Odisha (2025-04-21) — [Odisha starts training civil servants to use AI](https://wadhwanifoundation.org/press/workshop-held-on-ai-emerging-tech/)
- Maharashtra (2025-01-15) — [Maharashtra reconsiders AI age checks at Mumbai bars and liquor shops](https://indianexpress.com/article/cities/mumbai/maharashtra-to-put-installation-of-ai-cameras-at-liquor-shops-and-bars-on-hold-9779908/)

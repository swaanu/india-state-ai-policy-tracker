# India State AI Policy Tracker (2025)

**Author**  Swaraj

The tracker groups **40 reports into 22 distinct actions across seven Indian states**. Each row describes one step a state agency took or proposed during 2025. Five actions have only one source. The [analysis](ANALYSIS.md) lists them for follow-up.

- [Action dataset](web/state_ai.csv) with dates, stages and direct publisher links
- [Source log](data/reports.csv) with all 43 reviewed articles and reasons for the three exclusions
- [Coding decisions](data/events.csv) with evidence and notes for each action
- [Editing and hosting guide](START_HERE.txt)

## Run the project

Open `web/index.html` locally to inspect the saved tracker. To rebuild from the saved inputs, use Python 3.10 or later from the project root. The build and tests use the standard library and work offline.

```bash
python pipeline.py
python -m unittest -v
```

The expected build result is `43 checked, 3 excluded, 40 reports, 22 actions`, alongside RSS candidate clustering (`351 leads -> 310 clusters`, `41` collapsed, `92` audited pairs) and reviewed benchmark output (`P=1.0 R=0.9474`, `TP=18 FP=0 FN=1`). The 24 tests cover aliases across Indian states and UTs, New Delhi disambiguation, date precision, AMP URL cleanup, conflicting records, exclusions, evidence rules, grouping, feed parsing, state-targeted RSS collection, funnel summaries, hybrid deduplication and agreement between the reviewed inputs and the published outputs.

| File | Role |
| --- | --- |
| `collect.py` | Optional Google News India RSS collection (supports optional state arguments, e.g. `python collect.py Bihar`) |
| `data/rss.csv` | Saved candidate links, headlines, outlets and feed dates |
| `data/review.csv` | Publisher URLs, dates and inclusion decisions |
| `data/events.csv` | One row per milestone, with candidate categories and evidence codes |
| `pipeline.py` | Normalises articles, checks links and groups reports by action |
| `dedup.py` | State/date blocking, hybrid TF-IDF + character 4-gram similarity and Union-Find clustering |
| `classification.py` | Selects one category and the highest supported stage |
| `analysis.py` | Generates per-state pipeline funnel, coverage by state, category × stage matrix and single-source entries |
| `test_pipeline.py` | Offline checks across normalisation, collection, funnel summary, deduplication and Bihar cases |
| `data/reports.csv`, `data/dedup_audit.csv`, `ANALYSIS.md` | Generated source log, RSS similarity audit pairs and funnel/summary tables |
| `web/state_ai.csv`, `web/data.js` | Generated action export and site data (including funnel metrics) |
| `web/index.html`, `web/app.js`, `web/style.css` | Static dashboard with funnel KPI cards, clickable `Category × Stage` matrix and filtered CSV export |

## Why these states

Maharashtra, Odisha and Tamil Nadu received the most search time. They offered contrasting examples in agriculture, departmental oversight, schools and health care. Assam, Madhya Pradesh and Uttar Pradesh broadened the sample to the Northeast, Central and North regions. Bihar adds a second eastern state and a closer look at how Hindi reporting describes the difference between a product launch and a proposed feature.

| Region | State | Included reports | Actions | Search approach |
| --- | --- | ---: | ---: | --- |
| West | Maharashtra | 10 | 5 | First pass |
| East | Odisha | 7 | 4 | First pass |
| South | Tamil Nadu | 7 | 4 | First pass |
| Northeast | Assam | 4 | 2 | Second pass |
| Central | Madhya Pradesh | 3 | 2 | Second pass |
| North | Uttar Pradesh | 3 | 2 | Second pass |
| East | Bihar | 6 | 3 | Targeted Hindi and English searches |
| **Total** | **7 states** | **40** | **22** | |

The sample covers six regions. Unequal search time, two eastern states and greater visibility for English-language reporting make it unsuitable for ranking states or estimating national activity.

## Sources and collection

Google News RSS provides dated leads without an API key. The saved feed contains 351 distinct URLs across all seven states (302 from the original six states plus 49 fetched for Bihar via `python collect.py Bihar`). The optional command `python collect.py` searches all seven states by default or a subset passed as arguments. It appends unseen URLs and converts feed timestamps to Indian Standard Time. The search combines the state name, AI or artificial intelligence, and government, cabinet or budget terms within the 2025 window.

Targeted searches supplied official notices, specialist reporting, partner announcements and regional-language coverage. Of the 43 reviewed articles, 13 link to saved RSS IDs and 30 came from direct searches. The 40 included reports split into 12 RSS-linked and 28 direct, including all six Bihar articles. The 351 leads are a candidate pool. Only the articles in the review log received an inclusion decision.

The collector reads feed metadata. Article selection, interpretation, grouping and evidence coding are editorial steps recorded in the input CSVs. The build never infers approval from a headline. New feed hits cannot enter the output until a review row links them to an event.

## Inclusion and deduplication

Include a dated report that identifies a state authority, a specific AI application or decision, and a concrete step such as a proposal, order, agreement, trial or service. A general speech about AI falls outside the scope.

Three reports remain visible in the source log with exclusion reasons. Tamil Nadu’s ₹5 crore language technology line lacked a separate AI amount. Coverage of Odisha’s Ama Sathi chatbot did not establish AI use. An Odisha conference preview contained no new government decision.

1. **Normalise the publisher link.** Require a direct HTTPS link. Reject Google News redirects, strip leading `/amp/story/` prefixes, strip fragments and remove `utm_*`/`fbclid` parameters. Identical rows collapse. Conflicting decisions for the same URL stop the build.
2. **Match state, initiative and milestone.** Give reports of the same action the same `event_id`. Odisha’s cabinet approval on 28–29 May appears once. Its December portal launch has a separate ID. A report covering two steps can list two IDs separated by a vertical bar. Counts of reports use unique URLs.
3. **Cluster candidate duplicates (`dedup.py`).** Candidate feeds are blocked by canonical state and a ±5-day window, then scored using TF-IDF cosine similarity over stopword-filtered words and character 4-grams (plus URL path tokens on reviewed publisher links). Connected components at ≥0.32 collapse 351 RSS leads into 310 clusters (58 auto-merged and 34 borderline pairs in the 0.18–0.32 band exported to `data/dedup_audit.csv`), while evaluation against the 40 reviewed reports at 0.12 gives `P=1.000` (`18 TP, 0 FP`) and `R=0.9474` (`18/19`, missing one pair with zero headline/slug lexical overlap), keeping editorial `event_id` sign-off in the loop rather than blind auto-merging.
4. **Resolve the state and date.** `ALL_STATES` normalises Indian states and UTs (such as `UP`/`U.P.` → `Uttar Pradesh`, `BR`/`बिहार` → `Bihar`), while `New Delhi` datelines require a Delhi state actor (`Delhi government`, `GNCTD`, `NCT of Delhi`) so central-government stories do not leak into state counts. `parse_date()` classifies explicit `exact`, `month`, `fiscal_year` (`FY2025-26`) and `missing` precision; `report_date()` stops the build unless an exact 2025 calendar date is present. The earliest included publisher date sets the action date, with outlet name breaking ties.
5. **Keep the evidence trail.** The source log preserves the RSS date separately. For the Tamil Nadu hospital panel, ET Enterprise AI shows 16 September while its feed shows 17 September. DT Next reported the panel on 15 September, which sets the row date.

## Category and stage

Each action takes the first applicable category in this order. Candidate labels remain in the coding file.

| Priority | Category | What qualifies | Example |
| ---: | --- | --- | --- |
| 1 | Oversight | Rule, restriction or review body | Odisha’s purchase and confidentiality directive |
| 2 | Policy | State policy, strategy or mission | Bihar cabinet approval of the AI Mission |
| 3 | Budget | Separate AI allocation, sanction or release | None in this sample |
| 4 | MoU | Signed cooperation agreement | Bihar’s BHASHINI agreement for land records |
| 5 | Infrastructure | Facility, lab or shared platform | Assam’s proposed deepfake lab |
| 6 | Deployment | Service, field trial or training | Madhya Pradesh forest alerts |

Maharashtra’s agriculture policy includes a ₹500 crore outlay. The cabinet made one policy decision. A distinct release of funds would warrant a new record. An MoU to build a centre counts once under MoU until another report establishes a separate milestone.

| Stage | Evidence codes | Minimum evidence |
| --- | --- | --- |
| 1. Announced | `proposal` | Specific stated intention |
| 2. Approved | `approval`, `order` | Formal decision or directive |
| 3. Initiated | `funds_released`, `signed`, `formed`, `started` | Documented first step |
| 4. Pilot | `pilot` | Bounded trial |
| 5. Operational | `available`, `in_use` | Confirmed access to the AI feature or actual use |

The highest supported code sets the stage. Stage numbers indicate order only. A reported pause, formal pause or cancellation stays in a separate status field. Mumbai’s camera directive remains Approved with “Pause reported” because the report did not establish a written cancellation.

### Bihar decisions

| Earliest report | Action | Coding | Reason |
| --- | --- | --- | --- |
| 4 July | [BHASHINI land records](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2142209&lang=2&reg=48) | MoU, Initiated | The department signed an agreement to convert Kaithi script into Devanagari. Public access remained unconfirmed. |
| 29 September | [Krishi Radio](https://www.kisantak.in/knowledge/story/ai-radio-provide-farmers-complete-information-related-to-farming-agriculture-minister-launches-app-1284232-2025-09-29) | Deployment, Announced | Readers could download the app. Both reports described AI answers to farmers’ questions in the future tense. |
| 25 November | [Bihar AI Mission](https://www.jagran.com/bihar/patna-city-bihar-ai-hub-state-to-establish-artificial-intelligence-mission-40051528.html) | Policy, Approved | The cabinet approved the mission. Proposed centres remain part of the plan. |

## How to read the output

The page displays four pipeline-funnel KPI cards, a clickable `Category × Stage` matrix, and state report-vs-action bars alongside individual entries. Filter by state, category, stage or matrix cell, expand an entry to inspect its evidence note and publisher links, and export either the full `state_ai.csv` or the filtered slice (`state_ai_filtered.csv`).

| CSV fields | Meaning |
| --- | --- |
| `state`, `title`, `summary` | Canonical state name, action title and one-line description |
| `date`, `source`, `source_url` | Earliest included publication date in YYYY-MM-DD format, outlet and direct link |
| `category` | Primary action type after applying precedence |
| `stage_id`, `stage` | Ordinal number and evidence-based label |
| `status` | Blank, Pause reported, Paused or Cancelled |
| `report_count`, `event_id` | Number of linked reports and stable key for joining the source log |

## Known gaps

- Five included reports have Hindi or Marathi headlines. The English RSS search misses local-language and unindexed material, especially gazettes and scanned notices. Fund releases and later implementation can go unreported.
- Multiple URLs may repeat a single wire story. The five single-source actions merit follow-up, and a second URL alone cannot prove independent corroboration.
- Dates mark the earliest report in this sample. The actual decision may have occurred earlier. A stage describes what the included reporting established at the time. It says nothing about impact or continued use.
- Live feeds, article access and links can change. The offline build reproduces the saved coding decisions. It does not retrieve full text or check link availability. No mock articles are used.

# India State AI Policy Tracker (2025)

**Author:** Swaraj  
**Context:** Work test submission for **Special Projects Fellow (Data Analysis & Engineering)** at **Secure AI Futures Lab (SAFL)**

I built this tracker to collect, verify, and normalize news on AI-related policy activity across Indian states in 2025 — from cabinet approvals and oversight directives to institutional MoUs, infrastructure proposals, and public-sector deployments — and present it in a static webpage backed by a reproducible Python pipeline.

**Current sample:** **34 included reports** (from **37** reviewed) grouped into **19 distinct state actions** across **6 Indian states**.

- [Download processed actions (`web/state_ai.csv`)](web/state_ai.csv)
- [Inspect normalized source log (`data/reports.csv`)](data/reports.csv)
- [Quick editing & deploy notes (`START_HERE.txt`)](START_HERE.txt)

## Quick start

### View the dashboard locally
Open `web/index.html` in any browser. You can filter by state, category, and stage, search by topic or news outlet, sort newest/oldest first, expand any action to inspect its underlying source URLs and classification note, and download the full `web/state_ai.csv` file.

### Rebuild and run checks
Everything runs on the **Python 3.10+ standard library** — no external packages or API keys are needed to rebuild from the checked-in inputs:

```bash
python pipeline.py
python -m unittest -v
```

- `python pipeline.py` validates `data/rss.csv`, `data/review.csv`, and `data/events.csv`, applies state/date/URL normalization, resolves categories and progression stages, and regenerates `data/reports.csv`, `web/state_ai.csv`, and `web/data.js`.
- `python -m unittest -v` runs the 13 automated tests in `test_pipeline.py` (state aliases, strict date validation, duplicate/conflicting URL checks, multi-event mapping, category precedence, evidence-stage rules, and RSS parsing).

### Optional: Collect fresh RSS leads
```bash
python collect.py
```
Fetches Google News India RSS (`hl=en-IN`, `gl=IN`) results for 2025 state + AI governance queries and appends unseen links to `data/rss.csv` with sequential `R###` IDs. Unreviewed RSS hits never enter the dashboard automatically; each article must first be checked in `data/review.csv` and linked to an entry in `data/events.csv`.

### Deployment
`netlify.toml` runs `python pipeline.py` and publishes `web/`. Production builds rely strictly on checked-in snapshots rather than making live feed calls during deploy.

## Repository layout

| File / Folder | Purpose |
| --- | --- |
| `collect.py` | Pulls Google News India RSS leads per state (IST dates) and appends unseen URLs to `data/rss.csv` |
| `pipeline.py` | Normalizes states, dates, and URLs; validates review records; groups by `event_id`; writes CSV and JS exports |
| `classification.py` | Enforces the 6-category priority order, 5-stage evidence mapping, and interruption `status` checks |
| `test_pipeline.py` | 13 unit tests covering normalization, deduplication, classification rules, and sample sanity checks |
| `data/rss.csv` | Saved RSS lead pool (**302** unique links collected across two passes) |
| `data/review.csv` | Reviewed article log (**37** checked articles with `event_id` mappings or explicit `exclude_reason`s) |
| `data/events.csv` | **19** canonical state actions with candidate categories, evidence codes, status flags, summaries, and notes |
| `data/reports.csv` | Generated normalized source log (including excluded items and RSS vs. publisher date records) |
| `web/` | Static dashboard (`index.html`, `style.css`, `app.js`), generated `data.js`, and `state_ai.csv` export |

## State sampling & coverage

Instead of scraping noisy, uneven coverage across all 28 states, I chose a **purposive regional sample** with **one state per region** so every record could be read, dated, and verified against primary publisher pages:

| Region | State | Included Reports | Actions | Collection Pass |
| --- | --- | ---: | ---: | --- |
| West | Maharashtra | 10 | 5 | Pass 1 (initial deep pass) |
| East | Odisha | 7 | 4 | Pass 1 (initial deep pass) |
| South | Tamil Nadu | 7 | 4 | Pass 1 (initial deep pass) |
| Northeast | Assam | 4 | 2 | Pass 2 (regional expansion) |
| Central | Madhya Pradesh | 3 | 2 | Pass 2 (regional expansion) |
| North | Uttar Pradesh | 3 | 2 | Pass 2 (regional expansion) |
| **Total** | **6 states** | **34** | **19** | |

Maharashtra, Odisha, and Tamil Nadu received more search time in the first pass than Assam, Madhya Pradesh, and Uttar Pradesh in the second. Because of that — and because English-language press coverage varies by state — these numbers show what was captured in this sample, **not** a ranking of state AI policy activity.

## Editorial boundaries, taxonomy & stage rules

State tech headlines often treat AI announcements loosely. I separated inclusion decisions from classification rules so every call in the dataset is explicit and auditable.

### 1. Where I drew the inclusion line
An item is included only if reporting establishes a concrete state-government action (cabinet policy or mission decision, procurement/oversight rule, budget allocation, signed MoU, infrastructure proposal/launch, or public-sector deployment/training).

Three reviewed articles stay in `data/reports.csv` with explicit exclusion reasons so borderline decisions remain visible:
- **Tamil Nadu budget language-tech line (South First, 14 Mar 2025):** Mentions ₹5 crore for language technology without specifying how much, if any, goes to AI.
- **Odisha *Ama Sathi* WhatsApp chatbot (The New Indian Express, 26 Sep 2025):** Describes a 120-service WhatsApp bot without stating whether it uses AI.
- **Odisha regional AI conference preview (PIB, 17 Dec 2025, `R052`):** Previews an upcoming conference with no new state AI decision.

### 2. Category priority (`classification.py`)
A single announcement often spans multiple categories (e.g., an agricultural AI policy that also cites an outlay, or an MoU proposing future centres). Rather than forcing an arbitrary single tag in raw input or double-counting actions, `data/events.csv` lists all applicable `|`-separated categories and `classification.py` picks one winner in fixed priority order:

| Priority | Category | Qualifying action | Example in dataset |
| ---: | --- | --- | --- |
| 1 | `Oversight` | Binding rule, restriction, or review committee | Odisha restricting confidential data in external AI tools (`odisha-tools`); TN hospital AI review panel (`health-panel`) |
| 2 | `Policy` | Cabinet policy, strategy, or mission decision | Maharashtra MahaAgri-AI 2025–29 (its ₹500 cr outlay stays under `Policy` rather than splitting into `Budget`) |
| 3 | `Budget` | Standalone funding allocation, sanction, or release | *(0 standalone rows in current sample)* |
| 4 | `MoU` | Cooperation agreement with industry/academic partners | Maharashtra–Microsoft 3-centre agreement (`microsoft-mou`); Assam–Google MoU (`assam-google`) |
| 5 | `Infrastructure` | Physical facility, lab, or shared data platform | Coimbatore AI facility proposal (`coimbatore-plan`); TN TiNAI land-use platform (`tinai`) |
| 6 | `Deployment` | Concrete public service, trial, or civil-servant training | Nagpur MahaCrimeOS (`crimeos-announcement`); MP forest alert pilot (`forest-pilot`) |

### 3. Evidence-based stages (not headline claims)
Headlines routinely say "launched" when an initiative has only been proposed or signed on paper. `classification.py` assigns `stage` strictly from verified `evidence` codes in `data/events.csv`:

| Stage ID | Stage | Accepted `evidence` codes | How it works in practice |
| ---: | --- | --- | --- |
| 1 | `Announced` | `proposal` | Budget speech mention or intent without formal cabinet approval |
| 2 | `Approved` | `approval`, `order` | Cabinet sign-off or departmental directive |
| 3 | `Initiated` | `funds_released`, `signed`, `formed`, `started` | Signed MoU, committee formed, portal launch, or first training session |
| 4 | `Pilot` | `pilot` | Bounded field trial (e.g., MP forest alerts in 5 divisions; TN SPARK school trial) |
| 5 | `Operational` | `available`, `in_use` | Confirmed public access (`MahaVistaar`, `Safe Clicks`) or active operational use (23 police stations using `MahaCrimeOS`, not the 1,100-station target) |

Interruptions sit in a separate `status` field (`Pause reported`, `Paused`, or `Cancelled`) rather than erasing the last supported stage. For instance, Maharashtra's directive for AI cameras at Mumbai bars and liquor shops (`mumbai-cameras`) remains `Approved` with `status = Pause reported`, because officials put installation on hold without issuing a written cancellation order.

## Pipeline engineering: sourcing, deduplication & normalization

### Sourcing mix
- **Google News India RSS (`collect.py`):** Collected **302** unique candidate URLs (`data/rss.csv`) querying each state with AI and governance terms (`government`, `cabinet`, `budget`) for 2025.
- **Targeted searches:** Supplemented RSS where state reporting came from official portals, partner press releases (Microsoft Source Asia, Wadhwani Foundation), or regional-language outlets (Marathi *Agrowon*, Hindi *NDTV MP Chhattisgarh*).
- Of the **37** articles in `data/review.csv`, **13** link to saved `rss.csv` IDs and **24** came from direct searches (among the **34** included reports, **12** are RSS-linked and **22** are direct).

### Deduplication (`pipeline.py`)
- **URL canonicalization:** `article_url()` rejects `news.google.com` redirect links (requiring direct HTTPS publisher URLs), strips `utm_*` parameters, `fbclid`, and fragments, and fails the build if duplicate canonical URLs in `data/review.csv` carry conflicting decisions.
- **Event clustering (`event_id`):** Multiple reports on the same state, initiative, and milestone share one `event_id` in `data/events.csv`. Odisha's May cabinet approval appeared across two outlets a day apart and collapses into one action (`odisha-policy`), while its December AI Mission portal launch is tracked separately (`mission-portal`). One article can also support two distinct events via `|`, and the dashboard counts distinct article URLs in any filtered view.

### State & date normalization
- **State aliases:** `state_name()` normalizes punctuation and casing across `STATES` so variants like `UP`, `U.P.`, `Uttar-Pradesh` resolve to `Uttar Pradesh` (same for `TN`/`T.N.`, `Maha`/`MH`, `OD`/`Orissa`, `MP`, `AS`). Unknown states or conflicting states under one `event_id` halt the build.
- **Strict dates & timezone handling:** `report_date()` parses explicit calendar formats into ISO-8601 `YYYY-MM-DD` and raises an error on missing, invalid, or approximate dates like `"May 2025"`. Each action uses its earliest included publisher date (`(reported, source)` tie-break).
- **RSS vs. publisher dates:** `collect.py` converts RSS `pubDate` values to IST (`UTC+05:30`), while `data/review.csv` keeps the publisher's stated date. Both stay visible in `data/reports.csv` — for example, ET Enterprise AI (`R099`) shows `2025-09-16` on the article page versus `2025-09-17` in the RSS feed, while DT Next (`2025-09-15`) sets the earliest date for `health-panel`.

## Output schema (`web/state_ai.csv`) & presentation

I kept the dashboard zero-dependency (`index.html`, `style.css`, `app.js`, `data.js`) so any policy researcher can open an action row, verify its evidence note and original publisher links, compare report volume against distinct actions per state, and download the clean CSV (`web/state_ai.csv`, sorted newest first):

| Column | Description |
| --- | --- |
| `state` | Canonical Indian state name |
| `title` | Concise action title |
| `date` | Earliest verified included report date (`YYYY-MM-DD`) |
| `source` | Publisher name for that earliest report |
| `source_url` | Canonical HTTPS publisher URL |
| `summary` | One-line summary of the decision or deployment |
| `category` | Single winning category from the priority taxonomy |
| `stage_id` | Numeric order (`1`–`5`) for sorting/progress display only (not for averaging) |
| `stage` | Highest evidence-supported stage (`Announced` → `Operational`) |
| `status` | Optional interruption flag (`Pause reported`, `Paused`, `Cancelled`, or blank) |
| `report_count` | Number of included reports linked to this action |
| `event_id` | Stable slug connecting `events.csv`, `reports.csv`, and `web/data.js` |

## Assumptions, limitations & known holes

1. **Purposive 6-state scope:** Only six states and calendar year 2025 are covered, with deeper search effort on Maharashtra, Odisha, and Tamil Nadu than on Assam, Madhya Pradesh, and Uttar Pradesh. The dataset optimizes for clean verification rather than exhaustive national recall.
2. **English-RSS sampling bias:** `collect.py` queries English Google News RSS (`en-IN`). Only two regional-language pieces (one Marathi, one Hindi) were included manually. Actions covered solely in regional print or unindexed state portals/gazettes require regional-language queries and PDF/gazette scrapers.
3. **Human-in-the-loop review boundary:** `collect.py` automates RSS fetching and `pipeline.py` enforces normalization, deduplication checks, and deterministic classification, while relevance screening, `event_id` grouping, and evidence coding in `data/review.csv` and `data/events.csv` are explicit human review steps rather than automated LLM extraction.
4. **Syndication & follow-through lag:** URL canonicalization and `event_id` grouping catch known duplicates, but syndicated wire text republished under different domains/headlines still depends on manual review. Stages and `status` flags capture what reporting confirmed at collection time and do not auto-update if a project later stalls or launches.
5. **No standalone `Budget` row in this sample:** All funding figures in these 19 actions were either embedded in a broader cabinet policy (`agri-approval`) or lacked a verifiable AI-only figure (excluded TN language-tech line, Assam's budget-speech lab proposal). Filtering by `Budget` in the UI therefore displays zero rows with an explanatory note.

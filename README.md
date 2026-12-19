# State AI policy tracker

**34 reports, 19 state actions, six Indian states.** The tracker covers 2025. A state can announce an AI centre, sign an agreement and open the centre on different dates. Each step needs its own evidence.

[Download the event data](web/state_ai.csv) · [Inspect the source log](data/reports.csv) · [Editing guide](START_HERE.txt)

## Run it

Open `web/index.html` in a browser. Select a state or filter by category and stage. Open any result to see the source articles and the reason for the classification. The CSV download always includes the full sample.

To rebuild from the saved inputs, run these commands with Python 3.10 or later. No API key or package installation is needed.

```sh
python pipeline.py
python -m unittest -v
```

Netlify uses `netlify.toml` to rebuild from the checked-in data and publish only `web/`. For a manual deployment, upload that folder after rebuilding.

## What the counts mean

| Region | State | Reports | Actions |
| --- | --- | ---: | ---: |
| North | Uttar Pradesh | 3 | 2 |
| Central | Madhya Pradesh | 3 | 2 |
| East | Odisha | 7 | 4 |
| Northeast | Assam | 4 | 2 |
| West | Maharashtra | 10 | 5 |
| South | Tamil Nadu | 7 | 4 |
| **Total** | | **34** | **19** |

This is a purposive sample with one state per region. The first pass focused on Maharashtra, Odisha and Tamil Nadu. A second pass added three regions. The initial states had more search time. English reporting dominates, with some Marathi and Hindi coverage. The figures cannot support a ranking of state activity or policy effectiveness.

## Which category wins?

The input lists plausible categories for one action, separated by `|`. A reviewer checks the action taken, rather than tagging every topic mentioned in the article. The first applicable category in this table wins.

| Priority | Category | Evidence |
| ---: | --- | --- |
| 1 | Oversight | A binding rule, restriction or review body |
| 2 | Policy | A policy, strategy or mission decision |
| 3 | Budget | A separate funding allocation, sanction or release |
| 4 | MoU | A cooperation agreement |
| 5 | Infrastructure | A facility or shared platform |
| 6 | Deployment | A specific service or programme, including public-sector training |

For example, Maharashtra signed an agreement for three centres. That event is an MoU. The agricultural policy included an outlay, so it counts once as Policy. Odisha's procurement directive set conditions on the use of external AI tools, so it falls under Oversight. The sample contains no separate Budget action. A proposed cyber lab mentioned in a budget speech stays under Infrastructure.

## How far had it progressed?

The stage describes the particular action at the time of reporting. A reviewer enters only milestones backed by the sources in the evidence field. The script chooses the highest supported stage for that action. It does not infer a stage from keywords in a headline.

| ID | Stage | Accepted evidence codes |
| ---: | --- | --- |
| 1 | Announced | `proposal` |
| 2 | Approved | `approval`, `order` |
| 3 | Initiated | `funds_released`, `signed`, `formed`, `started` |
| 4 | Pilot | `pilot` for a confirmed trial |
| 5 | Operational | `available` for confirmed access or `in_use` for documented use |

A launch ceremony establishes at most that work started unless coverage confirms access or use. Nagpur's 23 police stations count as operational. The target of 1,100 stations does not. Stage IDs indicate order only. Do not average them across projects.

An empty status means no interruption was recorded. Use `Pause reported`, `Paused` or `Cancelled` separately from the last supported stage. The Mumbai camera entry records a reported pause after an installation directive. No written cancellation was confirmed.

## How the sample was assembled

Google News RSS searches paired each state with AI terms and government, cabinet or budget. The English India feed yielded 302 distinct saved links across two collection passes. Targeted searches also located government, news and partner accounts. Only 37 reports went through the review table. Of those, 13 link to an RSS ID and 24 came through direct searches. Some outlets carry the same wire copy.

Three articles remain in the log with exclusion reasons. A language technology budget gave no separate AI figure, a WhatsApp service lacked an explicit AI component in the selected report, and a conference preview contained no new decision.

Coverage of the same state, initiative and milestone shares an event ID. The two reports on Odisha's May cabinet approval count once. The December portal launch is a different action. One article can support two events by listing both IDs with a `|` separator. The dashboard counts distinct article URLs in any filtered view.

## Dates and checks

- The date is the earliest selected publisher date, with outlet name breaking ties. When only an update date is available, that is the date used. An action may have occurred earlier.
- RSS dates use Indian time. The ET Enterprise AI article R099 shows 16 September on the publisher page and 17 September in the feed. Both remain visible in the source log. DT Next reported the same committee on 15 September, which supplies the event date.
- State aliases such as UP, U.P. and Uttar-Pradesh map to Uttar Pradesh. Unknown states, conflicting states, missing or approximate dates, unsupported labels and conflicting URL records stop the build for review.
- The script strips common tracking parameters and collapses identical records. It cannot independently verify the truth of a claim or detect every syndicated article.

## Working record

ChatGPT prepared the initial code, data selection, summaries, tests and documentation. The first 14 local changes were replayed through the GitHub connection after an initial repository setup commit. Commit messages record the original author and local commit IDs. The subsequent work applies the six-category and five-stage rules discussed during review. The repository contains no private review documents or chat transcript.

# State AI policy tracker

[Private review site](https://india-state-ai-tracker-47.publiclamp9.chatgpt.site)

Open **web/index.html** for the dashboard. It works offline. Select an entry to see the original headlines, dates and links. The CSV download always includes the full sample.

## What the numbers mean

| State | Reports included | Actions |
| --- | ---: | ---: |
| Maharashtra | 10 | 5 |
| Odisha | 7 | 4 |
| Tamil Nadu | 7 | 4 |
| **Total** | **24** | **13** |

A decision can make the news more than once. For example, two articles cover the same Odisha order allowing departments to buy an AI subscription. The tracker counts it once. Both links are available so you can check the terms of the order.

The sample covers 2025. The counts reflect the stories selected for review. They cannot tell us which state did the most or whether a policy worked.

## Rebuild the saved version

Use Python 3.10 or later. No installs or API keys are needed. Run these commands from the project folder.

```sh
python pipeline.py
python -m unittest -v
```

The first command prints the number of articles checked, excluded and included, followed by the action count. It generates **data/reports.csv** for auditing, **web/state_ai.csv** for download and **web/data.js** for the dashboard. Editing these files directly will lose your changes on the next run.

## Where the stories came from

The saved Google News RSS search returned 150 leads for three states. It used the India edition in English and combined each state name with AI or artificial intelligence and government, cabinet or budget. A hit can be irrelevant, repeat another story or mention a different state. Only articles selected for review enter the pipeline.

The 27 reviewed links consist of 12 that appear in the RSS snapshot and 15 from direct searches. Some direct searches preceded the feed run. Matching a link to the feed does not establish that it was discovered there first. Most reports are in English. Agrowon supplied Marathi coverage of the farm app launch.

Three items were set aside. The Tamil language technology budget did not identify a separate AI amount. The Ama Sathi article described a chatbot without specifying how it worked. The conference preview announced a meeting. The reasons and links remain in **data/reports.csv**.

## Add or change an entry

1. To fetch more leads for the same year, run `python collect.py`. The collector adds new Google News links to **data/rss.csv** and keeps old IDs. A failed query prints the state and error. Feed results change over time. The site stays unchanged until review and rebuild.
2. Read the publisher's page. Check the state actor, action, AI connection and date. Add a row to **data/review.csv** with the direct URL and publisher details. For feed items use the RSS ID and leave the headline blank to reuse it. For other sources leave the ID blank and supply the headline. The state field must describe the government taking the action.
3. Reuse an event ID for the same state, initiative and step. A different milestone gets a new row in **data/events.csv**. For an exclusion, give a reason and leave the event ID empty. The note explains the judgement behind each entry.
4. Run the two rebuild commands and reopen **web/index.html**. Check the changed row and its links. Update the counts in this README if the sample changes. Local edits do not update the hosted copy. Publish only the contents of **web/** when ready.

## Checks and limits

- The date is the earliest selected report date for an action. Same-day ties use outlet name. An outlet that displays only an update date supplies the available date. The output uses YYYY-MM-DD. Blank, approximate, invalid and out-of-year dates stop the build.
- RSS times are converted to Indian time. R099 illustrates why the review matters. The feed lists 17 September for the ET Enterprise AI story. The publisher shows 16 September. The earlier DT Next report on 15 September supplies the date for the committee entry.
- State aliases such as TN and Tamil-Nadu are standardised. An unknown state or two states assigned to one event trigger an error. To add a state or change the year, update the state dictionary, search window and year check as applicable, then revise the page labels and tests.
- The script strips common tracking parameters and collapses identical records. Conflicting decisions on the same URL stop the build. Grouping different headlines into one event depends on editorial review. A pair of outlets can carry the same wire copy.
- Stage reflects what was known when the article appeared. A proposal can change later. An announcement from a project partner may omit problems. Publisher links may move or require a subscription.

## Authorship

ChatGPT prepared this working version, including article selection, event decisions, summaries, code, tests and documentation. The Git bundle records those changes under the assistant's name. The tests exercise the software. A person still needs to check the reporting and decide what belongs in the final sample.

"""Summarise the validated actions and the distinct reports behind them."""

from collections import Counter

from classification import PRIORITY, STAGES


def summary(rows, sources, reports):
    def urls(actions):
        return {r["url"] for row in actions for r in sources[row["event_id"]]}

    states = sorted({row["state"] for row in rows})
    included = urls(rows)
    excluded = sum(bool(r["exclude_reason"]) for r in reports)
    single = sum(row["report_count"] == 1 for row in rows)
    lines = [
        "# State AI actions in 2025",
        "",
        f"Of {len(reports)} reviewed articles, {len(included)} cover "
        f"**{len(rows)} distinct actions in {len(states)} states**. "
        f"The [source log](data/reports.csv) records the reasons for {excluded} exclusions.",
        "",
        "## Coverage by state",
        "",
        "| State | Included reports | Actions | Actions with one report |",
        "| --- | ---: | ---: | ---: |",
    ]
    for state in states:
        group = [row for row in rows if row["state"] == state]
        one = sum(row["report_count"] == 1 for row in group)
        lines.append(f"| {state} | {len(urls(group))} | {len(group)} | {one} |")
    lines.extend([
        f"| **Total** | **{len(included)}** | **{len(rows)}** | **{single}** |",
        "",
        "Reports count distinct publisher URLs. Two outlets may carry the same wire story. "
        "Search effort and language coverage vary by state, so the totals cannot rank states.",
        "",
        "## Actions by category and stage",
        "",
        "| Category | " + " | ".join(STAGES) + " | Total |",
        "| --- |" + " ---: |" * (len(STAGES) + 1),
    ])
    for category in (*PRIORITY, "Total"):
        counts = Counter(row["stage"] for row in rows
                         if category == "Total" or row["category"] == category)
        values = [str(counts[stage]) for stage in STAGES]
        lines.append(f"| {category} | " + " | ".join(values) + f" | {sum(counts.values())} |")
    lines.extend([
        "",
        "Each action has one primary category and the highest stage its sources support. "
        "An approved policy can include funding. Only a separate funding decision counts as Budget.",
        "",
        "## Actions with a single source",
        "",
        "These entries are priorities for follow-up. Each link opens the report used for the action.",
        "",
    ])
    for row in rows:
        if row["report_count"] == 1:
            lines.append(f"- {row['state']} ({row['date']}) — [{row['title']}]({row['source_url']})")
    if not single:
        lines.append("Every action has multiple reports.")
    return "\n".join(lines) + "\n"

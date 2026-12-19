import csv
import math
import re
from collections import Counter, defaultdict
from datetime import date
from urllib.parse import urlsplit

STOP = {
    "a", "an", "the", "in", "on", "of", "to", "for", "with", "at", "by", "from",
    "and", "or", "as", "is", "are", "be", "will", "has", "have", "its", "that",
    "this", "how", "into", "over", "after", "ai", "artificial", "intelligence",
    "state", "govt", "government", "india", "indian", "cm", "minister", "new",
    "first", "use", "using", "based", "powered", "driven", "system", "launches",
    "launch", "launched", "announces", "announced", "set", "sets", "plan", "plans",
    "pilot", "project", "programme", "program", "says", "told", "gets", "get",
    "leads", "maharashtra", "maha", "odisha", "tamil", "nadu", "tn", "assam",
    "bihar", "madhya", "pradesh", "mp", "uttar", "up", "news", "article",
    "articleshow", "story", "cities", "city", "states", "latest", "amp", "html",
    "cms", "aspx", "press", "industry", "business", "explained", "interview",
    "knowledge"
}


def features(headline, url=""):
    path = re.sub(r"\d+", " ", urlsplit(url).path) if url else ""
    raw = f"{headline} {path}".lower()
    words = [w for w in re.findall(r"[a-z]{3,}|[\u0900-\u097f]{2,}", raw) if w not in STOP]
    grams = [f"#{w[i:i + 4]}" for w in set(words) if len(w) >= 5 and w.isascii() for i in range(len(w) - 3)]
    return words + grams


def build_idf(docs):
    df = Counter()
    for doc in docs:
        df.update(set(doc))
    n = len(docs)
    return {t: math.log((n + 1) / (c + 1)) + 1.0 for t, c in df.items()}


def cosine(a, b, idf):
    ca, cb = Counter(a), Counter(b)
    va = {t: (1.0 + math.log(c)) * idf.get(t, 1.0) for t, c in ca.items()}
    vb = {t: (1.0 + math.log(c)) * idf.get(t, 1.0) for t, c in cb.items()}
    na = math.sqrt(sum(v * v for v in va.values()))
    nb = math.sqrt(sum(v * v for v in vb.values()))
    if not na or not nb:
        return 0.0
    return sum(va[t] * vb[t] for t in va if t in vb) / (na * nb)


def cluster_articles(rows, threshold=0.32, review_floor=0.18, window=5, use_url=False):
    valid = [r for r in rows if r.get("reported") and r.get("state")]
    docs = [features(r["headline"], r["url"] if use_url else "") for r in valid]
    idf = build_idf(docs)
    dates = [date.fromisoformat(r["reported"]) for r in valid]
    parent = list(range(len(valid)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(x, y):
        rx, ry = find(x), find(y)
        if rx != ry:
            parent[ry] = rx

    pairs = []
    for i in range(len(valid)):
        for j in range(i + 1, len(valid)):
            if valid[i]["state"] != valid[j]["state"]:
                continue
            gap = abs((dates[i] - dates[j]).days)
            if gap > window:
                continue
            score = cosine(docs[i], docs[j], idf)
            if score >= threshold:
                union(i, j)
                pairs.append(("auto_merge", round(score, 4), gap, valid[i], valid[j]))
            elif score >= review_floor:
                pairs.append(("borderline", round(score, 4), gap, valid[i], valid[j]))

    groups = defaultdict(list)
    for i in range(len(valid)):
        groups[find(i)].append(valid[i])
    clusters = sorted(groups.values(), key=lambda g: (-len(g), g[0]["state"], g[0]["reported"]))
    pairs.sort(key=lambda p: (-p[1], p[2]))
    return clusters, pairs


def audit_reviewed(reports, threshold=0.12, window=5):
    inc = [r for r in reports if not r.get("exclude_reason")]
    docs = [features(r["headline"], r["url"]) for r in inc]
    idf = build_idf(docs)
    dates = [date.fromisoformat(r["reported"]) for r in inc]
    tp = fp = fn = tn = 0
    for i in range(len(inc)):
        for j in range(i + 1, len(inc)):
            if inc[i]["state"] != inc[j]["state"]:
                continue
            if abs((dates[i] - dates[j]).days) > window:
                continue
            same = bool(set(inc[i]["event_id"].split("|")) & set(inc[j]["event_id"].split("|")))
            pred = cosine(docs[i], docs[j], idf) >= threshold
            if same and pred:
                tp += 1
            elif not same and pred:
                fp += 1
            elif same and not pred:
                fn += 1
            else:
                tn += 1
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, precision=round(precision, 4), recall=round(recall, 4))


def export_audit(path, pairs):
    fields = ["decision", "similarity", "days_apart", "state", "id_a", "source_a",
              "date_a", "headline_a", "id_b", "source_b", "date_b", "headline_b"]
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for decision, score, gap, a, b in pairs:
            writer.writerow(dict(
                decision=decision,
                similarity=score,
                days_apart=gap,
                state=a["state"],
                id_a=a.get("rss_id") or a.get("event_id", ""),
                source_a=a["source"],
                date_a=a["reported"],
                headline_a=a["headline"],
                id_b=b.get("rss_id") or b.get("event_id", ""),
                source_b=b["source"],
                date_b=b["reported"],
                headline_b=b["headline"]
            ))

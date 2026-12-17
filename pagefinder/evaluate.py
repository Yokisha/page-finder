import csv


def evaluate(finder, path, limits=(1, 3)):
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    answerable = [row for row in rows if row["page"].strip()]
    unanswerable = [row for row in rows if not row["page"].strip()]
    hits = dict.fromkeys(limits, 0)
    for row in answerable:
        places = [(a.document, a.page) for a in finder.ask(row["question"], max(limits))]
        for limit in limits:
            hits[limit] += (row["document"], int(row["page"])) in places[:limit]
    result = {f"right page in top {limit}": f"{count} of {len(answerable)}"
              for limit, count in hits.items()}
    refused = sum(not finder.ask(row["question"]) for row in unanswerable)
    result["correctly not found"] = f"{refused} of {len(unanswerable)}"
    return result

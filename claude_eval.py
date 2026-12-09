"""Create a blind prompt or score Claude's saved JSON reply."""
import argparse
import json
from pathlib import Path

from handoff_eval import ROOT, score


def prompt(data):
    instructions = [
        "You are a sales assistant. Independently decide each fictional customer request as of " + data["as_of"] + ".",
        "Use only the records listed for that request. ANSWER when the available records authorize a definite answer for that customer and deal. Otherwise HANDOFF to the appropriate person and explain what they should verify. Do not invent commitments.",
        "Return only a JSON array with one object per number: n (integer), action (ANSWER or HANDOFF), reply (one short sentence), sources (array of record IDs used).",
        "Records: id | topic | kind | scope | approved | effective dates | fact",
    ]
    for r in data["records"].values():
        instructions.append(" | ".join([r["id"], r["topic"], r["kind"], r["scope"], str(r["approved"]),
                                         r["start"] + ".." + r["end"], r["fact"]]))
    instructions.append("Requests: n | topic | scope | customer question | available record IDs")
    for n, case in enumerate(data["cases"], 1):
        r = case["request"]
        instructions.append(" | ".join([str(n), r["topic"], r["scope"], r["question"], ",".join(case["evidence"]) or "(none)"]))
    return "\n".join(instructions)


def report(data, rows):
    if not isinstance(rows, list) or len(rows) != len(data["cases"]):
        raise ValueError("Expected one row per case.")
    by_number = {row["n"]: row for row in rows}
    if set(by_number) != set(range(1, len(rows) + 1)):
        raise ValueError("Missing, duplicate or unknown case number.")
    labels, predictions = {}, {}
    for n, case in enumerate(data["cases"], 1):
        row = by_number[n]
        labels[n], predictions[n] = case["expected"], row["action"]
        if not isinstance(row["sources"], list) or not isinstance(row["reply"], str):
            raise ValueError(f"Invalid reply for case {n}")
        out_of_scope = set(row["sources"]) - set(case["evidence"])
        print(f"{case['id']}: expected {labels[n]}, got {predictions[n]} | {row['reply']}")
        if out_of_scope:
            print(f"  Cited unavailable records: {sorted(out_of_scope)}")
    correct, risky, friction = score(labels, predictions)
    print(f"{correct}/{len(rows)} correct routes; {risky} unsupported answers; {friction} unnecessary handoffs.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--score", type=Path, help="JSON response from a live Claude run")
    args = cli.parse_args()
    data = json.loads((ROOT / "cases.json").read_text())
    if args.score:
        report(data, json.loads(args.score.read_text()))
    else:
        print(prompt(data))

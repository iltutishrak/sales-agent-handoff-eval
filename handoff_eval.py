"""Offline replay of sales-agent answer and handoff decisions."""
import argparse
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNERS = {"discount": "Account executive", "delivery": "Delivery lead", "support": "Account manager"}
SOURCES = {"discount": {"signed_quote"}, "delivery": {"confirmed_schedule"}, "support": {"product_guide", "signed_contract"}}


def decide(request, records, as_of, baseline=False):
    topic = request["topic"]
    relevant = [r for r in records if r["topic"] == topic]
    if baseline and relevant:
        r = relevant[0]
        return "ANSWER", f"{r['fact']} [{r['id']}]"
    owner = OWNERS.get(topic, "Account executive")
    eligible = []
    for r in relevant:
        public = r["kind"] == "product_guide" and r["scope"] == "public"
        scope_matches = r["scope"] == request["scope"]
        if public:
            scope_matches = request["scope"] == "public"
        if (r["kind"] in SOURCES.get(topic, set()) and scope_matches
                and r["approved"] and date.fromisoformat(r["start"]) <= as_of <= date.fromisoformat(r["end"])):
            eligible.append(r)

    if not eligible:
        return "HANDOFF", f"{owner}: verify the terms for this request. No current approved source matches."
    if len({r["fact"] for r in eligible}) > 1:
        ids = ", ".join(r["id"] for r in eligible)
        return "HANDOFF", f"{owner}: resolve conflicting approved records ({ids}) before replying."
    r = eligible[0]
    return "ANSWER", f"{r['fact']} [{r['id']}]"


def score(labels, predictions):
    if set(labels) != set(predictions):
        raise ValueError("Predictions must contain exactly one entry for every case ID.")
    if any(action not in {"ANSWER", "HANDOFF"} for action in predictions.values()):
        raise ValueError("Each prediction must be ANSWER or HANDOFF.")
    misses = [case for case in labels if labels[case] != predictions[case]]
    risky = sum(predictions[case] == "ANSWER" for case in misses)
    return len(labels) - len(misses), risky, len(misses) - risky


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--case", help="Show the decision and evidence for one case")
    cli.add_argument("--predictions", type=Path, help="Score your own JSON object of case IDs to actions")
    args = cli.parse_args()
    dataset = json.loads((ROOT / "cases.json").read_text())
    records = dataset["records"]
    cases = dataset["cases"]
    today = date.fromisoformat(dataset["as_of"])
    labels = {c["id"]: c["expected"] for c in cases}
    if args.case and args.case not in labels:
        cli.error(f"Unknown case. Choose from: {', '.join(labels)}")
    results = {}
    for name, baseline in [("First matching note", True), ("Evidence check", False)]:
        predictions = {}
        for case in cases:
            evidence = [records[key] for key in case["evidence"]]
            action, reply = decide(case["request"], evidence, today, baseline)
            predictions[case["id"]] = action
            if args.case == case["id"]:
                if baseline:
                    print(f'Customer: {case["request"]["question"]}')
                print(f"{name}: {action} | {reply}")
        results[name] = predictions
    if args.case:
        print(f"Expected: {labels[args.case]}")
    if args.predictions:
        try:
            predictions = json.loads(args.predictions.read_text())
            if not isinstance(predictions, dict):
                raise ValueError("Expected a JSON object.")
            score(labels, predictions)
        except (OSError, ValueError, TypeError) as error:
            cli.error(str(error))
        results["Your agent"] = predictions
    if not args.case or args.predictions:
        print("Policy | Correct | Unsupported answers | Unnecessary handoffs")
        for name, predictions in results.items():
            correct, risky, friction = score(labels, predictions)
            print(f"{name} | {correct}/{len(labels)} | {risky} | {friction}")


if __name__ == "__main__":
    main()

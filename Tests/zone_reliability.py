#!/usr/bin/env python3
"""Describe owner-labelled zone outcomes by score bucket; this does not calibrate.

Input CSV columns: event_id,score,outcome. Scores are bounded heuristic scores,
not probabilities. Outcomes are 0 or 1 under an owner-specified, fixed definition;
no outcomes are inferred from market prices or QSMC audit rows. The owner must
ensure chronological out-of-sample data, no duplicated/overlapping events and
consistent horizon, symbol and cost assumptions.
"""
from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path


def read_events(path: Path) -> list[tuple[float, int]]:
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source)
        required = {"event_id", "score", "outcome"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV must have event_id,score,outcome columns")
        events: list[tuple[float, int]] = []
        seen: set[str] = set()
        for line, row in enumerate(reader, 2):
            identity = (row.get("event_id") or "").strip()
            if not identity or identity in seen:
                raise ValueError(f"line {line}: missing or duplicate event_id")
            seen.add(identity)
            try:
                score = float(row.get("score") or "")
            except ValueError as exc:
                raise ValueError(f"line {line}: invalid score") from exc
            if not math.isfinite(score) or not 0.0 <= score <= 1.0:
                raise ValueError(f"line {line}: score must be finite and in [0,1]")
            raw_outcome = (row.get("outcome") or "").strip()
            if raw_outcome not in ("0", "1"):
                raise ValueError(f"line {line}: outcome must be 0 or 1")
            events.append((score, int(raw_outcome)))
    return events


def reliability(events: list[tuple[float, int]], bins: int, min_samples: int):
    if not 1 <= bins <= 100 or min_samples < 1:
        raise ValueError("bins must be 1..100 and min_samples must be positive")
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(bins)]
    for score, outcome in events:
        if not math.isfinite(score) or not 0.0 <= score <= 1.0 or outcome not in (0, 1):
            raise ValueError("invalid score/outcome")
        buckets[min(int(score * bins), bins - 1)].append((score, outcome))
    result = []
    for i, bucket in enumerate(buckets):
        n = len(bucket)
        enough = n >= min_samples
        result.append({"lower": i / bins, "upper": (i + 1) / bins, "n": n,
                       "mean_score": sum(s for s, _ in bucket) / n if n else None,
                       "outcome_rate": sum(o for _, o in bucket) / n if enough else None})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    parser.add_argument("--outcome-definition", required=True,
                        help="owner-defined binary outcome and observation horizon")
    parser.add_argument("--bins", type=int, default=10)
    parser.add_argument("--min-samples", type=int, default=30)
    args = parser.parse_args()
    if not args.outcome_definition.strip():
        parser.error("outcome definition must not be empty")
    try:
        events = read_events(args.csv)
        rows = reliability(events, args.bins, args.min_samples)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print("DESCRIPTIVE ONLY; heuristic score is not a probability; no calibration fitted")
    print("Outcome definition:", args.outcome_definition)
    print("Events:", len(events), "minimum per bucket:", args.min_samples)
    print("bucket,n,mean_score,outcome_rate")
    for i, row in enumerate(rows):
        boundary = "]" if i == len(rows)-1 else ")"
        mean = "NA" if row["mean_score"] is None else f'{row["mean_score"]:.4f}'
        rate = "INSUFFICIENT" if row["outcome_rate"] is None else f'{row["outcome_rate"]:.4f}'
        print(f'[{row["lower"]:.2f},{row["upper"]:.2f}{boundary},{row["n"]},{mean},{rate}')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

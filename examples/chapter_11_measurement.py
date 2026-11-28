"""Summarize outcomes and timings from the local service's JSONL events."""

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median


DEMO_EVENTS = [
    {"release": "A", "outcome": "answer", "total_ms": 120},
    {"release": "A", "outcome": "answer", "total_ms": 340},
    {"release": "A", "outcome": "abstain", "total_ms": 80},
    {"release": "B", "outcome": "answer", "total_ms": 300},
    {"release": "B", "outcome": "abstain", "total_ms": 110},
    {"release": "B", "outcome": "unavailable", "total_ms": 950},
]


def nearest_rank(values, percentile):
    return sorted(values)[math.ceil(len(values) * percentile / 100) - 1]


def summarize(events):
    groups = defaultdict(list)
    for event in events:
        groups[event["release"]].append(event)
    for release, group in sorted(groups.items()):
        counts = Counter(event["outcome"] for event in group)
        durations = [event["total_ms"] for event in group]
        yield {
            "release": release, "requests": len(group),
            "answers": counts["answer"], "abstentions": counts["abstain"],
            "unavailable": counts["unavailable"], "median_ms": median(durations),
            "p95_ms": nearest_rank(durations, 95),
        }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("events", type=Path, nargs="?", help="A JSONL file from Chapter 10")
    args = parser.parse_args()
    events = DEMO_EVENTS
    if args.events:
        with args.events.open() as file:
            events = [json.loads(line) for line in file if line.strip()]
    for row in summarize(events):
        print(json.dumps(row))


if __name__ == "__main__":
    main()

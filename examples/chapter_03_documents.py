"""Inspect passages and compare two policy snapshots without editing either."""

import argparse
from pathlib import Path

from policy_assistant import POLICY_FILE, load_passages


def compare_snapshots(previous, current):
    old = {p.id: p for p in previous}
    new = {p.id: p for p in current}
    return {
        "removed": sorted(old.keys() - new.keys()),
        "added": sorted(new.keys() - old.keys()),
        "modified_in_place": sorted(
            key for key in old.keys() & new.keys() if old[key] != new[key]
        ),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policies", type=Path, default=POLICY_FILE)
    parser.add_argument("--compare", type=Path, metavar="NEXT_SNAPSHOT")
    args = parser.parse_args()
    passages = load_passages(args.policies)
    for passage in passages:
        print(f"{passage.id} [{passage.audience}] {passage.text}")
    if args.compare:
        comparison = compare_snapshots(passages, load_passages(args.compare))
        for label, ids in comparison.items():
            print(f"{label}: {', '.join(ids) or 'none'}")
        if comparison["modified_in_place"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()

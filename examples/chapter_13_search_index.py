"""Compare a bounded SQLite FTS5 index with the Chapter 4 passage scan."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
from statistics import median
from time import perf_counter

from policy_assistant import POLICY_FILE, STOP, Passage, load_passages, retrieve

AUDIENCES = {
    "staff": ("staff",),
    "finance": ("staff", "finance"),
    "operations": ("staff", "operations"),
}
MAX_QUERY_CHARS = 1_000
MAX_MATCH_TERMS = 12
SCHEMA = """
CREATE VIRTUAL TABLE IF NOT EXISTS passage_search USING fts5(
    passage_id UNINDEXED,
    audience UNINDEXED,
    text,
    tokenize = 'unicode61'
)
"""
CASES = (
    ("When should I submit expense claims?", "expenses@1/deadline", "staff"),
    ("Where do I reset my password?", "accounts@1/password-reset", "staff"),
    ("Where can I change my password?", "accounts@1/password-reset", "staff"),
    ("May I work remotely?", "remote-work@1/weekly-limit", "staff"),
    (
        "What requires manager approval for international travel?",
        "travel@1/approval",
        "staff",
    ),
    ("How do reviewers triage flagged expense claims?", "finance-review@1/triage", "finance"),
)


def validate_passages(passages):
    seen = set()
    for passage in passages:
        if passage.id in seen:
            raise ValueError(f"Duplicate passage ID: {passage.id}")
        if passage.audience not in AUDIENCES:
            raise ValueError(f"Unknown audience for {passage.id}")
        if not isinstance(passage.text, str) or not passage.text.strip():
            raise ValueError(f"Missing passage text for {passage.id}")
        seen.add(passage.id)


def refresh(connection, passages):
    """Synchronize approved snapshot rows and postings in one transaction."""
    validate_passages(passages)
    desired = {p.id: (p.audience, p.text) for p in passages}
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(SCHEMA)
        current = {
            row[0]: (row[1], row[2], row[3])
            for row in connection.execute(
                "SELECT passage_id, audience, text, rowid FROM passage_search"
            )
        }
        removed_ids = current.keys() - desired.keys()
        added_ids = desired.keys() - current.keys()
        unversioned_edits = {
            key for key in desired.keys() & current.keys()
            if desired[key][1] != current[key][1]
        }
        if unversioned_edits:
            raise ValueError(
                f"Passage text changed without a new version: {min(unversioned_edits)}"
            )
        changed_ids = {
            key for key in desired.keys() & current.keys()
            if desired[key][0] != current[key][0]
        }
        connection.executemany(
            "DELETE FROM passage_search WHERE rowid = ?",
            [(current[key][2],) for key in sorted(removed_ids | changed_ids)],
        )
        connection.executemany(
            """
            INSERT INTO passage_search(passage_id, audience, text)
            VALUES (?, ?, ?)
            """,
            [(key, *desired[key]) for key in sorted(added_ids | changed_ids)],
        )
    return {
        "added": len(added_ids), "changed": len(changed_ids),
        "removed": len(removed_ids), "passages": len(desired),
    }


def make_match(question, *, expand=False):
    if len(question) > MAX_QUERY_CHARS:
        raise ValueError(f"Question exceeds {MAX_QUERY_CHARS} characters")
    words = dict.fromkeys(
        word for word in re.findall(r"[a-z0-9]+", question.lower()) if word not in STOP
    )
    if expand and {"change", "password"} <= words.keys():
        words.setdefault("reset", None)
    return " OR ".join(f'"{word}"' for word in list(words)[:MAX_MATCH_TERMS])


def search(connection, question, *, role, limit=3, expand=False):
    expression = make_match(question, expand=expand)
    if not expression:
        return []
    audiences = AUDIENCES[role]
    placeholders = ", ".join("?" for _ in audiences)
    rows = connection.execute(
        f"""
        SELECT passage_id, text, bm25(passage_search) AS score
        FROM passage_search
        WHERE passage_search MATCH ? AND audience IN ({placeholders})
        ORDER BY score, passage_id
        LIMIT ?
        """,
        (expression, *audiences, limit),
    )
    return [
        {"id": passage_id, "text": passage_text, "score": score}
        for passage_id, passage_text, score in rows
    ]


def compare(connection, passages, *, limit, expand=False):
    scan_hits = index_hits = 0
    for question, target, role in CASES:
        scan = retrieve(
            question, passages, audiences=set(AUDIENCES[role]),
            limit=limit, expand=expand,
        )
        indexed = search(connection, question, role=role, limit=limit, expand=expand)
        scan_ids = [p.id for p in scan]
        index_ids = [row["id"] for row in indexed]
        scan_hits += target in scan_ids
        index_hits += target in index_ids
        print(question)
        print("  expected:", target)
        print("  scan:    ", ", ".join(scan_ids) or "(no candidates)")
        print("  index:   ", ", ".join(index_ids) or "(no candidates)")
    print(f"Hit rate at {limit} · scan {scan_hits}/{len(CASES)} · index {index_hits}/{len(CASES)}")


def benchmark(connection, passages, *, distractors, repeat):
    additions = [
        Passage(
            f"office-{number}@1/delivery", "staff",
            f"Office {number} receives parcel deliveries at the north counter.",
        )
        for number in range(distractors)
    ]
    corpus = passages + additions
    start = perf_counter()
    refresh(connection, corpus)
    build_ms = (perf_counter() - start) * 1_000
    question = "Where do I reset my password?"
    scan_ms = []
    index_ms = []
    for _ in range(repeat):
        start = perf_counter()
        retrieve(question, corpus, audiences={"staff"}, limit=3)
        scan_ms.append((perf_counter() - start) * 1_000)

        start = perf_counter()
        search(connection, question, role="staff")
        index_ms.append((perf_counter() - start) * 1_000)
    print(json.dumps({
        "passages": len(corpus), "samples_per_method": repeat,
        "in_memory_refresh_ms": round(build_ms, 3),
        "scan_median_ms": round(median(scan_ms), 3),
        "index_median_ms": round(median(index_ms), 3),
    }, indent=2))


def limit_value(value):
    limit = int(value)
    if not 1 <= limit <= 20:
        raise argparse.ArgumentTypeError("limit must be between 1 and 20")
    return limit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")

    sync = commands.add_parser("refresh", help="Synchronize one approved snapshot")
    sync.add_argument("--db", type=Path, required=True)
    sync.add_argument("--policies", type=Path, default=POLICY_FILE)

    query = commands.add_parser("search", help="Search a previously built index")
    query.add_argument("question")
    query.add_argument("--db", type=Path, required=True)
    query.add_argument("--role", choices=AUDIENCES, default="staff",
                       help="Fictional role for this local exercise")
    query.add_argument("--limit", type=limit_value, default=3)
    query.add_argument("--expand", action="store_true")

    comparison = commands.add_parser("compare", help="Compare two rankers offline")
    comparison.add_argument("--limit", type=limit_value, default=3)
    comparison.add_argument("--expand", action="store_true")

    timing = commands.add_parser("benchmark", help="Time an in-memory synthetic corpus")
    timing.add_argument("--distractors", type=int, default=5_000)
    timing.add_argument("--repeat", type=int, default=20)
    args = parser.parse_args()

    try:
        if args.command == "search":
            path = args.db.resolve().as_uri() + "?mode=ro"
            with closing(sqlite3.connect(path, uri=True)) as connection:
                rows = search(connection, args.question, role=args.role,
                              limit=args.limit, expand=args.expand)
            print(json.dumps(rows, indent=2))
        elif args.command == "refresh":
            passages = load_passages(args.policies)
            with closing(sqlite3.connect(args.db)) as connection:
                updates = refresh(connection, passages)
            print(json.dumps(updates))
        else:
            passages = load_passages(POLICY_FILE)
            with closing(sqlite3.connect(":memory:")) as connection:
                if args.command == "benchmark":
                    if not 0 <= args.distractors <= 100_000 or not 1 <= args.repeat <= 100:
                        parser.error("use 0–100000 distractors and 1–100 samples")
                    benchmark(connection, passages, distractors=args.distractors,
                              repeat=args.repeat)
                else:
                    refresh(connection, passages)
                    compare(connection, passages, limit=getattr(args, "limit", 3),
                            expand=getattr(args, "expand", False))
    except (KeyError, OSError, TypeError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Search index: {error}\n")


if __name__ == "__main__":
    main()

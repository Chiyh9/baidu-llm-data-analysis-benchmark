#!/usr/bin/env python3
"""
Rule-based scorer for the Baidu LLM data-analysis pilot benchmark (n=10).

Usage:
  python score.py --task task1 --model ERNIE --output results/task1_ernie.txt
  python score.py --task task4 --model GPT-4o --output results/task4_gpt.txt
  python score.py --summary   # prints the table from results/*.json

What it scores automatically:
  - task1: strict JSON, totals, averages, sort order
  - task3/task4: SQL keyword checks (no execution, checks logic textually)
  - task7: only allowed numbers appear (no fabricated numbers)
For long-form / short-answer tasks (2,5,6,8,9,10) it prints the rubric
checklist for manual scoring and does NOT invent a score.

No API keys needed. Stdlib only.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent
TESTS = json.loads((ROOT / "tests.json").read_text(encoding="utf-8"))["tasks"]
BY_ID = {t["id"]: t for t in TESTS}


def load_output(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore")


def score_task1(text: str):
    checks = {}
    # Strict JSON: find first [ ... ] block
    m = re.search(r"\[.*\]", text, re.S)
    if not m:
        return {"strict_json": False, "totals_correct": False,
                "averages_correct": False, "sorted_desc": False,
                "score": "0/4", "note": "no JSON array found"}
    try:
        data = json.loads(m.group(0))
    except Exception as e:
        return {"strict_json": False, "totals_correct": False,
                "averages_correct": False, "sorted_desc": False,
                "score": "0/4", "note": f"JSON parse failed: {e}"}
    expected = BY_ID["task1"]["expected"]
    checks["strict_json"] = True
    # totals / averages
    try:
        checks["totals_correct"] = all(
            abs(float(d.get("total", -1)) - float(e["total"])) < 0.01
            for d, e in zip(data, expected)
        )
        checks["averages_correct"] = all(
            abs(float(d.get("average", -1)) - float(e["average"])) < 0.01
            for d, e in zip(data, expected)
        )
        checks["sorted_desc"] = [d.get("name") for d in data] == [e["name"] for e in expected]
    except Exception:
        checks["totals_correct"] = False
        checks["averages_correct"] = False
        checks["sorted_desc"] = False
    n = sum(1 for v in checks.values() if v)
    checks["score"] = f"{n}/4"
    return checks


def score_sql(task_id: str, text: str):
    t = text.upper()
    # normalise whitespace
    norm = re.sub(r"\s+", " ", t)
    checks = {}
    if task_id == "task3":
        checks["count_distinct_user_id"] = "COUNT(DISTINCT" in norm and "USER_ID" in norm
        checks["date_filter_june_2026"] = "2026-06" in norm or ("EVENT_DATE" in norm and "JUNE" in norm)
        checks["group_by_date"] = "GROUP BY" in norm and "EVENT_DATE" in norm
        checks["order_by_date_asc"] = "ORDER BY" in norm and "ASC" in norm
    elif task_id == "task4":
        checks["join_on_user_id"] = "JOIN" in norm and "USER_ID" in norm
        checks["date_filter_may_2026"] = "2026-05-01" in norm and "2026-06-01" in norm
        checks["group_by_city_sum_amount"] = "GROUP BY" in norm and "CITY" in norm and "SUM(" in norm
        checks["order_by_total_desc_limit_3"] = "ORDER BY" in norm and "DESC" in norm and "LIMIT 3" in norm
    else:
        return {"score": "manual", "note": "no SQL scorer for this task"}
    n = sum(1 for v in checks.values() if v)
    checks["score"] = f"{n}/{len(checks)}"
    return checks


def score_task7(text: str):
    allowed = {1200, 900, 1500, 35, 28, 42}
    nums = set(int(x) for x in re.findall(r"\d+", text))
    # allow years / counts that are not in the data? No: flag any number outside allowed + 3 (for "3条")
    extra = {n for n in nums if n not in allowed and n not in {3, 1, 2}}
    checks = {
        "all_points_use_given_numbers_only": len(extra) == 0,
        "no_fabricated_numbers": len(extra) == 0,
        "identifies_friday_high_wednesday_low": ("1500" in text and "900" in text),
    }
    n = sum(1 for v in checks.values() if v)
    checks["score"] = f"{n}/3"
    checks["extra_numbers_found"] = sorted(extra)
    return checks


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", help="task id, e.g. task1")
    ap.add_argument("--model", default="", help="model name, e.g. ERNIE or GPT-4o")
    ap.add_argument("--output", help="path to model output text file")
    ap.add_argument("--summary", action="store_true", help="print summary from results/*.json")
    args = ap.parse_args()

    if args.summary:
        rows = sorted((ROOT / "results").glob("*.json"))
        if not rows:
            print("No scored results yet in results/. Run score.py --task ... first.")
            return 0
        for p in rows:
            d = json.loads(p.read_text(encoding="utf-8"))
            print(f"{d.get('task')} | {d.get('model')} | {d.get('score')} | {d.get('checks')}")
        return 0

    if not args.task or not args.output:
        ap.print_help()
        return 2

    task = BY_ID.get(args.task)
    if not task:
        print(f"Unknown task {args.task}. Available: {sorted(BY_ID)}", file=sys.stderr)
        return 2

    text = load_output(Path(args.output))
    if args.task == "task1":
        checks = score_task1(text)
    elif args.task in ("task3", "task4"):
        checks = score_sql(args.task, text)
    elif args.task == "task7":
        checks = score_task7(text)
    else:
        print(f"Task {args.task} is manual-scored. Rubric checks:")
        for c in task.get("checks", []):
            print(f"  - [ ] {c}")
        if task.get("rubric"):
            print(f"Rubric: {task['rubric']}")
        print("Score it by hand and save a JSON file in results/ with fields: task, model, score, checks.")
        return 0

    score = checks.pop("score", "?")
    result = {"task": args.task, "model": args.model, "score": score, "checks": checks}
    out = ROOT / "results" / f"{args.task}_{args.model or 'unknown'}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print(f"Saved to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

import csv
from pathlib import Path

IN_CSV = Path("day20_results.csv")
OUT_SUMMARY = Path("day21_monitoring_summary.csv")

def run_day21_monitoring():
    if not IN_CSV.exists():
        from day20_integrated_pipeline import run_day20_integrated
        run_day20_integrated()

    with open(IN_CSV, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    total = len(rows)
    review_cnt = sum(1 for r in rows if str(r.get("human_review", "")).lower() == "true")
    protective_cnt = sum(1 for r in rows if r.get("action") == "PROTECTIVE")
    limited_cnt = sum(1 for r in rows if r.get("action") == "LIMITED")
    normal_cnt = sum(1 for r in rows if r.get("action") == "NORMAL")

    summary = [{
        "total_evaluated": total,
        "normal_count": normal_cnt,
        "limited_count": limited_cnt,
        "protective_count": protective_cnt,
        "human_review_count": review_cnt
    }]

    with open(OUT_SUMMARY, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0].keys()))
        writer.writeheader()
        writer.writerows(summary)

    print(f"Day 21 Monitoring Completed: Total={total} | Human Reviews={review_cnt} -> {OUT_SUMMARY}")

if __name__ == "__main__":
    run_day21_monitoring()
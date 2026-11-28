"""Recalculate selected public records; written after the competition for curation."""
from pathlib import Path
import csv
import json
import statistics

ROOT = Path(__file__).resolve().parents[1]


def read_csv(relative_path):
    with (ROOT / relative_path).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def summarize():
    best = {}
    for row in read_csv("records/preliminary/evaluation_history.csv"):
        total = float(row["total"])
        parts = sum(float(row[key]) for key in ("simulation", "design", "report"))
        if abs(total - parts) > 1e-8:
            raise ValueError(f"Score components disagree: {row}")
        best[row["robot"]] = max(best.get(row["robot"], 0), total)

    events = read_csv("records/practice/collection_events.csv")
    practice = []
    for run in read_csv("records/practice/run_summaries.csv"):
        selected = [event for event in events if event["run_id"] == run["run_id"]]
        if len(selected) != int(run["collected"]):
            raise ValueError(f"Collection count disagrees: {run['run_id']}")
        if sum(int(event["points"]) for event in selected) != int(run["score"]):
            raise ValueError(f"Collection score disagrees: {run['run_id']}")
        practice.append({
            "run_id": run["run_id"],
            "nominal_screen_s": float(run["time_limit_sim_s"]) / float(run["playback_speed"]),
            "collected_by_99_sim_s": sum(float(event["sim_time_s"]) <= 99 for event in selected),
            "last_collection_sim_s": max(float(event["sim_time_s"]) for event in selected),
        })

    scalars = read_csv("records/training/go2_selected_scalars.csv")
    for comparison in read_csv("records/training/go2_7999_vs_8320.csv"):
        for window in ("before", "after"):
            values = [
                float(row["value"]) for row in scalars
                if row["window"] == window and row["metric"] == comparison["metric"]
            ]
            if len(values) != 50:
                raise ValueError(f"Expected 50 updates: {comparison['metric']} / {window}")
            if abs(statistics.fmean(values) - float(comparison[window + "_mean"])) > 1e-10:
                raise ValueError(f"Window mean disagrees: {comparison['metric']} / {window}")

    return {
        "best_documented_official": best,
        "team_total": round(sum(best.values()), 2),
        "practice": practice,
        "training_window_checks": "passed",
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), ensure_ascii=False, indent=2))

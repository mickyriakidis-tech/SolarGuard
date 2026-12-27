
from pathlib import Path
from datetime import datetime, timezone
import json
import time
import gc
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore", category=FutureWarning)

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILES = {
    "NOAA": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "Validation": OUTPUT_DIR / "day30_validation_results_2.csv",
    "Physics": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "Resources": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "Hybrid Risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "Decision Gate": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "ML Snapshot": OUTPUT_DIR / "day62_ml_system_snapshot_2.csv",
    "Hybrid Engine": OUTPUT_DIR / "day64_hybrid_decision_results_2.csv",
}

OUTPUT_FILES = {
    "performance": OUTPUT_DIR / "day65_performance_results_2.csv",
    "memory": OUTPUT_DIR / "day65_memory_analysis_2.csv",
    "recommendations": OUTPUT_DIR / "day65_optimization_recommendations_2.csv",
    "plot": OUTPUT_DIR / "day65_performance_2.png",
    "metadata": OUTPUT_DIR / "day65_performance_metadata_2.json",
    "report": OUTPUT_DIR / "day65_performance_report_2.txt",
}


def get_file_size_mb(path):
    if not path.exists():
        return None

    return path.stat().st_size / (1024 * 1024)


def measure_csv_loading(name, path):
    result = {
        "dataset": name,
        "file_path": str(path),
        "file_exists": path.exists(),
        "file_size_mb": get_file_size_mb(path),
        "load_time_seconds": None,
        "row_count": 0,
        "column_count": 0,
        "memory_usage_mb": None,
        "status": "NOT_AVAILABLE",
        "error": None,
    }

    if not path.exists():
        result["error"] = "Input file does not exist."
        return result, None

    try:
        start = time.perf_counter()
        data = pd.read_csv(path)
        elapsed = time.perf_counter() - start

        memory_bytes = int(
            data.memory_usage(index=True, deep=True).sum()
        )

        result.update({
            "load_time_seconds": round(elapsed, 6),
            "row_count": int(len(data)),
            "column_count": int(len(data.columns)),
            "memory_usage_mb": round(
                memory_bytes / (1024 * 1024), 6
            ),
            "status": "LOADED",
        })

        return result, data

    except Exception as exc:
        result["status"] = "LOAD_ERROR"
        result["error"] = str(exc)
        return result, None


def analyze_memory(name, data):
    if data is None:
        return []

    rows = []

    for column in data.columns:
        series = data[column]

        memory_bytes = int(
            series.memory_usage(index=False, deep=True)
        )

        rows.append({
            "dataset": name,
            "column": str(column),
            "data_type": str(series.dtype),
            "memory_usage_mb": round(
                memory_bytes / (1024 * 1024), 6
            ),
            "missing_values": int(series.isna().sum()),
            "unique_values": int(series.nunique(dropna=True)),
        })

    return rows


def create_optimization_recommendations(performance_df, memory_df):
    recommendations = []

    for _, row in performance_df.iterrows():
        if row["status"] != "LOADED":
            recommendations.append({
                "dataset": row["dataset"],
                "priority": "HIGH",
                "recommendation": (
                    "Investigate the missing or unreadable input file."
                ),
                "reason": row["error"] or "Dataset unavailable.",
            })
            continue

        load_time = row["load_time_seconds"] or 0
        memory = row["memory_usage_mb"] or 0
        file_size = row["file_size_mb"] or 0

        if load_time > 2:
            recommendations.append({
                "dataset": row["dataset"],
                "priority": "MEDIUM",
                "recommendation": (
                    "Consider Streamlit caching for repeated reads."
                ),
                "reason": (
                    f"Measured CSV load time was {load_time:.3f} seconds."
                ),
            })

        if memory > 50:
            recommendations.append({
                "dataset": row["dataset"],
                "priority": "MEDIUM",
                "recommendation": (
                    "Inspect column types and consider selective loading."
                ),
                "reason": (
                    f"Loaded DataFrame memory was {memory:.2f} MB."
                ),
            })

        if file_size is not None and file_size > 25:
            recommendations.append({
                "dataset": row["dataset"],
                "priority": "LOW",
                "recommendation": (
                    "Consider loading only the rows and columns "
                    "required by the dashboard."
                ),
                "reason": (
                    f"CSV file size was {file_size:.2f} MB."
                ),
            })

    if memory_df.empty:
        recommendations.append({
            "dataset": "ALL",
            "priority": "LOW",
            "recommendation": "No column-level memory data available.",
            "reason": "No datasets were successfully loaded.",
        })

    if not recommendations:
        recommendations.append({
            "dataset": "ALL",
            "priority": "LOW",
            "recommendation": (
                "No threshold-based optimization issue was detected."
            ),
            "reason": (
                "All measured datasets loaded within the selected "
                "prototype thresholds."
            ),
        })

    return pd.DataFrame(recommendations)


def run_benchmarks():
    performance_rows = []
    memory_rows = []
    loaded_data = {}

    for name, path in INPUT_FILES.items():
        print(f"Testing dataset: {name}")

        result, data = measure_csv_loading(name, path)
        performance_rows.append(result)

        if data is not None:
            loaded_data[name] = data
            memory_rows.extend(analyze_memory(name, data))

    performance_df = pd.DataFrame(performance_rows)
    memory_df = pd.DataFrame(memory_rows)

    return performance_df, memory_df, loaded_data

def create_performance_plot(performance_df):
    valid = performance_df[
        performance_df["status"] == "LOADED"
    ].copy()

    if valid.empty:
        print("No successfully loaded datasets available for plotting.")
        return

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))

    axes[0].bar(
        valid["dataset"],
        valid["load_time_seconds"]
    )
    axes[0].set_title("CSV Loading Time")
    axes[0].set_ylabel("Seconds")
    axes[0].tick_params(axis="x", rotation=65)
    axes[0].grid(axis="y", alpha=0.25)

    axes[1].bar(
        valid["dataset"],
        valid["memory_usage_mb"]
    )
    axes[1].set_title("DataFrame Memory Usage")
    axes[1].set_ylabel("MB")
    axes[1].tick_params(axis="x", rotation=65)
    axes[1].grid(axis="y", alpha=0.25)

    fig.suptitle("SolarGuard Day 65 - Performance Benchmark")
    plt.tight_layout()
    plt.savefig(OUTPUT_FILES["plot"], dpi=160)
    plt.close()


def build_summary(performance_df, memory_df):
    loaded = performance_df[
        performance_df["status"] == "LOADED"
    ]

    if loaded.empty:
        return {
            "datasets_tested": int(len(performance_df)),
            "datasets_loaded": 0,
            "datasets_failed": int(len(performance_df)),
            "average_load_time_seconds": None,
            "total_dataframe_memory_mb": None,
            "largest_dataset": None,
            "largest_dataset_memory_mb": None,
        }

    largest_index = loaded["memory_usage_mb"].idxmax()
    largest = loaded.loc[largest_index]

    return {
        "datasets_tested": int(len(performance_df)),
        "datasets_loaded": int(len(loaded)),
        "datasets_failed": int(
            len(performance_df) - len(loaded)
        ),
        "average_load_time_seconds": round(
            float(loaded["load_time_seconds"].mean()), 6
        ),
        "total_dataframe_memory_mb": round(
            float(loaded["memory_usage_mb"].sum()), 6
        ),
        "largest_dataset": str(largest["dataset"]),
        "largest_dataset_memory_mb": float(
            largest["memory_usage_mb"]
        ),
        "total_memory_columns_analyzed": int(len(memory_df)),
    }


def write_report(performance_df, memory_df, recommendations, summary):
    lines = [
        "SOLARGUARD DAY 65 - DASHBOARD PERFORMANCE OPTIMIZATION",
        "=" * 65,
        "",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "PERFORMANCE SUMMARY",
        "-" * 35,
    ]

    for key, value in summary.items():
        lines.append(f"{key}: {value}")

    lines.extend([
        "",
        "DATASET PERFORMANCE",
        "-" * 35,
    ])

    for _, row in performance_df.iterrows():
        lines.append(
            f"{row['dataset']}: status={row['status']}, "
            f"load_time={row['load_time_seconds']}, "
            f"memory_mb={row['memory_usage_mb']}, "
            f"rows={row['row_count']}, "
            f"columns={row['column_count']}"
        )

        if row["error"]:
            lines.append(f" Error: {row['error']}")

    lines.extend([
        "",
        "OPTIMIZATION RECOMMENDATIONS",
        "-" * 35,
    ])

    for _, row in recommendations.iterrows():
        lines.append(
            f"{row['priority']} - {row['dataset']}: "
            f"{row['recommendation']}"
        )
        lines.append(f"Reason: {row['reason']}")

    lines.extend([
        "",
        "MEMORY ANALYSIS",
        "-" * 35,
        f"Analyzed columns: {len(memory_df)}",
    ])

    if not memory_df.empty:
        largest_columns = memory_df.sort_values(
            "memory_usage_mb",
            ascending=False
        ).head(10)

        for _, row in largest_columns.iterrows():
            lines.append(
                f"{row['dataset']} / {row['column']}: "
                f"{row['memory_usage_mb']:.6f} MB "
                f"({row['data_type']})"
            )

    lines.extend([
        "",
        "METHODOLOGY AND LIMITATIONS",
        "-" * 35,
        "1. CSV loading time is measured locally using perf_counter.",
        "2. Memory usage refers to the loaded Pandas DataFrame.",
        "3. Results depend on the computer and current system load.",
        "4. This script benchmarks data loading, not browser rendering.",
        "5. It does not measure Streamlit interaction latency.",
        "6. It does not modify or overwrite source datasets.",
        "7. Recommendations use simple prototype thresholds.",
        "",
        "END OF REPORT",
    ])

    OUTPUT_FILES["report"].write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def main():
    print("\nStarting SolarGuard Day 65...")
    print("Running dashboard data performance benchmarks...")

    performance_df, memory_df, loaded_data = run_benchmarks()

    recommendations = create_optimization_recommendations(
        performance_df,
        memory_df
    )

    summary = build_summary(
        performance_df,
        memory_df
    )

    performance_df.to_csv(
        OUTPUT_FILES["performance"],
        index=False
    )

    memory_df.to_csv(
        OUTPUT_FILES["memory"],
        index=False
    )

    recommendations.to_csv(
        OUTPUT_FILES["recommendations"],
        index=False
    )

    create_performance_plot(performance_df)

    metadata = {
        "day": 65,
        "project": "SolarGuard",
        "module": "Dashboard Performance Optimization",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "input_files": {
            name: str(path)
            for name, path in INPUT_FILES.items()
        },
        "output_files": {
            name: str(path)
            for name, path in OUTPUT_FILES.items()
        },
        "method": {
            "timer": "time.perf_counter",
            "memory_measurement": (
                "DataFrame.memory_usage(index=True, deep=True)"
            ),
            "source_files_modified": False,
        },
    }

    OUTPUT_FILES["metadata"].write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    write_report(
        performance_df,
        memory_df,
        recommendations,
        summary
    )

    print("\nDay 65 completed successfully.")
    print(f"Datasets loaded: {summary['datasets_loaded']}")
    print(f"Datasets failed: {summary['datasets_failed']}")
    print(
        "Average load time: "
        f"{summary['average_load_time_seconds']}"
    )
    print(
        "Total DataFrame memory: "
        f"{summary['total_dataframe_memory_mb']} MB"
    )

    print("\nGenerated files:")

    for name, path in OUTPUT_FILES.items():
        print(f"{name}: {path}")

    # Release temporary DataFrames after measurements.
    loaded_data.clear()
    gc.collect()


if __name__ == "__main__":
    main()
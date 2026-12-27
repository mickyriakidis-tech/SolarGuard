from pathlib import Path
from datetime import datetime, timezone
import json

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

INPUT_FILES = {
    "NOAA Pipeline": OUTPUT_DIR / "day29_noaa_unified_data_2.csv",
    "Data Validation": OUTPUT_DIR / "day30_validation_results_2.csv",
    "DBM Parameters": OUTPUT_DIR / "day31_dbm_parameters_2.json",
    "Physics Integration": OUTPUT_DIR / "day36_integrated_dbm_results_2.csv",
    "Digital Twin": OUTPUT_DIR / "day38_resource_simulation_2.csv",
    "Hybrid Risk": OUTPUT_DIR / "day39_hybrid_risk_results_2.csv",
    "Decision Gate": OUTPUT_DIR / "day49_decision_gate_results_2.csv",
    "Gate Evaluation": OUTPUT_DIR / "day61_gate_evaluation_2.csv",
    "ML Integration": OUTPUT_DIR / "day62_ml_integration_status_2.csv",
    "Physics ML Comparison": OUTPUT_DIR / "day63_model_component_comparison_2.csv",
    "Hybrid Decision Engine": OUTPUT_DIR / "day64_hybrid_decision_results_2.csv",
    "Scientific Validation": OUTPUT_DIR / "day67_scientific_validation_results_2.csv",
}

OUTPUT_FILES = {
    "inventory": OUTPUT_DIR / "day68_system_inventory_2.csv",
    "status": OUTPUT_DIR / "day68_integration_status_2.csv",
    "dependencies": OUTPUT_DIR / "day68_dependency_audit_2.csv",
    "summary": OUTPUT_DIR / "day68_final_integration_summary_2.csv",
    "plot": OUTPUT_DIR / "day68_system_integration_2.png",
    "metadata": OUTPUT_DIR / "day68_integration_metadata_2.json",
    "report": OUTPUT_DIR / "day68_integration_report_2.txt",
}


def inspect_input(name, path):
    result = {
        "module": name,
        "file_path": str(path),
        "exists": path.exists(),
        "readable": False,
        "record_count": 0,
        "column_count": 0,
        "file_size_kb": None,
        "file_type": path.suffix.lower(),
        "status": "MISSING",
        "error": None,
    }

    if not path.exists():
        result["error"] = "Input file does not exist."
        return result

    result["file_size_kb"] = round(
        path.stat().st_size / 1024, 3
    )

    try:
        if path.suffix.lower() == ".csv":
            data = pd.read_csv(path)

            result["record_count"] = int(len(data))
            result["column_count"] = int(len(data.columns))

            result["readable"] = True
            result["status"] = (
                "READABLE_NONEMPTY"
                if not data.empty
                else "READABLE_EMPTY"
            )

        elif path.suffix.lower() == ".json":
            with path.open("r", encoding="utf-8") as file:
                json.load(file)

            result["readable"] = True
            result["status"] = "READABLE_JSON"

        else:
            result["status"] = "UNSUPPORTED_FILE_TYPE"

    except Exception as exc:
        result["status"] = "READ_ERROR"
        result["error"] = str(exc)

    return result


def build_inventory():
    rows = []

    for name, path in INPUT_FILES.items():
        rows.append(inspect_input(name, path))

    return pd.DataFrame(rows)


def define_dependencies():
    return [
        {
            "module": "Data Validation",
            "dependency": "NOAA Pipeline",
            "required": True,
        },
        {
            "module": "Physics Integration",
            "dependency": "DBM Parameters",
            "required": True,
        },
        {
            "module": "Digital Twin",
            "dependency": "DBM Parameters",
            "required": True,
        },
        {
            "module": "Hybrid Risk",
            "dependency": "Physics Integration",
            "required": True,
        },
        {
            "module": "Hybrid Risk",
            "dependency": "Digital Twin",
            "required": True,
        },
        {
            "module": "Decision Gate",
            "dependency": "Hybrid Risk",
            "required": True,
        },
        {
            "module": "Gate Evaluation",
            "dependency": "Decision Gate",
            "required": True,
        },
        {
            "module": "ML Integration",
            "dependency": "Physics Integration",
            "required": True,
        },
        {
            "module": "Physics ML Comparison",
            "dependency": "ML Integration",
            "required": False,
        },
        {
            "module": "Hybrid Decision Engine",
            "dependency": "Decision Gate",
            "required": True,
        },
        {
            "module": "Scientific Validation",
            "dependency": "Hybrid Decision Engine",
            "required": True,
        },
    ]


def build_dependency_audit(inventory):
    lookup = inventory.set_index("module")["readable"].to_dict()

    dependency_rows = []

    for item in define_dependencies():
        module_available = bool(lookup.get(item["module"], False))
        dependency_available = bool(
            lookup.get(item["dependency"], False)
        )

        if module_available and dependency_available:
            status = "AVAILABLE"
        elif not item["required"]:
            status = "OPTIONAL_DEPENDENCY_MISSING"
        else:
            status = "DEPENDENCY_MISSING"

        dependency_rows.append({
            **item,
            "module_available": module_available,
            "dependency_available": dependency_available,
            "dependency_status": status,
        })

    return pd.DataFrame(dependency_rows)


def build_integration_status(inventory, dependencies):
    rows = []

    for _, item in inventory.iterrows():
        if not item["exists"]:
            status = "MISSING"
        elif not item["readable"]:
            status = "READ_ERROR"
        elif item["record_count"] == 0 and item["file_type"] == ".csv":
            status = "EMPTY"
        else:
            status = "AVAILABLE"

        rows.append({
            "module": item["module"],
            "status": status,
            "readable": bool(item["readable"]),
            "record_count": int(item["record_count"]),
        })

    status_df = pd.DataFrame(rows)

    dependency_failures = dependencies[
        dependencies["dependency_status"] == "DEPENDENCY_MISSING"
    ]

    status_df["dependency_issues"] = 0

    for _, dependency in dependency_failures.iterrows():
        mask = status_df["module"] == dependency["module"]
        status_df.loc[mask, "dependency_issues"] += 1

    status_df["integration_readiness"] = np.where(
        (status_df["status"] == "AVAILABLE")
        & (status_df["dependency_issues"] == 0),
        "READY_FOR_TESTING",
        "REVIEW_REQUIRED"
    )

    return status_df

def build_summary(inventory, dependencies, status):
    total_modules = len(inventory)

    readable_modules = int(inventory["readable"].sum())

    missing_modules = int(
        (~inventory["exists"]).sum()
    )

    dependency_failures = int(
        (
            dependencies["dependency_status"]
            == "DEPENDENCY_MISSING"
        ).sum()
    )

    ready_modules = int(
        (
            status["integration_readiness"]
            == "READY_FOR_TESTING"
        ).sum()
    )

    summary = {
        "total_modules": total_modules,
        "readable_modules": readable_modules,
        "missing_modules": missing_modules,
        "dependency_failures": dependency_failures,
        "ready_modules": ready_modules,
        "review_required_modules": (
            total_modules - ready_modules
        ),
        "integration_status": (
            "READY_FOR_SYSTEM_TESTING"
            if (
                readable_modules == total_modules
                and dependency_failures == 0
            )
            else "PARTIAL_INTEGRATION"
        ),
    }

    return pd.DataFrame([
        {"metric": key, "value": value}
        for key, value in summary.items()
    ]), summary


def create_plot(status):
    labels = status["module"].tolist()

    values = [
        1 if value == "READY_FOR_TESTING" else 0
        for value in status["integration_readiness"]
    ]

    fig, ax = plt.subplots(figsize=(12, 6))

    ax.bar(
        labels,
        values,
        edgecolor="black"
    )

    ax.set_ylim(0, 1.3)
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["Review Required", "Ready"])
    ax.set_title("SolarGuard Day 68 - Integration Readiness")
    ax.tick_params(axis="x", rotation=65)
    ax.grid(axis="y", alpha=0.25)

    for index, value in enumerate(values):
        label = "Ready" if value else "Review"
        ax.text(index, value + 0.04, label, ha="center", fontsize=8)

    plt.tight_layout()
    plt.savefig(OUTPUT_FILES["plot"], dpi=160)
    plt.close()


def write_report(inventory, dependencies, status, summary):
    lines = [
        "SOLARGUARD DAY 68 - FINAL SYSTEM INTEGRATION",
        "=" * 65,
        "",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        "",
        "INTEGRATION SUMMARY",
        "-" * 35,
    ]

    for key, value in summary.items():
        lines.append(f"{key}: {value}")

    lines.extend([
        "",
        "MODULE STATUS",
        "-" * 35,
    ])

    for _, row in status.iterrows():
        lines.append(
            f"{row['module']}: {row['status']} | "
            f"{row['integration_readiness']}"
        )

    lines.extend([
        "",
        "DEPENDENCY AUDIT",
        "-" * 35,
    ])

    for _, row in dependencies.iterrows():
        lines.append(
            f"{row['module']} -> {row['dependency']}: "
            f"{row['dependency_status']}"
        )

    lines.extend([
        "",
        "INTEGRATION LIMITATIONS",
        "-" * 35,
        "1. File readability does not prove scientific correctness.",
        "2. Dependency presence does not prove data compatibility.",
        "3. Timestamp alignment is not verified by this audit.",
        "4. CNN availability does not establish predictive accuracy.",
        "5. The Digital Twin uses hypothetical spacecraft profiles.",
        "6. The system remains a research decision-support prototype.",
        "7. No autonomous spacecraft control is performed.",
        "",
        "END OF REPORT",
    ])

    OUTPUT_FILES["report"].write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def main():
    print("\nStarting SolarGuard Day 68...")
    print("Inspecting system modules...")

    inventory = build_inventory()

    dependencies = build_dependency_audit(inventory)

    status = build_integration_status(
        inventory,
        dependencies
    )

    summary_df, summary = build_summary(
        inventory,
        dependencies,
        status
    )

    inventory.to_csv(
        OUTPUT_FILES["inventory"],
        index=False
    )

    dependencies.to_csv(
        OUTPUT_FILES["dependencies"],
        index=False
    )

    status.to_csv(
        OUTPUT_FILES["status"],
        index=False
    )

    summary_df.to_csv(
        OUTPUT_FILES["summary"],
        index=False
    )

    create_plot(status)

    metadata = {
        "day": 68,
        "project": "SolarGuard",
        "module": "Final System Integration",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "inputs": {
            name: str(path)
            for name, path in INPUT_FILES.items()
        },
        "outputs": {
            name: str(path)
            for name, path in OUTPUT_FILES.items()
        },
        "integration_type": "FILE_AND_DEPENDENCY_AUDIT",
        "timestamp_alignment_verified": False,
        "scientific_validity_verified": False,
    }

    OUTPUT_FILES["metadata"].write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    write_report(
        inventory,
        dependencies,
        status,
        summary
    )

    print("\nDay 68 completed.")
    print(f"Integration status: {summary['integration_status']}")
    print(f"Readable modules: {summary['readable_modules']}")
    print(f"Missing modules: {summary['missing_modules']}")
    print(f"Dependency failures: {summary['dependency_failures']}")
    print(f"Ready modules: {summary['ready_modules']}")

    print("\nGenerated files:")

    for name, path in OUTPUT_FILES.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
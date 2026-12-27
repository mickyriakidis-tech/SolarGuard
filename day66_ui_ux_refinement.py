from pathlib import Path
from datetime import datetime, timezone
import json

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILES = {
    "inventory": OUTPUT_DIR / "day66_ui_component_inventory_2.csv",
    "readiness": OUTPUT_DIR / "day66_ui_readiness_2.csv",
    "recommendations": OUTPUT_DIR / "day66_ui_ux_recommendations_2.csv",
    "report": OUTPUT_DIR / "day66_ui_ux_report_2.txt",
    "metadata": OUTPUT_DIR / "day66_ui_ux_metadata_2.json",
}

DASHBOARD_CANDIDATES = [
    BASE_DIR / "day41_dashboard_foundation.py",
    BASE_DIR / "day50_integrated_dashboard.py",
]

REQUIRED_COMPONENTS = [
    {
        "component": "Persistent Sidebar",
        "category": "Navigation",
        "priority": "HIGH",
        "description": "Navigation between the main SolarGuard pages.",
        "keywords": ["sidebar", "st.sidebar"],
    },
    {
        "component": "Top Status Bar",
        "category": "System Status",
        "priority": "HIGH",
        "description": "System state, date and data source information.",
        "keywords": ["status", "data source", "last update"],
    },
    {
        "component": "Central Earth Visualization",
        "category": "Visualization",
        "priority": "HIGH",
        "description": "Scientific Earth and space-weather context view.",
        "keywords": ["earth", "plotly", "scatter3d", "surface"],
    },
    {
        "component": "Solar Wind Panel",
        "category": "Telemetry",
        "priority": "HIGH",
        "description": "Solar wind speed information.",
        "keywords": ["solar wind", "speed"],
    },
    {
        "component": "IMF Bz Panel",
        "category": "Telemetry",
        "priority": "HIGH",
        "description": "Interplanetary magnetic field Bz.",
        "keywords": ["bz", "imf"],
    },
    {
        "component": "Kp Panel",
        "category": "Telemetry",
        "priority": "MEDIUM",
        "description": "Geomagnetic Kp index when a valid source is available.",
        "keywords": ["kp index", "kp"],
    },
    {
        "component": "Data Quality Panel",
        "category": "Data Quality",
        "priority": "HIGH",
        "description": "Timestamp, missing-data and validation status.",
        "keywords": ["data quality", "validation"],
    },
    {
        "component": "Forecast Uncertainty Panel",
        "category": "Uncertainty",
        "priority": "HIGH",
        "description": "Clear uncertainty and evidence limitations.",
        "keywords": ["uncertainty", "confidence"],
    },
    {
        "component": "Space Weather Timeline",
        "category": "Historical Analysis",
        "priority": "HIGH",
        "description": "Historical solar wind and magnetic field charts.",
        "keywords": ["timeline", "historical"],
    },
    {
        "component": "CME Analysis",
        "category": "Physics",
        "priority": "HIGH",
        "description": "DBM scenario and CME propagation information.",
        "keywords": ["cme", "dbm", "propagation"],
    },
    {
        "component": "Digital Twin",
        "category": "Simulation",
        "priority": "HIGH",
        "description": "Hypothetical spacecraft resource simulation.",
        "keywords": ["digital twin", "battery", "memory", "radiation"],
    },
    {
        "component": "Risk Analysis",
        "category": "Decision Support",
        "priority": "HIGH",
        "description": "Hybrid risk score and component contributions.",
        "keywords": ["risk analysis", "risk score"],
    },
    {
        "component": "Decision Confidence Gate",
        "category": "Decision Support",
        "priority": "HIGH",
        "description": "Confidence state, action and decision status.",
        "keywords": ["confidence gate", "recommended_action"],
    },
    {
        "component": "Decision History",
        "category": "Audit",
        "priority": "MEDIUM",
        "description": "Historical Gate outputs and decision audit.",
        "keywords": ["decision history", "decision audit"],
    },
    {
        "component": "Experiments and Results",
        "category": "Research",
        "priority": "MEDIUM",
        "description": "Scientific comparison and experiment results.",
        "keywords": ["experiments", "benchmark", "ablation"],
    },
    {
        "component": "Reports",
        "category": "Research",
        "priority": "MEDIUM",
        "description": "Generated research reports and metadata.",
        "keywords": ["reports", "download_button"],
    },
    {
        "component": "AI Assistant",
        "category": "AI",
        "priority": "HIGH",
        "description": "Grounded SolarGuard question-answer interface.",
        "keywords": ["ai assistant", "chat_input", "chat_message"],
    },
]


def find_dashboard_file():
    for path in DASHBOARD_CANDIDATES:
        if path.exists():
            return path

    return None


def inspect_dashboard(path):
    if path is None:
        return None, "DASHBOARD_FILE_NOT_FOUND"

    try:
        source = path.read_text(encoding="utf-8")
        return source, "READ_SUCCESS"
    except Exception as exc:
        return None, f"READ_ERROR: {exc}"


def build_component_inventory(source):
    rows = []

    for component in REQUIRED_COMPONENTS:
        if source is None:
            found = False
            matched = []
        else:
            source_lower = source.lower()
            matched = [
                keyword
                for keyword in component["keywords"]
                if keyword.lower() in source_lower
            ]
            found = len(matched) > 0

        rows.append({
            "component": component["component"],
            "category": component["category"],
            "priority": component["priority"],
            "detected_in_source": found,
            "matched_keywords": ";".join(matched),
            "description": component["description"],
        })

    return pd.DataFrame(rows)


def build_readiness(inventory, source_status):
    rows = []

    for _, component in inventory.iterrows():
        if source_status != "READ_SUCCESS":
            status = "NOT_INSPECTED"
        elif component["detected_in_source"]:
            status = "KEYWORD_DETECTED_REQUIRES_MANUAL_REVIEW"
        else:
            status = "NOT_DETECTED"

        rows.append({
            "component": component["component"],
            "priority": component["priority"],
            "readiness_status": status,
            "verification_method": "SOURCE_KEYWORD_SCAN",
        })

    return pd.DataFrame(rows)


def build_recommendations(readiness):
    rows = []

    for _, item in readiness.iterrows():
        if item["readiness_status"] == "NOT_DETECTED":
            recommendation = (
                "Review the dashboard source and add this component "
                "if it is not already implemented."
            )
        elif item["readiness_status"] == "NOT_INSPECTED":
            recommendation = (
                "Provide the current dashboard source file "
                "for inspection."
            )
        else:
            recommendation = (
                "Verify that the component renders correctly, "
                "uses real data and handles missing inputs."
            )

        rows.append({
            "component": item["component"],
            "priority": item["priority"],
            "recommendation": recommendation,
        })

    return pd.DataFrame(rows)

def write_report(
    dashboard_path,
    source_status,
    inventory,
    readiness,
    recommendations
):
    detected = int(inventory["detected_in_source"].sum())

    lines = [
        "SOLARGUARD DAY 66 - UI/UX REFINEMENT",
        "=" * 55,
        "",
        f"Generated UTC: {datetime.now(timezone.utc).isoformat()}",
        f"Dashboard file: {dashboard_path}",
        f"Source inspection: {source_status}",
        "",
        "COMPONENT INVENTORY",
        "-" * 35,
        f"Required components: {len(inventory)}",
        f"Components with detected keywords: {detected}",
        "",
    ]

    for _, row in readiness.iterrows():
        lines.append(
            f"{row['component']}: {row['readiness_status']}"
        )

    lines.extend([
        "",
        "UI/UX RECOMMENDATIONS",
        "-" * 35,
    ])

    for _, row in recommendations.iterrows():
        lines.append(
            f"{row['priority']} - {row['component']}: "
            f"{row['recommendation']}"
        )

    lines.extend([
        "",
        "DESIGN REQUIREMENTS",
        "-" * 35,
        "1. Dark navy mission-control visual theme.",
        "2. Persistent left navigation sidebar.",
        "3. Compact top system status bar.",
        "4. Central scientific Earth visualization.",
        "5. Compact space-weather telemetry panels.",
        "6. Historical charts and risk analysis.",
        "7. Digital Twin resource simulation panels.",
        "8. Decision Confidence Gate and decision history.",
        "9. Dedicated SolarGuard AI Assistant interface.",
        "10. Responsive layout and readable typography.",
        "",
        "SCIENTIFIC DISPLAY REQUIREMENTS",
        "-" * 35,
        "1. Distinguish measured data from simulated values.",
        "2. Show unavailable values as N/A.",
        "3. Do not invent Kp measurements or satellite coordinates.",
        "4. Display uncertainty and data-quality limitations.",
        "5. Keep human operator authority explicit.",
        "",
        "LIMITATIONS",
        "-" * 35,
        "This script performs a keyword scan of dashboard source.",
        "Keyword detection does not prove that a component works.",
        "Visual appearance requires manual browser inspection.",
        "",
        "END OF REPORT",
    ])

    OUTPUT_FILES["report"].write_text(
        "\n".join(lines),
        encoding="utf-8"
    )


def main():
    print("\nStarting SolarGuard Day 66...")
    print("Inspecting dashboard UI components...")

    dashboard_path = find_dashboard_file()
    source, source_status = inspect_dashboard(dashboard_path)

    inventory = build_component_inventory(source)

    readiness = build_readiness(
        inventory,
        source_status
    )

    recommendations = build_recommendations(readiness)

    inventory.to_csv(
        OUTPUT_FILES["inventory"],
        index=False
    )

    readiness.to_csv(
        OUTPUT_FILES["readiness"],
        index=False
    )

    recommendations.to_csv(
        OUTPUT_FILES["recommendations"],
        index=False
    )

    write_report(
        dashboard_path,
        source_status,
        inventory,
        readiness,
        recommendations
    )

    metadata = {
        "day": 66,
        "project": "SolarGuard",
        "module": "UI/UX Refinement",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "dashboard_file": (
            str(dashboard_path)
            if dashboard_path else None
        ),
        "source_status": source_status,
        "required_components": len(inventory),
        "keyword_detected_components": int(
            inventory["detected_in_source"].sum()
        ),
        "inspection_type": "STATIC_SOURCE_KEYWORD_SCAN",
        "visual_verification_completed": False,
        "limitations": [
            "Keyword detection does not prove functionality.",
            "No browser rendering test is performed.",
            "No dashboard source file is modified.",
        ],
    }

    OUTPUT_FILES["metadata"].write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8"
    )

    print("\nDay 66 completed successfully.")
    print(f"Dashboard inspected: {dashboard_path}")
    print(f"Source status: {source_status}")
    print(
        "Detected components: "
        f"{metadata['keyword_detected_components']}/"
        f"{metadata['required_components']}"
    )

    print("\nGenerated files:")

    for name, path in OUTPUT_FILES.items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
from pathlib import Path
from datetime import datetime, timezone
import json

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

DBM_FILE = OUTPUT_DIR / "day36_integrated_dbm_results_2.csv"
NOAA_FILE = OUTPUT_DIR / "day29_noaa_unified_data_2.csv"
VALIDATION_FILE = OUTPUT_DIR / "day30_validation_results_2.csv"
RISK_FILE = OUTPUT_DIR / "day39_hybrid_risk_results_2.csv"
SCENARIO_FILE = OUTPUT_DIR / "day33_cme_scenarios_2.csv"

OUTPUT_FILE = OUTPUT_DIR / "day94_physics_interface_2.csv"
METADATA_FILE = OUTPUT_DIR / "day94_physics_metadata_2.json"
REPORT_FILE = OUTPUT_DIR / "day94_physics_interface_report_2.txt"

SOLAR_RADIUS_KM = 695700.0

COLUMN_CANDIDATES = {
    "time_hours": [
        "time_hours",
        "elapsed_hours",
        "time"
    ],
    "velocity_km_s": [
        "velocity_km_s",
        "cme_velocity_km_s",
        "velocity",
        "speed"
    ],
    "distance_km": [
        "distance_km",
        "cme_distance_km"
    ],
    "distance_solar_radii": [
        "distance_solar_radii",
        "distance_rsun"
    ],
    "solar_wind_speed": [
        "speed",
        "proton_speed",
        "solar_wind_speed"
    ],
    "imf_bz": [
        "bz_gsm",
        "bz",
        "imf_bz"
    ]
}


def load_csv(path, required=False):
    if not path.exists():
        if required:
            raise FileNotFoundError(
                f"Required input file not found: {path}"
            )

        return pd.DataFrame(), "MISSING"

    try:
        data = pd.read_csv(path)

        if data.empty:
            return data, "EMPTY"

        return data, "LOADED"

    except Exception as error:
        if required:
            raise RuntimeError(
                f"Could not read required file {path}: {error}"
            ) from error

        return pd.DataFrame(), f"READ_ERROR: {error}"


def find_column(data, candidates):
    if data.empty:
        return None

    lookup = {
        str(column).strip().lower(): column
        for column in data.columns
    }

    for candidate in candidates:
        key = candidate.strip().lower()

        if key in lookup:
            return lookup[key]

    return None


def get_numeric_series(data, candidates):
    column = find_column(data, candidates)

    if column is None:
        return pd.Series(
            np.nan,
            index=data.index,
            dtype="float64"
        ), None

    values = pd.to_numeric(
        data[column],
        errors="coerce"
    )

    return values, str(column)


def load_all_sources():
    dbm, dbm_status = load_csv(
        DBM_FILE,
        required=True
    )

    noaa, noaa_status = load_csv(NOAA_FILE)
    validation, validation_status = load_csv(
        VALIDATION_FILE
    )
    risk, risk_status = load_csv(RISK_FILE)
    scenarios, scenario_status = load_csv(
        SCENARIO_FILE
    )

    return {
        "dbm": dbm,
        "noaa": noaa,
        "validation": validation,
        "risk": risk,
        "scenarios": scenarios
    }, {
        "dbm": dbm_status,
        "noaa": noaa_status,
        "validation": validation_status,
        "risk": risk_status,
        "scenarios": scenario_status
    }


def build_dbm_interface(dbm):
    time_values, time_column = get_numeric_series(
        dbm,
        COLUMN_CANDIDATES["time_hours"]
    )

    velocity_values, velocity_column = get_numeric_series(
        dbm,
        COLUMN_CANDIDATES["velocity_km_s"]
    )

    distance_km_values, distance_km_column = get_numeric_series(
        dbm,
        COLUMN_CANDIDATES["distance_km"]
    )

    distance_rsun_values, distance_rsun_column = get_numeric_series(
        dbm,
        COLUMN_CANDIDATES["distance_solar_radii"]
    )

    if distance_km_column is not None:
        distance_values = distance_km_values
        distance_source = "DISTANCE_KM"

    elif distance_rsun_column is not None:
        distance_values = (
            distance_rsun_values * SOLAR_RADIUS_KM
        )
        distance_source = "DISTANCE_SOLAR_RADII_CONVERTED"

    else:
        distance_values = pd.Series(
            np.nan,
            index=dbm.index,
            dtype="float64"
        )
        distance_source = "DISTANCE_COLUMN_NOT_FOUND"

    result = pd.DataFrame({
        "record_index": np.arange(len(dbm)),
        "time_hours": time_values,
        "cme_velocity_km_s": velocity_values,
        "cme_distance_km": distance_values
    })

    result["distance_conversion_source"] = distance_source

    result["physics_record_valid"] = (
        result["time_hours"].notna()
        & result["cme_velocity_km_s"].notna()
        & result["cme_distance_km"].notna()
    )

    result["physics_source"] = "Day36 DBM simulation"

    source_columns = {
        "time_column": time_column,
        "velocity_column": velocity_column,
        "distance_km_column": distance_km_column,
        "distance_solar_radii_column": distance_rsun_column
    }

    return result, source_columns


def calculate_noaa_context(noaa):
    if noaa.empty:
        return {
            "available": False,
            "record_count": 0,
            "mean_solar_wind_km_s": None,
            "mean_imf_bz_nt": None,
            "source_columns": {}
        }

    wind, wind_column = get_numeric_series(
        noaa,
        COLUMN_CANDIDATES["solar_wind_speed"]
    )

    bz, bz_column = get_numeric_series(
        noaa,
        COLUMN_CANDIDATES["imf_bz"]
    )

    return {
        "available": True,
        "record_count": int(len(noaa)),
        "mean_solar_wind_km_s": (
            float(wind.mean()) if wind.notna().any() else None
        ),
        "mean_imf_bz_nt": (
            float(bz.mean()) if bz.notna().any() else None
        ),
        "source_columns": {
            "solar_wind": wind_column,
            "imf_bz": bz_column
        }
    }

def calculate_validation_context(validation):
    if validation.empty:
        return {
            "available": False,
            "record_count": 0,
            "valid_record_fraction": None,
            "validation_status_counts": {}
        }

    status_column = find_column(
        validation,
        ["validation_status", "status"]
    )

    valid_column = find_column(
        validation,
        ["valid_record", "complete_record"]
    )

    valid_fraction = None

    if valid_column is not None:
        values = validation[valid_column]

        if values.dtype == object:
            normalized = values.astype(str).str.lower().str.strip()
            valid_values = normalized.isin(
                ["true", "1", "yes", "valid"]
            )
        else:
            valid_values = values.fillna(0).astype(bool)

        valid_fraction = float(valid_values.mean())

    status_counts = {}

    if status_column is not None:
        status_counts = {
            str(key): int(value)
            for key, value in validation[
                status_column
            ].value_counts(dropna=False).items()
        }

    return {
        "available": True,
        "record_count": int(len(validation)),
        "valid_record_fraction": valid_fraction,
        "validation_status_counts": status_counts
    }


def calculate_risk_context(risk):
    if risk.empty:
        return {
            "available": False,
            "record_count": 0,
            "mean_risk_score": None,
            "risk_column": None
        }

    risk_values, risk_column = get_numeric_series(
        risk,
        ["risk_score", "hybrid_risk_score", "total_risk"]
    )

    mean_score = None

    if risk_values.notna().any():
        mean_score = float(risk_values.mean())

    return {
        "available": True,
        "record_count": int(len(risk)),
        "mean_risk_score": mean_score,
        "risk_column": risk_column
    }


def calculate_scenario_context(scenarios):
    if scenarios.empty:
        return {
            "available": False,
            "record_count": 0,
            "scenario_column": None,
            "scenario_names": []
        }

    scenario_column = find_column(
        scenarios,
        ["scenario", "scenario_name", "case", "label"]
    )

    names = []

    if scenario_column is not None:
        names = [
            str(value)
            for value in scenarios[scenario_column]
            .dropna()
            .unique()
        ]

    return {
        "available": True,
        "record_count": int(len(scenarios)),
        "scenario_column": (
            str(scenario_column)
            if scenario_column is not None
            else None
        ),
        "scenario_names": names
    }


def attach_global_context(
    physics,
    noaa_context,
    validation_context,
    risk_context,
    scenario_context
):
    result = physics.copy()

    result["global_noaa_mean_wind_km_s"] = (
        noaa_context["mean_solar_wind_km_s"]
    )

    result["global_noaa_mean_imf_bz_nt"] = (
        noaa_context["mean_imf_bz_nt"]
    )

    result["global_validation_valid_fraction"] = (
        validation_context["valid_record_fraction"]
    )

    result["global_mean_risk_score"] = (
        risk_context["mean_risk_score"]
    )

    result["available_cme_scenario_count"] = (
        scenario_context["record_count"]
    )

    result["context_alignment"] = (
        "GLOBAL_SUMMARIES_NOT_TIME_ALIGNED"
    )

    return result


def build_metadata(
    sources,
    source_status,
    source_columns,
    physics,
    noaa_context,
    validation_context,
    risk_context,
    scenario_context
):
    return {
        "module": "SolarGuard Unified Physics Data Interface",
        "created_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "source_status": source_status,
        "source_columns_detected": source_columns,
        "source_record_counts": {
            name: int(len(data))
            for name, data in sources.items()
        },
        "physics_records": int(len(physics)),
        "valid_physics_records": int(
            physics["physics_record_valid"].sum()
        ),
        "noaa_context": noaa_context,
        "validation_context": validation_context,
        "risk_context": risk_context,
        "scenario_context": scenario_context,
        "units": {
            "time": "hours from simulation start",
            "velocity": "km/s",
            "distance": "km",
            "solar_wind_speed": "km/s",
            "imf_bz": "nT"
        },
        "scientific_limitations": [
            "The DBM is a simplified CME propagation simulation.",
            "NOAA historical measurements are not automatically "
            "aligned with the simulated CME timeline.",
            "Global NOAA means are contextual summaries only.",
            "Risk values are inherited from the existing prototype.",
            "Risk values are not calibrated probabilities.",
            "CME scenario records are not independent observations.",
            "This interface does not generate operational forecasts.",
            "This interface does not control spacecraft."
        ]
    }


def create_report(metadata, result):
    lines = [
        "SOLARGUARD UNIFIED PHYSICS INTERFACE REPORT",
        "=" * 55,
        f"Created UTC: {metadata['created_utc']}",
        "",
        "PHYSICS DATA",
        "-" * 55,
        f"DBM records: {metadata['physics_records']}",
        f"Valid DBM records: {metadata['valid_physics_records']}",
        "",
        "SOURCE AVAILABILITY",
        "-" * 55
    ]

    for name, status in metadata["source_status"].items():
        lines.append(f"{name}: {status}")

    lines.extend([
        "",
        "GLOBAL CONTEXT",
        "-" * 55,
        f"NOAA records: {metadata['noaa_context']['record_count']}",
        (
            "Mean solar wind speed: "
            f"{metadata['noaa_context']['mean_solar_wind_km_s']}"
        ),
        (
            "Mean IMF Bz: "
            f"{metadata['noaa_context']['mean_imf_bz_nt']}"
        ),
        (
            "Validation valid fraction: "
            f"{metadata['validation_context']['valid_record_fraction']}"
        ),
        (
            "Mean risk score: "
            f"{metadata['risk_context']['mean_risk_score']}"
        ),
        (
            "CME scenario records: "
            f"{metadata['scenario_context']['record_count']}"
        ),
        "",
        "OUTPUT",
        "-" * 55,
        f"Output records: {len(result)}",
        f"Output columns: {len(result.columns)}",
        "",
        "SCIENTIFIC LIMITATIONS",
        "-" * 55
    ])

    lines.extend(
        metadata["scientific_limitations"]
    )

    lines.extend([
        "",
        "INTERPRETATION",
        "-" * 55,
        "This interface standardizes selected DBM fields.",
        "It adds global context summaries without claiming",
        "that historical observations are time-aligned with",
        "the simulated CME timeline.",
        "",
        "The output is an integration data product, not a",
        "validated space-weather prediction."
    ])

    return "\n".join(lines)


def run():
    sources, source_status = load_all_sources()

    physics, source_columns = build_dbm_interface(
        sources["dbm"]
    )

    noaa_context = calculate_noaa_context(
        sources["noaa"]
    )

    validation_context = calculate_validation_context(
        sources["validation"]
    )

    risk_context = calculate_risk_context(
        sources["risk"]
    )

    scenario_context = calculate_scenario_context(
        sources["scenarios"]
    )

    result = attach_global_context(
        physics,
        noaa_context,
        validation_context,
        risk_context,
        scenario_context
    )

    result.to_csv(
        OUTPUT_FILE,
        index=False
    )

    metadata = build_metadata(
        sources,
        source_status,
        source_columns,
        physics,
        noaa_context,
        validation_context,
        risk_context,
        scenario_context
    )

    with open(
        METADATA_FILE,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            metadata,
            file,
            indent=4,
            allow_nan=False
        )

    report = create_report(metadata, result)

    REPORT_FILE.write_text(
        report,
        encoding="utf-8"
    )

    print("Unified Physics Interface completed.")
    print(f"DBM records: {len(result)}")
    print(
        "Valid DBM records: "
        f"{metadata['valid_physics_records']}"
    )
    print(f"CSV output: {OUTPUT_FILE}")
    print(f"Metadata: {METADATA_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    run()

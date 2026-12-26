import sys
from pathlib import Path
_R = str(Path(__file__).resolve().parents[1])
if _R not in sys.path:
 sys.path.insert(0, _R)

from pathlib import Path
from datetime import datetime, timezone

import requests
import pandas as pd


BASE_DIR = Path(__file__).resolve().parents[1]
OUTPUT_DIR = BASE_DIR / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)

WIND_URL = (
    "https://services.swpc.noaa.gov/products/"
    "solar-wind/plasma-1-hour.json"
)

MAG_URL = (
    "https://services.swpc.noaa.gov/products/"
    "solar-wind/mag-1-hour.json"
)

OUTPUT_FILE = OUTPUT_DIR / "day60_noaa_provider_2.csv"
REPORT_FILE = OUTPUT_DIR / "day60_api_test_report_2.txt"


class NOAAProvider:

    def __init__(self, timeout=30):
        self.timeout = timeout

    def fetch(self, url):
        response = requests.get(
            url,
            timeout=self.timeout,
            headers={"User-Agent": "SolarGuard-Research/1.0"}
        )
        response.raise_for_status()
        return response.json()

    def parse(self, raw):
        if not isinstance(raw, list) or not raw:
            raise ValueError("Unexpected NOAA response.")

        if isinstance(raw[0], list):
            return pd.DataFrame(
                raw[1:],
                columns=raw[0]
            )

        if isinstance(raw[0], dict):
            return pd.DataFrame(raw)

        raise ValueError("Unsupported NOAA data format.")

    def get_wind(self):
        raw = self.fetch(WIND_URL)
        df = self.parse(raw)

        required = ["time_tag", "speed"]

        for column in required:
            if column not in df.columns:
                raise ValueError(
                    f"Solar wind field missing: {column}"
                )

        df = df[required].copy()
        df["speed"] = pd.to_numeric(
            df["speed"], errors="coerce"
        )
        df["time_tag"] = pd.to_datetime(
            df["time_tag"], utc=True, errors="coerce"
        )

        return df.dropna(subset=["time_tag"])

    def get_magnetic_field(self):
        raw = self.fetch(MAG_URL)
        df = self.parse(raw)

        required = ["time_tag", "bz_gsm"]

        for column in required:
            if column not in df.columns:
                raise ValueError(
                    f"Magnetic field missing: {column}"
                )

        df = df[required].copy()
        df["bz_gsm"] = pd.to_numeric(
            df["bz_gsm"], errors="coerce"
        )
        df["time_tag"] = pd.to_datetime(
            df["time_tag"], utc=True, errors="coerce"
        )

        return df.dropna(subset=["time_tag"])


def main():

    provider = NOAAProvider()

    report = []
    wind = pd.DataFrame()
    magnetic = pd.DataFrame()

    try:
        wind = provider.get_wind()
        report.append("Solar Wind API: SUCCESS")
    except Exception as error:
        report.append(f"Solar Wind API: FAILED - {error}")

    try:
        magnetic = provider.get_magnetic_field()
        report.append("IMF API: SUCCESS")
    except Exception as error:
        report.append(f"IMF API: FAILED - {error}")

    if wind.empty or magnetic.empty:
        report.append(
            "Combined dataset not created: "
            "one or both sources are unavailable."
        )

    else:
        wind = wind.sort_values("time_tag")
        magnetic = magnetic.sort_values("time_tag")

        combined = pd.merge_asof(
            wind,
            magnetic,
            on="time_tag",
            direction="nearest",
            tolerance=pd.Timedelta("60s")
        )

        combined["source"] = "NOAA_SWPC"
        combined["retrieved_at_utc"] = datetime.now(
            timezone.utc
        ).isoformat()

        combined["complete_record"] = (
            combined["speed"].notna()
            & combined["bz_gsm"].notna()
        )

        combined.to_csv(OUTPUT_FILE, index=False)

        report.append(
            f"Combined records: {len(combined)}"
        )
        report.append(
            f"Complete records: "
            f"{combined['complete_record'].sum()}"
        )
        report.append(f"Output: {OUTPUT_FILE}")

    report_text = "\n".join(report)

    REPORT_FILE.write_text(
        report_text,
        encoding="utf-8"
    )

    print(report_text)
    print("\nDAY 60 FINISHED")


if __name__ == "__main__":
    main()
import csv
import json
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen


def parse_utc(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


class TideProvider(ABC):
    @abstractmethod
    def tide_level(self, acquired_at_utc: str) -> dict:
        pass


class ManualCsvTideProvider(TideProvider):
    def __init__(self, csv_path: str | Path) -> None:
        self.csv_path = Path(csv_path)
        self.rows: list[tuple[datetime, float, str]] = []
        self._load()

    def _load(self) -> None:
        if not self.csv_path.exists():
            return
        with self.csv_path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            required = {"datetime_utc", "tide_level_m"}
            if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                raise ValueError(
                    "Manual tide CSV requires datetime_utc and tide_level_m columns"
                )
            for row in reader:
                if not row["datetime_utc"].strip():
                    continue
                level = row["tide_level_m"].strip()
                if not level:
                    continue
                source = row.get("tide_source", "").strip() or "manual_csv"
                self.rows.append((parse_utc(row["datetime_utc"]), float(level), source))
        self.rows.sort(key=lambda item: item[0])

    def tide_level(self, acquired_at_utc: str) -> dict:
        if not self.rows:
            return {
                "tide_level_m": None,
                "tide_source": "manual_csv_missing",
                "tide_status": "unavailable",
            }

        target = parse_utc(acquired_at_utc)
        before = None
        after = None
        for row in self.rows:
            if row[0] <= target:
                before = row
            if row[0] >= target:
                after = row
                break

        if before is None:
            return {
                "tide_level_m": None,
                "tide_source": "manual_csv_missing",
                "tide_status": "outside_coverage",
            }
        if after is None:
            return {
                "tide_level_m": None,
                "tide_source": "manual_csv_missing",
                "tide_status": "outside_coverage",
            }

        if before[0] == after[0]:
            level, source = before[1], before[2]
        else:
            total_seconds = (after[0] - before[0]).total_seconds()
            elapsed_seconds = (target - before[0]).total_seconds()
            fraction = elapsed_seconds / total_seconds
            level = before[1] + (after[1] - before[1]) * fraction
            source = before[2]

        return {
            "tide_level_m": round(level, 4),
            "tide_source": source,
            "tide_status": "interpolated",
        }


class PyTmdTideProvider(TideProvider):
    def tide_level(self, acquired_at_utc: str) -> dict:
        model_directory = os.getenv("PYTMD_MODEL_DIR")
        if not model_directory:
            return {
                "tide_level_m": None,
                "tide_source": "pytmd_unconfigured",
                "tide_status": "unavailable",
            }
        try:
            import pyTMD
        except ImportError:
            return {
                "tide_level_m": None,
                "tide_source": "pytmd_missing",
                "tide_status": "unavailable",
            }

        raise RuntimeError(
            "pyTMD model integration is not configured. "
            "Provide a concrete pyTMD model adapter before live estimates."
        )


class WebTideProvider(TideProvider):
    def __init__(self, latitude: float, longitude: float, api_url: str | None = None) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.api_url = api_url or os.getenv("TIDE_API_URL")

    def tide_level(self, acquired_at_utc: str) -> dict:
        if not self.api_url:
            return {
                "tide_level_m": None,
                "tide_source": "web_api_unconfigured",
                "tide_status": "unavailable",
            }
        query = urlencode({
            "datetime": acquired_at_utc,
            "latitude": self.latitude,
            "longitude": self.longitude,
        })
        with urlopen(f"{self.api_url}?{query}", timeout=15) as response:
            payload = json.loads(response.read().decode("utf-8"))
        level = payload.get("tide_level_m")
        if level is None:
            level = payload.get("height")
        if level is None:
            raise ValueError("Tide API response has no tide_level_m or height field")
        return {
            "tide_level_m": float(level),
            "tide_source": payload.get("tide_source", "web_api"),
            "tide_status": "estimated",
        }


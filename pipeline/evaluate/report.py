import json
from pathlib import Path


def generate_phase10_report(output: Path) -> dict:
    mapping_path = Path("docs/results/mapping_results.json")
    channel_path = Path("docs/results/channel_samples.json")
    change_path = Path("docs/results/change_priority_demo.json")

    mapping = json.loads(mapping_path.read_text(encoding="utf-8")) if mapping_path.exists() else {
        "status": "missing",
    }
    channel = json.loads(channel_path.read_text(encoding="utf-8")) if channel_path.exists() else {
        "status": "missing",
    }
    changes = json.loads(change_path.read_text(encoding="utf-8")) if change_path.exists() else {
        "status": "missing",
    }

    report = {
        "status": "partial",
        "mapping": {
            "status": mapping.get("status"),
            "note": "No mapping accuracy is reported until held-out labels exist.",
        },
        "channel": {
            "status": channel.get("status"),
            "note": "Channel figure is synthetic unless status is real.",
        },
        "change_priority": {
            "status": changes.get("status"),
            "note": "No real change or alert claim is reported.",
        },
        "limitations": [
            "10 m Sentinel-2 resolution",
            "Cloud and shadow uncertainty",
            "Tide data currently unavailable",
            "No reference labels",
            "No processed real change series",
            "No causal inference",
        ],
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    print(json.dumps(generate_phase10_report(Path("docs/results/phase10_report.json")), indent=2))

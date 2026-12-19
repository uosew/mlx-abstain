"""Download the pinned SKAB benchmark; no third-party data is bundled."""

import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

REVISION = "b2c0d46c2971dcbfe71e26087b6d231998bb91c2"
BASE = f"https://raw.githubusercontent.com/waico/SKAB/{REVISION}/data/"
FILES = {"normal.csv": "anomaly-free/anomaly-free.csv"}
for group, count in (("valve1", 15), ("valve2", 3), ("other", 14)):
    FILES.update({f"{group}_{i}.csv": f"{group}/{i}.csv" for i in range(1, count + 1)})


def download(destination):
    destination.mkdir(parents=True, exist_ok=True)
    hashes = {}
    manifest = (
        Path(__file__).resolve().parents[1]
        / "results"
        / "industrial_data_manifest.json"
    )
    expected = json.loads(manifest.read_text()) if manifest.exists() else {}
    for name, path in FILES.items():
        with urlopen(BASE + path, timeout=60) as response:
            data = response.read()
        if not data.startswith(b"datetime;"):
            raise ValueError(f"unexpected data format: {name}")
        hashes[name] = hashlib.sha256(data).hexdigest()
        if name in expected and hashes[name] != expected[name]:
            raise ValueError(f"SHA-256 mismatch: {name}")
        (destination / name).write_bytes(data)
    (destination / "manifest.json").write_text(json.dumps(hashes, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--data", type=Path, required=True)
    download(p.parse_args().data)

"""Check the public release and its per-camera files using only the Python standard library."""
import argparse
from datetime import date
import json
from pathlib import Path
import re


def check_catalog(root):
    dataset = json.loads((root / "cameras.json").read_bytes())
    cameras = dataset["cameras"]
    revision = dataset["sourceCommit"]
    day = date.fromisoformat(dataset["exportedAt"]).isoformat()
    if not re.fullmatch(r"[0-9a-f]{8}", revision) or dataset["release"] != f"{day}-{revision}":
        raise ValueError("release must identify the export date and exact source revision")
    ids = [camera["id"] for camera in cameras]
    if not ids or len(ids) != dataset["count"] or len(set(ids)) != len(ids):
        raise ValueError("camera count or unique ID inventory does not match the catalog")
    files = {p.stem: p for p in (root / "cameras").glob("*.json")}
    if set(ids) != files.keys():
        raise ValueError("camera files must exactly match the aggregate inventory")
    header = {k: v for k, v in dataset.items() if k not in ("cameras", "count")}
    total_modes = 0
    for camera in cameras:
        ident = camera["id"]
        if json.loads(files[ident].read_bytes()) != {**header, "camera": camera}:
            raise ValueError(f"{ident}: individual file differs from aggregate record or release header")
        rates = [m["maxFps"] for m in camera["modes"] if m["maxFps"] is not None]
        if camera["maxFps"] != max(rates, default=None):
            raise ValueError(f"{ident}: camera maximum differs from the published mode maxima")
        total_modes += len(camera["modes"])
    return f"{dataset['release']}: {len(ids)} cameras, {total_modes} modes"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        print(check_catalog(args.root))
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f"Camera catalog check failed: {error}\n")

"""Check the public release and its per-camera files using only the Python standard library."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit

from glossary import index_vocabulary, manufacturer_values, mode_feature_tags, unmapped_values


def check_glossary(root, cameras):
    registry = json.loads((root / "parameters.json").read_bytes())
    if registry["format"] != 1 or not registry["terms"]:
        raise ValueError("unsupported or empty parameter glossary")
    ids = set()
    fields = set()

    def present(path):
        nodes = cameras
        for part in path.split("."):
            key = part.removesuffix("[]")
            values = [node[key] for node in nodes if isinstance(node, dict) and key in node]
            if not values:
                return False
            nodes = [child for value in values if isinstance(value, list) for child in value] if part.endswith("[]") else values
        return True

    for term in registry["terms"]:
        ident = term["id"]
        if not re.fullmatch(r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*", ident) or ident in ids:
            raise ValueError(f"invalid or duplicate glossary identifier {ident}")
        ids.add(ident)
        if not term["label"].strip() or not term["definition"].strip() or not term["fields"]:
            raise ValueError(f"incomplete glossary term {ident}")
        for path in term["fields"]:
            if path in fields or not present(path):
                raise ValueError(f"{ident}: duplicate or unknown public field {path}")
            fields.add(path)

    vocabulary = json.loads((root / "parameter-values.json").read_bytes())
    if vocabulary["format"] != 1 or not vocabulary["terms"]:
        raise ValueError("unsupported or empty manufacturer vocabulary")
    for camera in cameras:
        for row, mode in enumerate(camera["modes"]):
            missing = {f"modes[].{key}" for key in mode} - fields
            if missing:
                raise ValueError(f"{camera['id']} mode {row + 1}: missing glossary fields {sorted(missing)}")
            unknown = mode_feature_tags(mode) - ids
            if unknown:
                raise ValueError(f"{camera['id']} mode {row + 1}: undefined feature tag {sorted(unknown)}")

    observed = {key for camera in cameras for key in manufacturer_values(camera)}
    orphaned = index_vocabulary(vocabulary).keys() - observed
    if orphaned:
        raise ValueError(f"manufacturer selectors match no exact camera, field and value: {sorted(orphaned)}")
    for term in vocabulary["terms"]:
        ident = term["id"]
        if ident in ids or not re.fullmatch(r"[a-z][a-z0-9-]*\.[a-z][a-z0-9-]*", ident):
            raise ValueError(f"duplicate or invalid manufacturer term {ident}")
        ids.add(ident)
        if not all(term.get(key) for key in ("manufacturer", "label", "definition", "matches", "sources")):
            raise ValueError(f"incomplete manufacturer term {ident}")
        for source in term["sources"]:
            url = urlsplit(source["url"])
            if url.scheme != "https" or not url.hostname or not source["title"].strip():
                raise ValueError(f"{ident}: missing manufacturer term citation")


def report_new_values(root, base):
    """Free-text values can be legitimate without a vendor tag. Flag additions for review."""
    def previous(name):
        data = subprocess.check_output(["git", "-C", str(root), "show", f"{base}:{name}"])
        return json.loads(data)

    before = unmapped_values(previous("cameras.json")["cameras"], previous("parameter-values.json"))
    after = unmapped_values(json.loads((root / "cameras.json").read_bytes())["cameras"],
                            json.loads((root / "parameter-values.json").read_bytes()))
    for maker, field, value in sorted(after.keys() - before.keys()):
        examples = ", ".join(after[(maker, field, value)][:3])
        print(f"Glossary review: {maker} {field} gained {value!r} ({examples}).")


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
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", ident) for ident in ids):
        raise ValueError("camera IDs must be safe URL path segments")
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
    check_glossary(root, cameras)
    return f"{dataset['release']}: {len(ids)} cameras, {total_modes} modes"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=Path(__file__).resolve().parents[1])
    parser.add_argument("--base", help="compare vendor values to this Git revision")
    args = parser.parse_args()
    try:
        print(check_catalog(args.root))
        if args.base:
            report_new_values(args.root, args.base)
    except (ValueError, KeyError, TypeError, OSError) as error:
        parser.exit(1, f"Camera catalog check failed: {error}\n")

#!/usr/bin/env python3
"""Audit camera-owned sources and require value-bound reviews for changed camera specifications. Offline, standard library only."""

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import tarfile
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

# First releases covered by change control. Full-history checkouts are required.
START = {
    "public": "0119fe22cc045f7f98c6b857da0e02b499f67873",
    "full": "7cc0c4c8a0fe8c555189307144838474208bb821",
}
SCHEMAS = "CineMath/Resources/CameraSchemas"
DOMAINS = {
    "ARRI": "arri.com arri.de arri.ae arrirental.com",
    "Blackmagic Design": "blackmagicdesign.com",
    "Canon": "canon canon.com canon.ca canon.co.uk canon-europe.com canon.com.au canon.co.nz canon.com.cn canon.jp c-wss.com",
    "DJI": "dji.com djicdn.com",
    "Fujifilm": "fujifilm.com fujifilm-x.com fujifilm-dsc.com",
    "Kinefinity": "kinefinity.com",
    "Leica": "leica-camera.com",
    "Nikon": "nikon.com nikonusa.com nikonimglib.com nikon-asia.com",
    "Panasonic": "panasonic.com panasonic.net panasonic.co.jp panasonic.jp panasonic.ca panasonic.com.au",
    "RED": "red.com reddigitalcinema.com",
    "Sigma": "sigma-global.com sigmaphoto.com",
    "Sony": "sony sony.com sony.net sony.jp sony.co.jp sony.co.uk sony-asia.com sony.eu sony.ca sony.com.au sony.fr sony-cinematography.com sony.mediaroom.com",
    "Z CAM": "z-cam.com",
}
# Shared providers require the manufacturer's own tenant, never an entire CDN domain.
TENANTS = {
    "Canon": [("s7d1.scene7.com", "/is/content/canon/")],
    "Z CAM": [("github.com", "/imaginevision/Z-Camera-Doc/blob/")],
}
# Exclude research bookkeeping and third-party approval judgements, not unknown future specification fields.
CAMERA_METADATA = {
    "camera_id",
    "id",
    "url",
    "schema_version",
    "name",
    "lastVerified",
    "last_updated",
    "product_status_checked",
    "sources",
    "provenance",
    "correction_log",
    "compliance",
    "certification_notes",
    "certifications",
    "netflix_approved",
    "netflixApproved",
}
META = {
    "source",
    "sources",
    "source_url",
    "source_urls",
    "source_note",
    "source_notes",
    "citation",
    "verification",
    "confidence",
    "last_verified",
    "official_page",
    "mode_id",
}
MODE_GROUPS = {"full": ("recording_modes", "premium_recording_modes"), "public": ("modes",)}


def official(maker, url):
    if not isinstance(url, str) or any(ord(ch) < 33 for ch in url) or "\\" in url:
        return False
    try:
        u = urlsplit(url)
        if (
            u.scheme not in ("http", "https")
            or not u.hostname
            or u.username
            or u.password
            or u.port not in (None, 80, 443)
        ):
            return False
        if u.hostname == "web.archive.org":
            match = re.fullmatch(r"/web/\d{4,14}(?:id_|if_|im_)?/(https?://.+)", u.path)
            return bool(
                match and urlsplit(match[1]).hostname != "web.archive.org" and official(maker, match[1])
            )
        if not u.path.strip("/") or any(part in (".", "..") for part in unquote(u.path).split("/")):
            return False
        host = u.hostname.lower()
        return any(
            host == domain or host.endswith("." + domain) for domain in DOMAINS.get(maker, "").split()
        ) or any(host == tenant and u.path.startswith(prefix) for tenant, prefix in TENANTS.get(maker, ()))
    except ValueError:
        return False


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def pointer_key(key):
    return str(key).replace("~", "~0").replace("/", "~1")


def get(record, pointer):
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError(f"invalid JSON pointer {pointer!r}")
    for raw in pointer[1:].split("/"):
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(record, list) and key.isdigit() and int(key) < len(record):
            record = record[int(key)]
        elif isinstance(record, dict) and key in record:
            record = record[key]
        else:
            return None
    return record


def claims(obj, path="", full=False):
    """Per-value expectations. Ordered scalar vectors are one claim with all their values and units."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if full and (k in META or k.endswith(("_source", "_sources", "_source_url", "_source_audit"))):
                continue
            yield from claims(v, path + "/" + pointer_key(k), full)
    elif isinstance(obj, list) and any(isinstance(i, (list, dict)) for i in obj):
        for i, v in enumerate(obj):
            yield from claims(v, path + "/" + str(i), full)
    elif obj is not None and obj != [] and obj != "":
        yield path, obj


def identity(row):
    # Where maker IDs are absent, retain the recording configuration, including crop/output and codec.
    return wire(
        [
            row.get(k)
            for k in (
                "mode_id",
                "sensor_mode",
                "mode",
                "recordingLabel",
                "active_resolution",
                "width",
                "height",
                "codec",
                "compression",
                "container",
            )
        ]
    )


def mode_pairs(before, after):
    """Match unchanged rows first (including duplicates), then pair changed configurations by identity."""
    remaining = defaultdict(list)
    for i, row in enumerate(before):
        remaining[wire(row)].append(i)
    pairs, consumed = {}, set()
    for j, row in enumerate(after):
        exact = remaining.get(wire(row))
        if exact:
            i = exact.pop()
            pairs[j] = i
            consumed.add(i)
    old = defaultdict(list)
    for i, row in enumerate(before):
        if i not in consumed:
            old[identity(row)].append(i)
    for j, row in enumerate(after):
        if j not in pairs:
            candidates = old.get(identity(row), [])
            if candidates:
                i = candidates.pop(0)
                pairs[j] = i
                consumed.add(i)
    return pairs, set(range(len(before))) - consumed


def physical_fields(record, layout):
    return {
        key: value
        for key, value in record.items()
        if key not in CAMERA_METADATA and key not in MODE_GROUPS[layout] and not key.endswith("_source_audit")
    }


def delta(before, after, layout):
    prior = before or {}
    full = layout == "full"

    def changed(old, new, prefix):
        left, right = dict(claims(old, full=full)), dict(claims(new, full=full))
        for p in sorted(left.keys() | right.keys()):
            if wire(left.get(p)) != wire(right.get(p)):
                yield prefix + p, right.get(p)

    yield from changed(physical_fields(prior, layout), physical_fields(after, layout), "")
    for group in MODE_GROUPS[layout]:
        a, b = prior.get(group) or [], after.get(group) or []
        pairs, removed = mode_pairs(a, b)
        for j, row in enumerate(b):
            if j not in pairs or wire(a[pairs[j]]) != wire(row):
                yield from changed(a[pairs[j]] if j in pairs else {}, row, f"/{group}/{j}")
        for i in sorted(removed):
            # A removed mode no longer has an address in the new record. Bind withdrawal to its complete prior contents.
            digest = hashlib.sha256(wire(a[i]).encode()).hexdigest()
            yield f"/{group}/removed/{digest}", None


def git(root, *args):
    cmd = subprocess.run(["git", "-C", str(root), *args], check=False, capture_output=True)
    if cmd.returncode:
        raise ValueError(cmd.stderr.decode().strip() or f"git {args[0]} failed")
    return cmd.stdout


def inventory(root, layout, ref):
    if layout == "public":
        data = json.loads(
            (root / "cameras.json").read_bytes() if not ref else git(root, "show", ref + ":cameras.json")
        )
        records = data["cameras"]
        result = {r["id"]: r for r in records}
        if not result or len(result) != len(records) or len(result) != data["count"]:
            raise ValueError("invalid public camera inventory")
        return result
    result = {}

    def collect(name, body):
        if not name.endswith(".json") or name.endswith(".schema.json"):
            return
        record = json.loads(body)
        if not isinstance(record, dict) or not all(
            isinstance(record.get(k), str) for k in ("schema_version", "camera_id", "manufacturer", "model")
        ):
            return
        cid = record["camera_id"]
        if cid in result:
            raise ValueError(f"duplicate camera ID {cid} in {name}")
        result[cid] = record

    if ref:
        with subprocess.Popen(
            ["git", "-C", str(root), "archive", ref, "--", SCHEMAS], stdout=subprocess.PIPE
        ) as proc:
            with tarfile.open(fileobj=proc.stdout, mode="r|") as files:
                for member in files:
                    if member.isfile() and member.name.endswith(".json"):
                        collect(member.name, files.extractfile(member).read())
            if proc.wait():
                raise ValueError(f"cannot read manufacturer baseline {ref}")
    else:
        for path in (root / SCHEMAS).rglob("*.json"):
            collect(path.name, path.read_bytes())
    if not result:
        raise ValueError("no full camera records found")
    return result


def calculated_value(entry, camera):
    inputs = entry.get("inputs")
    if not isinstance(inputs, list) or not inputs:
        raise ValueError("calculated value requires ordered, value-bound numeric inputs")
    values = []
    for item in inputs:
        path, value = item["field"], item["value"]
        if type(value) not in (float, int) or wire(get(camera, path)) != wire(value):
            raise ValueError(f"calculation input does not match {path}")
        values.append(value)
    operation = entry.get("calculation")
    if operation == "ratio" and len(values) == 2 and values[1]:
        result = values[0] / values[1]
    elif operation == "product":
        result = math.prod(values)
    elif operation == "hypot" and len(values) == 2:
        result = math.hypot(*values)
    else:
        raise ValueError("unsupported calculation or invalid inputs; use ratio, product, or hypot")
    digits, factor = entry.get("decimals", 6), entry.get("scale", 1)
    if type(digits) is not int or not 0 <= digits <= 12 or type(factor) not in (float, int):
        raise ValueError("invalid calculation rounding or scale")
    return round(result * factor, digits)


def review_index(entries, camera, layout, owned):
    maker = camera["manufacturer"]
    accepted = {}
    errors = []
    for entry in entries:
        try:
            url, locator, basis = entry["source"], entry["locator"], entry["basis"]
            if not official(maker, url) or not isinstance(locator, str) or not locator.strip():
                raise ValueError("expected camera manufacturer document URL and exact page/table/section")
            if url.split("#", 1)[0] not in {s.split("#", 1)[0] for s in owned}:
                raise ValueError("review source is absent from this camera’s cited manufacturer documents")
            group = entry.get("group")
            scope = camera
            prefix = ""
            selector = entry.get("mode")
            if group is not None:
                if group not in MODE_GROUPS[layout] or not isinstance(selector, dict) or not selector:
                    raise ValueError("recording evidence requires a nonempty mode selector")
                rows = camera.get(group, [])
                matching = [
                    i
                    for i, r in enumerate(rows)
                    if all(get(r, k) is not None and wire(get(r, k)) == wire(v) for k, v in selector.items())
                ]
                if len(matching) != 1:
                    raise ValueError(f"{group} selector matches {len(matching)} modes: {selector}")
                prefix = f"/{group}/{matching[0]}"
                scope = rows[matching[0]]
            if (
                basis not in ("reported", "calculated", "withdrawn")
                or not isinstance(entry.get("statement"), str)
                or not entry["statement"].strip()
            ):
                raise ValueError(
                    "expected reported/calculated/withdrawn basis and manufacturer statement or reason"
                )
            computed = calculated_value(entry, camera) if basis == "calculated" else None
            fields = entry["fields"]
            if not isinstance(fields, dict) or not fields:
                raise ValueError("expected value-bound fields")
            for p, v in fields.items():
                if (
                    group is None
                    and any(p.startswith("/" + g + "/") for g in MODE_GROUPS[layout])
                    and not re.fullmatch(r"/[^/]+/removed/[0-9a-f]{64}", p)
                ):
                    raise ValueError("use a stable mode selector for a recording claim")
                if v is None and basis != "withdrawn" or v is not None and basis == "withdrawn":
                    raise ValueError(f"{p} requires an explicit withdrawal or a documented value")
                if basis == "calculated" and (
                    type(v) not in (float, int) or not math.isclose(v, computed, rel_tol=0, abs_tol=1.0e-12)
                ):
                    raise ValueError(f"{p}: review calculation gives {computed!r}, claimed {v!r}")
                sensor = camera.get("sensor") or {}
                pitch_derived = sensor.get("pixelPitchCalculated") or str(
                    sensor.get("pixel_pitch_source_status", "")
                ).startswith("derived_")
                dimensions_derived = sensor.get("dimensionsCalculated") or str(
                    (sensor.get("dimensions_mm") or {}).get("source_status", "")
                ).startswith("derived_")
                if (
                    (p in ("/sensor/pixelPitchUm", "/sensor/pixel_pitch_um") and pitch_derived)
                    or (
                        p
                        in (
                            "/sensor/widthMm",
                            "/sensor/heightMm",
                            "/sensor/diagonalMm",
                            "/sensor/dimensions_mm/width_mm",
                            "/sensor/dimensions_mm/height_mm",
                            "/sensor/dimensions_mm/diagonal_mm",
                        )
                        and dimensions_derived
                    )
                ) and basis != "calculated":
                    raise ValueError(
                        f"{p}: the camera record marks this value calculated; supply its inputs and operation"
                    )
                actual = get(scope, p)
                if wire(actual) != wire(v):
                    raise ValueError(f"{prefix}{p}: documented {v!r}, current {actual!r}")
                if isinstance(v, dict) or isinstance(v, list) and any(isinstance(i, (list, dict)) for i in v):
                    raise ValueError(f"{prefix}{p}: identify individual source fields")
                accepted[prefix + p] = basis
        except (ValueError, KeyError, TypeError) as e:
            errors.append(str(e))
    return accepted, errors


def audit(root, base=None, report=None):
    layout = "full" if (root / SCHEMAS).is_dir() else "public"
    proof = root / ("docs/camera-schema-deep-qc/sources/changes" if layout == "full" else "evidence/changes")
    ref = (
        git(root, "rev-parse", "--verify", "--end-of-options", (base or START[layout]) + "^{commit}")
        .decode()
        .strip()
    )
    before = inventory(root, layout, ref)
    after = inventory(root, layout, None)
    missing = sorted(before.keys() - after.keys())
    problems = [f"{cid}: camera removed from baseline inventory" for cid in missing]
    entries = {}
    for p in sorted(proof.glob("*.json")):
        if p.stem not in after:
            problems.append(f"{p.name}: unknown camera")
            continue
        entries[p.stem] = json.loads(p.read_bytes())
    stats = Counter()
    findings = {}
    for cid, item in sorted(after.items()):
        camera = item
        if camera.get("camera_id" if layout == "full" else "id") != cid:
            problems.append(f"{cid}: invalid camera identity")
            continue
        old = before.get(cid)
        sources = (
            camera.get("provenance", {}).get("sources", []) if layout == "full" else camera.get("sources", [])
        )
        owned = sorted(
            {
                s["url"]
                for s in sources
                if isinstance(s, dict) and official(camera["manufacturer"], s.get("url"))
            }
        )
        if not owned:
            problems.append(
                f"{cid}: no model document on a recognized manufacturer host in "
                + ("provenance.sources" if layout == "full" else "sources")
            )
        changes = dict(delta(old, camera, layout)) if wire(old) != wire(camera) else {}
        accepted, errors = review_index(entries.get(cid, []), camera, layout, owned)
        problems.extend(f"{cid}: {e}" for e in errors)
        unbound = sorted(changes.keys() - accepted.keys())
        problems.extend(f"{cid} {p}: missing field/source review for {changes[p]!r}" for p in unbound)
        stats.update(
            {
                "cameras": 1,
                "with_manufacturer_document": bool(owned),
                "changed_fields": len(changes),
                "reviewed_fields": len(accepted),
                "missing_changed_fields": len(unbound),
            }
        )
        if report:
            findings[cid] = {
                "manufacturerDocuments": owned,
                "activeReviewFields": accepted,
                "changedFields": len(changes),
                "missingChangedFields": unbound,
            }
    if layout == "full":
        from manufacturer_ledger import audit_historical

        historical, counts, historical_problems = audit_historical(after)
        problems.extend(historical_problems)
        stats.update({"legacy_hard": counts.get("hard", 0), "legacy_broad": counts.get("broad", 0)})
        if report:
            for cid, fields in historical.items():
                findings[cid]["legacyUnsupportedFields"] = fields
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(
            json.dumps(
                {
                    "layout": layout,
                    "base": ref,
                    "counts": dict(stats),
                    "cameras": findings,
                    "errors": problems,
                },
                indent=2,
                ensure_ascii=False,
            )
            + "\n"
        )
    return stats, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--base", help="Git revision to compare (default: first audited production baseline)")
    ap.add_argument("--report", type=Path, help="write the complete camera-by-camera findings as JSON")
    args = ap.parse_args()
    try:
        stats, problems = audit(args.root.resolve(), args.base, args.report)
    except (OSError, ValueError, TypeError, KeyError) as e:
        ap.exit(1, f"manufacturer evidence check failed: {e}\n")
    print(", ".join(f"{k}={v}" for k, v in stats.items()))
    for problem in problems:
        print(problem, file=sys.stderr)
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())

"""Exercise production Browse, camera tags, and the signed CineMath update for this checkout."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from glossary import index_vocabulary, manufacturer_values, mode_feature_tags

SITE = "https://www.openspecs.video"
SELECTOR = "https://raw.githubusercontent.com/samuelgursky/openspecs-dot-video/main/cameras.json"
HOST = "https://www.cinemath.app/camera-data/v1"
ROOT = Path(__file__).resolve().parents[1]
# Same public verification keys as the shipped updater. No signing capability is needed in CI.
PUBLIC_KEYS = {
    "primary": "dHwif7U5QkKu3Ri5C/U/68r4kULuDEDCXUqM0ncJy4Q=",
    "rotation": "J1Fq7bVZB3VEpMnEoYHEv+MJdPlxl70YyB0AVn3g/LI=",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


class UnexpectedStatus(ValueError):
    def __init__(self, url, actual, expected):
        self.status = actual
        super().__init__(f"{url} returned {actual}; expected {expected}")


def fetch(url, status=200):
    request = Request(url, headers={"User-Agent": "OpenSpecs-Release-QC/1.0", "Accept-Encoding": "identity"})
    for attempt in range(3):
        try:
            try:
                response = urlopen(request, timeout=25)
            except HTTPError as error:
                response = error  # The two model chooser APIs deliberately return 300.
            with response:
                if response.status in (429, 502, 503, 504) and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                if response.status != status:
                    raise UnexpectedStatus(url, response.status, status)
                return response.read(), response.headers, response.url
        except (URLError, TimeoutError, ConnectionError):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


class Page(HTMLParser):
    def __init__(self, body):
        super().__init__()
        self.links = set()
        self.anchors = set()
        self.heading = ""
        self.in_heading = False
        self.status_text = []
        self.status_tag = None
        self.status_depth = 0
        self.feed(body.decode())

    def handle_starttag(self, tag, attrs):
        attr = dict(attrs)
        self.in_heading |= tag == "h1"
        if self.status_tag == tag:
            self.status_depth += 1
        elif self.status_tag is None and attr.get("role") == "status":
            self.status_tag, self.status_depth = tag, 1
            self.status_text.append("")
        if tag == "a" and "href" in attr:
            self.links.add(attr["href"])
        if "id" in attr:
            self.anchors.add(attr["id"])

    def handle_endtag(self, tag):
        if tag == self.status_tag:
            self.status_depth -= 1
            if self.status_depth == 0:
                self.status_tag = None
        if tag == "h1":
            self.in_heading = False

    def handle_data(self, data):
        if self.status_tag is not None:
            self.status_text[-1] += data
        if self.in_heading:
            self.heading += data


def recording_page_matches(body, camera, counts):
    page = Page(body)
    if page.heading.casefold() != (camera["name"] + " recording modes").casefold():
        return False
    for status in page.status_text:
        match = re.fullmatch(r"([\d,]+) of ([\d,]+) settings across ([\d,]+) recording modes?", status.strip())
        if match and tuple(int(n.replace(",", "")) for n in match.groups()) == (
                counts["settings"], counts["settings"], counts["modes"]):
            return True
    return False


def recording_counts(root, dataset):
    with tempfile.TemporaryDirectory() as temp:
        report = Path(temp) / "recording-field-audit.json"
        subprocess.run(["node", str(root / "scripts/check-recording-settings.mjs"),
                        "--catalog", str(root / "cameras.json"), "--report", str(report)],
                       check=True, stdout=subprocess.DEVNULL)
        audit = json.loads(report.read_bytes())
    counts = audit["perCamera"]
    require(audit["release"] == dataset["release"] and set(counts) == {c["id"] for c in dataset["cameras"]}
            and all(counts[c["id"]]["modes"] == len(c["modes"]) for c in dataset["cameras"]),
            "recording audit covers a different camera release")
    return counts


def converge(root, dataset, expected, seconds):
    """Raw GitHub, the HTML origin and the data rewrites can refresh at different times."""
    deadline = time.monotonic() + seconds
    while True:
        try:
            require(fetch(SELECTOR)[0] == expected, "GitHub main has a different catalog digest")
            for name in ("cameras.json", "parameters.json", "parameter-values.json"):
                data, headers, _ = fetch(f"{SITE}/data/{name}")
                require(headers.get_content_type() == "application/json" and data == (root / name).read_bytes(),
                        f"the public download {name} differs from the checked-out release")
            listing, headers, _ = fetch(f"{SITE}/api/cameras")
            require(headers.get("X-OpenSpecs-Release") == dataset["release"] and headers.get("X-OpenSpecs-Stale") == "false",
                    "the website is serving another or stale release")
            ids = [c["id"] for c in json.loads(listing)]
            require(sorted(ids) == sorted(c["id"] for c in dataset["cameras"]), "Browse API camera inventory differs")
            return
        except (ValueError, OSError) as error:
            if time.monotonic() >= deadline:
                raise
            print(f"Waiting for {dataset['release']}: {error}", flush=True)
            time.sleep(min(15, max(0, deadline - time.monotonic())))


def legacy_route(item):
    slug, target = item
    is_choice = isinstance(target, list)
    canonical = slug if is_choice else target
    model_url = f"{SITE}/cameras/{canonical}"
    raw, _, landed = fetch(f"https://openspecs.video/camera/{slug}")
    require(landed == model_url, f"legacy link {slug} resolved to {landed}, expected {model_url}")
    require(fetch(f"{SITE}/cameras/{slug}")[2] == model_url, f"plural camera route changed for {slug}")
    response = json.loads(fetch(f"{SITE}/api/camera/{slug}", 300 if is_choice else 200)[0])
    if is_choice:
        actual = [entry["id"] for entry in response["choices"]]
        require(len(actual) == len(target) and set(actual) == set(target), f"wrong API choices for {slug}: {actual}")
        links = Page(raw).links
        require(all(f"/cameras/{ident}" in links for ident in target), f"missing model choices in {slug} HTML")
    else:
        require(response["id"] == canonical, f"{slug} returned API record {response['id']}")


def published_resource(url, matches, deadline):
    """Each camera JSON and each Vercel function can retain the prior revision independently."""
    while True:
        try:
            raw, headers, _ = fetch(url)
            if matches(raw, headers):
                return raw
        except UnexpectedStatus as error:
            if error.status != 404:
                raise
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise ValueError(f"{url} does not serve the expected camera release")
        time.sleep(min(10, remaining))


def check_camera(camera, release, registry, root, deadline, counts):
    ident = camera["id"]
    data = published_resource(f"{SITE}/api/camera/{ident}",
                              lambda _, h: h.get("X-OpenSpecs-Release") == release and h.get("X-OpenSpecs-Stale") == "false",
                              deadline)
    api = json.loads(data)
    require(api["id"] == ident and api["modes"] == camera["modes"], f"{ident}: detail API differs from release")
    published_resource(f"{SITE}/cameras/{ident}", lambda body, _: Page(body).heading == camera["name"], deadline)
    modes_url = f"{SITE}/cameras/{ident}/modes"
    if camera["modes"]:
        published_resource(modes_url, lambda body, _: recording_page_matches(body, camera, counts), deadline)
    else:
        fetch(modes_url, 404)
    expected_file = (root / "cameras" / f"{ident}.json").read_bytes()
    published_resource(f"{SITE}/data/cameras/{ident}.json",
                       lambda data, headers: data == expected_file and headers.get_content_type() == "application/json",
                       deadline)
    expected = {(field, value, *registry[(maker, field, value)]) for maker, field, value in manufacturer_values(camera)
                if (maker, field, value) in registry}
    actual = [(t["field"], t["value"], t["id"], t["label"]) for t in api["manufacturerParameterTags"]]
    require(set(actual) == expected and len(actual) == len(expected), f"{ident}: incorrect manufacturer tags")
    capabilities = api["recording_capabilities"]
    require(len(capabilities) == len(camera["modes"]), f"{ident}: API mode count differs")
    tagged = 0
    for number, (row, mode) in enumerate(zip(capabilities, camera["modes"]), 1):
        tags = row["parameterTags"]
        want = mode_feature_tags(mode)
        require(set(tags) == want and len(tags) == len(want), f"{ident} mode {number}: got {tags}, expected {sorted(want)}")
        tagged += len(tags)
    return len(expected), tagged


def manifest_pair(path):
    raw = fetch(f"{HOST}/{path}manifest.json")[0]
    signature = json.loads(fetch(f"{HOST}/{path}manifest.sig")[0])
    key = Ed25519PublicKey.from_public_bytes(base64.b64decode(PUBLIC_KEYS[signature["key"]], validate=True))
    key.verify(base64.b64decode(signature["signature"], validate=True), raw)
    return raw


def check_signed(dataset, digest, pool):
    raw = manifest_pair(f"by-openspecs/{dataset['release']}/")
    manifest = json.loads(raw)
    version = manifest["dataVersion"]
    require(isinstance(version, int) and version > 0, "invalid CineMath data version")
    require(manifest["format"] == 1 and manifest["gated"] is True and not manifest.get("revoked"), "ineligible signed release")
    require(manifest["openSpecsRelease"] == dataset["release"] and manifest["openSpecsSHA256"] == digest
            and manifest["sourceCommit"].startswith(dataset["sourceCommit"]), "signed release does not bind this public catalog")
    require(manifest_pair(f"releases/{version}/") == raw, "versioned archive differs from the release selected by GitHub")
    current = json.loads(manifest_pair(""))
    # A subsequent release can already be staged on CineMath while GitHub selects this one.
    require(current["dataVersion"] > version or current == manifest, "default signed manifest is behind or conflicts")
    ids = [f["cameraId"] for f in manifest["files"]]
    require(sorted(ids) == sorted(c["id"] for c in dataset["cameras"]) and manifest["cameraCount"] == len(ids),
            "signed and public camera inventories differ")

    def check_file(entry):
        ident = entry["cameraId"]
        sha = entry["sha256"]
        require(re.fullmatch("[0-9a-f]{64}", sha), f"{ident}: invalid digest")
        body = fetch(f"{HOST}/files/{sha}.json.gz")[0]
        if body.startswith(b"\x1f\x8b"):
            body = gzip.decompress(body)
        require(len(body) == entry["bytes"] and hashlib.sha256(body).hexdigest() == sha
                and json.loads(body)["camera_id"] == ident, f"{ident}: signed payload ID, size or digest differs")
        return len(body)

    return {"dataVersion": version, "hostRootVersion": current["dataVersion"], "signedCameras": len(ids),
            "signedBytes": sum(pool.map(check_file, manifest["files"]))}


def verify(root, wait_seconds):
    raw = (root / "cameras.json").read_bytes()
    dataset = json.loads(raw)
    release = dataset["release"]
    digest = hashlib.sha256(raw).hexdigest()
    deadline = time.monotonic() + wait_seconds
    converge(root, dataset, raw, wait_seconds)
    glossary = json.loads((root / "parameters.json").read_bytes())
    vocabulary = json.loads((root / "parameter-values.json").read_bytes())
    registry = index_vocabulary(vocabulary)
    definitions = {term["id"] for term in glossary["terms"] + vocabulary["terms"]}
    published_resource(f"{SITE}/glossary", lambda body, _: definitions <= Page(body).anchors, deadline)
    settings = recording_counts(root, dataset)
    browse, _, landed = fetch("https://openspecs.video/browse")
    require(landed == f"{SITE}/cameras", f"Browse landed at {landed}")
    wanted_links = {f"/cameras/{camera['id']}" for camera in dataset["cameras"]}
    if not wanted_links <= Page(browse).links:
        published_resource(landed, lambda body, _: wanted_links <= Page(body).links, deadline)
    routes = json.loads((root / "scripts/legacy-browse.json").read_bytes())
    with ThreadPoolExecutor(max_workers=6) as pool:
        signed = check_signed(dataset, digest, pool)
        counts = list(pool.map(lambda c: check_camera(c, release, registry, root, deadline, settings[c["id"]]), dataset["cameras"]))
        list(pool.map(legacy_route, routes.items()))
    fetch(f"{SITE}/api/camera/openspecs-qc-unknown-model", 404)
    return {"release": release, "catalogSHA256": digest, **signed, "cameras": len(counts),
            "modes": sum(len(c["modes"]) for c in dataset["cameras"]), "historicBrowseLinks": len(routes),
            "recordingSettings": sum(camera["settings"] for camera in settings.values()),
            "glossaryTerms": len(definitions), "manufacturerTags": sum(n for n, _ in counts),
            "modeFeatureTags": sum(n for _, n in counts), "checkedAt": datetime.now(timezone.utc).isoformat()}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--wait-seconds", type=int, default=600)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    try:
        report = json.dumps(verify(args.root, args.wait_seconds), indent=2) + "\n"
        if args.report:
            args.report.write_text(report)
        print(report, end="")
    except Exception as error:
        sys.exit(f"Live release QC failed ({type(error).__name__}): {error}")

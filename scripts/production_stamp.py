"""Identify the deployed site and the signed data selection for scheduled checks."""
import hashlib
import json
import re
from urllib.request import urlopen


def document(url):
    with urlopen(url, timeout=30) as response:
        return json.load(response)


if __name__ == "__main__":
    photos = document("https://www.openspecs.video/api/camera-photos")
    deployment = photos.get("deployment")
    if deployment:
        with open("cameras.json", "rb") as stream:
            raw = stream.read()
        release = json.loads(raw)["release"]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}-[a-f0-9]{8}", release):
            raise ValueError("Invalid checked-out public release ID")
        manifest = document(f"https://www.cinemath.app/camera-data/v1/by-openspecs/{release}/manifest.json")
        # This identifies a candidate. Only a fully verified result is cached.
        key = [deployment, hashlib.sha256(raw).hexdigest(), manifest["dataVersion"]]
        print(hashlib.sha256(json.dumps(key).encode()).hexdigest())

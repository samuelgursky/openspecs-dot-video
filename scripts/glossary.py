"""Glossary facts shared by the catalog validator and the deployed API check."""
from collections import defaultdict

COLOR_FIELDS = ("logCurve", "pipeline", "gamut", "nativeColorSpace")
ENCODING_FIELDS = ("label", "gamma", "gamut")


def manufacturer_values(camera):
    color = camera.get("colorScience") or {}
    maker = camera["manufacturer"]
    for field in COLOR_FIELDS:
        if value := color.get(field):
            yield maker, f"colorScience.{field}", value
    for encoding in color.get("encodings", []):
        for field in ENCODING_FIELDS:
            if value := encoding.get(field):
                yield maker, f"colorScience.encodings.{field}", value


def index_vocabulary(vocabulary):
    matches = {}
    for term in vocabulary["terms"]:
        for selector in term["matches"]:
            if not selector["values"]:
                raise ValueError(f"{term['id']}: empty manufacturer selector")
            for value in selector["values"]:
                key = (term["manufacturer"], selector["field"], value)
                if not value.strip() or key in matches:
                    raise ValueError(f"{term['id']}: duplicate or empty manufacturer value {key}")
                matches[key] = (term["id"], term["label"])
    return matches


def unmapped_values(cameras, vocabulary):
    matches = index_vocabulary(vocabulary)
    result = defaultdict(list)
    for camera in cameras:
        for key in set(manufacturer_values(camera)) - matches.keys():
            result[key].append(camera["id"])
    return result


def mode_feature_tags(mode):
    conditions = {
        "recording.off-speed": mode.get("offSpeed") or mode.get("slowQuick") or mode.get("sqMaxFps") is not None,
        "recording.media-rate": mode.get("fpsByMedia"),
        "recording.required-media": mode.get("mediaByFpsMbps"),
        "recording.bitrate": mode.get("bitrateConditions"),
        "arri.sensor-overdrive": mode.get("overdriveFpsByMedia"),
        "recording.license": mode.get("licensed"),
        "recording.rate-license": mode.get("highSpeedLicenseAboveFps") is not None,
        "recording.firmware": mode.get("firmwareIntroduced"),
        "recording.condition": mode.get("captureCondition"),
    }
    return {key for key, applies in conditions.items() if applies}

"""Field-scoped camera evidence regressions. All network access is disabled in these tests."""

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "evidence"), str(HERE.parent / "scripts")]
import check_manufacturer_evidence as qc

SOURCE = "https://www.arri.com/resource/blob/405022/a7f09a1b2b341f7231be2503b9660c84/2026-07-arri-formatsandresolutionsoverview-v6-3-data.pdf#page=2"
ROW = {
    "mode": "4K 2:1",
    "width": 4096,
    "height": 2048,
    "codec": "ProRes 4444 XQ",
    "maxFps": 120,
    "highSpeedLicenseAboveFps": 60,
}
CAM = {
    "id": "arri_alexa_35_live",
    "manufacturer": "ARRI",
    "model": "ALEXA 35 Live",
    "modes": [ROW],
    "sources": [{"url": SOURCE, "publisher": "ARRI"}],
}
REVIEW = {
    "source": SOURCE,
    "locator": "PDF p.2, Live table, 4K 2:1",
    "statement": "The Live table gives 120 fps on both Compact Drives.",
    "basis": "reported",
    "group": "modes",
    "mode": {"/mode": "4K 2:1", "/codec": "ProRes 4444 XQ"},
    "fields": {"/maxFps": 120},
}


class EvidenceTests(unittest.TestCase):
    def test_owned_document_and_archive_boundaries(self):
        self.assertTrue(qc.official("ARRI", SOURCE))
        self.assertTrue(qc.official("ARRI", "https://web.archive.org/web/20201212010101id_/" + SOURCE))
        self.assertTrue(qc.official("Canon", "https://s7d1.scene7.com/is/content/canon/C80.pdf"))
        for bad in (
            "https://arri.com.attacker.test/manual",
            "https://notarri.com/manual",
            "https://arri.com@evil.test/manual",
            "https://web.archive.org/web/20201212010101/https://retailer.test/manual",
            "https://arri.com/",
            "https://www.sony.com/manual",
        ):
            self.assertFalse(qc.official("ARRI", bad), bad)
        self.assertFalse(qc.official("Canon", "https://s7d1.scene7.com/is/content/other/Fake.pdf"))
        self.assertFalse(
            qc.official("Canon", "https://s7d1.scene7.com/is/content/canon/%2e%2e/dealer/Fake.pdf")
        )
        self.assertTrue(
            qc.official(
                "Z CAM", "https://github.com/imaginevision/Z-Camera-Doc/blob/master/E2/spec/E2_spec.md"
            )
        )
        self.assertFalse(qc.official("Z CAM", "https://github.com/imaginevision/Z-Camera-Doc/issues/80"))

    def test_false_stale_or_ambiguous_evidence_rejected(self):
        for doc, cam in (
            (dict(REVIEW, fields={"/maxFps": 121}), CAM),
            (dict(REVIEW, source="https://dealer.example/specs"), CAM),
            (dict(REVIEW, source="https://www.arri.com/another-camera/manual"), CAM),
            (dict(REVIEW, locator=" "), CAM),
            (dict(REVIEW, mode={"/codec": "ARRIRAW"}), CAM),
            (dict(REVIEW, group=None, fields={"/modes/0/maxFps": 120}), CAM),
            (REVIEW, dict(CAM, modes=[ROW, ROW])),
        ):
            with self.subTest(doc=doc):
                self.assertTrue(qc.review_index([doc], cam, "public", [SOURCE])[1])

    def test_reorders_do_not_change_facts(self):
        other = dict(ROW, codec="ProRes 422 HQ")
        a = dict(CAM, modes=[ROW, other])
        b = dict(CAM, modes=[other, ROW])
        self.assertEqual(dict(qc.delta(a, b, "public")), {})
        self.assertEqual(qc.review_index([REVIEW], b, "public", [SOURCE])[0], {"/modes/1/maxFps": "reported"})

    def test_project_rates_not_capture_rates(self):
        prior = dict(CAM, modes=[dict(ROW, rates=[25, 30])])
        current = deepcopy(prior)
        current["modes"][0]["captureRates"] = [25, 30]
        d = dict(qc.delta(prior, current, "public"))
        self.assertIn("/modes/0/captureRates", d)
        reviews, _ = qc.review_index([dict(REVIEW, fields={"/rates": [25, 30]})], current, "public", [SOURCE])
        self.assertFalse(d.keys() <= reviews.keys())

    def test_numeric_derivations_recompute_the_reviewed_inputs(self):
        cam = dict(
            CAM,
            sensor={
                "widthMm": 36,
                "photosites": [6000, 4000],
                "pixelPitchUm": 6,
                "pixelPitchCalculated": True,
            },
        )
        r = {
            "source": SOURCE,
            "locator": "sensor data table",
            "statement": "Calculate pitch from active sensor width and photosites.",
            "basis": "calculated",
            "inputs": [
                {"field": "/sensor/widthMm", "value": 36},
                {"field": "/sensor/photosites/0", "value": 6000},
            ],
            "scale": 1000,
            "calculation": "ratio",
            "fields": {"/sensor/pixelPitchUm": 6},
        }
        self.assertFalse(qc.review_index([r], cam, "public", [SOURCE])[1])
        self.assertTrue(qc.review_index([dict(r, basis="reported")], cam, "public", [SOURCE])[1])
        self.assertTrue(qc.review_index([dict(r, scale=100)], cam, "public", [SOURCE])[1])
        self.assertTrue(
            qc.review_index([r], dict(cam, sensor=dict(cam["sensor"], widthMm=35)), "public", [SOURCE])[1]
        )
        self.assertTrue(qc.review_index([dict(r, inputs=[])], cam, "public", [SOURCE])[1])

    def test_public_normal_entrypoint(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "evidence/changes").mkdir(parents=True)
            data = {"count": 1, "cameras": [deepcopy(CAM)]}
            data["cameras"][0]["modes"][0]["maxFps"] = 100
            path = root / "cameras.json"
            path.write_text(json.dumps(data))
            subprocess.run(["git", "init", "-q", root], check=True)
            subprocess.run(["git", "-C", root, "add", "cameras.json"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    root,
                    "-c",
                    "user.name=QC",
                    "-c",
                    "user.email=qc@example.org",
                    "commit",
                    "-qm",
                    "baseline",
                ],
                check=True,
            )
            path.write_text(json.dumps({"count": 1, "cameras": [CAM]}))
            report = root / "report.json"
            stats, errors = qc.audit(root, "HEAD", report)
            self.assertEqual(stats["missing_changed_fields"], 1)
            self.assertIn("arri_alexa_35_live /modes/0/maxFps", errors[0])
            self.assertIn(
                "/modes/0/maxFps",
                json.loads(report.read_text())["cameras"][CAM["id"]]["missingChangedFields"],
            )
            proof = root / "evidence/changes/arri_alexa_35_live.json"
            proof.write_text(json.dumps([REVIEW]))
            self.assertEqual(qc.audit(root, "HEAD")[1], [])
            madeup = deepcopy(CAM)
            madeup["modes"][0]["maxFps"] = 999
            path.write_text(json.dumps({"count": 1, "cameras": [madeup]}))
            self.assertTrue(qc.audit(root, "HEAD")[1])
            path.write_text(
                json.dumps(
                    {
                        "count": 1,
                        "cameras": [
                            dict(CAM, sources=[{"url": "https://dealer.test/manual", "publisher": "ARRI"}])
                        ],
                    }
                )
            )
            self.assertTrue(any("manufacturer host" in e for e in qc.audit(root, "HEAD")[1]))


if __name__ == "__main__":
    unittest.main()

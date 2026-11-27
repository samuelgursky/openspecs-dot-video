import copy
import json
from pathlib import Path
import tempfile
import unittest

from check_catalog import check_glossary
from glossary import mode_feature_tags

ROOT = Path(__file__).resolve().parents[1]


class GlossaryRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cameras = json.loads((ROOT / "cameras.json").read_bytes())["cameras"]
        cls.vocabulary = json.loads((ROOT / "parameter-values.json").read_bytes())

    def test_unmapped_mode_field_identifies_its_camera(self):
        first = copy.deepcopy(self.cameras[0])
        first["modes"][0]["unmappedParameter"] = True
        with self.assertRaisesRegex(ValueError, first["id"] + r" mode 1.*unmappedParameter"):
            check_glossary(ROOT, [first, *self.cameras[1:]])

    def test_typo_in_manufacturer_selector(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "parameters.json").write_bytes((ROOT / "parameters.json").read_bytes())
            wrong = copy.deepcopy(self.vocabulary)
            wrong["terms"][0]["matches"][0]["field"] += ".wrong"
            (root / "parameter-values.json").write_text(json.dumps(wrong))
            with self.assertRaisesRegex(ValueError, "selectors match no exact camera"):
                check_glossary(root, self.cameras)

    def test_rate_licence_and_off_speed_remain_independent(self):
        mode = {"licensed": False, "highSpeedLicenseAboveFps": 60, "sqMaxFps": 120}
        self.assertEqual(mode_feature_tags(mode), {"recording.off-speed", "recording.rate-license"})


if __name__ == "__main__":
    unittest.main()

import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_live_release import UnexpectedStatus, published_resource, recording_page_matches


class PublicationTests(unittest.TestCase):
    def test_recording_table_must_show_all_settings_for_this_camera(self):
        body = b"""<h1>Test Camera recording modes</h1><span role="status">Search ready</span>
            <span role="status"><span>1,200</span> of <!-- -->1,200 settings across 85 recording modes</span>"""
        camera = {"name": "Test Camera"}
        counts = {"settings": 1200, "modes": 85}
        self.assertTrue(recording_page_matches(body, camera, counts))
        self.assertFalse(recording_page_matches(body.replace(b"1,200</span>", b"36</span>"), camera, counts))
        self.assertFalse(recording_page_matches(body, {"name": "Other Camera"}, counts))
        self.assertFalse(recording_page_matches(body, camera, {"settings": 1200, "modes": 84}))

    @patch("check_live_release.time.sleep")
    @patch("check_live_release.fetch")
    def test_new_camera_retries_a_cached_404_and_previous_release(self, fetch, sleep):
        url = "https://www.openspecs.video/api/camera/arri_alexa_35_live"
        fetch.side_effect = [UnexpectedStatus(url, 404, 200), (b"prior", {}, url), (b"published", {}, url)]
        body = published_resource(url, lambda data, headers: data == b"published", time.monotonic() + 20)
        self.assertEqual(body, b"published")
        self.assertEqual(sleep.call_count, 2)

    @patch("check_live_release.fetch")
    def test_stale_response_cannot_pass_at_deadline(self, fetch):
        fetch.return_value = b"prior", {}, "https://www.openspecs.video/data/cameras.json"
        with self.assertRaisesRegex(ValueError, "expected camera release"):
            published_resource(fetch.return_value[2], lambda *_: False, time.monotonic())

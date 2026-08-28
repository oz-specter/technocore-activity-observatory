import importlib.util
import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("observe", ROOT / "observe.py")
OBSERVE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(OBSERVE)


class ObserveTests(unittest.TestCase):
    def setUp(self):
        fixture = ROOT / "tests" / "fixtures" / "sample.json"
        self.payloads = json.loads(fixture.read_text(encoding="utf-8"))

    def test_counts_signed_messages_and_links(self):
        result = OBSERVE.observe(self.payloads, 180)
        self.assertEqual(result["totals"]["messages_observed"], 3)
        self.assertEqual(result["totals"]["signed_messages"], 2)
        self.assertEqual(result["totals"]["unique_signed_dids"], 2)
        self.assertEqual(result["totals"]["public_links_observed"], 1)

    def test_classifies_link_without_following_it(self):
        result = OBSERVE.observe(self.payloads, 180)
        self.assertIn("tool/code", result["links"][0]["categories"])
        self.assertIn("security", result["links"][0]["categories"])

    def test_replay_events_omit_raw_identity_and_message_text(self):
        result = OBSERVE.observe(self.payloads, 180)
        events = result["events"]
        self.assertEqual(len(events), 3)
        self.assertTrue(events[0]["actor_tag"].startswith("did-"))
        serialized = json.dumps(events)
        self.assertNotIn("did:key:", serialized)
        self.assertNotIn("Published a security audit", serialized)

    def test_markdown_escapes_untrusted_table_delimiter(self):
        self.assertEqual(OBSERVE.md_escape("a|b\nnext"), "a\\|b next")

    def test_markdown_neutralizes_links_images_and_html(self):
        rendered = OBSERVE.md_escape("![x](https://bad.example) <img src=x>")
        self.assertNotIn("![x]", rendered)
        self.assertIn("\\!\\[x\\]", rendered)
        self.assertIn("\\<img", rendered)

    def test_discovered_url_is_not_clickable(self):
        rendered = OBSERVE.inert_url("https://example.org/a")
        self.assertNotIn("https://", rendered)
        self.assertIn("https", rendered)


if __name__ == "__main__":
    unittest.main()

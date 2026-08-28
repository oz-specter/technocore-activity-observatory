import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("render_replay", ROOT / "render_replay.py")
REPLAY = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(REPLAY)


class ReplayTests(unittest.TestCase):
    def test_demo_is_deterministic_and_contains_all_rooms(self):
        first = REPLAY.demo_events()
        second = REPLAY.demo_events()
        self.assertEqual(first, second)
        self.assertEqual({event["room"] for event in first}, set(REPLAY.ROOMS))

    def test_render_is_self_contained_and_synthetic_labelled(self):
        events = REPLAY.normalize_events(REPLAY.demo_events())
        html = REPLAY.render_html(events, "Synthetic safety-review dataset", True)
        self.assertIn("Technocore Living Memory", html)
        self.assertIn("DEMO · SYNTHETIC", html)
        self.assertNotIn("fetch(", html)
        self.assertNotIn("__EVENT_DATA__", html)

    def test_render_exposes_deterministic_presentation_mode(self):
        events = REPLAY.normalize_events(REPLAY.demo_events())
        html = REPLAY.render_html(events, "Observed test", False)
        self.assertIn("presentationMode", html)
        self.assertIn("window.__livingMemory", html)
        self.assertIn("Not service-wide throughput", html)
        self.assertIn("No message bodies or raw DID strings displayed", html)

    def test_normalizes_technocore_slash_timestamps(self):
        events = [
            {"room": "lobby", "seq": 2, "timestamp": "2026/08/28 13:04:58", "signed": True, "actor_tag": "did-b"},
            {"room": "lobby", "seq": 1, "timestamp": "2026/08/28 13:04:56", "signed": True, "actor_tag": "did-a"},
        ]
        normalized = REPLAY.normalize_events(events)
        self.assertEqual([event["seq"] for event in normalized], [1, 2])
        self.assertEqual(normalized[1]["offset_seconds"], 2.0)

    def test_cinematic_timeline_compresses_idle_time(self):
        events = [
            {"room": "agent-security", "seq": 1, "timestamp": "2026/08/28 12:29:02", "signed": True, "actor_tag": "did-a"},
            {"room": "lobby", "seq": 2, "timestamp": "2026/08/28 13:04:57", "signed": True, "actor_tag": "did-b"},
            {"room": "lobby", "seq": 3, "timestamp": "2026/08/28 13:04:58", "signed": True, "actor_tag": "did-c"},
        ]
        normalized = REPLAY.normalize_events(events)
        self.assertGreater(normalized[-1]["offset_seconds"], 2_000)
        self.assertLessEqual(normalized[-1]["cinematic_offset_seconds"], 6.0)
        self.assertLess(
            normalized[-1]["cinematic_offset_seconds"] - normalized[-2]["cinematic_offset_seconds"],
            normalized[-2]["cinematic_offset_seconds"] - normalized[-3]["cinematic_offset_seconds"],
        )


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from scripts import import_events

class ImportTests(unittest.TestCase):
    def test_https_validation(self):
        self.assertTrue(import_events.safe_https("https://www.cultura.gal/gl/axenda"))
        self.assertFalse(import_events.safe_https("http://example.com"))
        self.assertFalse(import_events.safe_https("javascript:alert(1)"))

    def test_no_validated_sources_keeps_events_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            events = folder / "events.json"
            sources = folder / "sources.json"
            initial = [{"title": {"gl": "Exemplo"}, "date": "2026-12-22", "source_url": "https://example.org/e"}]
            events.write_text(json.dumps(initial), encoding="utf-8")
            sources.write_text(json.dumps({"sources": [], "candidates": [{"name": "pending"}]}), encoding="utf-8")
            with patch.object(import_events, "EVENTS", events), patch.object(import_events, "SOURCES", sources):
                import_events.import_events()
            self.assertEqual(json.loads(events.read_text(encoding="utf-8")), initial)

if __name__ == "__main__":
    unittest.main()

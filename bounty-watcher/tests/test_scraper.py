import json
import sqlite3
import unittest
from unittest.mock import patch

from scraper import extract_records, matches, poll


class ScraperTests(unittest.TestCase):
    def test_extracts_html_links_and_resolves_relative_urls(self):
        source = {"name": "Example", "url": "https://example.test/programs"}
        records = extract_records(
            source,
            b'<a href="/bug-bounty/acme">Acme on Avalanche</a>',
            "text/html",
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["url"], "https://example.test/bug-bounty/acme")
        self.assertTrue(matches(records[0], ["Avalanche"]))

    def test_polls_only_new_or_changed_matching_records(self):
        config = {
            "sources": [{"name": "Example", "url": "https://example.test/feed", "format": "json"}],
            "target_chains": ["Avalanche"],
            "signer_bridge_url": "http://localhost:8765/requests",
            "signer_bridge_token": "test-token",
        }
        content = json.dumps([
            {"name": "Acme", "chain": "Avalanche", "url": "https://example.test/acme"},
            {"name": "Other", "chain": "Ethereum", "url": "https://example.test/other"},
        ]).encode()
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE findings(url TEXT PRIMARY KEY, fingerprint TEXT NOT NULL)")

        with patch("scraper.fetch", return_value=(content, "application/json")):
            with patch("scraper.post_json") as post:
                poll(config, db)
                poll(config, db)
                self.assertEqual(post.call_count, 1)
                self.assertEqual(post.call_args.args[2]["finding"]["change"], "new")

                changed = json.dumps([
                    {"name": "Acme", "chain": "Avalanche", "url": "https://example.test/acme", "scope": "updated"}
                ]).encode()
                with patch("scraper.fetch", return_value=(changed, "application/json")):
                    poll(config, db)
                self.assertEqual(post.call_count, 2)
                self.assertEqual(post.call_args.args[2]["finding"]["change"], "updated")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Offline tests of update.py: versions, tags, pin rewriting, the private-data filter. No network, no GPU."""
import unittest

import update


class UpdateTest(unittest.TestCase):
    def test_tags_order_numerically_and_take_the_peeled_commit(self):
        out = ("a" * 40 + "\trefs/tags/v9.0.0\n" + "b" * 40 + "\trefs/tags/v11.6.0\n"
               + "c" * 40 + "\trefs/tags/v11.6.0^{}\n" + "d" * 40 + "\trefs/tags/v12.0.0-rc1\n")
        tags = update.tag_commits(out)
        self.assertEqual(max(tags, key=update.key), "v11.6.0")
        self.assertEqual(tags["v11.6.0"], "c" * 40)

    def test_no_tags_is_an_error(self):
        with self.assertRaises(update.CannotRun):
            update.tag_commits("")

    def test_only_higher_versions_are_news(self):
        current = {"resolve": "21.2", "mcp": "v7.1.2", "makeresolvedeb": "1.10.1"}
        self.assertEqual(update.newer(current, {"resolve": "21.2.0", "mcp": "v7.1.2", "makeresolvedeb": "1.9.0"}), {})
        self.assertEqual(sorted(update.newer(current, {"resolve": "21.2.1", "mcp": "v11.6.0",
                                                       "makeresolvedeb": "1.9.0"})), ["mcp", "resolve"])

    def test_pin_rewrite(self):
        new = update.set_mcp_pin((update.ROOT / update.DOCKERFILE).read_text(), "v99.0.0", "f" * 40)
        self.assertIn("ARG MCP_TAG=v99.0.0\n", new)
        self.assertIn("ARG MCP_COMMIT=" + "f" * 40 + "\n", new)

    def test_pins_are_readable(self):
        self.assertEqual(sorted(update.pins()[0]), ["makeresolvedeb", "mcp", "resolve"])

    def test_private_data_is_caught(self):
        for text in ("host 192.168.1.20", "10.1.2.3", "/home/someone/x", "a.person@mail.com", "sk-ant-" + "a1" * 12):
            self.assertTrue(update.PRIVATE.search(text), text)
        for text in ("21.2.1.0007", "/home/resolve/Videos", "1+x@users.noreply.github.com", "v11.6.0", '"community_package": "10.0.1"'):
            self.assertFalse(update.PRIVATE.search(text), text)


if __name__ == "__main__":
    unittest.main()

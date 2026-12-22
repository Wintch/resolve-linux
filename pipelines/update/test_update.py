#!/usr/bin/env python3
"""Offline tests of update.py: versions, tags, pin rewriting, the private-data filter. No network, no GPU."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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

    def test_resolve_log_is_saved_before_a_failed_container_goes(self):
        calls = []

        def fake_sh(argv, **kwargs):
            calls.append(" ".join(str(a) for a in argv))
            return (2 if "check.sh" in calls[-1] else 0), ""

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "extras").mkdir()
            env = {"MAKERESOLVEDEB": tmp / "makeresolvedeb_1.0_multi.sh", "RESOLVE_EXTRAS": tmp / "extras"}
            with mock.patch.multiple(update, sh=fake_sh, need_env=env.get, refuse_if_in_use=lambda: None,
                                     gpu_hook=lambda name, *a: calls.append(name)):
                with self.assertRaises(update.CannotRun):
                    update.build_and_test(tmp, tmp, {"resolve": "1.0", "makeresolvedeb": "1.0"}, tmp / "run-x.log")
        saved = next(i for i, c in enumerate(calls) if c.startswith("docker cp") and "DaVinciResolve/logs" in c)
        removed = max(i for i, c in enumerate(calls) if c.startswith("docker volume rm"))
        self.assertLess(saved, removed)
        seeded = next(i for i, c in enumerate(calls) if f"{update.SEED}:/from:ro" in c)
        self.assertLess(seeded, next(i for i, c in enumerate(calls) if "check.sh" in c))
        self.assertEqual(calls[-1], "RESOLVE_UPDATE_GPU_LEAVE")

    def test_a_log_copy_that_hangs_keeps_the_fail_verdict(self):
        def fake_sh(argv, **kwargs):
            line = " ".join(str(a) for a in argv)
            if line.startswith("docker cp"):
                raise update.CannotRun("no end after 60 s")
            return (1 if "check.sh" in line else 0), ""

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "extras").mkdir()
            env = {"MAKERESOLVEDEB": tmp / "makeresolvedeb_1.0_multi.sh", "RESOLVE_EXTRAS": tmp / "extras"}
            with mock.patch.multiple(update, sh=fake_sh, need_env=env.get, refuse_if_in_use=lambda: None,
                                     gpu_hook=lambda *a: None), mock.patch("builtins.print"):
                self.assertFalse(update.build_and_test(tmp, tmp, {"resolve": "1.0", "makeresolvedeb": "1.0"},
                                                       tmp / "run-x.log"))

    def test_the_seed_cannot_be_the_volume_that_gets_removed(self):
        with mock.patch.multiple(update, SEED=update.VOLUME, state_dir=lambda: Path("."), need_env=lambda name: None,
                                 refuse_if_in_use=lambda: None, sh=lambda argv, **kwargs: (0, "")), \
                mock.patch.object(update.shutil, "which", return_value="x"):
            with self.assertRaisesRegex(update.CannotRun, "cannot be"):
                update.preflight()


if __name__ == "__main__":
    unittest.main()

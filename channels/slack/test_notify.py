#!/usr/bin/env python3
"""Offline tests for notify.py (no network, no Slack). Run: python3 channels/slack/test_notify.py"""
import json, os, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import notify


def make_cfg(tmp, **extra):
    state = os.path.join(tmp, "state")
    os.makedirs(state)
    with open(os.path.join(state, "channels.json"), "w") as f:
        json.dump({"agent-chat": "C0AAAAAAAA", "alerts": "C0BBBBBBBB"}, f)
    cfg = {"state_dir": state, "default_channel": "agent-chat",
           "routes": [["disk|watchdog", "alerts"], ["morning", "agent-chat"]]}
    cfg.update(extra)
    path = os.path.join(tmp, "notify.config.json")
    with open(path, "w") as f:
        json.dump(cfg, f)
    return path, state


class NotifyTests(unittest.TestCase):
    def test_split_on_break_line(self):
        parts = notify.split_text("one\n---8<---\ntwo")
        self.assertEqual(parts, ["one", "two"])

    def test_split_long_text_at_lines(self):
        text = "\n".join("line %04d " % i + "x" * 90 for i in range(80))
        parts = notify.split_text(text)
        self.assertGreater(len(parts), 1)
        self.assertTrue(all(len(p) <= notify.MAX + 100 for p in parts))
        self.assertTrue(parts[1].startswith("(continued)"))

    def test_routes_and_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp)
            cfg = notify.load_config(path)
            self.assertEqual(notify.resolve_channel(cfg, session="Disk guard"), "alerts")
            self.assertEqual(notify.resolve_channel(cfg, session="Other"), "agent-chat")
            self.assertEqual(notify.resolve_channel(cfg, channel="explicit"), "explicit")

    def test_channel_id_lookup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp)
            cfg = notify.load_config(path)
            self.assertEqual(notify.channel_id(cfg, "alerts"), "C0BBBBBBBB")
            self.assertEqual(notify.channel_id(cfg, "#alerts"), "C0BBBBBBBB")
            self.assertEqual(notify.channel_id(cfg, "C0CCCCCCCC"), "C0CCCCCCCC")
            self.assertEqual(notify.channel_id(cfg, "unknown"), "unknown")

    def test_state_dir_env_overrides_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp)
            with mock.patch.dict(os.environ, {"SLACK_STATE_DIR": "/somewhere/else"}):
                self.assertEqual(notify.load_config(path)["state_dir"], "/somewhere/else")

    def test_missing_token_without_fallback_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp)
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("LOOPLING_BOT_TOKEN", None)
                with self.assertRaises(RuntimeError):
                    notify.notify("hi", config=path)

    def test_slack_failure_uses_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp, fallback={"telegram_env": "/nonexistent", "chat_id": "1"})
            with mock.patch.dict(os.environ, {"LOOPLING_BOT_TOKEN": "tok"}), \
                 mock.patch.object(notify, "_slack", side_effect=RuntimeError("down")), \
                 mock.patch.object(notify, "_telegram") as tg:
                self.assertEqual(notify.notify("hi", config=path), "telegram")
                tg.assert_called_once()

    def test_slack_success_returns_channel(self):
        with tempfile.TemporaryDirectory() as tmp:
            path, _ = make_cfg(tmp)
            with mock.patch.object(notify, "_slack") as sl:
                self.assertEqual(notify.notify("hi", session="watchdog hit", config=path), "slack:alerts")
                self.assertEqual(sl.call_args[0][1], "alerts")


if __name__ == "__main__":
    unittest.main()

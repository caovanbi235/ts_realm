"""Nút Tự Đánh (realm/features.py auto_fight): bật / giữ / tắt hộp máy của game, không cần server."""
import os
import sys
import threading
import time
import unittest
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from realm import features  # noqa: E402

TS_BOT_PY = os.environ.get("TS_BOT_PYTHON", os.path.expanduser("~/Documents/ts_bot/app/src/main/python"))


class FakeClient:
    running, current_map, auto_combat = True, 23803, False

    def __init__(self, in_battle=False):
        self.state = NS(in_battle=in_battle, support_combat=False)
        self.log = []

    def in_combat(self, idle_secs=4.0):
        return self.state.in_battle

    def apply_auto_mode(self, mode, enabled=None):
        self.auto_combat = enabled
        self.log.append((mode, enabled))

    def combat_ready(self):
        self.log.append("ready")

    def rearm_ready(self):
        self.log.append("rearm")

    def send(self, op, payload):
        self.log.append((op, payload.hex()))

    def _wait_combat_clear(self, idle=1.0, cap=90.0):
        self.log.append(("wait", self.auto_combat, self.state.support_combat))
        self.state.in_battle = False

    def do_daily_dungeon(self, cho_phep=None):
        self.log.append("pb_don")
        return True


def until(cond, timeout=5):
    end = time.time() + timeout
    while not cond() and time.time() < end:
        time.sleep(0.01)
    return cond()


class AutoFightTest(unittest.TestCase):
    def start(self, c):
        stop = threading.Event()
        r = features.Runner(c, None, {}, stop)
        out = []
        t = threading.Thread(target=lambda: out.append(r.auto_fight()), daemon=True)
        t.start()
        self.addCleanup(stop.set)
        return r, stop, t, out

    def test_holds_until_stop_then_finishes_battle(self):
        c = FakeClient()
        _, stop, t, out = self.start(c)
        self.assertTrue(until(lambda: c.log))
        self.assertTrue(c.auto_combat and c.state.support_combat)
        c.state.in_battle = True
        time.sleep(0.1)
        self.assertTrue(t.is_alive())
        stop.set()
        t.join(5)
        # tạm dừng trước, vẫn ra lệnh cho tới khi hết trận, rồi mới tắt
        self.assertEqual(c.log, [("battle", True), (0x41, "0200"), ("wait", True, True), ("battle", False)])
        self.assertFalse(c.auto_combat or c.state.support_combat)
        self.assertEqual(out, [True])

    def test_enabled_mid_battle_arms_after_it_ends(self):
        c = FakeClient(in_battle=True)
        _, stop, t, _ = self.start(c)
        time.sleep(0.1)
        self.assertNotIn("ready", c.log)
        c.state.in_battle = False
        self.assertTrue(until(lambda: "ready" in c.log))
        stop.set()
        t.join(5)
        self.assertEqual(c.log.count("ready"), 1)

    def test_disconnect_ends_without_sending(self):
        c = FakeClient()
        _, _, t, out = self.start(c)
        self.assertTrue(until(lambda: c.log))
        c.running = False
        t.join(5)
        self.assertEqual(c.log, [("battle", True), ("battle", False)])
        self.assertEqual(out, [False])

    def test_next_activity_restores_login_state_once(self):
        c = FakeClient()
        r = features.Runner(c, None, {}, threading.Event())
        r.run(["pb_don"])
        self.assertNotIn("rearm", c.log)               # chưa dùng Tự Đánh thì không gửi gì thêm
        c._auto_fight_off = True
        r.run(["pb_don", "pb_don"])
        self.assertEqual(c.log, ["pb_don", "rearm", "pb_don", "pb_don"])


@unittest.skipUnless(os.path.isdir(os.path.join(TS_BOT_PY, "train_bot")), "không có ts_bot")
class RealClientTest(unittest.TestCase):
    def client(self):
        import tempfile
        from realm import bootstrap
        data = os.path.join(os.path.dirname(TS_BOT_PY), "assets", "train_bot_data")
        bootstrap.prepare({"ts_bot_python": TS_BOT_PY, "ts_bot_data": data, "runtime_dir": tempfile.mkdtemp()})
        from train_bot.client import GameClient
        c = GameClient("u", "t", host="127.0.0.1")
        sent = []
        c.send = lambda op, pl: sent.append((op, pl.hex()))
        c.running, c.current_map = True, 23803
        return c, sent

    def test_stop_right_after_start_still_ends_off(self):
        c, sent = self.client()
        stop = threading.Event()
        t = threading.Thread(target=features.Runner(c, None, {}, stop).auto_fight, daemon=True)
        t.start()
        self.assertTrue(until(lambda: sent))
        stop.set()                                     # chuỗi bật còn đang gửi dở
        t.join(20)
        time.sleep(0.5)
        self.assertIn((0x41, "0100" + c.machinebox_payload().hex()), sent)
        self.assertEqual(sent[-1], (0x41, "0200"))

    def test_packets_with_real_client(self):
        c, sent = self.client()
        stop = threading.Event()
        r = features.Runner(c, None, {}, stop)
        t = threading.Thread(target=r.auto_fight, daemon=True)
        t.start()
        on = (0x41, "0100" + c.machinebox_payload().hex())
        self.assertTrue(until(lambda: on in sent, 10))
        self.assertTrue(c.auto_combat)
        stop.set()
        t.join(15)
        self.assertFalse(t.is_alive())
        self.assertEqual(sent[-1], (0x41, "0200"))
        self.assertFalse(c.auto_combat)
        n = len(sent)
        c._handle_machinebox_paused()                  # server báo đã dừng -> không tự bật lại
        self.assertEqual(len(sent), n)


if __name__ == "__main__":
    unittest.main()

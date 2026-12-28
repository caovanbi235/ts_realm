"""Đặc kỹ võ tướng (skill thức tỉnh) thiếu trong dữ liệu ts_bot: realm/special_skills.py."""
import json
import os
import subprocess
import sys
import unittest
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from realm import special_skills as sp  # noqa: E402

TS_BOT_PY = os.environ.get("TS_BOT_PYTHON", os.path.expanduser("~/Documents/ts_bot/app/src/main/python"))


def wiki(name):
    with open(os.path.join(ROOT, "data", "wiki", name), encoding="utf-8") as f:
        d = json.load(f)
    rows = d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list))
    return {r["id"]: r for r in rows}


class SpecialSkillTest(unittest.TestCase):
    def test_tables_match_wiki(self):
        npc, skill = wiki("npc.json"), wiki("skill.json")
        for pid, sid in sp.SPECIAL.items():
            self.assertEqual(npc[pid]["s4"], sid)
        for sid, v in sp.SKILLS.items():
            self.assertEqual((skill[sid]["name"], skill[sid]["sp"]), (v["name"], v["cost"]))
        for pid, (name, sk) in sp.PETS.items():
            self.assertEqual((npc[pid]["name"], tuple(npc[pid]["sk"])), (name, sk))

    def test_does_not_override_ts_bot_data(self):
        cfg = NS(SKILL_INFO={46002: {"cost": 1}}, PET_SPECIAL_SKILL={45523: 7}, PET_SKILLS={}, PET_NAMES={})
        sp.install(NS(config=cfg))
        self.assertEqual((cfg.SKILL_INFO[46002], cfg.PET_SPECIAL_SKILL[45523]), ({"cost": 1}, 7))


REAL = r'''
import sys, tempfile, os
sys.path.insert(0, sys.argv[1])
from realm import bootstrap
py = sys.argv[2]
bootstrap.prepare({"ts_bot_python": py, "runtime_dir": tempfile.mkdtemp(),
                   "ts_bot_data": os.path.join(os.path.dirname(py), "assets", "train_bot_data")})
from train_bot import client, combat
from realm import loadout, party_pets, realm_login
from types import SimpleNamespace as NS
realm_login.install(client)
P, S = 45523, 46002
c = client.GameClient("u", "t", host="127.0.0.1")
c.state.carried_pets = [(P, "Quan Vũ")]
ids = lambda: [s["id"] for s in loadout.loadout(c)["pets"][0]["skills"]]
assert ids() == [13029, 13033, 21024], ids()             # chưa mở đặc kỹ: không cho chọn
c.pet_special_skill[P] = True
assert ids()[-1] == S, ids()
e = loadout.loadout(c)["pets"][0]["skills"][-1]
assert (e["name"], e["cost"], e["cat"]) == ("Cuồng Long Phá Nguyệt", 450, 2), e
c.state.enemy_hp = {1: 5000, 2: 5000}
u = lambda sp: NS(role_id=P.to_bytes(2, "little") + bytes(6), sp=sp)
assert party_pets.decide(c, combat, 2, 0, u(700), S).skill == S          # 2K: võ tướng phụ đánh skill đã chọn
assert party_pets.decide(c, combat, 2, 0, u(100), S).skill != S          # thiếu SP: skill khác
print("PASS")
'''


@unittest.skipUnless(os.path.isdir(os.path.join(TS_BOT_PY, "train_bot")), "không có ts_bot")
class RealClientTest(unittest.TestCase):
    def test_quan_vu_vo_thanh(self):
        # tiến trình riêng: install() vá GameClient toàn cục
        r = subprocess.run([sys.executable, "-c", REAL, ROOT, TS_BOT_PY], capture_output=True, text=True, timeout=60)
        self.assertIn("PASS", r.stdout, r.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()

"""Bảng Skill chung (realm/loadout.apply_common): một bảng dùng cho mọi hoạt động."""
import os
import subprocess
import sys
import threading
import unittest
from types import SimpleNamespace as NS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from realm import features, loadout  # noqa: E402

TS_BOT_PY = os.environ.get("TS_BOT_PYTHON", os.path.expanduser("~/Documents/ts_bot/app/src/main/python"))


def skills(rules):
    return [r["skill"] for r in rules]


class CommonTableTest(unittest.TestCase):
    def test_mode_choice_first_and_common_survives_clear(self):
        c = NS(state=NS(battle_config={"char": [{"skill": 1}]}, active_pet_id=7))
        loadout.apply_common(c, 100, {7: 200, 8: 300, 9: 0})
        loadout.apply(c, {"char_skill": 101, "pet_skill": 201}, mode="npc40")
        cfg = c.state.battle_config
        self.assertEqual(skills(cfg["char"]), [101, 1, 100])
        self.assertEqual({k: skills(v) for k, v in cfg["pets"].items()}, {"7": [201, 200], "8": [300]})
        loadout.clear(c, "npc40")
        cfg = c.state.battle_config
        self.assertEqual(skills(cfg["char"]), [1, 100])
        self.assertEqual({k: skills(v) for k, v in cfg["pets"].items()}, {"7": [200], "8": [300]})
        loadout.apply_common(c)                        # về tự động: gỡ sạch bảng cũ
        self.assertEqual(skills(c.state.battle_config["char"]), [1])
        self.assertNotIn("pets", c.state.battle_config)

    def test_applied_before_every_activity(self):
        seen = []

        class R(features.Runner):
            def pb_don(self):
                seen.append(skills(self.c.state.battle_config["char"]))
                return True
            pb_doi = world_boss = npc40 = nhi_kieu = tower2k = pb_don
        names = [n for n in features.Runner.ALL if n != "auto_fight"]
        R(NS(state=NS(), running=True), None, {"char_skill": 5}, threading.Event()).run(names)
        self.assertEqual(seen, [[5]] * len(names))

    def test_auto_fight_applies_after_battle_config_reset(self):
        stop = threading.Event()
        c = NS(state=NS(in_battle=False, battle_config={}), running=True, current_map=1, send=lambda *a: None,
               in_combat=lambda *a, **k: False, _wait_combat_clear=lambda **k: True)
        seen = []

        def mode(name, on):
            if on:
                c.state.battle_config = {}             # như apply_auto_mode thật
                stop.set()
            else:
                seen.append(skills(c.state.battle_config["pets"]["7"]))
        c.apply_auto_mode = mode
        r = features.Runner(c, None, {"pet_skills": {7: 200}}, stop)
        r._cho_phep = lambda n=iter([None]): next(n, "đã bấm dừng")
        r.auto_fight()
        self.assertEqual(seen, [[200]])


REAL = r'''
import sys, tempfile, os
sys.path.insert(0, sys.argv[1])
from realm import bootstrap
py = sys.argv[2]
bootstrap.prepare({"ts_bot_python": py, "runtime_dir": tempfile.mkdtemp(),
                   "ts_bot_data": os.path.join(os.path.dirname(py), "assets", "train_bot_data")})
from train_bot import client, combat
from realm import combat_rules, loadout, realm_login
combat_rules.install(combat, {"tsm_modes": ["npc40", "nhi_kieu", "boss"], "npc40_ai": "ts_manager"})
realm_login.install(client)
P, S, CHAR = 45523, 46002, 13010
def pick(mode, quest=False, boss=False, sp=700, common=True, own=None):
    c = client.GameClient("u", "t", host="127.0.0.1")
    c.pet_special_skill[P] = True
    st = c.state
    st.my_atype, st.active_pet_id, st.support_combat = 2, P, True
    st.realm_mode, st.quest_mode, st.boss_mode = mode, quest, boss
    st.skills_char, st.pet_skills = [13009, 13010, 13013], c.pet_usable_skills(P)
    st.enemy_hp, st.enemy_slots, st.enemy_gen = {1: 5000, 2: 5000, 3: 5000}, [1, 2, 3], 1
    for u in (st.char, st.pet):
        u.hp = u.hp_max = 1000; u.sp = sp; u.sp_max = 1000
    if common:
        loadout.apply_common(c, CHAR, {P: S})
    if own:
        loadout.apply(c, {"pet_skill": own}, mode=mode)
    opts = [(2, 1), (2, 2), (2, 3)]
    return combat.decide_char(st, opts).skill, combat.decide_pet(st, opts).skill
for m in (("boss", False, True), ("npc40", True), ("nhi_kieu", True), ("nhi_kieu", False), (None, False, True),
          (None, True), (None, False)):
    assert pick(*m) == (CHAR, S), (m, pick(*m))
    assert pick(*m, sp=0) == (10000, 10000), (m, pick(*m, sp=0))
assert pick(None, common=False)[1] != S                       # không có bảng: farm không dùng đặc kỹ
assert pick("npc40", True, own=13029)[1] == 13029             # skill riêng của chế độ được ưu tiên
assert pick("nhi_kieu", False, own=13029)[1] == 13029         # thành viên party (không có quest_mode)
print("PASS")
'''


@unittest.skipUnless(os.path.isdir(os.path.join(TS_BOT_PY, "train_bot")), "không có ts_bot")
class RealCombatTest(unittest.TestCase):
    def test_every_mode_uses_table(self):
        # tiến trình riêng: install() vá train_bot toàn cục
        r = subprocess.run([sys.executable, "-c", REAL, ROOT, TS_BOT_PY], capture_output=True, text=True, timeout=60)
        self.assertIn("PASS", r.stdout, r.stderr[-1800:])


if __name__ == "__main__":
    unittest.main()

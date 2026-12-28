"""Đặc kỹ (skill thức tỉnh) của võ tướng mà dữ liệu ts_bot còn thiếu.

ts_bot chỉ cho dùng đặc kỹ khi đủ 3 điều: võ tướng ĐÃ MỞ (cờ trong gói S:015-008), có mã đặc kỹ trong
npc_special_skill.json, và skill có trong skills_data.json. Vài võ tướng mới của TS Realm không có trong hai
file đó (vd Quan Vũ Võ Thánh 45523 + Cuồng Long Phá Nguyệt 46002) nên app không hiện skill để chọn.

Bảng lấy từ data/wiki/npc.json (s4 = đặc kỹ, sk = 3 skill thường) và data/wiki/skill.json. Đặc kỹ bị động
(Na Tra, Trụ Vương, Đát Kỷ...) không đưa vào vì không ra lệnh được. Chỉ điền chỗ thiếu, không đè dữ liệu
ts_bot; cờ "đã mở" vẫn do server quyết định.
"""
from __future__ import annotations

# mã võ tướng -> mã đặc kỹ chủ động
SPECIAL = {
    22113: 22030, 22114: 22040, 22115: 22041, 22117: 22031, 22119: 21044,   # Lưu / Quan / Trương / Đổng / Gia Cát BDY
    45505: 22042,       # Đổng Bạch: Ám Hồn Truy Sát
    45510: 22044,       # Bế Nguyệt Điêu Thuyền: Băng Tinh Thủ Hộ
    45519: 42004,       # Nhị Lang Thần: Huyễn Diệt Thiên Nhãn
    45520: 46001,       # Trương Phi Vạn Nhân Địch: Hét Sập Trường Bản
    45523: 46002,       # Quan Vũ Võ Thánh: Cuồng Long Phá Nguyệt
    45524: 46003,       # Điêu Thuyền Khuynh Quốc: Bế Nguyệt Chi Nhan
    45525: 46004,       # Chân Cơ Lạc Thần: Lạc Thần Xả Thân
}

# cat: 2 = đánh (không combo, như 46001), 5 = hỗ trợ; splash: 8 = toàn đội địch, 1 = đơn
SKILLS = {
    46002: {"name": "Cuồng Long Phá Nguyệt", "cost": 450, "cat": 2, "splash": 8, "element": 4},
    46003: {"name": "Bế Nguyệt Chi Nhan", "cost": 220, "cat": 5, "splash": 8, "element": 2},
    46004: {"name": "Lạc Thần Xả Thân", "cost": 258, "cat": 2, "splash": 1, "element": 2},
}

# võ tướng pets.json của ts_bot chưa có: tên + 3 skill thường
PETS = {
    45505: ("Đổng Bạch", (23003, 23021, 23011)),
    45506: ("Đát Kỷ", (23025, 23023, 23011)),
    45510: ("Bế Nguyệt Điêu Thuyền", (11031, 11048, 11034)),
    45513: ("Lạc Thần‧Chân Cơ", (23017, 23009, 23004)),
    45514: ("Tài Nữ‧Thái Diễm", (12026, 12030, 12059)),
    45525: ("Chân Cơ Lạc Thần", (11030, 11031, 21029)),
}


def _table(config, name):
    t = getattr(config, name, None)
    if t is None:
        t = {}
        setattr(config, name, t)
    return t


def install(client_module) -> None:
    config = getattr(client_module, "config", None)
    if config is None:
        return
    info, special = _table(config, "SKILL_INFO"), _table(config, "PET_SPECIAL_SKILL")
    skills, names = _table(config, "PET_SKILLS"), _table(config, "PET_NAMES")
    for sid, v in SKILLS.items():
        info.setdefault(sid, dict(v))
    for pid, sid in SPECIAL.items():
        special.setdefault(pid, sid)
    for pid, (name, sk) in PETS.items():
        skills.setdefault(pid, list(sk))
        names.setdefault(pid, name)

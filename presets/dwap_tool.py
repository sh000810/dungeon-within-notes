# -*- coding: utf-8 -*-
"""
Dungeon Within (v0.8.1) DWAP1 Preset Manager & Master ID Registry Builder.
Permanent workspace utility for decoding, archiving, and generating verified DWAP1 share codes.
"""
import os
import json
import zlib
import base64
from collections import defaultdict

PRESETS_DIR = "/Users/ben.chang/Documents/antigravity/excited-kepler/presets"
SCRATCH_DIR = "/Users/ben.chang/.gemini/antigravity/brain/4eb72432-e60a-48e7-8c1d-fdfad4ace456/scratch"

def decode_dwap(code: str) -> dict:
    ver, crc, b64 = code.strip().split(":")
    assert ver == "DWAP1", f"Unsupported version: {ver}"
    raw = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
    actual_crc = f"{zlib.crc32(raw) & 0xffffffff:08X}"
    assert actual_crc == crc, f"CRC mismatch: {actual_crc} != {crc}"
    return json.loads(zlib.decompress(raw, -15).decode("utf-8"))

def encode_dwap(obj: dict) -> str:
    compact = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    comp = zlib.compressobj(level=9, method=zlib.DEFLATED, wbits=-15)
    raw = comp.compress(compact) + comp.flush()
    crc = f"{zlib.crc32(raw) & 0xffffffff:08X}"
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    code = f"DWAP1:{crc}:{b64}"
    # Self round-trip verify
    rt = decode_dwap(code)
    assert rt["v"] == obj["v"] and len(rt["cr"]) == len(obj["cr"])
    return code

def build_master_registry():
    """Merge all captured user dumps into a single permanent Master ID Registry."""
    sources = [
        os.path.join(SCRATCH_DIR, "dwap_decoded.json"),
        os.path.join(SCRATCH_DIR, "dwap_v2_user.json"),
        os.path.join(PRESETS_DIR, "raw_full_dump_ostea.json"),
    ]
    cats = defaultdict(set)
    events = set()
    for p in sources:
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
        for item in d.get("cr", []):
            cat, key, _ = item.split(":")
            cats[cat].add(key)
        for ev in d.get("er", []):
            events.add(ev.split(":")[0])

    registry = {
        "game_version": "v0.8.1 Build 229",
        "demon_lords": {
            "UDD001": {"name": "德斯波尼亞 (Desponia)", "asc_prefix": "ASC_D", "relic_prefix": "ART_U1_"},
            "UDD002": {"name": "奧斯特亞 (Ostea)", "asc_prefix": "ASC_O", "relic_prefix": "ART_U2_"},
            "BST001": {"name": "蕾亞 (Rhea)", "asc_prefix": "ASC_R", "relic_prefix": "ART_B1_"},
            "BST002": {"name": "札莉亞 (Zaria)", "asc_prefix": "ASC_Z", "relic_prefix": "ART_B2_"},
            "ELM001": {"name": "奧拉 (Aura)", "asc_prefix": "ASC_A", "relic_prefix": "ART_E1_"},
            "ELM002": {"name": "昆特莎 (Quintessa)", "asc_prefix": "ASC_Q", "relic_prefix": "ART_E2_"},
        },
        "categories": {
            "0_relics": sorted(cats["0"]),
            "1_ascensions_and_curses": sorted(cats["1"]),
            "3_goddess_blessings": sorted(cats["3"]),
            "4_authority_options": sorted(cats["4"]),
            "5_demon_lord_traits": sorted(cats["5"]),
            "6_facilities": sorted(cats["6"]),
        },
        "events": sorted(events),
        "counts": {
            "relics": len(cats["0"]),
            "ascensions_and_curses": len(cats["1"]),
            "goddess_blessings": len(cats["3"]),
            "authority_options": len(cats["4"]),
            "demon_lord_traits": len(cats["5"]),
            "facilities": len(cats["6"]),
            "events": len(events),
        },
    }
    reg_path = os.path.join(PRESETS_DIR, "master_id_registry.json")
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(registry, f, ensure_ascii=False, indent=2)
    print("Archived master_id_registry.json:", registry["counts"])
    return registry

def build_ostea_complete(registry):
    """Build the clean, complete, verified Ostea Constitution + Pure Essence Farm DWAP1 preset."""
    with open(os.path.join(PRESETS_DIR, "raw_full_dump_ostea.json"), "r", encoding="utf-8") as f:
        base = json.load(f)
    with open(os.path.join(SCRATCH_DIR, "dwap_ultimate.json"), "r", encoding="utf-8") as f:
        rhea_ult = json.load(f)

    # Start from clean layout & user-confirmed base settings
    d = json.loads(json.dumps(base))
    d["ult"] = False
    d["psSec"] = 0
    d["cMod"] = 2          # 精髓收集
    d["cTrn"] = False      # 不限超越怪
    d["cEss"] = True       # 優先精髓未滿
    d["scS"] = True        # 聖所只開獻祭
    d["scR"] = False
    d["scF"] = False
    d["rru"] = True
    d["rba"] = True
    d["layout"]["name"] = "奧斯特亞體質完全體"
    d["layout"]["mawangIndex"] = "UDD002"

    cr = []

    # --- CAT 0: Relics (57 verified items from base, already clean Ostea + T1~T4 + Acorn + Event + Demon God) ---
    for item in base["cr"]:
        if item.startswith("0:"):
            cr.append(item)

    # --- CAT 1: Ascensions (Ostea ALL 10 + Common proven + Curses proven w/ safe fallback buffer) ---
    # Ostea exclusive (10 items -> Priority 1)
    ostea_ascs = [k for k in registry["categories"]["1_ascensions_and_curses"] if k.startswith("ASC_O")]
    for k in ostea_ascs:
        cr.append(f"1:{k}:1")

    # Common Ascensions & Promotions (carry over user's proven Rhea common set + promote C44/C46 tank/CON legendaries)
    rhea_common = {x.split(":")[1]: int(x.split(":")[2]) for x in rhea_ult["cr"] if x.startswith("1:ASC_C") and not x.startswith("1:ASC_CR")}
    rhea_common["ASC_C44"] = 2   # Legendary common tank/HP/CON candidate (previously unset in Rhea)
    rhea_common["ASC_C46"] = 2   # Legendary common tank/HP/CON candidate (previously unset in Rhea)
    for k in sorted(rhea_common.keys()):
        cr.append(f"1:{k}:{rhea_common[k]}")

    # Curses (17 items: proven priorities + put CR01/CR04/CR09 cleanly at Priority 5 as deterministic fallback buffer!)
    rhea_curses = {x.split(":")[1]: int(x.split(":")[2]) for x in rhea_ult["cr"] if x.startswith("1:ASC_CR")}
    for fallback_k in ("ASC_CR01", "ASC_CR04", "ASC_CR09"):
        if fallback_k not in rhea_curses:
            rhea_curses[fallback_k] = 5
    for k in sorted(rhea_curses.keys()):
        cr.append(f"1:{k}:{rhea_curses[k]}")

    # --- CAT 3: Goddess Blessings (all 16 items from user's proven set) ---
    for item in base["cr"]:
        if item.startswith("3:"):
            cr.append(item)

    # --- CAT 4: Authority Options (Ostea-tailored: 10 Ostea specializations + best universal upgrades) ---
    valid_cat4 = set(registry["categories"]["4_authority_options"])
    ostea_cat4 = {
        # Priority 1: Core Damage + Whirlwind/Storm duration/tick + TempHP + Top 4 Ostea Specializations
        "Damage_Heavy": 1,
        "Tick_Rapid": 1,
        "EntityTime_Linger": 1,
        "TempHP_Amplify": 1,
        "M_GrindingAxe": 1,       # 粉碎迴旋 (迴旋斧核心!)
        "M_DeepFracture": 1,      # 深部粉碎
        "M_FractureSpread": 1,    # 骨折傳播
        "M_BoneShrapnel": 1,      # 骨片破裂
        # Priority 2: Ammo / Fire Rate / Cooldown / Other Ostea Specializations
        "Ammo_Magazine": 2,
        "Ammo_RapidFire": 2,
        "Ammo_Conserve": 2,
        "Cool_FastCharge": 2,
        "Shot_Extra": 2,
        "Volley_Multi": 2,
        "M_TitanAxe": 2,          # 巨神斧
        "M_FocusedBoneShot": 2,   # 集中骨片射擊
        "M_PiercingSplinters": 2, # 貫穿骨片
        "M_MarrowSupply": 2,      # 骨髓補給
        # Priority 3: Reload / Area / Bone Armor survival specializations
        "Ammo_FastReload": 3,
        "Hitbox_Large": 3,
        "Radius_Wide": 3,
        "ExtraTarget_Add": 3,
        "StackApply_Accelerate": 3,
        "M_RegeneratingArmor": 3, # 再生骨鎧
        "M_RetaliatingArmor": 3,  # 反擊骨鎧
        # Priority 4: Useful secondary generic options
        "Bounce_Ricochet": 4,
        "Pierce_Enhance": 4,
        "Shot_HighSpeed": 4,
        "BuffTime_Blessing": 4,
        "Heal_Amplify": 4,
    }
    for k, v in ostea_cat4.items():
        assert k in valid_cat4, f"Invalid CAT4 key: {k}"
        cr.append(f"4:{k}:{v}")

    # --- CAT 5: Demon Lord Traits (Laser-focused 5 categories! Total 17 items) ---
    valid_cat5 = set(registry["categories"]["5_demon_lord_traits"])
    ostea_cat5 = {
        # Priority 1: Authority Core + Dual Propagation (Tyrant + Elite Few!)
        "TR_AUT_BSC_01": 1,   # 權能基礎
        "TR_AUT_BSC_02": 1,   # 權能基底
        "TR_AUT_SUP_01": 1,   # 君主庇護
        "TR_AUT_SUP_02": 1,   # 壓制之鎖
        "TR_AUT_SPC_01": 1,   # 壓倒性規模
        "TR_LGN_LDR_02": 1,   # 暴君波及力 (全場體質傳播 +50%!)
        "TR_ELT_DOM_01": 1,   # 少數精銳 (魔王房體質傳播 +100%!)
        # Priority 2: Trap Slow/Debuff + Royal Guard & Four Kings
        "TR_TRP_CC_01": 2,    # 麻醉針 (緩速 40%)
        "TR_TRP_CC_02": 2,    # 殘酷環境 (全敵 AC/豁免 -6)
        "TR_ELT_GRP_01": 2,   # 魔王親衛隊 (魔王房減支配)
        "TR_ELT_GRP_04": 2,   # 魔王四天王 (魔王房全屬性 +2/3/4)
        # Priority 3: Physical Crit Trio (synergizes with Ostea physical + WarForge + 3 Reapers!)
        "TR_CMB_ATK_01": 3,   # 魯莽攻擊
        "TR_CMB_ATK_02": 3,   # 暴擊強化
        "TR_CMB_ATK_03": 3,   # 殘酷暴擊
        "TR_AUT_SPC_02": 3,   # 特殊權能次級
        # Priority 5: Ult traits lowered since ult=False
        "TR_AUT_ULT_01": 5,
        "TR_AUT_ULT_02": 5,
    }
    for k, v in ostea_cat5.items():
        assert k in valid_cat5, f"Invalid CAT5 key: {k}"
        cr.append(f"5:{k}:{v}")

    # --- CAT 6: Facilities (All 44 items from base, already tuned for Ostea: WarForge:1, TitanHall:1, Rampart:2, Unholy:2, ForceField:2, ZeroRune:3, Gladiator/Frenzy:4, Leyline:5) ---
    for item in base["cr"]:
        if item.startswith("6:"):
            cr.append(item)

    d["cr"] = cr

    # --- EVENTS (All 23 events configured!) ---
    ev_map = dict(x.split(":") for x in base["er"])
    ev_map["CHIMERA_LABORATORY"] = "2"            # 選 2 心臟 [永動之心]: 體質+5 & 每8秒比例回血!
    ev_map["STRATEGIC_COMMAND_BLUEPRINT"] = "1"   # 選 1 要塞化 [力場發生器]: 搭配戰神鍛造廠組合!
    ev_map["TANGLED_BLOODLINE"] = "3"             # 選 3 離開: 防止洗掉已畢業的神話氣質!
    d["er"] = [f"{k}:{v}" for k, v in ev_map.items()]

    # Verify total cr count
    code = encode_dwap(d)
    out_json = os.path.join(PRESETS_DIR, "ostea_con_farm.json")
    out_txt = os.path.join(PRESETS_DIR, "ostea_con_farm.txt")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write(code)

    # Also archive Rhea ultimate preset cleanly in presets/ (with TANGLED_BLOODLINE:3 safety!)
    rhea_ev = dict(x.split(":") for x in rhea_ult["er"])
    rhea_ev["TANGLED_BLOODLINE"] = "3"
    rhea_ult["er"] = [f"{k}:{v}" for k, v in rhea_ev.items()]
    rhea_code = encode_dwap(rhea_ult)
    with open(os.path.join(PRESETS_DIR, "rhea_thunder_farm.json"), "w", encoding="utf-8") as f:
        json.dump(rhea_ult, f, ensure_ascii=False, indent=2)
    with open(os.path.join(PRESETS_DIR, "rhea_thunder_farm.txt"), "w", encoding="utf-8") as f:
        f.write(rhea_code)

    from collections import Counter
    cat_counts = Counter(x.split(":")[0] for x in d["cr"])
    print(f"OSTEA COMPLETE BUILT! Total cr={len(d['cr'])}, per-cat={dict(sorted(cat_counts.items()))}, events={len(d['er'])}")
    print(f"Code len={len(code)}, CRC={code.split(':')[1]}")
    print("\n--- OSTEA COMPLETE SHARE CODE ---")
    print(code)

if __name__ == "__main__":
    reg = build_master_registry()
    build_ostea_complete(reg)

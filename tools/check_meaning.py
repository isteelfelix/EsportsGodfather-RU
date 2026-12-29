"""Regression checks for previously mistranslated rules, thresholds and warnings."""

import re
import sys
from pathlib import Path

from localization import ROOT, fields


def validate(folder):
    en = fields(ROOT / "en")
    ru = fields(folder)
    failures = []
    count = 0

    def check(key, *patterns):
        nonlocal count
        count += 1
        text = re.sub(r"\[[^]]+\]", "", ru[key].casefold()).replace(",", ".")
        for pattern in patterns:
            if not re.search(pattern, text):
                failures.append((key, pattern))
                break

    for key, original in en.items():
        table, row, field = key
        if table == "Skill" and field == "Desc":
            if original.startswith("At the start of the game"):
                check(key, "в начале (игры|матча)|на старте (игры|матча)")
            if "Critical Chance is at least" in original:
                check(
                    key,
                    r"шанс\w* (?:крит\w* )?(?:удара )?не ниже|шанс\w* крит\w* (?:удара )?не менее",
                )
            if "Presence" in original and ("HP is at least" in original or "HP is ≥" in original):
                raw = re.sub(r"\[[^]]+\]", "", original)
                hp = re.search(r"(\d+%) of Max HP", raw).group(1)
                bonus = re.search(r"(\d+) Presence", raw).group(1)
                check(key, rf"не ниже {hp}", rf"\b{bonus} (к )?присутстви")
        elif table == "UI":
            if "delete your current save" in original:
                check(key, r"удал", r"сохранен", r"нов\w+ игр")
            if "overwrite the save in the last slot" in original:
                check(key, r"последн\w+ слот", r"перезапис")
            if original == "View Colossus Rules":
                check(key, "колосс")
            if original == "View Herald Rules":
                check(key, "герольд")
            if original == "Transfer Window Closes in 2 weeks":
                check(key, r"(2|две) недел")
            if original == "0.75m²":
                check(key, r"0\.75\s*[мm]²")
        elif table == "Card" and field == "Description":
            if row in {"RU00018", "RU00020", "RU00021"}:
                check(
                    key,
                    r"100%.{0,24}(?:здоров|оз)",
                    r"6 ход",
                    r"(?:одн|1 ).*за ход|за ход.*(?:одн|1 )",
                )
            if row == "TC10017":
                check(key, r"5 ход", r"80%.{0,22}золот")
            if row == "SC10028":
                check(key, r"не (?:складыва|суммир)")
            if row == "157":
                check(key, r"до (?:конца|окончания) (?:текущей )?(?:игры|матча)")
        elif table == "AdjustableRule" and row == "ADR1070" and field == "Desc":
            check(key, r"10 (?:крип|монстр)", r"75 золот")
    print(f"Meaning checks: {count} fields, {len(failures)} failures")
    for key, pattern in failures[:8]:
        print(key, pattern)
    return failures


if __name__ == "__main__":
    sys.exit(bool(validate(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "src")))

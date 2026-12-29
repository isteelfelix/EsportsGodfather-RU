"""Extract, compare and check Esports Godfather language packs. Python 3.10+."""

import argparse
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
XML = "EnglishFGUI.xml"


def unique(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"duplicate key {k}")
        out[k] = v
    return out


def extract(game, dest):
    import UnityPy

    (bundle,) = (game / "Esport Godfather_Data/StreamingAssets/aa/StandaloneWindows64").glob(
        "setting_assets_all_*.bundle"
    )
    env = UnityPy.load(str(bundle))
    (pack,) = [
        obj
        for name, obj in env.container.items()
        if name.endswith("/LanguagePackSettingObject/English.asset")
    ]
    tree = pack.read_typetree()
    dest.mkdir(parents=True, exist_ok=False)
    for block in tree["textBlocks"]:
        rows = unique(
            (r["key"], unique((c["key"], c["value"]) for c in r["value"]["kvPairs"]))
            for r in block["itemTextDict"]["kvPairs"]
        )
        path = dest / (block["key"] + ".json")
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), "utf-8")
    (dest / XML).write_bytes(tree["fairyGuiXml"].encode("utf-8"))
    print("Extracted", len(tree["textBlocks"]), "tables to", dest)


def fields(folder):
    result = {}
    for path in sorted(folder.glob("*.json")):
        data = json.loads(path.read_text("utf-8-sig"), object_pairs_hook=unique)
        for row, entry in data.items():
            for key, value in entry.items():
                if not isinstance(value, str):
                    raise TypeError((path, row, key))
                result[path.stem, row, key] = value
    for x in ET.parse(folder / XML).getroot():
        key = ("UI", x.attrib["name"], x.get("mz"))
        if key in result:
            raise ValueError(f"duplicate XML entry {key}")
        result[key] = x.text or ""
    return result


def tokens(s, ui):
    args = re.findall(r"\{([^{}]+)\}", s)
    if ui:
        args = [a.split("=", 1)[0] for a in args]
    tags = re.findall(r"<[a-zA-Z/][^<>\n]*>|\[l_[a-zA-Z_]+:[^\]]+\]", s)
    return Counter(args + tags + re.findall(r"@\w+@", s))


def color_balance(s):
    return len(re.findall(r"\[(?:\w+_c|\w+_color|color=[^\]]+)\]", s)) - s.count("[/color]")


def check(folder):
    original = fields(ROOT / "en")
    ru = fields(folder)
    errors = []
    if {p.name for p in folder.glob("*.json")} != {p.name for p in (ROOT / "en").glob("*.json")}:
        errors.append("Different table names")
    for k in original.keys() ^ ru.keys():
        errors.append(("key", k))
    for k in original.keys() & ru.keys():
        a, b = original[k], ru[k]
        ui = k[0] == "UI"
        if bool(a.strip()) != bool(b.strip()):
            errors.append(("empty", k))
        if tokens(a, ui) != tokens(b, ui):
            errors.append(("tokens", k))
        if re.search(r"(^\s*(?:TODO:|// TODO)|@[A-Z]\b|\ufffd)", b) and b != a:
            errors.append(("unfinished", k))
        if color_balance(b) and not color_balance(a):
            errors.append(("unbalanced color", k))
        if (
            re.search(r"\[l_\w+:[^]]*\[|\[(?:\w+_c|\w+_color)\]\[(?:\w+_c|\w+_color)\]", b)
            and b != a
        ):
            errors.append(("nested tag", k))
        if k[2] in ("TextureUrl", "API") and a != b:
            errors.append(("identifier", k))
    print(
        f"{len(original)} fields, {sum(k[0] == 'UI' for k in original)} UI entries, {len(errors)} errors"
    )
    if errors:
        for error in sorted(errors, key=str)[:25]:
            print(error)
        raise SystemExit(1)


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    commands = cli.add_subparsers(dest="command", required=True)
    c = commands.add_parser("check")
    c.add_argument("folder", nargs="?", type=Path, default=ROOT / "src")
    c = commands.add_parser("extract")
    c.add_argument("game", type=Path)
    c.add_argument("dest", type=Path)
    c = commands.add_parser("diff")
    c.add_argument("next", type=Path)
    c.add_argument("report", type=Path)
    opt = cli.parse_args()
    if opt.command == "check":
        check(opt.folder)
    elif opt.command == "extract":
        extract(opt.game, opt.dest)
    else:
        old, new, ru = map(fields, [ROOT / "en", opt.next, ROOT / "src"])
        report = [
            [*k, new.get(k), old.get(k), ru.get(k)]
            for k in sorted(old.keys() | new.keys(), key=lambda k: (k[0], k[1], k[2] or ""))
            if old.get(k) != new.get(k)
        ]
        with opt.report.open("x", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(len(report), "changes")

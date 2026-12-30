"""Check regional preferences, optionally against a Starsector installation. No writes."""
import argparse
import csv
import re
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GAME = Path(r"C:\Program Files (x86)\Fractal Softworks\Starsector")
NAVIES = "kazeron westernesse madeira mazalot salamanca laicaille yesod mayasura olinadu".split()
PACKS = {
    "vanilla": 13, "pl_additions": 8, "platt": 30, "swp": 7,
    "NSP": 3, "jaydeepiracy": 3, "Meatball-Wondrous_Weapons": 4,
}
STOCK_ROLES = [
    {"vigilance", "brawler", "monitor"}, {"hammerhead", "sunder"},
    {"falcon", "eagle", "champion", "gryphon"}, {"conquest", "pegasus"},
    {"drover"}, {"heron"},
]
FEDERAL = {
    "pl_alcazar", "swp_eagle_black", "swp_eagle_white",
    "platt_plataea", "platt_isthmus", "platt_menelaus", "platt_tethys",
    "platt_aegisthus", "platt_iapetus", "platt_talos", "platt_orpheus",
    "platt_aegaeon", "platt_tantalus",
}
FACTION = "data/world/factions/persean_league.faction"


def check(ok, message):
    if not ok:
        raise SystemExit("FAIL " + message)


def check_table(path):
    weights, packs = {}, {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        check(reader.fieldnames == ["hull", "pack", *NAVIES], f"wrong header in {path}")
        for row in reader:
            check(None not in row and None not in row.values(), f"row {reader.line_num} width")
            hull = row["hull"]
            check(re.fullmatch(r"[a-zA-Z0-9_]+", hull), f"malformed hull ID {hull!r}")
            check(hull not in weights, f"duplicate hull {hull}")
            packs[hull] = row["pack"]
            weights[hull] = [float(row[navy]) for navy in NAVIES]
            check(all(0 <= w <= 4 for w in weights[hull]), f"{hull} weight outside 0..4")
    check(Counter(packs.values()) == PACKS, f"unexpected pack counts {Counter(packs.values())}")
    stock = {hull for hull, pack in packs.items() if pack == "vanilla"}
    check(stock == set().union(*STOCK_ROLES), "vanilla lineup changed")
    check({h for h, w in weights.items() if not any(w)} == FEDERAL, "federal exclusions changed")
    for hull in ("nsp_upgradedmule", "w_w_igneon"):
        check(weights[hull] == [1] * len(NAVIES), f"{hull} support weights changed")
    for i, navy in enumerate(NAVIES):
        for role in STOCK_ROLES:
            check(any(weights[h][i] for h in role), f"{navy} lacks vanilla picks from {role}")
        for role in STOCK_ROLES[:3]:
            check(max(weights[h][i] for h in role) > 1, f"{navy} no preferred hull in {role}")
    check(len({tuple(weights[h][i] for h in sorted(stock)) for i in range(len(NAVIES))})
          == len(NAVIES), "duplicate vanilla profile")
    print(f"PASS {len(weights)} unique hulls, {len(FEDERAL)} federal exclusions, "
          f"{len(NAVIES)} distinct vanilla profiles")
    return packs


# Only extract named fields. Starsector allows bare keys, comments and trailing
# commas. Never evaluate installed scripts or assume a filename is the hull ID.
def source(path):
    raw = path.read_text(encoding="utf-8-sig", errors="replace")
    return re.sub(r'"(?:\\.|[^"\\])*"|(?:#|//)[^\n]*',
                  lambda m: m[0] if m[0].startswith('"') else "", raw)


def field(text, key):
    match = re.search(r'(?<!\w)"?' + key + r'"?\s*:\s*"([^"]+)"', text)
    return match[1] if match else None


def check_source(folder, pack, assigned):
    faction = source(folder / FACTION)
    known = re.search(r'"?knownShips"?\s*:\s*\{[^}]*?"?hulls"?\s*:\s*\[([^\]]*)\]', faction)
    check(known, f"missing knownShips.hulls in {folder}")
    listed = set(re.findall(r'"([^"]+)"', known[1]))
    if pack == "vanilla":
        check(field(faction, "id") == "persean", "wrong vanilla faction ID")
        listed &= set().union(*STOCK_ROLES)
    if pack == "pl_additions" and "pl_gyrfalcon" not in listed:
        assigned = assigned - {"pl_gyrfalcon"}  # v0.9.6 and earlier
    if pack == "platt" and "platt_goshawk" not in listed:
        assigned = assigned - {"platt_goshawk"}  # v1.1.1 and earlier
    check(listed == assigned, f"{pack} faction/roster disagreement {sorted(listed ^ assigned)}")
    data = folder / "data"
    specs = {field(source(p), "skinHullId" if p.suffix == ".skin" else "hullId")
             for p in (data / "hulls").rglob("*") if p.suffix in (".skin", ".ship")}
    check(assigned <= specs, f"{pack} missing hull specs {assigned - specs}")

    # Some stock roles carry zero weight until the League's variantOverrides
    # enables them. Also resolve these for packs with faction-only variants.
    roles = source(data / "world/factions/default_ship_roles.json")
    number = r'"([\w-]+)"\s*:\s*(-?\d+(?:\.\d+)?)'
    block = re.search(r'"?variantOverrides"?\s*:\s*\{([^}]*)\}', faction)
    overrides = dict(re.findall(number, block[1])) if block else {}
    role_ids = {v for v, weight in re.findall(number, roles)
                if float(overrides.get(v, weight)) > 0}
    eligible = set()
    for path in (data / "variants").rglob("*.variant"):
        variant = source(path)
        if field(variant, "variantId") in role_ids:
            eligible.add(field(variant, "hullId"))
    check(assigned <= eligible, f"{pack} no matching role variants {assigned - eligible}")
    print(f"PASS {pack} matched {len(assigned)} League hull IDs, specs and role variants")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", type=Path, default=ROOT / "data/config/npl_rosters.csv")
    parser.add_argument("--game", type=Path, help="Starsector directory, default local installation")
    parser.add_argument("--offline", action="store_true", help="validate CSV without any game files")
    args = parser.parse_args()
    packs = check_table(args.roster)
    if args.offline or (not args.game and not GAME.is_dir()):
        return
    game = args.game or GAME
    folders = {"vanilla": game / "starsector-core"}
    for info in (game / "mods").glob("*/mod_info.json"):
        if (info.parent / FACTION).is_file():
            pack = field(source(info), "id")
            if pack in PACKS:
                check(pack not in folders, f"duplicate installation of {pack}")
                folders[pack] = info.parent
    for pack in PACKS:
        if pack in folders:
            check_source(folders[pack], pack, {h for h, p in packs.items() if p == pack})
        else:
            print(f"SKIP {pack} (optional pack absent)")


if __name__ == "__main__":
    main()

"""Audit the latest complete campaign samples. Run after tests/engine/engine_test.py."""
import argparse
import csv
import re
from collections import Counter
from pathlib import Path
from typing import NamedTuple


ROOT = Path(__file__).resolve().parents[1]
MODES = ("vanilla", "standalone", "packs", "three", "pla", "att", "allpacks", "only_pla", "only_att")
CONTROLS = ("vanilla", "packs", "only_pla", "only_att", "livebase", "reloadbase")
TYPES = ("FAST", "COMBAT", "HEAVY")
# MilitaryBase.apply(), assuming the stock 0.98.5a industries, before improvements.
# Guest patrols use a host slot. Direct reserve probes at Mairaath and Olinadu
# exercise their behavior, but do not count toward standing League strength.
SLOTS = {
    "kazeron": (3, 3, 2), "madeira": (3, 2, 1), "laicaille_habitat": (2, 1, 0),
    "fikenhild": (2, 0, 0), "salamanca": (2, 0, 0), "mazalot": (2, 0, 0),
    "yesod": (2, 0, 0), "mairaath": (0, 0, 0), "olinadu": (0, 0, 0),
}
GUESTS = {"kazeron": "olinadu", "laicaille_habitat": "mayasura"}
SAMPLES = {(port, i) for port in SLOTS for i in range(12)}


class Patrol(NamedTuple):
    kind: str
    command: str
    fp: int
    dp: float
    ships: tuple


def rows_from(path):
    with path.open(encoding="utf-8", errors="replace") as stream:
        lines = [s.strip() for s in stream if s.startswith("NPL_")]
    if not lines or lines[-1] != "NPL_TEST PASS":
        return None
    samples = [s for s in lines if s.startswith("NPL_ROW ")]
    if len(samples) != len(SAMPLES):  # Older smoke tests also emitted PASS.
        return None
    rows = {}
    for sample in samples:
        desc, ships = sample.split(" | ", 1)
        _, port, index, kind, cmd, fp, dp, _name = desc.split(maxsplit=7)
        hulls = tuple(re.sub(r"_default_D$", "", h.strip()) for h in ships.split(","))
        rows[port, int(index)] = Patrol(kind, cmd, int(fp), float(dp), hulls)
    if set(rows) != SAMPLES:
        return None
    return rows


def latest(base, mode):
    if (base / (mode + ".txt")).is_file():
        return rows_from(base / (mode + ".txt"))
    logs = [p for p in base.glob(mode + "-*/console.log") if p.parent.name.split("-")[-1].isdigit()]
    for path in sorted(logs, key=lambda p: int(p.parent.name.split("-")[-1]), reverse=True):
        rows = rows_from(path)
        if rows is not None:
            print(path.parent.name)
            return rows
    return None


def table(name):
    with (ROOT / "data/config" / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def audit(mode, rows, homes, roster):
    local, guests, equipment = Counter(), Counter(), Counter()
    for (port, i), patrol in rows.items():
        context = f"{mode} {port} #{i}"
        if patrol.kind != TYPES[i % 3] or patrol.fp <= 0 or not patrol.dp > 0:
            raise SystemExit(f"FAIL {context} unexpected patrol type or empty patrol")
        cmd = patrol.command
        if cmd == "null":
            continue
        if mode in CONTROLS:
            raise SystemExit(f"FAIL {context} unexpected regional fleet in control")
        if cmd != homes[port]:
            if patrol.kind != "FAST" or GUESTS.get(port) != cmd:
                raise SystemExit(f"FAIL {context} unexpected visiting command {cmd}")
            guests[cmd] += 1
        local[cmd] += 1
        for hull in patrol.ships:
            if hull in ("wayfarer", "gemini"):  # vanilla combat freighters
                continue
            if hull not in roster or not float(roster[hull][cmd]) > 0:
                raise SystemExit(f"FAIL {context} excluded or unknown hull {hull} in {cmd}")
            equipment[roster[hull]["pack"]] += 1
    if mode not in CONTROLS and set(local) != set(homes.values()):
        raise SystemExit(f"FAIL {mode} missing commands {set(homes.values()) - set(local)}")
    count = sum(local.values())
    print(f"  {len(rows)} patrols ({count} regional, {len(rows)-count} federal), "
          f"{sum(len(r.ships) for r in rows.values())} ships, "
          f"{sum(r.fp for r in rows.values())} FP, {sum(r.dp for r in rows.values()):g} DP")
    if count:
        print("  Regional commands", dict(sorted(local.items())))
        print("  Regional hulls excluding vanilla combat freighters", dict(sorted(equipment.items())))
        print("  Visiting light patrols", dict(guests))


def compare(before, after, samples, details):
    if before not in samples or after not in samples:
        print(f"SKIP {before} -> {after} (missing complete PASS sample)")
        return
    left, right = samples[before], samples[after]
    print(f"{before} -> {after}, matched by market and route seed")
    if details:
        print("  Market             Draw  Patrol  Command         FP before/after  DP before/after")
        for key in sorted(SAMPLES):
            port, draw = key
            a, b = left[key], right[key]
            print(f"  {port:18} {draw:4}  {b.kind:6}  {b.command:14}  "
                  f"{a.fp:5}/{b.fp:<5}      {a.dp:5g}/{b.dp:<5g}")
    # Four equal seed draws per market/type. Average before multiplying by the
    # market's slot count. Never count a zero-slot probe as a real patrol.
    for label, weights in (
        ("All probes", {k: 1 for k in SAMPLES}),
        ("Home slots", {(p, i): SLOTS[p][i % 3] / 4 for p, i in SAMPLES}),
    ):
        regional = sum(w for k, w in weights.items() if right[k].command != "null")
        print(f"  {label} ({sum(weights.values()):g} patrols, "
              f"{regional / sum(weights.values()):.1%} regional with Navies)")
        for name, measure in (("FP", lambda r: r.fp), ("DP", lambda r: r.dp),
                              ("ships", lambda r: len(r.ships))):
            a, b = [sum(measure(side[k]) * w for k, w in weights.items()) for side in (left, right)]
            print(f"    {name:5} {a:8.2f} -> {b:8.2f}  {(b/a-1):+7.2%}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", type=Path, default=ROOT / "build/engine")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--samples", action="store_true", help="audit the sanitized release samples")
    source.add_argument("--installed", action="store_true", help="compare the enabled mod list with its control")
    parser.add_argument("--details", action="store_true", help="show paired FP/DP for each route seed")
    args = parser.parse_args()
    if args.samples:
        args.logs = ROOT / "tests/samples"
    homes = {p: r["id"] for r in table("npl_commands.csv") for p in r["markets"].split("|")}
    roster = {r["hull"]: r for r in table("npl_rosters.csv")}
    samples = {}
    for mode in (("livebase","full","reloadbase","upgrade") if args.installed else MODES):
        rows = latest(args.logs, mode)
        if rows:
            audit(mode, rows, homes, roster)
            samples[mode] = rows
    if args.samples and set(samples) != set(MODES):
        raise SystemExit(f"Incomplete release samples: {set(MODES) - set(samples)}")
    if not samples:
        raise SystemExit(f"No complete PASS samples under {args.logs}")
    if args.installed:
        if not {"livebase","full"}.issubset(samples):
            raise SystemExit("Need successful livebase and full runs for comparison")
        compare("livebase", "full", samples, args.details)
        if "reloadbase" in samples or "upgrade" in samples:
            if not {"reloadbase","upgrade"}.issubset(samples):
                raise SystemExit("Need both reloadbase and upgrade to compare an existing campaign")
            compare("reloadbase", "upgrade", samples, args.details)
        print("PASS installed fleet comparison and regional roster checks")
        return
    compare("vanilla", "standalone", samples, args.details)
    compare("packs", "three", samples, args.details)
    compare("only_pla", "pla", samples, args.details)
    compare("only_att", "att", samples, args.details)
    print("PASS regional assignments and exclusions for all available samples")


if __name__ == "__main__":
    main()

"""Keep fleet data for reproducible comparisons without distributing campaign files or logs."""
from compare_campaigns import CONTROLS, MODES, ROOT, rows_from
import csv
import json
import sys


def active_weights(path, enabled):
    with path.open(encoding="ascii", newline="") as f:
        return [row for row in csv.DictReader(f) if row["pack"] in enabled or row["pack"] == "vanilla"]


def capture(base, dest, mode):
    for log in sorted(base.glob(mode + "-*/console.log"), reverse=True):
        if rows_from(log) is None:
            continue
        mods = log.parent / "mods"
        enabled = set(json.loads((mods / "enabled_mods.json").read_text())["enabledMods"])
        for folder, version in (("PL_AgainstTheThreat", "1.2.0"), ("Persean League Additions", "0.9.8")):
            meta = mods / folder / "mod_info.json"
            if meta.exists() and json.loads(meta.read_text())["version"] != version:
                raise ValueError("Unexpected " + folder + " version in " + mode)
        if mode not in CONTROLS:
            mod = mods / "NPL"
            for path in [ROOT / "jars/npl.jar", ROOT / "mod_info.json", *sorted((ROOT / "data").rglob("*"))]:
                tested = mod / path.relative_to(ROOT)
                if path.name == "npl_rosters.csv":
                    if active_weights(path, enabled) != active_weights(tested, enabled):
                        raise ValueError("Active preferences changed in " + mode)
                elif path.is_file() and tested.read_bytes() != path.read_bytes():
                    raise ValueError("Rerun " + mode + " after change to " + path.name)
        text = log.read_text(encoding="utf-8", errors="replace")
        if "NPL retained League patrol" in text or "NPL could not load" in text:
            raise ValueError("Unexpected fallback in " + mode)
        rows = [line for line in text.splitlines() if line.startswith((
            "NPL_ROW ", "NPL_TEST guest ", "NPL_TEST local=", "NPL_TEST fresh ",
            "NPL_TEST Codex ", "NPL_TEST PASS"))]
        if any(":" + chr(92) in r or ":/" in r for r in rows):
            raise ValueError("Unwanted path in sample")
        (dest / (mode + ".txt")).write_text("\n".join(rows) + "\n", encoding="utf-8")
        print(mode, "captured")
        return
    raise SystemExit("Missing complete campaign sample for " + mode)


if __name__ == "__main__":
    dest = ROOT / "tests/samples"
    dest.mkdir(exist_ok=True)
    for mode in (sys.argv[1:] or MODES):
        if mode not in MODES:
            raise SystemExit("Unknown profile " + mode)
        capture(ROOT / "build/engine", dest, mode)

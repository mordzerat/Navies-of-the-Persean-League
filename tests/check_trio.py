"""Check that the three release archives stand on their own and match installed pack data."""
from pathlib import Path
from zipfile import ZipFile
import json, os, re

HOME = Path(__file__).resolve().parents[1]
GAME = Path(os.getenv("NPL_GAME", r"C:\Program Files (x86)\Fractal Softworks\Starsector"))
RELEASES = {
    "platt": HOME.parent / "Against the Threat/release/Against-the-Threat-v1.2.0.zip",
    "pl_additions": HOME.parent / "Persean League Additions/release/Persean-League-Additions-0.9.8.zip",
    "npl_navies": HOME / "release/Navies-of-the-Persean-League-1.0.0.zip",
}
SOURCES = {"platt": "PL_AgainstTheThreat", "pl_additions": "Persean League Additions"}
HULLS = {"platt": 30, "pl_additions": 8}


def require(value, message):
    if not value:
        raise SystemExit("FAIL " + message)


def test(pack, archive):
    with ZipFile(archive) as z:
        require(z.testzip() is None, str(archive))
        folders = {name.split("/", 1)[0] for name in z.namelist()}
        require(len(folders) == 1, "multiple roots")
        base = next(iter(folders)) + "/"
        meta = json.loads(z.read(base + "mod_info.json"))
        require(meta["id"] == pack and not meta.get("dependencies"), "unexpected dependency " + pack)
        if pack in SOURCES:
            faction = json.loads(z.read(base + "data/world/factions/persean_league.faction"))
            ids = faction["knownShips"]["hulls"]
            require(len(ids) == HULLS[pack], pack)
            foreign = rb"\b(?:pl_|npl_)" if pack == "platt" else rb"\b(?:platt_|npl_)"
            for filename in z.namelist():
                relative = filename[len(base):]
                if filename.endswith("/") or not relative.startswith("data/"):
                    continue
                require(z.read(filename) == (GAME / "mods" / SOURCES[pack] / relative).read_bytes(),
                        "installed data mismatch " + relative)
                if relative.endswith((".variant", ".faction", ".ship", ".json", ".java")):
                    require(not re.search(foreign, z.read(filename)), "cross reference " + relative)
        else:
            require(not any(name.endswith((".ship", ".faction", ".variant")) for name in z.namelist()),
                    "Navies includes ship data")
        print("PASS", pack, meta["version"], "independent metadata and archive layout")


if __name__ == "__main__":
    for mod, path in RELEASES.items():
        test(mod, path)

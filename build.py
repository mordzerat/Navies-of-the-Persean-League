"""Rebuild, validate, and optionally package a single self-contained Starsector mod."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
import argparse, csv, hashlib, json, os, re, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parent
GAME = Path(os.getenv("NPL_GAME", r"C:\Program Files (x86)\Fractal Softworks\Starsector"))
JDK = Path(os.getenv("NPL_JDK", r"C:\Program Files\Java\jdk-17\bin"))
NAME = "Navies of the Persean League"
INFO = json.loads((ROOT / "mod_info.json").read_text(encoding="utf-8"))


def run(*cmd):
    subprocess.run([str(x) for x in cmd], cwd=ROOT, check=True)


def require(ok, why):
    if not ok:
        raise SystemExit("FAIL " + why)


def binary(name):
    path = JDK / (name + (".exe" if os.name == "nt" else ""))
    return str(path) if path.is_file() else (shutil.which(name) or name)


def put(z, path, data):
    entry = ZipInfo(path, date_time=(2026, 1, 1, 0, 0, 0))
    entry.external_attr = 0o100644 << 16
    z.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=9)


def build(folder):
    classes = folder / "classes"
    tests = folder / "tests"
    classes.mkdir()
    tests.mkdir()
    cp = str(GAME / "starsector-core" / "*")
    javac = [binary("javac"), "-proc:none", "--release", "8", "-encoding", "UTF-8"]
    run(*javac, "-cp", cp, "-d", classes, *sorted((ROOT / "src").rglob("*.java")))
    with ZipFile(folder / "npl.jar", "w") as z:
        for path in sorted(classes.rglob("*.class")):
            put(z, path.relative_to(classes).as_posix(), path.read_bytes())
    jar = ROOT / "jars/npl.jar"
    jar.parent.mkdir(exist_ok=True)
    classpath = os.pathsep.join([str(folder / "npl.jar"), str(tests), cp])
    run(*javac, "-cp", classpath, "-d", tests, ROOT / "tests/GuardTest.java")
    run(binary("java"), "-cp", classpath, "npl.GuardTest")
    if not jar.exists() or jar.read_bytes() != (folder / "npl.jar").read_bytes():
        shutil.copyfile(folder / "npl.jar", jar)


def validate(root, offline):
    meta = json.loads((root / "mod_info.json").read_text(encoding="utf-8"))
    require(meta == INFO and not meta.get("dependencies"), "mod metadata or dependency")
    with ZipFile(root / meta["jars"][0]) as z:
        require(z.testzip() is None, "corrupt jar")
        require(meta["modPlugin"].replace(".", "/") + ".class" in z.namelist(), "plugin")
        for name in z.namelist():
            if name.endswith(".class"):
                require(name.startswith("npl/") and int.from_bytes(z.read(name)[6:8], "big") == 52, name)
    data = root / "data"
    require(not (data / "world").exists() and not (data / "hulls").exists(), "global data overrides")
    cmd = [sys.executable, "-B", "tests/check_rosters.py", "--roster", data / "config/npl_rosters.csv"]
    run(*cmd, *(["--offline"] if offline else ["--game", GAME]))
    with (data / "config/npl_commands.csv").open(encoding="ascii", newline="") as f:
        commands = list(csv.DictReader(f))
    names = {row[size] for row in commands for size in ["light", "medium", "heavy"]}
    require(len(names) == 27, "patrol display names")
    ports = {p for row in commands for p in row["markets"].split("|")}
    require(len(ports) == 12, "port count")
    if not offline:
        actual = set()
        for market in (GAME / "starsector-core/data/campaign/econ").glob("*.json"):
            text = re.sub(r"(?:#|//).*", "", market.read_text(encoding="cp1252", errors="replace"))
            for block in text.split('"entities"')[1:]:
                if re.search(r'"faction"\s*:\s*"persean"', block):
                    actual.add(re.search(r'\[\s*"([^"]+)"', block)[1])
        require(actual == ports, f"market mismatch {actual ^ ports}")
    with (data / "campaign/rules.csv").open(encoding="ascii", newline="") as f:
        rules = list(csv.DictReader(f))
    require(len(rules) == len({r["id"] for r in rules}) == 11, "dialogue IDs")
    require(all(None not in r and None not in r.values() for r in rules), "dialogue CSV")
    for row in commands:
        require(sum("$entity.npl_command == " + row["id"] in r["conditions"] and
                    "cutCommLink:" in r["options"] for r in rules) == 1, row["id"])
    lore = (data / "codex/npl_recognition.txt").read_text(encoding="ascii")
    require(lore.startswith("CATEGORY npl_cat_navies|ships|League navies|root"), "codex registration")
    ids = set(re.findall(r"^BEGIN (\w+)\|", lore, re.M))
    require(ids == {"npl_recognition","npl_home_navies","npl_local_commands","npl_reserves","npl_yard_report"}
            and lore.splitlines().count("END") == 5, "codex sections")
    require(all(row["name"] in lore for row in commands), "missing command in codex")
    print("PASS metadata, plugin, 27 patrol names, 12 markets, 5 Codex entries")


def package(work, release):
    release.mkdir(parents=True, exist_ok=True)
    stem = "Navies-of-the-Persean-League-" + INFO["version"]
    runtime = ["mod_info.json", "jars/npl.jar", "README.md", "docs/field-guide.md",
               "docs/verification.md", "LICENSE", "NOTICE.md", "CONTRIBUTING.md",
               "CONTRIBUTOR-AGREEMENT.md", "CONTRIBUTORS.md"]
    runtime.extend(p.relative_to(ROOT).as_posix() for p in (ROOT / "data").rglob("*") if p.is_file())
    source = runtime + ["build.py", ".gitignore", ".gitattributes",
                        ".github/pull_request_template.md", ".github/workflows/signature.yml"]
    for tree in ["src", "tests"]:
        source += [p.relative_to(ROOT).as_posix() for p in (ROOT / tree).rglob("*")
                   if p.suffix in (".py", ".java", ".md", ".txt", ".csv")]
    for suffix, files in [("", runtime), ("-source", source)]:
        target = release / (stem + suffix + ".zip")
        stage = work / target.name
        with ZipFile(stage, "w") as z:
            for path in sorted(files):
                put(z, NAME + "/" + path, (ROOT / path).read_bytes())
        unpack = work / ("extracted" + suffix)
        with ZipFile(stage) as z:
            require(z.testzip() is None and len(set(z.namelist())) == len(files), "archive")
            z.extractall(unpack)
        require([p.name for p in unpack.iterdir()] == [NAME], "extra top-level entries")
        if not suffix:
            validate(unpack / NAME, True)
        for path in files:
            require((ROOT / path).read_bytes() == (unpack / NAME / path).read_bytes(), path)
        shutil.copyfile(stage, target)
        print(hashlib.sha256(target.read_bytes()).hexdigest(), target.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", action="store_true", help="create runtime and source ZIPs")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "release",
                        help="directory for packaged ZIPs")
    parser.add_argument("--check-only", action="store_true", help="skip Java compilation/tests")
    parser.add_argument("--offline", action="store_true", help="skip installed data checks")
    args = parser.parse_args()
    (ROOT / "build").mkdir(exist_ok=True)
    with TemporaryDirectory(dir=ROOT / "build") as tmp:
        if not args.check_only:
            build(Path(tmp))
        validate(ROOT, args.offline)
        if args.package:
            package(Path(tmp), args.output_dir)

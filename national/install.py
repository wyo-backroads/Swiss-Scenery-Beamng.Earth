"""Install or remove the Swiss building styles in a BeamNG.Earth source checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

HERE = Path(__file__).resolve().parent
SUPPORTED_VERSION = "1.10.1-beta"
BACKUP_DIR = ".bne-swiss-styles"

PATCHES = (
    ("\nLOOKS = {", "\nMATERIALS += swissstyles.MATERIALS\nLOOKS = {"),
    ("import francehouses\n", "import francehouses\nimport swissstyles\nimport sys\n"),
    ('"ship", "fr_house", "across"', '"ship", "fr_house", "swiss_style", "across"'),
    (
        "    return francehouses.adapt(spec, attrs, lat, lon)\n",
        "    spec = francehouses.adapt(spec, attrs, lat, lon)\n"
        "    return swissstyles.adapt(sys.modules[__name__], spec, attrs, neighbours) if swissstyles.ON else spec\n",
    ),
    (
        "        if francehouses.ON:\n            if not ok[i0:i1].all():\n",
        "        if swissstyles.ON and swissstyles.in_box(clat, clon) and ok[i0:i1].all():\n"
        "            at = dict(at, _ch_site=(float(la_all[i0:i1].mean()), float(lo_all[i0:i1].mean()),\n"
        "                                   float(g_all[i0:i1].mean())))\n"
        "        if francehouses.ON:\n            if not ok[i0:i1].all():\n",
    ),
    (
        "        _roof(m, spec, ring, z_eave, mat_idx, lite)\n"
        '        if spec.roof == "flat" and not spec.plain and spec.floors <= 6 and not lite:\n',
        "        _roof(m, spec, ring, z_eave, mat_idx, lite)\n"
        "        if spec.swiss_style:\n"
        "            swissstyles.details(sys.modules[__name__], m, spec, ring,\n"
        "                                base_z(spec, gmin, gmax) + mh, z_eave, mat_idx, lite)\n"
        '        if spec.roof == "flat" and not spec.plain and spec.floors <= 6 and not lite:\n',
    ),
    (
        '    if spec.roof != "flat" or spec.plain or spec.cls in CHURCH_CLASSES or len(ring) < 3 \\\n',
        '    storage = spec.swiss_style and spec.swiss_style[0] == "warehouse"\n'
        '    if spec.roof != "flat" or (spec.plain and not storage) or spec.cls in CHURCH_CLASSES or len(ring) < 3 \\\n',
    ),
    (
        "        if no_door and not storefront:\n",
        "        if no_door and not storefront and not spec.swiss_style:\n",
    ),
    (
        "        if spec.windows is False:\n            spec.front = edge",
        "        if spec.swiss_style:\n            spec.front = edge\n            continue\n"
        "        if spec.windows is False:\n            spec.front = edge",
    ),
    (
        'return (s.cls != landmarks.LANDMARK and not s.fr_house and s.cls not in BRIDGE_CLASSES and s.cls != "ship"',
        'return (s.cls != landmarks.LANDMARK and not s.fr_house and not s.swiss_style\n'
        '                and s.cls not in BRIDGE_CLASSES and s.cls != "ship"',
    ),
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, data):
    old_mode = (path.stat().st_mode & 0o777) if path.exists() else 0o644
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        file.write(data)
    try:
        temp.chmod(old_mode)
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def prepare(data):
    newline = "\r\n" if b"\r\n" in data else "\n"
    source = data.decode("utf-8").replace("\r\n", "\n")
    for before, after in PATCHES:
        if source.count(before) != 1:
            raise ValueError("Unexpected building-source layout near " + repr(before.splitlines()[0]))
        source = source.replace(before, after, 1)
    compile(source, "server/buildings.py", "exec")
    return source.replace("\n", newline).encode("utf-8")


def run(root, check, uninstall):
    root = root.resolve()
    buildings = root / "server" / "buildings.py"
    module = root / "server" / "swissstyles.py"
    backup = root / BACKUP_DIR
    state_path = backup / "state.json"
    if not buildings.is_file() or not (root / "start.py").is_file():
        raise ValueError("Choose the BeamNG.Earth source directory that contains start.py and server/buildings.py.")
    if state_path.exists():
        state = json.loads(state_path.read_text(encoding="utf-8"))
        current = buildings.read_bytes()
        if (sha(current) != state["patched"] or not module.exists()
                or sha(module.read_bytes()) != state["module"]):
            raise ValueError("The installed source files were edited. Preserve your edits before applying or removing this integration.")
        if uninstall:
            original = (backup / "buildings.py.orig").read_bytes()
            if sha(original) != state["original"]:
                raise ValueError("The original source backup did not pass its integrity check.")
            atomic_write(buildings, original)
            module.unlink()
            state_path.unlink()
            (backup / "buildings.py.orig").unlink()
            backup.rmdir()
            print("Swiss building styles removed. Original server/buildings.py restored.")
        else:
            print("Swiss building styles are already installed and verified.")
        return
    if uninstall:
        raise ValueError("This source directory has no tracked Swiss building styles installation.")
    if backup.exists() or module.exists():
        raise ValueError("A previous integration file or backup exists in this source directory.")
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if version != SUPPORTED_VERSION:
        raise ValueError(f"This integration targets source version {SUPPORTED_VERSION}. Found {version}.")
    original = buildings.read_bytes()
    patched = prepare(original)
    code = (HERE / "swissstyles.py").read_bytes()
    compile(code, "server/swissstyles.py", "exec")
    if check:
        print(f"Source version {version} and all integration points verified. No files written.")
        return
    backup.mkdir()
    state = {"original": sha(original), "patched": sha(patched), "module": sha(code)}
    try:
        atomic_write(backup / "buildings.py.orig", original)
        atomic_write(module, code)
        atomic_write(buildings, patched)
        atomic_write(state_path, (json.dumps(state, indent=2) + "\n").encode())
    except BaseException:
        atomic_write(buildings, original)
        module.unlink(missing_ok=True)
        state_path.unlink(missing_ok=True)
        (backup / "buildings.py.orig").unlink(missing_ok=True)
        backup.rmdir()
        raise
    print("Swiss building styles installed. Enable French and European road scenery and restart the source app.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_directory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--uninstall", action="store_true")
    args = parser.parse_args()
    try:
        run(args.source_directory, args.check, args.uninstall)
    except (ValueError, OSError, SyntaxError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")

"""Install the Swiss scenery integration into an upstream source checkout."""
import argparse
import json
from pathlib import Path

from install import atomic_write, prepare, sha, SUPPORTED_VERSION

HERE = Path(__file__).resolve().parent
ASSETS = "mod/beamng_earth/levels/beamng_earth/art/shapes/beamngEarth/ch_scenery"
LUA = "mod/beamng_earth/lua/ge/extensions/beamngEarth/"
VFS = "/levels/beamng_earth/art/shapes/beamngEarth/ch_scenery"

def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected upstream source around {old[:85]!r}")
    return source.replace(old, new, 1)

def changes(root):
    def source(name):
        return (root / name).read_text(encoding="utf-8")
    files = {}
    bld = prepare((root / "server/buildings.py").read_bytes()).decode().replace("\r\n", "\n")
    hook = "def near_rings(frame, tx, ty, md, margin=2.0, skip=frozenset()):"
    bld = replace(bld, hook, hook[:-2] + ", classes=None):")
    start = bld.index("def near_rings(")
    end = bld.index("\ndef bridge_footprints", start)
    bld = bld[:start] + replace(bld[start:end], "        bx = f.boxes(frame)\n        for i in range(len(f)):",
        "        tags = f.attrs.get('class') if classes is not None else None\n"
        "        if classes is not None and tags is None:\n            continue\n"
        "        bx = f.boxes(frame)\n        for i in range(len(f)):\n"
        "            if tags is not None and str(tags[i]).lower() not in classes:\n                continue") + bld[end:]
    files["server/swissnoise.py"] = (HERE / "swissnoise.py").read_bytes()
    files["server/buildings.py"] = bld
    files["server/swissstyles.py"] = (HERE / "swissstyles.py").read_bytes()
    files["server/swissnational.py"] = (HERE / "swissnational.py").read_bytes()
    town = source("server/townentry.py")
    files["server/townentry.py"] = replace(town, '    key = name if not local else name + "\\n" + local',
        '    if country == "CH" and group == G_ENTRY:\n        main = True\n    key = name if not local else name + "\\n" + local')
    files["server/townentry.py"] = replace(files["server/townentry.py"],
        '    paper, ink = (CH_BLUE, FACE_WHITE) if main else (FACE_WHITE, (0, 0, 0))',
        '    main = main or group == G_ENTRY\n    paper, ink = (CH_BLUE, FACE_WHITE) if main else (FACE_WHITE, (0, 0, 0))')
    systems = json.loads(source("server/data/sign_systems.json"))
    systems["countries"]["CH"] = {
        "atlas": "vienna_w", "lateral": [0.5, 1.5], "mount": [2.0, 2.0], "gap_m": [10, 20],
        "max_on_pole": 3, "order": ["priority", "prohibition", "mandatory", "information"],
        "only": ["reg.no_entry", "info.dead_end", "info.crossing_right", "warn.curve_right",
                 "warn.curve_left", "warn.double_right", "warn.double_left", "warn.roundabout",
                 "mand.roundabout", "warn.signals", "warn.narrow_both", "warn.side_right",
                 "warn.side_left", "prio.give_way", "prio.stop", "info.parking", "mand.bicycle"],
    }
    files["server/data/sign_systems.json"] = json.dumps(systems, indent=2) + "\n"
    signs = source("server/roadsigns.py")
    signs = replace(signs, '    sys_row = system(country)\n    if sys_row is None:',
        '    import swissnational\n    x0, y0, x1, y1 = roads.tile_bbox(tx, ty)\n'
        '    if swissnational.contains(frame, (x0 + x1) / 2, (y0 + y1) / 2):\n'
        '        country = "CH"\n    sys_row = system(country)\n    if sys_row is None:')
    files["server/roadsigns.py"] = replace(signs,
        '    keep = [k for k in range(len(signs)) if not exitsigns._on_deck(signs[k, :2], decks, 1.5)]',
        '    keep = [k for k in range(len(signs)) if (country != "CH" or swissnational.contains(frame, *signs[k, :2]))\n'
        '            and not exitsigns._on_deck(signs[k, :2], decks, 1.5)]')
    directions = json.loads(source("server/data/dirsigns_styles.json"))
    white, black = [255, 255, 255], [0, 0, 0]
    blue, green, red = [0, 83, 165], [0, 115, 65], [195, 30, 43]
    directions["countries"]["CH"] = {
        "verified": False,
        "board": {name: {"bg": paper, "ink": ink, "trim": ink}
                  for name, paper, ink in (("freeway", green, white), ("road", blue, white), ("urban", white, black))},
        "plates": {"a": [0, red, white, white], "b": [0, blue, white, white], "e": [0, green, white, white]},
        "networks": [{"network": "e-road", "plate": "e"}, {"network": "ch:national", "plate": "a"},
                     {"network": "ch:regional", "plate": "b"}, {"network": "", "ref": "^A[ ]?[0-9]", "plate": "a"}],
    }
    files["server/data/dirsigns_styles.json"] = json.dumps(directions, indent=2) + "\n"
    files["server/data/swiss_places.json.gz"] = (HERE / "swiss_places.json.gz").read_bytes()
    files["server/dirsigns.py"] = replace(source("server/dirsigns.py"),
        '    return Places(json.loads(gzip.decompress(raw)))',
        '    doc = json.loads(gzip.decompress(raw))\n'
        '    with gzip.open(os.path.join(DATA, "swiss_places.json.gz"), "rt", encoding="utf-8") as swiss:\n'
        '        doc["places"].extend(json.load(swiss))\n'
        '    return Places(doc)')
    for name, frame in (("server/earthd.py", "anchor.frame"), ("server/blockworker.py", "frame")):
        body = source(name)
        old = "roadmeshmod.tunnel(chunks, (x0, y0, 0.0), rwalls)"
        body = replace(body, old, f"roadmeshmod.tunnel(chunks, (x0, y0, 0.0), swissnational.walls({frame}, rwalls))")
        if frame == "frame":
            body = replace(body, "    P.tmesh = roadmeshmod.tunnel", "    import swissnational\n    P.tmesh = roadmeshmod.tunnel")
        else:
            body = replace(body, "import roadmesh as roadmeshmod", "import swissnational\nimport roadmesh as roadmeshmod")
        indent = "            " if frame == "frame" else "                "
        mapped = 'roads=near_roads, french=frontage_country == "FR"))'
        md = "_s.md" if frame == "frame" else "self.mapdata"
        body = replace(body, mapped, mapped + "\n" + indent + "import swissnoise\n" + indent
            + f"props.extend(swissnoise.rows({frame}, tx, ty, {md}, box, elev, near_roads, guardrail_decks + rail_decks, props))")
        files[name] = body
    mesh = source("server/roadmesh.py")
    mesh = replace(mesh, '(2, STONE_UV_M)  # (a major road\'s: concrete)',
                   '(8 if w.get("swiss_stone") else 2, STONE_UV_M)  # (a major road\'s: concrete)')
    files["server/roadmesh.py"] = replace(mesh, "            PORTAL_COLLAR]\n    Tall", '            PORTAL_COLLAR, "bne_swiss_chalet_stone_rubble"]\n    Tall')
    fences = source("server/fences.py")
    files["server/fences.py"] = replace(fences, "        out.append([group, round(px, 2),",
        '        if group == G_WALL:\n            import swissnational\n            if swissnational.contains(frame, p[4], p[5]):\n                group = "ch_noisewall"\n        out.append([group, round(px, 2),')
    # A mapped stone retaining wall can use either barrier spelling.
    files["server/fences.py"] = replace(files["server/fences.py"],
        '    if tags.get("barrier", cls) != "wall" and cls != "wall":',
        '    if tags.get("barrier", cls) not in {"wall", "retaining_wall"} and cls not in {"wall", "retaining_wall"}:')
    tree = source(LUA + "trees.lua")
    tree = replace(tree, "local MATERIALS = {", f'local MATERIALS = {{ "{VFS}",')
    files[LUA + "trees.lua"] = replace(tree, "M.GROUP_MAX_M.noisewall = 2000",
        f'M.GROUP_MAX_M.noisewall = 2000\nM.CATALOG.ch_noisewall = {{ {{ "{VFS}/ch_noisewall", 2.4 }} }}\nM.GROUP_MAX_M.ch_noisewall = 2000\nM.ONE_SPELLING.ch_noisewall = true')
    roads = source(LUA + "roads.lua")
    files[LUA + "roads.lua"] = replace(roads, "M.MATERIAL_FILES = { ",
        f'M.MATERIAL_FILES = {{ "{VFS}/main.materials.json", ')
    for asset in (HERE / "assets").rglob("*"):
        if asset.is_file():
            files[f"{ASSETS}/{asset.relative_to(HERE / 'assets').as_posix()}"] = asset.read_bytes()
    for name, data in files.items():
        if name.endswith(".py"):
            compile(data, name, "exec")
    return {name: data.encode() if isinstance(data, str) else data for name, data in files.items()}

def run(root, mode):
    backup = root / ".bne-swiss-national"
    state = backup / "manifest.json"
    if state.exists():
        rows = json.loads(state.read_text())
        for name, checks in rows.items():
            if sha((root / name).read_bytes()) != checks["installed"]:
                raise ValueError(f"Local changes detected in {name}")
            if checks["original"] and sha((backup / name).read_bytes()) != checks["original"]:
                raise ValueError(f"Invalid backup for {name}")
        if mode == "uninstall":
            for name, checks in rows.items():
                path = root / name
                if checks["original"]:
                    atomic_write(path, (backup / name).read_bytes())
                else:
                    path.unlink()
            import shutil
            shutil.rmtree(backup)
            print("Swiss national scenery removed.")
        else:
            print("Swiss national scenery installation verified.")
        return
    if mode == "uninstall" or backup.exists():
        raise ValueError("No complete Swiss national installation was found.")
    if (root / ".bne-swiss-styles").exists():
        raise ValueError("Uninstall the earlier Swiss building integration before installing this package.")
    if (root / "VERSION").read_text().strip() != SUPPORTED_VERSION:
        raise ValueError(f"Expected BeamNG.Earth source version {SUPPORTED_VERSION}.")
    files = changes(root)
    originals = {name: (root / name).read_bytes() if (root / name).exists() else None for name in files}
    for name, data in originals.items():
        if data is not None and (name.startswith(ASSETS) or name in {"server/swissnational.py", "server/swissnoise.py", "server/swissstyles.py", "server/data/swiss_places.json.gz"}):
            raise ValueError(f"Existing custom file at {name}.")
    if mode == "check":
        print(f"Verified {len(files)} installation paths without writing.")
        return
    backup.mkdir()
    applied = []
    try:
        for name, data in files.items():
            path = root / name
            old = originals[name]
            if old is not None:
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                atomic_write(saved, old)
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(path, data)
            applied.append(name)
        atomic_write(state, json.dumps({name: {"installed": sha(data), "original": sha(originals[name]) if originals[name] is not None else None}
                                      for name, data in files.items()}, indent=2).encode())
    except BaseException:
        for name in reversed(applied):
            if originals[name] is None:
                (root / name).unlink()
            else:
                atomic_write(root / name, originals[name])
        import shutil
        shutil.rmtree(backup)
        raise
    print("Swiss national scenery installed.")

if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkout", type=Path)
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--check", dest="mode", action="store_const", const="check")
    group.add_argument("--uninstall", dest="mode", action="store_const", const="uninstall")
    args = cli.parse_args()
    try:
        run(args.checkout.resolve(), args.mode)
    except (ValueError, OSError) as error:
        cli.exit(1, str(error) + "\n")

# Swiss Scenery for BeamNG.Earth

This source integration targets BeamNG.Earth **1.10.1-beta**. It integrates Swiss scenery into the existing tile generators for a countrywide drive. You need a BeamNG.Earth source checkout containing `VERSION`, `start.py`, `server/`, and `mod/beamng_earth/`.

## v0.4.3 Swiss exits, junction signs, and the Evionnaz wall

Swiss motorway sign tiles now use BeamNG.Earth's exit placement pipeline. Recorded ramp destinations drive blue exit boards and ramp markers. Advance boards can use a steel gantry where both footings clear the generated road. Through panels are green. Martigny-Fully exit 21 has a bundled fallback based on its mapped A9 and ramp geometry, with road-relative placement at runtime. Elsewhere, exits depend on available sign records and suitable geometry.

At non-motorway junctions, Swiss turn directions use blue arrow-shaped signs. Detected mapped roundabouts with multiple destinations use diagram boards. The regular direction function supplies destination names where map topology allows. Long-distance through signs can still use the upstream renderer.

The Evionnaz noise wall trace from the pilot is now available through the national tile generator, including when the residential inference finds no run. Mapped walls take priority, and proposed panels still check roadway clearance. The rest of Switzerland continues to use mapped or inferred wall placement.

Upgrade from v0.4.0–v0.4.2 using the uninstall and reinstall steps below. Enable the companion app's **Highway signs** and **Direction signs**. For an isolated national test, disable the standalone pilot to avoid seeing both sets of props.

- A9 Exit 21. Start northwest of `46.119844, 7.068097` and drive southeast toward Martigny-Fully.
- Fully junctions. Follow the ramp toward Avenue de Fully near `46.11283, 7.07787`.
- Evionnaz. Start near `46.17832, 7.02638` and look toward the west verge of the A9.

The mapped exit approach and ramp use OpenStreetMap data. Wall reference sources are recorded in `swiss_corridors.json`. [OpenStreetMap attribution and license](https://www.openstreetmap.org/copyright)

## v0.4.2 motorway noise walls

The scenery can now infer transparent noise walls along Swiss motorways when at least three mapped homes are clustered within 110 m on the same side. It reuses BeamNG.Earth's guardrail placement helpers to check lane clearance, sample ground height and keep panel ownership consistent between tiles. Generated runs are at least 20 m long. They leave gaps for interchanges, bridges, footprints, nearby mapped walls and steep grade changes. These are inferred scenery placements.

If v0.4.0 or v0.4.1 is already installed, close BeamNG and the companion app. From this extracted ZIP, run `national.py` with your existing source checkout path and `--uninstall`, then run it again without `--uninstall`. Launch `start.py` from that same checkout.

## v0.4.1 update

This version adds 7,869 Swiss places to the direction-sign destination list, keeps GeoNames place names in their local spelling, and recognizes stone walls mapped as either `wall` or `retaining_wall`. It also loads the noise-wall materials when roadside props load.

If v0.4.0 is already installed, close BeamNG and its companion app. Run the new package's `national.py` with `--uninstall` using the same BeamNG.Earth source path, then run it again without `--uninstall`. Launch `start.py` from that checkout to refresh the game mod. Enable **Direction signs** before testing.

Direction boards depend on eligible road junctions and destination selection. Try the approaches to Martigny near `46.11283, 7.07787`. National walls still depend on mapped infrastructure. For the hand-placed Evionnaz noise wall and Chermignon retaining wall shown in the pilot, install the separate pilot ZIP and use `bneSwissPilot.go("barriers")` and `bneSwissPilot.go("stone_wall")`.

Swiss destination data is derived from the GeoNames Switzerland extract, filtered to populated places and deduplicated by name and approximate location. [GeoNames download](https://download.geonames.org/export/dump/CH.zip) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## Setup

1. Close BeamNG and the BeamNG.Earth companion app.
2. If the earlier Swiss building patch is installed, use that release's installer with `--uninstall` first.
3. Extract the ZIP and open PowerShell in the extracted folder. If File Explorer hides extensions, `national.py` appears as **national** with type **Python File**. Use its full name in PowerShell. In Windows 11, **View → Show → File name extensions** displays the full filenames.

   ```powershell
   py .\national.py "C:\path\to\BeamNG.Earth" --check
   py .\national.py "C:\path\to\BeamNG.Earth"
   ```

   Replace the example path with your BeamNG.Earth source folder. If your Python command is `python`, use it in place of `py`. Run `national.py` for this package. The other Python files are imported by the installer or companion app.
4. Launch BeamNG.Earth from the patched checkout and install or refresh the game mod from that checkout so the game receives the added materials and wall panel.
5. Enable **French and European road scenery**, **Road signs**, **Direction signs**, and **Town signs**. For source launches the building integration can also be enabled with `BNE_CH_SCENERY=on`. The road sign and direction sign flags are `BNE_ROADSIGNS=on` and `BNE_DIRSIGNS=on`.
6. Restart the companion app and open **Freeroam → BeamNG.Earth**.

Run `python national.py "path/to/BeamNG.Earth" --uninstall` to restore the original files. The installer keeps a backup and checks it before restoring. Refresh the game mod from the restored checkout afterward.

## National coverage

- Generated Swiss houses, hotels, apartment lodges and warehouses use the authored larch, limewash, rubble, roof, shutter and warehouse materials where appropriate. The meshes follow actual mapped outlines and heights. Exact handcrafted landmark meshes remain available in the separate pilot ZIP, along with its existing test placements.
- Mapped non-concrete retaining walls use the Swiss rubble finish. Mapped sound walls use the transparent panel model and the upstream wall placement and deck-height logic.
- Swiss town entry faces use the upstream Swiss plate layout with blue backgrounds and local place names. This build uses blue on local approaches as requested. Swiss local-road entry signs in the real world can also be white.
- The ordinary road sign generator enables 17 Swiss-compatible priority, warning, restriction, mandatory and information roles. The direction renderer supports green motorway, blue main-road and white local boards where routes and destinations are available. The content and placement depend on the source map. Bespoke motorway exits, EV countdown signs, garage boards and other individual faces remain limited to the pilot locations. A nationwide survey of all signs is outside this build's coverage.

The separate pilot ZIP streams its sign props within 1,800 m and retains them to 2,100 m. BeamNG.Earth still needs terrain collision available before an unplaced prop can appear. The national scope is in this source package. The pilot ZIP works as a standalone mod on the normal BeamNG.Earth release.

The installer, package, building geometry and Lua streaming behavior have offline checks. A live drive is needed to verify final appearance, terrain alignment, and streaming across multiple Swiss regions.

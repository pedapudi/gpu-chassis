# GPU chassis

Sheet-metal models and interactive engineering viewers for a 9U full chassis and a 5U upper module that mounts on a SilverStone RM53-502 case. The module is drawn for ordering from [SendCutSend](SENDCUTSEND.md); the 9U needs a sheet-metal shop that can weld. Both hold eight dual-slot GPUs on the twelve-socket Miwin MG-SW510B backplane, in a cartridge with twenty-one rear bracket positions. Two replaceable printed adapters with integral bosses support the PCB. Every part that meets both side walls has clearance or slots, so the wall spacing does not have to be exact. The cover removes as one assembly using five screws on the module or eight on the full chassis.

- [Open both viewers](https://pedapudi.github.io/gpu-chassis/)
- [Construction, metric hardware and assembly](MANUFACTURING.md)
- [Interface dimensions and qualification limits](ENGINEERING.md)
- [SendCutSend build of the 5U module](SENDCUTSEND.md)
- [Drawing coverage](DRAWING_COVERAGE.md)

Each chassis has one compact drawing book covering its fan options. Shared parts appear once. Individual STEP files contain manufactured chassis parts and printed adapters; assembly STEP files contain chassis structure and hardware. GPUs, motherboards, fans, cables and hoses remain optional viewer references and have no separate STEP exports. Select a part in the viewer to download its STEP. Each viewer also links to a front-cover assembly STEP, including the frame, mesh and rivets.

Each book has a parts list on sheet 2 beside an annotated assembly view. The list gives drawing references, linked McMaster-Carr item numbers and quantities for each fan option, including modeled fasteners. Matching parts-list and hardware-list CSV files include supplier URLs. Custom parts and equipment-supplied screws are identified separately. Electronics, cooling equipment and installation consumables require a separate kit.

Rounded mesh-cover corners and rack-ear corners remove sharp plan-view points; all exposed sheet edges still require deburring. A removable crossbar sits above the cable-restraint angles and ties the side walls together with four top-access M4 screws. Sixteen captive M3 threads on the crossbar, one pair per GPU, accept custom printed cable guides or GPU supports. The package defines the mounting interface; support shape, material, padding and screw length depend on the actual GPU. Remove the bar before GPU or cartridge service. The rear stock-mesh frame stays installed during cartridge extraction. Screw-mounted tray handholds remain attached; their load capacity requires qualification.

Each adapter half measures 209.5 x 240 x 19.95 mm. Print them last: their height sets the card seating, so size them from the assembled steel and the measured backplane. Both fit separately on a 256 x 256 mm print bed with a 5 mm brim. The halves fasten independently to the steel tray.

The full chassis offers three complete interchangeable fan plates for six 120 mm, two 180 mm or three 120 mm intake fans. Each includes the lower AIO mounting pattern. The upper module offers three 140 mm, three 120 mm with five 80 mm fans, or two 180 mm fans. Fan toggles preserve the camera position.

**Interface dimensions.** The case, card and rack dimensions come from published drawings and standards, listed in [ENGINEERING.md](ENGINEERING.md#where-the-interface-dimensions-come-from). Measure the backplane when it arrives, before printing the adapters.

**Power.** The design is for eight NVIDIA RTX PRO 6000 Blackwell Max-Q cards, 300 W each or 250 W with a power limit. They need two power supplies at either setting, because one does not have enough connectors. The RM53-502 holds two. See [ENGINEERING.md](ENGINEERING.md#power) before buying a supply.

## Build the manufacturing package

Use a virtual environment with `cad_source/requirements.txt` and `drawing_source/requirements.txt`. One driver runs every step in dependency order:

```sh
python scripts/build_all.py --out work --libs path/to/local/threejs-libraries --node path/to/node
```

It writes `work/package` and `work/consolidated`, with a log for each step and a timing table in `work/logs`. Independent variants build and check in parallel; `--jobs` sets the number of processes (default 8; each CAD process uses about three cores). The analytic baseline in `work/baseline` is reused while `cad_source/rebuild.py` and every local module it imports are unchanged, so a change to the manufacturing revision rebuilds only the package. `--force-baseline` rebuilds it anyway. Without `--node`, the final package check is skipped and reported.

`--finish` selects the SendCutSend finish of the module parts, and `scripts/export_quote_files.py` writes their quote files. See [SENDCUTSEND.md](SENDCUTSEND.md).

The website's pages come from `site/` (landing page, viewer and shared stylesheet). `scripts/build_compact_viewers.py` fills them in, and `scripts/render_preview.py` draws the pictures from the built models.

The release archive holds the contents of `work/consolidated` in a folder named `chassis-engineering`. Leave out the `parts.brep.pickle` files, which only the build scripts read. Record the release name and the archive's SHA-256 in `bundle.json`.

For development, `--variant nine-u` (or any other variant) builds and checks only that variant's package folder; drawing books, viewers and consolidation need all six variants. `--fast` skips the three slowest checks and the final package check. A fast build is not a release gate.

The driver runs these scripts, which can also be run directly in this order from fresh directories:

```sh
python cad_source/rebuild.py --out work/baseline --variant both
python scripts/build_manufacturing_revision.py work/baseline work/package
python scripts/validate_manufacturing_revision.py work/baseline work/package
python scripts/validate_card_datums.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/validate_front_clearance.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/validate_service_crossbar.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/audit_fastener_access.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/validate_inward_psu.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120
python scripts/validate_rear_rivets.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/validate_assembly_steps.py work/package/nine-u work/package/nine-u-180 work/package/nine-u-120 work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/check_sendcutsend.py work/package/modular work/package/modular-120-80 work/package/modular-180
python scripts/validate_scs_stackups.py work/package/modular work/package/modular-120-80 work/package/modular-180
python drawing_source/compact_drawings.py work/package
python scripts/build_compact_viewers.py work/package path/to/local/threejs-libraries
python scripts/consolidate_part_steps.py work/package work/consolidated
python scripts/build_compact_viewers.py work/consolidated
python scripts/validate_fan_plates.py work/consolidated
python scripts/validate_compact_package.py work/consolidated path/to/node
```

The viewer builder expects `three.min.js` and `OrbitControls.js` in the library directory. It writes static pages with local assets and vector drawing sheets. The analytic Python sources control dimensions. The consolidation step writes one STEP file per distinct manufactured geometry into a shared `parts/` library, using local part coordinates. Printed STL files sit at Z0. Assembly STEP files retain every installed part and its position.

Each configuration has a `parts-catalog.csv` with quantities and shared STEP links. Its `parts-index.json` records each assembly occurrence and a 4 x 4 `assembly_from_part` matrix mapping local part coordinates to assembly coordinates. The parts index remains an occurrence list; it is not the number of distinct parts to manufacture. Consolidation allows translations and proper rotations, never reflections. The handed power-side and signal-side cable restraint angles remain separate parts.

The baseline generator supplies the established chassis interfaces. The manufacturing pass adds the printed PCB adapters, replaces the front grilles, and substitutes catalog press nuts where their seating and edge requirements fit. Its reports list remaining formed-thread exceptions. Do not use baseline parts as substitutes for manufacturing-package parts.

## Publish

GitHub Pages deploys through `.github/workflows/pages.yml`. `bundle.json` identifies a release ZIP and its SHA-256. `scripts/prepare_pages.py` verifies the archive before publishing the viewers, compact PDFs and downloadable CAD parts. Package files live under a `chassis-engineering/` archive root.

# Rebuild analytic geometry

`rebuild.py` writes the base geometry. `scripts/build_manufacturing_revision.py` then applies the shared passes and finishes each design: `sendcutsend.py` rebuilds the 5U module and `nine_u_joints.py` rebuilds the 9U joints. Neither base geometry is meant to be made as it stands.

Create a virtual environment and install `requirements.txt` there. Run `python cad_source/rebuild.py --out scratch --variant both` from the package directory. The output directory must be a disposable build directory. The script writes serialized part snapshots, check reports and flat-pattern schedules; it does not regenerate drawing PDFs or the interactive viewer. Add `--legacy-exports` to also write the assembly STEP, formed-part STEP, flat-pattern DXF and `model_meshes.json` files of the base geometry for inspection; no current script reads them. `--variant` accepts several variants; `scripts/build_all.py` uses this to build variants in parallel processes.

Lengths are millimeters. The source uses a construction X axis that is reflected into the exported right-handed assembly coordinates. See the package datum definition before editing hardware locations.

The full chassis supports `nine-u` (six 120 mm upper fans), `nine-u-180` (two 180 mm fans), and `nine-u-120` (three 120 mm fans). The 5U module supports `modular` (three 140 mm fans), `modular-120-80` (three 120 mm fans with five 80 mm fans above) and `modular-180` (two 180 mm fans); each has its own front carrier. `both` builds all six configurations. The single-row variants derive from the same full-chassis assembly and replace its front intake hardware. `full_intake.py` defines their analytic geometry in exported assembly coordinates.

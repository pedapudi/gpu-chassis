# SendCutSend build of the 5U module

This document describes the 5U upper module (`modular`, `modular-120-80` and `modular-180`). Every custom sheet part in it can be ordered from SendCutSend (SCS) as drawn, without welding, formed threads or a quote-tool caution. The 9U chassis has welds and formed threads, so it needs a sheet-metal shop.

There is no fit-check prototype: the first SCS order is the production build. The design therefore treats every SCS caution as a failure. It closes each critical fit at worst-case SCS tolerances, or gives it a slot or other adjustment that covers the shortfall. `interface-checklist.csv` lists every dimension that depends on a purchased part.

## Build

```sh
python scripts/build_all.py --out work --libs path/to/threejs-libraries [--finish recommended|powder_coat|g90]
python scripts/export_quote_files.py work/consolidated path/to/quote-folder [modular | modular-120-80 | modular-180]
```

The exporter writes one fan configuration at a time, `modular` (three 140 mm fans) by default. The configurations differ only in the front plate.

After the shared manufacturing passes, `cad_source/sendcutsend.py` rebuilds the module parts and their hardware. The build then runs every shared check plus two module checks:

- `scripts/check_sendcutsend.py` reads each part's geometry as SCS does and writes `sendcutsend-checks.json`.
- `scripts/validate_scs_stackups.py` writes the worst-case tolerance stacks to `scs-stackups.json`.

`--finish` selects the coating the clearances are built for. `recommended` (the default) and `g90` order every part in G90 except the cable-restraint angles. `powder_coat` orders every part with powder coat except the tray handholds. Clearances close for both options.

## Process rules

SCS cold-rolled mild steel gauges, bend radii and K-factors set the sheet:

| Gauge | Thickness | Inside radius | K-factor | Minimum flange | Feature-to-bend | Parts |
|---|---|---|---|---|---|---|
| .048 in | 1.22 | R1.14 | 0.38 | 7.57 | 6.0 | Rear slot panel, rear sill |
| .059 in | 1.50 | R1.6 | 0.40 | 7.85 | 6.0 | Body, lid, tray, cover frame, angles, crossbar and small parts |
| .074 in | 1.88 | R1.6 | 0.40 | 8.13 | 6.0 | Front plate, rear frame, GPU bracket shelf |

The checker enforces these rules:

- Each part is one continuous formed sheet of one gauge at the SCS radius; it develops to a single flat.
- Every flange meets the minimum length on both sides of at least half of its bend.
- Channel bases are at least twice the flange.
- Holes and cutouts sit at least half the die width from every bend centerline.
- SCS-installed M3 and M4 nuts (PEM S-M3-0 and S-M4-0 class, 4.22 and 5.41 mm holes) sit 6.35 and 6.91 mm from edges, other holes and bend-allowance areas. Same-size nuts are 8.53 and 9.63 mm apart, in parts at least 1 in wide.
- The SCS-installed M4 x 6 standoffs (PEM SO-M4-6 class, 7.14 mm holes) sit at least 8 mm from edges, in .059 in and thicker sheet.
- SCS-tapped M3 holes are drawn 2.6 mm, in .059 in and thicker sheet, in parts at least 1 x 1.5 in. Their centers sit at least half the hole diameter plus 0.020 in (.059 in sheet) or 0.022 in (.074 in sheet) from any cut edge, the minimum on SCS's material pages.
- No part carries a formed thread, emboss, weld or welded strip, and every part can take its ordered finish.

## Parts and joints

One module has 27 custom pieces: 22 sheet parts, three cut mesh blanks and two prints. Parts that meet the side walls are each fixed to one wall, or have slots, so the wall spacing does not have to be exact.

- **U-body.** One .059 in channel with two bends and no nuts. The walls are 219.75 mm high, so the 440 mm base meets the channel rule. Above Z375.3 the walls extend to Y505.5, where they hold the rear frame. Four M3 lid-guide holes are tapped by SCS.
- **Front plate.** One flat .074 in sheet, 482.6 mm wide, is both the fan plate and the rack face. Five standoffs carry the front cover. Six slotted holes take screws into two corner angles, and each angle is screwed to its own wall. The five 80 mm fans of `modular-120-80` sit at 83 mm pitch, 1 mm closer than their nominal 84 mm, to clear the corner angles. The outer 140 mm fan openings lose about 1 mm at the side for the same reason.
- **Front cover.** Twelve large-flange blind rivets hold the stock mesh to the cover frame. Their 9.5 mm heads bridge the mesh openings. The frame seats on the standoffs with five M4 x 6 screws.
- **Rear sill.** A .048 in angle is riveted to the floor with five 97447A801 rivets, set from below. The 0.8 mm factory heads lie in the gasket gap between the module and the RM53-502 lid, so the gasket must be thicker than that when compressed. Aim for 1.5 mm (1.2 to 2.2): this also lines the module's rack slots up with the rack holes above the RM53-502. The formed tails are inside the module.
- **Side angles.** Two identical .059 in angles carry the cartridge, each on four wall screws.
- **Tray.** One .059 in sheet with four flanged edges. The rear flange has 21 notches, 13.2 mm wide, for the toes of the GPU brackets, and five tapped holes for the rear panel. The front lip stiffens the sheet.
- **Rear panel and bracket shelf.** The .048 in panel has 21 apertures. It laps behind the tray flange and the sill, and is screwed to both from the rear. The separate .074 in shelf has 21 SCS-tapped M3 holes for the bracket screws, because SCS cannot install nuts 5.08 mm behind the panel face. One M3 screw and one tab join the shelf to the panel. Vertical slots let the panel and shelf move ±2 mm together, so the shelf is set to the seated cards.
- **Rear frame.** A .074 in frame, level with the wall ends at Y505.5. A 14 mm flange on each side and a 14 mm lip along the bottom point forward and end at Y491.5, 6.5 mm behind the cartridge. Four M3 x 6 screws pass through the walls into SCS-tapped holes in the flanges. The lip closes the gap above the bracket shelf. Large-flange rivets hold the two mesh blanks.
- **Cable entry.** The opening is 140 mm wide. It is 23 mm high with the brush cap fitted and 35 mm high with the cap removed. The cap's 8.5 mm flange points forward through the notch and stiffens its 8.5 mm web. The cap top is at Z439, clear of the lid slide.
- **Crossbar.** The channel is 35 x 17 mm for the channel rule. Its ledges are long enough for SCS hardware in either finish. It is centered over the cable-restraint angles at Y148.2, and its rear face at Y165.7 is 34.7 mm ahead of the GPU noses.
- **Lid.** The side returns hang 1.45 mm inside the walls on M3 x 8 guide screws at Y118.2 and Y170. The top covers the rear frame, and its two tabs hang behind the frame face. Vertical 10.7 mm tab slots meet SCS nuts on the frame.
- **Mounting.** Six M4 x 8 screws pass through the floor into rivet nuts in the lid supplied with the RM53-502. The finished floor is the drilling template.

## Fits and adjustment

`scs-stackups.json` lists each fit with its nominal clearance, every contributor and the worst-case result. It uses SCS's published tolerances:

- Cut features: ±0.005 in on parts under 12 in and ±0.010 in on longer parts.
- Bend angle: ±1°.
- Bend-to-edge: ±0.015 in, plus at least the same for each further bend.
- Nut holes: +0.003 in.
- Powder coat: up to 0.005 in on every coated face.

Five fits rely on an adjustment during assembly; each closes at worst case:

| Fit | Shortfall without adjustment | Adjustment |
|---|---|---|
| Bracket shelf height to the seated cards | 1.64 mm | Panel slots, ±2 mm: seat the cards, press the shelf onto the brackets, then tighten |
| Shelf tapped holes to the bracket screw notches | 0.51 mm | The prints move ±0.75 mm on the tray before they are tightened |
| Rear-frame flanges to the walls | 0.72 mm (powder coat) | The 1.5 mm walls bend slightly as the screws are tightened, by calculation about 1 mm per 2 N |
| Rear-frame face to the wall ends | 0.64 mm | The 4.5 mm wall holes let the frame move ±0.75 mm: set the face with a straightedge, then tighten |
| Crossbar slots to the ledge nuts, front to back | 0.13 mm | Ledge wall slots, ±1 mm: fit the bar, then tighten the ledges |

These fits have the smallest worst-case margins without adjustment, in millimeters:

| Fit | G90 | Powder coat |
|---|---|---|
| Front-plate slot to corner-angle tapped hole, vertical | 0.02 | 0.02 |
| Rear-panel slot to sill nut | 0.17 | 0.04 |
| Cover-frame hole to standoff | 0.17 | 0.04 |
| Lid returns to walls | 0.34 | 0.08 |
| Tray notch to bracket toe | 0.09 | 0.09 |
| Shelf tab in the rear-panel slot | 0.35 | 0.09 |

## Finish

SCS publishes these finish facts ([powder coating](https://sendcutsend.com/guidelines/powder-coating/), [hardware](https://sendcutsend.com/guidelines/hardware/), [G90](https://sendcutsend.com/materials/g30-steel)):

- **Powder coat**
  - Thickness is 0.002–0.005 in per side.
  - It comes in 15 stock colors: gloss, matte, textured and wrinkle black; gloss, metallic and textured gray; gloss and matte white; gloss blue; bronze; gloss green; safety orange; gloss red; and gloss yellow.
  - SCS inserts hardware before coating and caps or plugs it.
  - SCS does not plug tapped holes, so those threads must be chased after coating.
  - Parts must be at least 1 x 3 in and have a hole of 0.063 in or more for hanging.
- **G90 galvanized**
  - It comes only up to .074 in.
  - Hardware is allowed only on parts at least 1 x 5 in.
  - G90 parts cannot be powder coated.

**Recommendation: order G90 galvanized for every module part except the two cable-restraint angles, which take CRS with powder coat.** This choice has five advantages:

- G90 adds no coating thickness to the fits.
- The tapped holes need no chasing.
- The zinc conducts, so screwed joints bond the panels without extra parts.
- Every part is .074 in or thinner.
- Each part that carries hardware meets the 1 x 5 in limit, except the restraint angles.

The restraint angles are too small for hardware on G90. The handholds are too small for powder coat, so they ship as G90 under either option. Every fit also closes with powder coat, so visible parts such as the front plate and cover frame can be coated for appearance. Mask or clear the coating at the front plate's rack slots if the rack provides the chassis ground. Cut edges of G90 parts expose bare steel, which the zinc protects only partly. Expect edge staining in humid environments.

## Electrical bonding

On G90 parts, every screwed joint into an SCS nut or tapped hole bonds the parts.

On powder-coated parts, bonding works as follows:

- **Nuts.** SCS clinches each nut into bare metal before coating and caps it, so a screw into a nut bonds to that nut's part.
- **Tapped holes.** Chasing the threads restores bare metal.
- **The clamped part.** Fit serrated or internal-tooth hardware under one screw per joint, or remove the coating beneath the screw head. The parts to bond are the front plate, lid, rear frame, side angles, crossbar, tray and rear panel.
- **Riveted parts.** The rear sill and cover frame do not bond reliably through powder coat.

G90 avoids this work.

## Assembly order

1. Check every SCS part against `materials.csv` and the drawings. Chase any powder-coated tapped holes.
2. Lay the bare U-body floor on the RM53-502 lid and mark the two cable passages and six mounting holes. Cut the lid and fit the rivet nuts.
3. Rivet the rear sill to the floor from below. Rivet the front mesh to the cover frame and the rear meshes to the rear frame.
4. Fit the gasket and bolt the floor to the RM53-502 lid with six M4 x 8 screws.
5. Screw on the side angles, corner angles, cable-restraint angles and crossbar ledges. Leave the ledge screws loose.
6. Slide the rear frame between the wall ends. Bring its face level with them, using a straightedge, and tighten its four screws. Fit the cable-entry base.
7. Fit the fans to the front plate, then the plate to the corner angles.
8. Fit the tray, rear panel and shelf together with loose screws, and measure from the tray top to the shelf top. Set the print height from that value and the measured backplane, then print the two adapters.
9. On a bench, fit the prints with their screws snug. Fit the backplane with a card at each end and drive those cards' bracket screws, so the prints move into line. Lift the cards and board off without disturbing the prints and tighten the eight print screws.
10. Fit the backplane and all cards. Press the shelf down onto the brackets, tighten the five panel-to-tray screws, then drive the bracket screws.
11. Lower the cartridge onto the side angles and slide it 0.8 mm forward. Drive the four rear M4 sill screws and the two front M4 hold-downs.
12. Connect the cables. Fit the crossbar and tighten its ledges, then fit the lid and front cover.

## Before ordering

The quote folder includes `interface-checklist.csv`. For each supplier part it gives the dimension the module relies on, the acceptable range, the source that confirms it and anything left to do. The main supplier parts are:

- **RM53-502 case.** SilverStone publishes no CAD file or dimensioned drawing. The manual's orthographic views are scaled line drawings, so the lid, shelf tabs and rack ears were measured from them. The floor is still the drilling template for the lid.
- **Cards and brackets.** NVIDIA's data sheet and the PCI Express specification fix the sizes. The print position sets the cards sideways, and the panel slots set the shelf height.
- **Backplane holes, thickness and seat height.** The supplier publishes no drawing. Only the prints depend on them, so measure the board when it arrives and print last.

`other-items.csv` lists what SCS does not supply: mesh, prints, screws, rivets, rivet nuts and heat-set inserts. The rows marked "Order by specification" have no confirmed McMaster-Carr number.

## Spares and quantity pricing

SCS publishes no quantity tiers. It says that "savings start at 2 parts", up to 80% at higher quantities, and that it has no minimum order ([pricing](https://sendcutsend.com/pricing/)). Discounts apply to identical parts. SCS's own examples:

| Part | 1 piece | 100 pieces |
|---|---|---|
| .135 in CRS, 3 x 3 in, with hardware | $27.05 | $6.44 each |
| .119 in CRS, powder coated | $73.26 | $17.57 each |

Small parts cost little and are the most exposed to fit or handling damage. `quantities.csv` recommends one spare each of the bracket shelf, brush cap, tray handhold, cable-restraint angles and corner angles, and two spare crossbar ledges.

## Open risks

CAD does not prove these items:

- **Thread strength.** M3 threads tapped in the 1.88 mm shelf are short. Use a torque below 0.5 N·m on the bracket screws.
- **Loads.** Strength is calculated, not tested. The loaded tray should sag about 0.5 mm at rest and 0.9 mm while a card is pushed in. The crossbar and handholds have no load rating, so do not lift a populated module by them. Support the complete server on a shelf rated for at least 70 kg. The front plate only locates it in the rack.
- **Bracket toes.** The tray notches guide each toe sideways but do not stop it moving forward. The shelf screw and socket hold the card.
- **Large-flange rivets.** Set one through a mesh offcut and a .059 in or .074 in sheet offcut first, and confirm that the head bridges the openings.
- **Thin margins.** The fits with the smallest worst-case margins are listed under Fits and adjustment. They rely on SCS staying within its published tolerances.
- **Power.** The module contains no power supply. The eight cards and the host need two, which the RM53-502 can hold. One question for the backplane supplier is open; see the power section of [ENGINEERING.md](ENGINEERING.md#power).
- **Cooling.** Airflow is calculated, not tested. The cards need blower coolers at this spacing.

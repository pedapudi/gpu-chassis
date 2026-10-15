# SendCutSend build of the 5U module

This document describes a second fabricator profile for the 5U upper module (`modular`, `modular-120-80` and `modular-180`). Every custom sheet part in it can be ordered from SendCutSend (SCS) as drawn, without welding, formed threads or a quote-tool caution. The original design in [MANUFACTURING.md](MANUFACTURING.md) and [ENGINEERING.md](ENGINEERING.md) is unchanged; the default build still produces it. The 9U chassis has no SendCutSend profile.

There is no fit-check prototype: the first SCS order is the production build. The profile therefore treats every SCS caution as a failure. It closes each critical fit at worst-case SCS tolerances, or gives it a slot, float or shim range that covers the shortfall. Every dimension that depends on an unmeasured supplier part is listed in the pre-order checklist.

## Build

```sh
python scripts/build_all.py --out work --libs path/to/threejs-libraries --fabricator sendcutsend [--finish recommended|powder_coat|g90]
python scripts/export_quote_files.py work/consolidated path/to/quote-folder
```

The baseline and the 9U variants are identical to the default build. After the original manufacturing revision, `cad_source/sendcutsend.py` rebuilds the module parts and their hardware. The build then runs every original check plus two module checks:

- `scripts/check_sendcutsend.py` reads each part's geometry as SCS does and writes `sendcutsend-checks.json`.
- `scripts/validate_scs_stackups.py` writes the worst-case tolerance stacks to `scs-stackups.json`.

`--finish` selects the coating the clearances are built for. `recommended` (the default) and `g90` order every part in G90 except the cable-restraint angles. `powder_coat` orders every part with powder coat except the tray handholds. Clearances close for both options.

## Process rules

SCS cold-rolled mild steel gauges, bend radii and K-factors replace the original 1.2, 1.5, 2.0 and 3.0 mm sheet with R = t:

| Gauge | Thickness | Inside radius | K-factor | Minimum flange | Feature-to-bend | Parts |
|---|---|---|---|---|---|---|
| .048 in | 1.22 | R1.14 | 0.38 | 7.57 | 6.0 | Rear panel, rear sill |
| .059 in | 1.50 | R1.6 | 0.40 | 7.85 | 6.0 | Body, lid, adapter, bearing frame, tray and most small parts |
| .074 in | 1.88 | R1.6 | 0.40 | 8.13 | 6.0 | Fan carriers, rack ears, rear frame, GPU bracket shelf |

The checker enforces these rules:

- Each part is one continuous formed sheet of one gauge at the SCS radius; it develops to a single flat.
- Every flange meets the minimum length on both sides of at least half of its bend.
- Channel bases are at least twice the flange.
- Holes and cutouts sit at least half the die width from every bend centerline.
- SCS-installed M3 and M4 nuts (PEM S-M3-0 and S-M4-0 class, 4.22 and 5.41 mm holes) sit 6.35 and 6.91 mm from edges, other holes and bend-allowance areas. Same-size nuts are 8.53 and 9.63 mm apart, in parts at least 1 in wide.
- SCS-tapped M3 holes are drawn 2.6 mm, in .059 in and thicker sheet. They sit 4.5 mm from edges, in parts at least 1 x 1.5 in.
- No part carries a formed thread, emboss, weld or welded strip, and every part can take its ordered finish.

To reach this, the profile makes these changes:

- **U-body.** The walls are 219.75 mm high, so the 440 mm base meets the channel rule. All side holes move clear of the floor bends. The lid guide holes become SCS-tapped M3. The rear returns are 16.5 wide and carry four SCS nuts for the rear frame. The crossbar-ledge holes become 4.5 x 6.5 slots.
- **Rear sill.** It becomes a .048 in angle riveted to the floor with five 97447A801 rivets, replacing the welded returns and the side screws. The 20 mm sill fits between the floor and the cartridge, which is too narrow for SCS hardware.
- **Front carriers.** All three are now single .074 in sheets. Integral returns carry the eight side nuts at Z242 / 296 / 350 / 404. The top corners stay full width, so the X7.5 / 432.5 cover nuts keep their position. The outer 140 mm fan openings lose a 0.6 mm chord to stay clear of the bends.
- **Lid adapter.** The ring is 435 mm wide between the OEM walls, with integral blank returns for drilling on assembly.
- **Brush cap.** It has an 8.5 mm flange and a full-width 8.5 mm web for flange contact. Its top is lowered to Z439 to clear the lid slide.
- **Rack ears.** They are .074 in, because SCS's .119 in die zone would distort the EIA holes. The EIA holes are 6.6 x 7.75 slots that keep 6 mm from the bend.
- **GPU bracket screws.** No hardware can sit 5.08 mm behind the panel face within SCS edge rules, and a nut bar under the shelf cannot be 1 in wide inside the cartridge envelope. A separate .074 in shelf with 21 SCS-tapped M3 holes now sits on the top edge of the panel web; its rear leg makes it 1 in wide. Flush web tabs in 8.2 mm notches locate it and let it slide ±1 mm onto the brackets. The panel keeps 21 apertures. Its left return stops below the apertures, which are too close to a full-height bend.
- **Toe comb.** It is now three identical .059 in segments joined by tab and slot. Six rear tabs per segment ride in 7 mm panel slots, so each segment centers itself on the bracket toes. Two front tabs drop into tray slots.
- **Bearing angles.** One formed bearing frame replaces the two side angles and the spot-welded front angle.
- **Tray stiffeners.** Two riveted .059 in angles replace the spot-welded hat channels.
- **Crossbar.** The channel is 35 x 17 for the channel rule, on ledges that are long enough for SCS hardware and both finishes. The crossbar is centered over the cable-restraint angles at Y148.2, as before, but its rear face is now at Y165.7, 34.7 mm ahead of the GPU noses.
- **Rear frame.** It is .074 in and screwed to SCS nuts in the body returns with four M3 x 6 screws. The nuts project 1.5 mm inside, where the old rivet tails needed 4.6 mm.
- **Lid.** The lid returns are integral and hang 1.45 inside the walls on M3 x 8 guide screws at Y118.2 and Y170. Vertical 10.7 mm tab slots meet SCS nuts on the rear frame.

## Fits and adjustment

`scs-stackups.json` lists each fit with its nominal clearance, every contributor and the worst-case result. It uses SCS's published tolerances:

- Cut features: ±0.005 in on parts under 12 in and ±0.010 in on longer parts.
- Bend angle: ±1°.
- Bend-to-edge: ±0.015 in, plus at least the same for each further bend.
- Nut holes: +0.003 in.
- Powder coat: up to 0.005 in on every coated face.

The fits that need adjustment are listed below; each closes at worst case:

- **Parts screwed between the walls.** The bearing frame and fan carrier sit 1.45 mm inside the walls, enough that the worst-case stack cannot interfere. Fit 0.5 mm M3 washers (McMaster 90965A130) as shims wherever the measured gap exceeds 0.5 mm.
- **Cartridge alignment.** The tray hold-down holes are 4.5 x 7.5 slots: center the brackets in the rear apertures, then tighten. The shelf floats ±1 mm onto the bracket screws. The toe-comb segments center themselves on the bracket toes.
- **Crossbar.** The crossbar top slots allow ±2.5 mm along the bar and the ledge wall slots ±1 mm across it. Fit the bar first, then tighten the ledges.
- **Rack ears.** The slots allow -0.45 / +0.7 mm; cage-nut float covers the rest.
- **Front cover.** The cover frame holes are 4.5 mm, and the large washers bridge them.

These fits have the smallest worst-case margins:

| Fit | G90 | Powder coat |
|---|---|---|
| Toe comb lateral clearance (0.6 mm nominal; assumes a ±0.1 mm bracket toe position) | 0.01 | 0.01 |
| Fan carrier return to wall | 0.28 | 0.02 |
| Front-cover frame hole to carrier nut | 0.17 | 0.04 |
| Bearing frame, cartridge rear panel and lid returns to wall | 0.34 | 0.08 |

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
- The 21 shelf taps and the lid-guide and frame taps need no chasing.
- The zinc conducts, so screwed joints bond the panels without extra parts.
- Every part is .074 in or thinner.
- Each part that carries hardware meets the 1 x 5 in limit, except the restraint angles.

The restraint angles are too small for hardware on G90. The handholds are too small for powder coat, so they ship as G90 under either option. The front cover, rear frame and other visible parts can be powder coated for appearance if needed; their clearances already allow for coating. Cut edges of G90 parts expose bare steel, which the zinc protects only partly. Expect edge staining in humid environments.

## Electrical bonding

On G90 parts, every screwed joint into an SCS nut or tapped hole bonds the parts.

On powder-coated parts, bonding works as follows:

- **Nuts.** SCS clinches each nut into bare metal before coating and caps it, so a screw into a nut bonds to that nut's part.
- **Tapped holes.** Chasing the threads restores bare metal.
- **The clamped part.** Under one screw per joint, fit an internal-tooth lock washer (DIN 6797 J, M3, zinc-plated steel). Confirm the McMaster item before ordering. Use one per joint at these locations:
  - one fan-carrier side screw;
  - one lid retention screw;
  - one rear-frame screw;
  - one rack-ear screw per ear;
  - one bearing-frame wall screw;
  - one crossbar release screw;
  - one ledge wall screw per ledge;
  - one tray hold-down screw;
  - one cartridge side screw per side;
  - one module-to-adapter screw.
- **Riveted and tab-and-slot parts.** The rear sill, tray stiffeners and toe comb do not bond reliably through powder coat. They carry no current, so they need no bonding.

## Assembly order

1. Check the SCS parts against the stack report:
   - Measure the gap at each bearing-frame and fan-carrier screw.
   - Fit shims.
   - Chase any powder-coated tapped holes.
2. Rivet the rear sill to the floor.
3. Screw the rear frame to the body-return nuts.
4. Attach the lid adapter.
5. Fit the bearing frame.
6. Fit the crossbar ledges loosely.
7. Prepare the cartridge on a bench:
   1. Rivet the two stiffeners under the tray.
   2. Drop the three comb segments into the tray slots.
   3. Fit the rear panel over the comb tabs.
   4. Set the shelf on the panel web.
8. Fit the PCB and GPUs, and slide the shelf onto the bracket screws.
9. Seat the cartridge, center the brackets in the apertures and tighten the hold-downs.
10. Fit the crossbar, then tighten the ledge screws.
11. Fit the lid and front cover.

## Before ordering

The quote folder includes `pre-order-measurement-checklist.csv`. For each supplier part, it lists the dimension to measure, the tool, the range that keeps every fit closed and what to do outside that range. The supplier parts are:

- RM53-502 chassis;
- rack;
- Miwin backplane;
- GPU brackets;
- fans;
- MCIO plugs;
- SCS stock thickness.

Three interfaces cannot be verified before ordering, so the design adjusts to them or leaves them to assembly:

- **OEM lid screws.** The adapter returns are blank, for drilling on assembly.
- **Socket and bracket positions.** The shelf float, cartridge slots and self-aligning comb absorb them.
- **Rack holes.** The ear slots and cage-nut float absorb them.

## Spares and quantity pricing

SCS publishes no quantity tiers. It says that "savings start at 2 parts", up to 80% at higher quantities, and that it has no minimum order ([pricing](https://sendcutsend.com/pricing/)). Discounts apply to identical parts. SCS's own examples:

| Part | 1 piece | 100 pieces |
|---|---|---|
| .135 in CRS, 3 x 3 in, with hardware | $27.05 | $6.44 each |
| .119 in CRS, powder coated | $73.26 | $17.57 each |

Small parts cost little and are the most exposed to fit or handling risk. Order these spares (`quantities.csv`, column `recommended_spares`):

- three toe-comb segments, for a second set or notches opened after measuring the GPU brackets;
- one GPU bracket shelf;
- one brush cap;
- two crossbar ledges;
- one lid adapter, in case the OEM transfer drilling goes wrong;
- one tray handhold;
- one of each cable-restraint angle.

Each spare adds little to the order, because a second identical part already earns the quantity discount.

## Open risks

These items are not proven by CAD, and no prototype will test them before use:

- **Thread strength.** M3 threads tapped in the 1.88 mm shelf are shorter than the original 2.5 mm formed collars. Use a torque below 0.5 N·m on the bracket screws.
- **Rivet and tab joints.** These have no qualified strength:
  - the sill rivets;
  - the stiffener rivets;
  - the toe-comb tab-and-slot joints.
- **Loads.** The bearing frame, crossbar and handholds have no qualified load capacity.
- **Thin margins.** The fits with the smallest worst-case margins are listed under Fits and adjustment. All but one rely on SCS staying within its published tolerances; the toe comb also relies on the measured bracket toe.
- **Adapter fit.** The adapter assumes an RM53-502 inner wall span of at least 435.6 mm.
- **Cooling.** The 0.6 mm chord removed from the outer 140 mm fan openings slightly reduces their open area.

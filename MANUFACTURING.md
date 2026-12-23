# Chassis construction and service

The manufacturing package contains a 9U full chassis and a 5U GPU module for the SilverStone RM53-502. The module is drawn for SendCutSend; its process rules, joints, finishes and tolerance stacks are in [SENDCUTSEND.md](SENDCUTSEND.md), which governs wherever a module value differs from this document. Sections that do not name the module describe the 9U. Both designs have a nominal 440 x 485 mm footprint. The full chassis is 399.25 mm high; the module is 221.75 mm high and starts at Z222.25 in the combined assembly. The 9U rear returns add 6.5 mm beyond the footprint and its lid adds 10 mm. The GPU carrier retains twenty-one rear bracket positions, for eight dual-slot GPUs and five covered positions.

Each chassis has one drawing book covering its fan variants. Drawings show complete part outlines, critical interface dimensions and hole-family callouts. The feature-centers CSV supplies exact circular-feature coordinates without hundreds of schedule pages. Nominal formed STEP geometry controls the remaining cut paths. Production tolerances, bend tooling and supplier interfaces require approval before cutting metal.

## Printed adapters carry the backplane

Two printed adapters sit directly on the steel GPU tray. Each measures **209.5 x 240 x 19.95 mm**: an 11.95 mm base with 10 mm diameter bosses that rise 8 mm to the PCB. Each half fits a 256 x 256 mm bed; a 5 mm brim gives a 219.5 x 250 mm print footprint. A 1 mm gap separates the independently fastened halves; no printed joining feature carries the GPU load. Windows reduce material while leaving broad webs beneath the bosses. The steel tray remains the structural support.

Eleven bosses support the PCB along every row of holes and at all four ends, so card insertion does not lever the board. An M3 x 8 screw passes through the 2.5 mm PCB into an M3 brass heat-set insert, flush with the boss top. Nominal insert engagement is 5.5 mm. The 5.7 mm insert sits in a 6.7 mm deep blind pilot, leaving 1 mm below the insert. There are no loose spacers or washers under or over the PCB.

**Print the adapters last.** Their height sets the card seating, and only the print can absorb the tolerances of the steel around it. Assemble the steel, measure from the tray top to the top of the bracket shelf, and subtract 104.86 mm, the measured slot-floor height above the PCB (3.40 nominal) and the measured PCB thickness (2.50 nominal). The nominal result is 19.95 mm. [ENGINEERING.md](ENGINEERING.md) explains the chain. The board mounting holes in the model are scaled from a photo, to about 1 mm; measure the actual board before printing.

Print flat using unfilled flame-retardant polycarbonate with documented temperature properties. Start with six perimeter walls and solid material around insert locations. The 4.0 mm pilot diameter is a catalog starting dimension; verify insert fit on a coupon made with the chosen printer and material. Carbon-filled filament can be electrically conductive and is unsuitable beneath exposed PCB circuitry. CAD does not establish printed-part fire performance, insertion strength or long-term creep under GPU heat.

Eight M3 x 12 screws attach the two adapters to press nuts in the steel tray at Y220 and Y420. The PCB covers these screws, so align the prints first. Leave the screws snug, fit the board with a card at each end, and fit those cards' bracket screws; the print's 4.5 mm holes let it move up to 0.75 mm into line. Then lift the cards and board off without disturbing the prints, and tighten all eight screws.

Ten self-clinching #6-32 standoffs, 9.525 mm long (PEM SO-632-12), are pressed into the 2 mm motherboard tray and end at the board underside, Z16. Ten #6-32 x 1/4 in screws hold the board; there are no loose spacers or washers. #6-32 is the usual PC board screw. An M3 standoff would bear on only 0.1 mm of steel around the board's 3.96 mm holes. The tray bolts to four floor bosses with M3 x 6 screws, so the board can be fitted on a bench.

## One folded sheet spans the walls at a time

The body and the parts between its walls each vary by up to about ±0.76 mm in width at common shop tolerances, so a part drawn to touch both walls may not go in. Four rules make the 9U tolerant of that:

- **Clearance.** The fan plate, lower rear panel, GPU tray and lid returns are at least 0.8 mm clear of each wall. The GPU rear panel is 0.8 mm clear on one side and 0.5 mm on the other, where its end aperture sits beside the bend. Tightening a side screw pulls the wall in to close the gap. The lowest wall screws of the fan plate are at Z60, because the wall is too stiff to move near the floor bend.
- **Side angles.** Two identical 1.5 mm angles carry the GPU cartridge, each fixed to its own wall by four M3 x 5 screws. They need no weld, washer or shim, and the wall spacing does not affect them.
- **Folded parts, not welded ones.** The GPU tray is one 1.5 mm sheet with four flanged edges. Its rear flange has the 21 toe notches and five holes tapped M3 for the rear panel, and its front lip stiffens it. The fan plate and the lower rear panel are each one folded sheet, including their side returns.
- **Adjustment.** The GPU rear panel moves ±2 mm vertically on slots in the walls and in the panel. Seat the cards, set the bracket shelf on their brackets, then tighten the five tray screws and four side screws.

The lower rear panel has a foot that is spot welded to the body floor before finishing. Its lower retention flange and toe receiver, and the lid's two return strips, are also welded.

## A stock mesh cover protects the fan plate

The front consists of a steel fan carrier, separate screw-mounted rack ears, and a removable mesh cover. The fan carrier takes the fan loads. The mesh is cut from pre-perforated steel stock; its thousands of openings are not custom laser cuts.

The rack ears' side screws are M4 countersunk flat heads, seated flush in the 3 mm flange, because pan heads would make the chassis wider than a standard rack opening. The 3 mm rack ears have R5 exposed front corners and R3 corners at the rear ends of their side flanges. Rack-hole centers and mounting flanges retain their specified positions. Deburr both sheet faces and break every exposed edge by 0.3-0.5 mm; corner radii alone do not remove sharp cut edges.

The front cover is one removable assembly: a 1.5 mm steel frame riveted to stock mesh. The frame overlaps each mesh edge by 16 mm. M4 x 6 screws attach the finished cover to standoffs pressed into the fan plate: eight on the 9U, five on the module. Nothing else comes loose.

Assemble the cover on a bench:

1. Cut the frame and stock mesh to the outlines on sheet 5. Round the frame's outer corners to R12 and its opening to R8. Round the mesh corners to R8, then remove burrs from every cut edge.
2. Place the frame face down and center the mesh behind it. The mesh edge sits 4 mm inside the frame's outer edge. Clamp the pieces together. Use the frame as a template to clear the mesh at the rivet and mounting positions.
3. Insert each 3.2 mm large-flange blind rivet from the mesh side, through the mesh and frame, and pull it with a suitable hand tool. Its 9.5 mm head bridges the mesh openings, so no washer is needed. The factory head faces the fans; the formed tail appears on the outside of the frame.
4. Check a sample joint before riveting the cover. The nominal grip stack is 2.4144 mm; choose a rivet that accepts 1.6–3.2 mm. The modeled outside tail reserves a 6.5 mm diameter by 3 mm clearance envelope; its final shape depends on installation.
5. Seat the frame on the standoffs and start every M4 x 6 screw before tightening evenly.

To reach the fans, remove the five or eight mounting screws and lift off the complete riveted cover. The rivets stay installed.

Sheet 5 shows the mounting-screw section and both hole patterns. Rivet holes in the frame are 3.3 mm diameter; cover mounting holes are 5.5 mm in the frame and 9 mm in the mesh, so the frame seats directly on the standoffs. Stock perforations may already provide clearance in the mesh. Enlarge a web only where it blocks a fastener.

On the 9U the frame projects 5.5 mm ahead of the fan plate, excluding fastener heads and rivet tails, and the mesh sits 3.09 mm ahead of it. Modeled fan screw heads leave 0.58 mm to the mesh, so use fan screws with heads no taller than 2.5 mm. The rivet heads project 1.1 mm behind the mesh and are clear of the fan screws.

The protective mesh is 0.9144 mm steel with 6.35 mm hexagonal openings and 79% nominal open area. Its STEP file defines the blank and assembly holes. The viewer's perforation positions are illustrative; purchased stock has no controlled pattern origin. A fine dust filter requires a continuous perimeter seal and a separate clearance check.

The fan variants retain their existing mounting patterns: 120 mm fans use 105 mm square axes; 140 mm fans use 124.5 mm; 180 mm fans use 165 mm; 80 mm fans use 71.5 mm. Direct case fans use short manufacturer-compatible screws into the plastic frame. Radiator screws require the cooler's specified thread and penetration limit.

## Self-clinching nuts suit low-volume sheet fabrication

Self-clinching nuts create permanent threads with standard purchased hardware and a press operation. Extruded-and-tapped collars require forming tooling and tapping. For the service panels, press nuts are the preferred process where a complete seating land and installation-tool access exist.

The model converts supported panel collars to M3 or M4 self-clinching nuts. Interrupted seating lands and existing special interface threads remain explicit exceptions in `manufacturing-changes.json`; they must not be silently substituted on the shop floor. The GPU retention shelf and motherboard seating datums remain fixed. Press nuts must be installed before the assembly obstructs their reverse face.

M3 press-nut installation holes are 4.22 mm; M4 holes are 5.41 mm. Specify +0.08/-0.00 mm unless the purchased fastener drawing requires otherwise. The selected zinc-plated steel nuts require compatible sheet hardness. Confirm hole-to-edge distance, bend distance and press tooling with the fabricator. Hole preparation must follow the nut manufacturer's instructions; a clearance hole and a press-nut installation hole are different features.

All custom chassis joints use metric threads, principally M3 x 0.5 and M4 x 0.7; the motherboard uses #6-32. Existing PSU and radiator threads are supplier-controlled: retain their specified factory screws. An M3 screw must not be forced into a PSU's #6-32 hole. Fan thread-forming screws likewise follow the selected plastic frame.

## The removable crossbar ties the side walls together

On the 9U, a 431 x 30 x 20 mm inverted channel spans the chassis at Y133.2 to Y163.2, centered above the cable-restraint angles. Its captive M3 threads accept printed cable guides. It uses 1.5 mm steel and two bends with R1.5 inside radii. Two folded side ledges attach through the walls with M4 screws into self-clinching nuts. Install those ledges before placing the chassis in the rack. Four top-access M4 x 8 screws secure the crossbar to the ledges; routine crossbar removal needs no access outside or beneath the chassis.

The ledges end at Y159.7, ahead of the reference GPU noses at Y200.4. They remain outside the cards' vertical extraction path. Remove the lid, undo the four top screws and lift the crossbar with any fitted custom supports. With the bar raised 40 mm, move it forward and lift clear. Disconnect signal and power cables and release card or cartridge screws before lifting. The fixed rear frame, stock mesh and entry hardware remain installed.

The crossbar ties the walls together but has no established lifting or transport load rating. Do not lift a populated chassis by this bar. It has not been load tested.

## The rear uses stock mesh on a fixed frame

A 2 mm steel perimeter frame carries the rear closure loads. Cut the rear screens from the same 0.9144 mm, 79% open-area stock as the front cover. The mesh itself has no structural duty. Four 3.2 mm stainless blind rivets fasten the flat frame to rear-facing returns formed into the body walls. Each return is 15 mm wide with an R1.5 inside bend. The bend begins at Y488.5, behind the cartridge rear at Y483. The frame front face is Y491.5.

Rivet the mesh to the frame first. Then set the four frame rivets from outside the body, before installing the cartridge or lid. The factory heads face outward. The formed tails face inward and must fit within the modeled diameter 6.5 x 4.5 mm envelope. Use McMaster 97525A218 with a 3.5 mm grip stack and diameter 3.4 holes. Use a stainless-rivet-rated tool. Confirm tool access and the formed tail on a coupon. The rear frame and its mesh are permanent.

Six large-flange rivets hold the mesh to the frame without washers; the nominal grip is 2.91 mm. Mesh upper-corner notches clear the lid tabs. The module's rear frame is screwed to its walls instead and has two screen blanks beside a cable entry; see [SENDCUTSEND.md](SENDCUTSEND.md).

The module has 61.14 mm from the GPU envelope top to the lid underside, so an 80 mm fan cannot fit above the cards. The full chassis has 88.64 mm. Five nominal 80 x 80 x 25 mm rear fan envelopes fit across the full chassis clear of the modeled component and cable references at Z310.5. Dedicated fan mounts and a suitable open frame would be required; rear GPU exhaust fans are not included in this package. Fixed internal fan bodies would also obstruct lifting the cartridge and would have to be removed for service. An external fan bracket could preserve the lift path but would add at least the fan depth behind the chassis; this option is not modeled.

The two tray handholds bolt to captive M3 tray nuts with four top-access M3 x 6 screws. Their grip openings are 18 x 18 mm with R3 corners; deburr all grip edges. They sit 6.2 mm ahead of the reference GPU noses and stay with the cartridge. These handholds have no established lifting load rating.

## Custom printed supports attach to the crossbar

The 9U crossbar occupies Y133.2-163.2; its rear face is 37.2 mm ahead of the reference GPU noses at Y200.4. The fixed ledges end at Y159.7, leaving 40.7 mm to the GPU noses. Its underside remains 16.39 mm above the GPU envelope. These are nominal envelope clearances, before fabrication tolerances.

The crossbar rear face has eight pairs of captive M3 x 0.5 threads, one pair per GPU. Each pair is 12 mm wide; pair centers repeat at 40.64 mm. Sixteen McMaster 95185A530 press nuts are included in the assembly. The package contains no generic finger, foam pad or support screw.

The attachment axes are 8.5 mm above the crossbar bottom, on its rear face at local Y30. Pair centers start at local X59.715; hole positions are X53.715 and X65.715 plus multiples of 40.64. Local origin is the lower-front-left corner of the crossbar envelope. Each configuration includes crossbar-interface.csv and crossbar-interface.json with local and assembly coordinates. The sheet-2 drawing shows the interface on the bar.

Design the printed support for a verified rigid GPU shroud land, leaving vents, connectors and cable bends clear. Choose support thickness, padding and screw length together; verify thread engagement against the actual press nut. Install the nuts before closing the channel. The supports screw on from the rear face and require no loose nut behind the crossbar.

Custom supports must clear the lid and permit removal of the bar before GPU extraction. Their geometry, thermal performance and contact loads require separate validation. The chassis clearance checks cover the bare crossbar and installed press nuts.

## Catalog purchase specifications

| Function | McMaster-Carr item or selection | Quantity basis |
|---|---|---|
| PCB heat-set insert | [94459A140](https://www.mcmaster.com/94459A140/), M3 x 0.5, brass, 5.7 mm installed length | Eleven per carrier |
| Motherboard standoff | #6-32 x 3/8 in self-clinching, PEM SO-632-12; item number not verified, order by specification | Ten per 9U |
| Motherboard screw | #6-32 x 1/4 in pan head; order by specification | Ten per 9U |
| M3 self-clinching nut | [95185A530](https://www.mcmaster.com/95185A530/), S-M3-1ZI | Counted in the assembly inventory |
| M4 self-clinching nut | [95185A590](https://www.mcmaster.com/95185A590/), S-M4-1ZI | Counted in the assembly inventory |
| Pre-perforated sheet | [92725T3](https://www.mcmaster.com/92725T3/), 0.9144 mm steel, 79% open hexagonal pattern | Cut to the drawing size |
| Large-flange blind rivet, 3.2 mm (1/8 in), 9.5 mm head, 1.6–3.2 mm grip | Item number not verified; order by specification | Front cover and rear mesh |
| Module sill rivet | [97447A801](https://www.mcmaster.com/97447A801/), 3.2 mm aluminum, 1.5–3.5 mm grip | Five per module |
| Front-cover standoff | M4 x 6 self-clinching, PEM SO-M4-6; item number not verified, order by specification | Eight per 9U; SendCutSend installs the module's five |
| M4 x 6 pan-head Phillips screw | Item number not verified; order by specification | Front cover |
| M3 x 3 pan-head Phillips screw | [92005A111](https://www.mcmaster.com/92005A111/) | Lid rear retention |
| 3.2 mm stainless blind rivet, 3-5 mm grip | [97525A218](https://www.mcmaster.com/97525A218/) | Four per 9U, rear frame to body |
| M3 x 5 pan-head Phillips screw | [92005A114](https://www.mcmaster.com/92005A114/) | Per configuration |
| M3 x 6 pan-head Phillips screw | [92005A116](https://www.mcmaster.com/92005A116/) | Per configuration; custom-support screws depend on printed thickness |
| M3 x 8 pan-head Phillips screw | [92005A118](https://www.mcmaster.com/92005A118/) | Per configuration |
| M3 x 12 pan-head Phillips screw | [92005A122](https://www.mcmaster.com/92005A122/) | Printed-adapter fasteners |
| M4 x 8 pan-head Phillips screw | [92005A218](https://www.mcmaster.com/92005A218/) | Per configuration |
| M4 x 10 flat-head screw, 90 degree, ISO 7046-1 | Item number not verified; order by specification | Rack-ear side screws; the heads sit flush in 8.8 mm countersinks |
| M4 flat-flange rivet nut | Choose the grip range from the measured RM53-502 lid | Six per module, fitted in the purchased lid |

The parts list on sheet 2 of each drawing book has a linked McMaster-Carr column. The companion CSVs include the same item numbers and supplier URLs. Quantities count installed pieces, not sales packs; round purchases to the catalog pack sizes. Custom sheet-metal and printed components are marked “Custom part.” PSU and plastic fan screws are marked “Supplier screw” because their threads and permitted penetration depend on the purchased equipment.

The selected zinc-plated Phillips screws use M3 x 0.5 and M4 x 0.7 threads. M3 head envelopes are 6 mm diameter x 2.4 mm high; M4 heads are 8 mm diameter x 3.1 mm high. Pan-head screw length is measured below the head.

Catalog dimensions were checked on 2026-10-08. Stock availability changes. The M3 and M4 press nuts are described in the [manufacturer's self-clinching nut catalog](https://products.pemnet.com/sku/wp-content/uploads/sites/9/2023/11/cldata-5.pdf). The [perforated sheet catalog](https://www.mcmaster.com/products/perforated-steel/) provides the stock dimensions.

## Installation and inspection

1. Measure the purchased backplane, the RM53-502 lid and the rack opening. Fixture the rear slot bank to the PCB socket datums before fastening the adapter.
2. Cut and bend the panels. Install press nuts while both sheet faces are accessible. Assemble the body, fixed rear frame, stock rear mesh and rack ears. For the upper module, use the finished floor as the template for the RM53-502 lid, fit its rivet nuts, and bolt the empty body to it before the side angles go in.
3. In the full chassis, fit the board to its tray on a bench, lower the tray onto the floor bosses, then fit the cooler and retimers. Install the PSU, then the lower rear fans, then the two cartridge side angles, which overhang the board tray and PSU. Install the external MCIO entry frame after the retimers; remove that frame for straight-driver access to the lower card-bracket screws.
4. Prepare the GPU cartridge on a bench. Print the adapters to the measured height, fit the inserts, screw the adapters to the tray, then fit the backplane. Fit the GPUs, blank covers and rear bracket screws, then set the bracket shelf on the seated brackets and tighten the rear panel.
5. Seat the cartridge, secure it and connect the power and MCIO harnesses. Keep connectors and bend allowances clear of the cartridge lifting path.
6. Install the crossbar after fitting cards and routing cables. Validate any custom supports against the actual GPU and the crossbar removal path. Fit the lid and front mesh cover; the fixed rear closure is already installed. Provide separately rated rack rails or a shelf. The rack shelf must be rated for at least 70 kg. The RM53-502 lid screws locate the upper module; they do not support it.

The STEP assemblies contain chassis structure and assembly hardware. Individual part files contain the manufactured chassis components and printed adapters. GPUs, motherboards, cables, hoses, fans and the OEM chassis are viewer-only fit references and have no individual STEP files in this package.

The shared `parts/` directory contains one STEP file per distinct manufactured geometry across both designs and their fan options. Use the selected configuration's `parts-catalog.csv` for quantities. Repeated stiffeners, handholds and reversible mounting angles share files. Power-side and signal-side cable restraint angles retain separate formed-part files because they are handed. Individual files use local part coordinates; `parts-index.json` records the transform for each installed occurrence. Complete assembly STEP files preserve all occurrences.

## Screw access depends on assembly order

The fastener audit checks a straight 100 mm driver shaft, with a 3 mm radius for M3 screws and 4 mm for M4 and fan screws. Stock mesh is treated as a removable cover rather than an arbitrary tool-access opening. The audit lists every intersecting part; it does not assume all screws remain accessible in a populated chassis.

Remove the riveted front cover to reach fan screws. Each 9U fan configuration uses a complete plate with common side mounts and lower AIO fixings. Remove the lid for upper card brackets and crossbar release screws. Disconnect and park GPU power and MCIO cables before releasing cartridge screws or handholds. Remove GPUs before backplane screws, and remove the backplane before printed-adapter screws.

Install the motherboard tray, with its board, before the lower rear fans and the side angles. Install motherboard screws before retimers and routed cables. The lower card-bracket screws require the external MCIO entry frame removed for the checked straight-driver path. Its accessible fasteners allow that service step; the fixed upper rear mesh frame stays installed during GPU-cartridge extraction.

Custom printed supports, actual cable bends, rack-post access and equipment-specific screw penetration require physical verification. The numeric reports establish nominal geometry and identify access dependencies; they do not qualify production tolerances or every possible tool.

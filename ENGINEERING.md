# Chassis interfaces and qualification

The full chassis and RM53-502 module share a nominal 440 x 485 mm footprint. Their heights are 399.25 mm and 221.75 mm, respectively. The module base starts at Z222.25 and its top is at Z444 in the combined assembly. Rear returns, the lid and cable-entry hardware extend beyond the footprint as specified below. The full chassis includes the ASUS WRX90E-SAGE SE motherboard, XE360-TR5 radiator and ASUS Pro WS 3000P fit references. Construction and purchased hardware are specified in [MANUFACTURING.md](MANUFACTURING.md). The module's own dimensions and joints are listed in [SENDCUTSEND.md](SENDCUTSEND.md), which governs wherever they differ.

## Coordinate system and handedness

Exported X0 is the body left in the front view. Y0 is the fan-carrier plane and Z0 is the full-chassis underside. The front view looks toward positive Y. The exterior rear view looks toward negative Y, so X decreases to the viewer's right. In that rear view the PSU is on the left, I/O and exhaust are central, and motherboard PCIe positions are on the right. Inside-face coordinate views use positive X to the right and are labeled accordingly.

The 9U rack ears extend beyond the 440 mm body to a 482.6 mm rack face. Their side flanges are 3 mm thick and their M4 side screws are countersunk flush, so the chassis is 446 mm wide behind the rack posts (446.2 mm over the crossbar wall screws). A rack built to EIA-310 leaves at least 450 mm between its posts. Check that the shelf or rails leave 448 mm free as well. The removable mesh cover projects 5.5 mm forward of Y0, excluding screw heads. A loaded chassis needs rack rails or a shelf rated for at least 70 kg; the ears and the RM53-502 lid screws are not a support.

## GPU interfaces

The reference Miwin MG-SW510B PCB measures 429 x 225 x 2.5 mm. Its twelve sockets span 406.4 mm: ten double-width positions on 40.64 mm pitch and one single-width socket 20.32 mm beyond each end. The carrier has twenty-one rear bracket positions on 20.32 mm pitch. Miwin's photo labels the middle eight double-width sockets #00 to #07 for GPUs and places network-card connectors beside the two outer ones, so the design holds **eight dual-slot GPUs** in the middle eight. The five other rear positions have blank covers that keep exhaust from recirculating; a network card can replace a cover. Confirm the slot wiring with the supplier.

Each upper rear aperture is 15.000 x 100.500 mm, leaving a 5.320 mm web. These are chassis aperture dimensions, distinct from the 18.420 mm bracket width. The M3 retention axes are at Y474.080, each 9.210 mm in positive X from its bracket center. Side screws pass through 3.4 x 7.4 mm vertical slots in the body walls. The 9U's integral shelf uses 1.2 mm sheet with an R1.2 inside bend and R2.4 outside bend.

The 9U shelf retains its formed M3 threads where standard press-nut edge distances cannot be met without changing the bracket interface. The nominal collar is 3.7 mm OD and extends 1.3 mm below the shelf. Its 2.5 mm tap-drill bore gives 2.5 mm total threaded length with the sheet. GPU bracket screws are M3 x 5. Use a torque below 0.5 N·m.

The upper bracket toes drop into 21 notches in the GPU tray's rear flange, 13.2 mm wide on 20.32 mm pitch and open at the top. A bracket toe is 10.19 mm wide, so each has 1.5 mm of clearance on each side. The notches only guide the toes; the socket and the shelf screw locate the card. Tighter notches would make twenty-one brackets fight the sockets over cutting and bracket tolerances. The lower motherboard bank keeps a separate stitch-welded toe receiver with 13.0 mm notches.

### Card seating height

Two values from the PCI Express Card Electromechanical specification set the height of both card banks. A fully seated card edge sits **3.40 mm** above the PCB that carries the socket (CEM 4.0, Figures 33 and 35). The bracket flange sits **104.86 mm** above that card edge (Figure 63). The shelf that receives the bracket screw must therefore be **108.26 mm** above the PCB top. The 4.40 mm dimension in the same figures is the height of the contact point above the seated edge, not the seat height.

In the full chassis the GPU card edge is at Z197.35, the PCB top at Z193.95 and the PCB underside at Z191.45. The tray top is Z171.5, so the printed adapter is 19.95 mm high. The module raises all of these by 72.25 mm. The motherboard PCB top is Z17.57 and its shelf top is Z125.83.

The seating chain runs through the tray, rear panel and shelf. The panel's vertical slots let the shelf follow the seated cards by ±2 mm, and the print removes the rest of the error if it is made last. Measure from the tray top to the shelf top in the assembled steel, then subtract 104.86, the measured slot-floor height above the PCB (3.40 nominal) and the measured PCB thickness (2.50 nominal). `scripts/validate_card_datums.py` checks both banks against the published values rather than the model's own constants.

Standard socket pitch is an explicit design assumption. The PCB hole positions are scaled from Miwin's top photo and are good to about 1 mm. PCB holes, component locations, connector keepouts, slot-floor height and latch-release access remain supplier-verification items.

## GPU stabilization and service

The removable crossbar is centered above the cable-restraint angles at Y148.2. On the 9U, its M3 attachment points accept custom printed cable guides and supports. Its fixed ledges end at Y159.7; reference cards start at Y200.4. Remove the crossbar before vertical card or cartridge extraction. Four top-access M4 screws release the bar. Sixteen captive M3 threads, one pair per GPU, support custom printed retainers. Crossbar stiffness, contact loads and the removal path with a custom retainer require physical qualification. The card envelopes do not establish safe contact lands.

## Lower motherboard, PSU and cooling

The lower rear has eight case apertures on 20.32 mm pitch. Its I/O shield opening, 158.75 x 44.45 mm, is cut directly in the 1.2 mm rear web. The web's inner face lies 12.11 mm behind the board's hole datum; ATX specifies 12.27 +/- 0.25 mm. ASUS identifies the [WRX90E-SAGE SE as an EEB motherboard](https://www.asus.com/us/motherboards-components/motherboards/workstation/pro-ws-wrx90e-sage-se/techspec/), nominally 305 x 330 mm. The tray has ten nominal mounting positions selected for that board: A, C, F, G, H, K, M, X, Y and Z. Confirm these against the physical motherboard and its integrated I/O shield.

The tray is not a universal ATX or SSI EEB mounting tray. ATX positions J and L are absent; their assembly coordinates are X318.65/Y301.95 and X161.17/Y229.56 mm. Seven alternate SSI EEB positions are also absent. EATX boards require a specific board drawing; the form-factor label alone does not establish hole compatibility. The audit compares the exported tray STEP against [ATX 2.2, Figures 2-3](https://analytika.sk/fileadmin/user_upload/developer_specs_atx2_2.PDF) and [SSI EEB 2011, Figure 2 and section 3.1](https://www.snia.org/sites/default/files/SSIF/2018-05-31/SSI%20EEB%202011%201.0.1.pdf). Adding these positions requires a tray revision; the present STEP retains the board-specific pattern.

The motherboard underside is Z16.00. The tray's underside is Z6.475 and its top Z8.475; ten pressed #6-32 standoffs, 9.525 mm long and flush with the underside, end at the board. PCB thickness is 1.57 mm. Each standoff is at least 6.86 mm from a tray edge, the PEM minimum. #6-32 x 1/4 in screws hold the board. The motherboard tray sits on four embossed floor bosses.

The PSU envelope is 175 x 150 x 86 mm, with its fan facing inward and a solid chassis side wall. A 180-degree rotation about its depth axis also rotates the rear aperture and mounting tabs. Four diameter 3.9 clearance holes lie at assembly (X,Z) coordinates (354,154), (354,16), (428,40) and (418,154) mm. The pattern matches the standard rear screw locations in [ATX Figure 9](https://scidyne.com/ftp/ref_info/atx_201.pdf); use the supplied #6-32 screws.

The cradle's inner return stops at Z16 alongside the intake. A 16 mm-deep intake clearance box is unobstructed in the nominal assembly; the nearest rear-fan frame is 17 mm from the intake face. Keep cables out of this space. Cooling performance with warm chassis air requires testing. Install the PSU before the adjacent side angle; remove that angle for PSU replacement.

The AIO reserves a 394 x 120 x 28 mm radiator and 38 mm fan depth. Verify radiator thread, screw length, penetration and hose routing against the actual cooler.

## Power

The cards are eight NVIDIA RTX PRO 6000 Blackwell Max-Q. Each draws 300 W by default. A published `nvidia-smi` printout from one card shows an adjustable range of 250 to 325 W, so 250 W is the lowest setting. The limit resets at every restart; set it from a startup service. Size the supplies for 300 W and treat 250 W as margin.

| | 250 W per card | 300 W per card |
|---|---|---|
| Eight cards | 2000 W | 2400 W |
| Host, switches, fans and pump (estimate) | 700 W | 700 W |
| Total | 2.7 kW | 3.1 kW |
| Current at 240 V, 91% efficient supplies | 12 A | 14 A |

One 20 A, 240 V circuit carries either load, within its 16 A continuous limit. A 120 V, 20 A circuit does not.

**One supply is not enough, even at 250 W.** The ASUS Pro WS 3000P could deliver 2.7 kW but does not have the connectors. **Two supplies fit inside the RM53-502.** Its main bay takes a supply up to 190 mm deep, and its second bay takes an SFX supply up to 130 mm deep. SilverStone shows both in use with a 360 mm radiator and an SSI-EEB board. One pair that fits:

| | Needed | ASUS Pro WS 3000P (175 mm deep) | SilverStone EX1200R-PL (130 mm deep) |
|---|---|---|---|
| Card power, 16-pin | 8 | 4, plus 2 through adapters | 1, plus 1 through an adapter |
| CPU 8-pin (EPS) | 2 motherboard, 4 backplane | 2 | 2 |
| Suggested load | | Motherboard and six cards: 2.1 to 2.4 kW | Backplane and two cards: at most 1.0 to 1.1 kW |

Each card comes with an adapter that needs two separate PCIe 8-pin cables. The second supply's load includes the 66 W that each of the eight slots may draw at 12 V.

**Ask the backplane supplier one question before buying the supplies:** can two of the four CPU 8-pin inputs power the board when all eight cards have their own 16-pin cable? If it needs all four, feed the backplane from a supply with four CPU 8-pin cables, such as the SilverStone HELA 3200Rz. That unit is 200 mm deep and needs the space of the second bay, so the other supply must then sit outside the case.

- Feed all backplane inputs from the same supply. The board may join them, and that would tie two supplies together.
- Make the supplies start together and share a ground.
- **Never feed a CPU 8-pin input from a PCIe 8-pin cable: the two have opposite polarity.**
- The 9U has one supply position, so its second supply must sit outside the chassis.

## Power cables and airflow

The Max-Q card's 16-pin socket stands on edge at the top corner of the nose, 98.5 mm above the card edge (scaled from NVIDIA's quick-start guide, about ±2 mm). The plug passes below the crossbar with about 18 mm to spare on the 9U and 21 mm on the module. The eight modeled GPU power routes are service envelopes, not a power-distribution plan. The airflow path suits blower cards of up to 300 W; cards with axial fans recirculate their exhaust.

## Cable routing and removal

Internal MCIO cables run from lower PCIe retimers through the two 195 x 65 mm forward deck openings to the backplane's long-edge connector bank. Power harnesses use the same service region with side restraints. Disconnect and park cables before lifting the cartridge.

The full chassis retains its lower external MCIO entry. The module has a top-open rear entry with a removable brush cap. Verify actual plugs, cable bend radii and brush selection.

The rear cover stays installed during cartridge extraction. On the 9U, remove the lid, crossbar, two front M4 cartridge screws and four rear-side M3 cartridge screws; disconnect and park every connected cable. The carrier rear ends at Y483.00 and the fixed rear frame starts at Y491.50, giving 8.50 mm nominal separation throughout a vertical lift. Integral body returns begin bending at Y488.50, 5.50 mm behind the carrier. Four metric blind rivets join the returns to the frame. Their factory heads face outward. The conservative formed-tail envelope starts at Y485.50, 2.50 mm behind the carrier. Manufacturing tolerances must preserve positive clearance.

The 9U lid has four M3 x 5 wall guide screws at Y118.2 and Y170, ahead of the cards, and two M3 x 3 rear retention screws. Its return strips are 0.8 mm inside the walls. Remove the rear screws, slide the lid 10 mm rearward and lift. Its rear tab outer face is Y495, 10 mm aft of the nominal body rear. The body returns extend to Y491.5 and the frame to Y493.5. Rear fasteners and the module cable cap extend farther; use the assembly STEP for the complete envelope. Short screw lengths control inward projection; do not substitute longer screws. Guide threads remain tapped in 1.5 mm sheet. Lower card screws, and the cards themselves, require removal of the lower external MCIO frame and brushes. The card window opens into that cable entry, which lets a card rise 8.5 mm out of its socket before it moves forward and up. Without that opening the bracket shelf traps a seated card.

Two screw-mounted handholds have 18 x 18 mm openings with R3 corners. Four top-access M3 x 6 screws enter tray press nuts. The handholds end 6.2 mm ahead of the GPU noses. They remain attached during service, but their load capacity is unqualified.

The module bolts directly to the lid sold with the RM53-502. Six diameter 4.5 mm floor holes at X40 and X400, Y80, Y242.5 and Y410 are the template for six M4 rivet nuts in that lid. M4 x 8 screws enter from inside the module before the cartridge goes in. Fit an even-thickness gasket around the perimeter so that tightening does not bow the floor. Remove the case's 5.25 inch cage and both side brackets, which block the two 195 x 65 mm cable passages.

The RM53-502 manual shows what lies under the lid once those three brackets are out. The six rivet nuts are at least 13 mm from the nearest case part sideways, and nothing stands below them for 57 mm. Four shelf tabs remain on the side walls, 11 to 12 mm below the lid top. They reach 6.6 mm under the outer edge of the passage at low X and 4.2 mm under the one at high X, which leaves 188 and 191 mm clear. Fit edge trim to those tabs as well as to the passages, and keep the cables off them.

## Where the interface dimensions come from

SilverStone publishes no CAD file or dimensioned drawing of the RM53-502. Its [manual](https://www.silverstonetek.com/downloads/Manual/case/Multi-RM53-502-Manual.pdf) (page 6) contains line drawings of the plan, front and side views. Each view was scaled from a dimension printed on it. The results then reproduce the published 440 x 220 x 485 mm size within 0.5 mm and the 15.875 / 12.7 mm rack-hole pattern within 0.02 mm. Readings are good to about ±0.3 mm. SilverStone can change the case without notice; the module floor is still used as the drilling template, so the lid holes follow the real parts.

| Interface | Value | Source |
|---|---|---|
| RM53-502 lid | 1.0 mm steel, flat | Manual, page 6 front view; product photos |
| Under the lid at the rivet nuts and passages | Clear except for the shelf tabs described above | Manual, page 6 plan and front views |
| Above the lid, behind the case | Nothing: 220 mm high with or without the rear fan cage | [Product sheet](https://www.silverstonetek.com/upload/sstedm/rm53-502/RM53-502ProductSheet-EN.pdf) |
| Rack ears of the case | Front face level with the door; slots 465.8 mm apart, against 465.1 on the module | Manual, pages 4 and 6 |
| Case height position | Centered in its 5U space; a gasket about 1.5 mm thick when compressed lines up the module's slots | Manual, page 6 front view |
| Rack opening | At least 450 mm; the module needs 448 | EIA-310, through IBM's rack specification |
| Card | 266.7 x 111.8 x 40 mm, 1.23 kg, blower cooler | NVIDIA data sheet; Puget Systems |
| Card power socket | On the nose, top corner | [NVIDIA quick-start guide](https://images.nvidia.com/aem-dam/en-zz/Solutions/design-visualization/quadro-product-literature/nvidia-rtx-pro-blackwell-online-qsg.pdf), page 11 |
| Card bracket and seating height | Toe, notch, flange and slot pitch | PCI Express CEM 4.0 |
| Backplane holes, thickness, slot-floor height | Photo estimates, about ±1 mm | **Measure the board before printing the adapters.** No metal part depends on them |

## Manufacturing and validation limits

The 9U steel models use inside bend radius equal to sheet thickness. Existing developed geometry assumes K-factor 0.40; regenerate production blanks for the chosen stock and tooling. Some rear lips require special tooling or forming oversize and trimming. PCIe apertures near side bends, the bend relief beside the lower bracket-head opening, the welded lower toe receiver and the motherboard floor bosses require fabricator review.

The manufacturing pass converts service-panel threads to self-clinching nuts only where the seating annulus and edge allowance fit. Remaining formed threads are listed in the package report or described above. Installation pressure, sheet hardness, coating, grounding and hardware torque require process qualification.

CAD checks cover nominal solid validity, changed-part intersections, preserved interface locations, individual and assembly STEP round trips, screw access and sampled service motions. Conservative swept prisms check the complete 300 mm vertical cartridge path against the retained rear closure, lid guides and their fasteners. Sampled checks include the remaining fixed parts. They do not establish load capacity, acceptable printed-part creep, thermal performance, cable bend radius, electrical safety or a flawless physical installation. No prototype is planned, so fit everything unpowered first.

## Fan-carrier interfaces

The 9U chassis has three complete fan plates: 6x120, 2x180 and 3x120. Each plate includes the lower AIO mounting pattern and uses ten side joints with M3 press nuts in diameter 4.22 installation holes. Side-hole axes lie at Y12 and Z60, 148, 205, 290 and 381.45 mm on both walls. Fit the nuts before installing the plate. All three plates use the same removable mesh cover. To exchange a plate, remove the mesh cover, detach the fans and radiator, and release the ten side screws.

The module's three front plates share their attachment pattern and mesh cover. Each configuration requires its matching fan plate and fan hardware. Shared STEP files preserve the formed-part handedness and store assembly placement separately.

The front cover consists of a frame and stock mesh joined by twelve 3.2 mm large-flange blind rivets. Their factory heads face inward, leaving 1.99 mm nominal clearance to the fan plate. The outside formed tails use a 6.5 mm diameter by 3 mm clearance envelope. Verify a sample riveted joint before production.

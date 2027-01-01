# P60 · a home-built 60 mm mecanum wheel for Compact 4195

**Prototype for a first print · reviewed 1 January 2027.** Start with the [42 × 32 mm fit coupon](parts/coupon.stl), two bushings and one pin. Check one complete wheel before printing the fleet. The Compact 4195 studio, its order lists and the drive simulation use these P60 solids.

![Turbine hubcap on the left wheel](hubcap.png)

**White turbine hubcap.** The retaining plate now carries nine swept vanes, nine rounded through-vents, a raised perimeter bead and a smooth recessed center. The [paired prints](pair.png) show the mirrored vanes on the front-left plate at left and the front-right plate at right. The hubcap and the stops print together. No extra hardware is needed. The crown stands 1.43 mm above the previous face. The design adds 0.60 g and about C$0.02 of resin per wheel. At uniform density the CAD centroid is within 0.001 mm of the rotation axis. Cure distortion and paint can change the actual balance.

The deep teal center in the [three-quarter render](assembled.png) is an optional paint finish. For a single white print, leave it bare. If painting, fill only the flat well inside the circular lip after post-cure. Keep the vents, three screw seats and back of the plate clear. Support the back where possible and keep supports off the pin stops and register.

[Left front or right rear STEP](P60-FL-RR.step) · [Right front or left rear STEP](P60-FR-RL.step) · [Supplier list with pack quantities](shopping.csv) · [Calculated totals](budget.json)

## What changed

A single printed rim carries both ends of all nine rollers. The posts have curved webs and 0.5 mm root blends. An 18 mm hex on the rear drive plate transmits torque. Three through screws engage steel nuts and hold the matching front plate. Its nine stops trap smooth steel pins against blind rear seats. The button heads sit 1.00 mm below the face. There are no threads cut into resin or bespoke metal parts.

The [AndyMark assembly guide, pages 5–6](https://files.andymark.com/SimpleBaseAssemblyGuide.pdf#page=5) illustrates two bushings in a molded roller and a separate bearing surface. Here the shaft itself provides that surface. A [2 × 30 mm shoulder screw with M1.6 threads](https://www.skdin.com/products/productid-0537FA00206) needs extra space for the head and threads beyond the shoulder. A conventional partially threaded machine screw also needs a guaranteed smooth length across both bearings. The common stop plate avoids nine extra fasteners and keeps threads away from the bronze. Removing it releases all nine pins, so service this wheel face up in a tray.

![The front plate, three screws, rim, rollers and rear carrier](retention.png)

## Buy for four, try one first

Estimated **C$23.27 consumed per wheel** at four-wheel pack rates, **C$217.66** to buy whole packs including two kilograms of materials. This assumes US$1 = C$1.40 and £1 = C$1.85 as planning rates. Recheck stock, shipping to Canada and exchange rates. Taxes, delivery, tools, test pieces, rejects, molds, motor, sensor electronics and labour are excluded. Allowances include 25% extra resin and silicone and 0.8 mL epoxy per wheel. Estimated 62.6 g mounted including the carrier and magnets, excluding adhesive. Mesh volumes and assumed densities drive this estimate.

| Item per wheel | Order reference and checks | C$ used |
| --- | --- | ---: |
| 18 plain bearings | [uxcell, seller toolhub68, listing 860258121458](https://www.ebay.com/itm/860258121458) · sintered bronze, 2 mm ID × 4 OD × 3 long. Two packs of 40. No maker tolerance or load certificate located. | 11.73 |
| 9 smooth pins | [Harfington p-1263796](https://www.harfington.com/en-gb/products/p-1263796) · 2 × 30 mm steel axles, pack of about 100. Grade and finish unspecified. | 1.83 |
| 3 screws | [Harfington a16042900ux1289](https://www.harfington.com/en-ca/products/p-1110475) · M2 × 25 button head, 10.9, pack of 25. Check actual head against Ø4.54 × 2.50 recess. | 1.70 |
| 3 nuts | [Harfington a18082200ux0392](https://www.harfington.com/en-ca/products/p-1034514) · M2, 4 mm across flats × 1.6 high, pack of 100. | 0.34 |
| 36.83 g cured print | [Elegoo ABS-like V3.0 Pro](https://ca.elegoo.com/products/elegoo-abs-like-resin-v-3-0-pro) · 1 kg, coupon-test the actual batch and orientation. | 1.29 |
| 12.54 g finished tread | [Smooth-Sil 960](https://www.smooth-on.com/products/smooth-sil-960/) · [Sculpture Supply Canada 800974](https://sculpturesupply.com/products/smooth-sil-960), 60A trial material. Grip, tear and wear need testing. | 0.77 |
| Adhesive | [LePage 067-1407-0](https://www.canadiantire.ca/en/pdp/lepage-5-minute-instant-epoxy-0671407p.html) · C$12 allowance per 14 mL. Check cured resin to metal adhesion and creep on scrap. | 0.69 |
| 32 encoder discs | [JC Magnetics JCN52-DSC1-1](https://www.jc-magnetics.com/Thin-Magnets/1mmx1mm-magnet-disc-N52) · 1 × 1 mm axially magnetized. Two packs of 100. | 4.93 |

Rounded line items differ slightly from the unrounded total. Using [MR52ZZ ball bearings](https://www.harfington.com/en-ca/products/p-1059845) at C$14.25 per ten would cost C$114 in packs for 72, against C$52.14 in bronze. MR52ZZ would also require different seats. Check sliding drag and wear on the bronze before buying a fleet. A mechanical fit sample without magnets saves C$4.93. The powered 4195 design depends on output feedback.

## Print and gauge

All geometry uses millimetres at 1:1 scale. Print solid parts. Tilt and support to drain each blind recess and keep support marks off seats, shaft flats, teeth, thrust faces, keyways and pilot lands. Wash out each pocket and post-cure in line with the resin supplier's directions. Follow the material safety sheets. Measure after curing. Support layout, exposure, shrinkage compensation and cure depend on the printer.

With the raised bosses facing you, put the three largest sockets along the bottom. Read each row from left to right. The small index hole is above the tightest bushing seat.

| Coupon row | Finished nominal geometry |
| --- | --- |
| Top | Ø2.09 / 2.13 / 2.17 pin gauges, Ø1.09 / 1.13 / 1.17 blind magnet pockets, nut pocket 4.18 across flats and button recess Ø4.54. The last two check fit only. |
| Middle | Ø3.94 / 3.98 / 4.02 / 4.06 seats, all 2.80 deep with Ø2.50 through bore. The core drawing uses Ø4.00. |
| Bottom | Double-flat socket diameter and width across flats in pairs, 5.44 × 3.74, 5.52 × 3.82, 5.60 × 3.90. The drive uses the middle pair. |

1. Check several rods for straightness, smooth ends and length near 30.00 mm. Reject rough, bent or binding pairs. The vendor nominal 2 mm pin and 2 mm bore give line contact in CAD. Require actual free rotation in both bearings together. Use a light locating fit in the resin that holds each bush without shrinking its bore. Reject cracking, whitening, loose seats or drag. Never drive a tight bush into a printed core.
2. Measure the actual [Lee’s 4195](https://leeselectronic.com/en/product/4195-tt-motor-3-6vdc-metal-gearbox-w-quadrature-encoder.html) shaft. The assumed Ø5.40 × 3.70 double-flat has 7.75 mm insertion and 0.10 mm end relief. Gauge the shaft, the Ø2.13 journals and the nut trap. Adjust local bore compensation from the coupon, then print and gauge one core. Global scaling changes the wheel pitch.
3. For each wheel print **one** [drive](parts/drive.stl), **one** [target](parts/target.stl) and **nine** [cores](parts/core.stl). Add one matched rim and plate from the table below. The target and drive are separate so that the magnet pockets can close against the carrier. Print two sets of each hand for the robot.

| Position | Rim | Face plate |
| --- | --- | --- |
| Front left, rear right | [FL-RR](parts/rim-FL-RR.stl) | [FL-RR](parts/face-FL-RR.stl) |
| Front right, rear left | [FR-RL](parts/rim-FR-RL.stl) | [FR-RL](parts/face-FR-RL.stl) |

## Cast and assemble

1. [Silicone STEP](parts/silicone.step) is the finished positive tread volume for the future mold. Each tread uses about 1.115 mL. The active length is 24 mm and the maximum diameter is 10.40 mm. The 25.70 mm long core has six rounded keys to resist slip. Mask the bearing seats and ends and fill every key. Test a small batch against the fully cleaned and cured print first. [Platinum silicone can suffer cure inhibition](https://www.smooth-on.com/products/inhibit-x/). Verify cure, attachment and concentricity on one roller. Install the bronze after casting.
2. Seat both bearings squarely on the core shoulders. Each projects 0.20 mm. Slide the completed roller radially between its two posts and insert a pin along its inclined axis from the open face. The pin ends should sit inside their stops. Repeat nine times. Check roller end float of 0.30 mm total and pin float of 0.36 mm total. Each journal retains at least 1.62 mm of pin at nominal maximum shift.
3. Fit the three M2 nuts into the rear carrier pockets. Retain their edges with a tiny amount of compatible adhesive if needed. Keep the threads clean. Dry-fit the hex, plate and screws before mounting anything to the motor.
4. For output feedback place the 32 discs in the target, alternating N and S toward the pickup around the full circle. Confirm polarity one at a time. Bond closed against the drive plate with a 0.10 mm bond line and a concentric fixture. The continuous 0.35 mm skin faces the sensor. [Small magnets present a severe ingestion hazard](https://www.magfine.ca/products/neodymium-disc-1mm). Keep them inaccessible to children and retire any cracked or loose target immediately.
5. Bond the carrier to the shaft only after a dry run with a centering fixture. Keep adhesive away from the gearbox. The carrier stays on the motor during routine wheel changes. Qualify this permanent joint for pull-off, reversing torque and runout on a sample. The flats transmit torque and the adhesive retains the carrier axially. A failed socket bond can release the wheel.
6. Keep the outer side up. Engage the rear hex, align all three screw holes and lower the matching plate axially so every stop enters its slot. Start the three screws by hand. Tighten progressively and evenly. Confirm the nuts stay seated, all heads are recessed and the plate sits flat. Do not use a steel-joint torque chart on printed resin. Mark screw heads for movement and inspect after the initial run and every service. Check all nine rollers for free motion and measure ≥1 mm tread separation through a full turn with each roller pushed to either end.
7. With power isolated, turn each wheel through a full revolution. Gauge the sensor gap including runout and shaft end play. Verify 64 clean, correctly ordered hub transitions per turn in both directions and test for missing counts under reversal. A missing count, rub, cracked web, rocking plate or dragging roller stops the trial. For service, support the assembly face up and withdraw pins into a tray after removing the plate. A small magnet can draw a magnetic steel pin out of its blind seat.

## Verification and limits

| Check | Evidence and boundaries |
| --- | --- |
| CAD transfer | Both STEP assemblies reloaded with 87 solids. Purchased parts are mating envelopes. Screw threads use major diameter and the sockets are illustrative. All eight [print meshes](mesh.json) have closed oriented edges and zero degenerate triangles. Volume differences to STEP are below 0.2%. |
| Assembly | 234 checks across both hands include twelve expected collisions for faulty assembly or deliberate stop engagement. [Radial roller feed, pin insertion and bearing fit](FL-RR-feed.csv) cover a representative station by ninefold symmetry and all eight neighbours. [Plate and register](FL-RR-face.csv) use six plate and four hub offsets. Each screw has a straight 4.10 mm diameter access path from its seated head through the front of the plate. Tool handles, hand clearance and resin distortion remain unmodelled. |
| Clearance | [FL-RR](FL-RR-tread.csv) and [FR-RL](FR-RL-tread.csv) measure all nine treads per hand, 1.36 mm centred minimum. Both end positions at one repeated station give 1.271 mm minimum. The conservative translation bound is 1.36 minus 0.15 = 1.21 mm unloaded. That leaves 0.21 mm combined manufacturing and alignment margin over the requested 1.00 mm. |
| Installed | [Four-corner sweep](spin.json) bounds the inboard rotating profiles against the chassis triangles and cable jackets. The rotating drive, pickup target, retained nuts and mating shaft are excluded from the fixed set. Minimum predicted distances are 0.64 mm at the pickup and 3.38 mm at a wire. The target surface to sensor case clearance is distinct from the magnetic distance to the die. |
| Hub feedback | [Magnetic calculation](pickup.csv) assumes ideal alternating axial discs at 8.375 mm radius, 1.4 T remanence, tangential and axial sensing. All sampled radii out to +/-0.35 mm produced ordered quadrature through 1.9 mm magnet-face to die spacing at symmetric latch thresholds of 0.2, 1.4 and 2.6 mT per axis. One 2.2 mm case lost counts and all 2.5 mm cases failed. [TI TMAG5110 B2 data](https://www.ti.com/lit/ds/symlink/tmag5110.pdf#page=6). Check the real die position, steel interference, polarity and output timing. |
| Working load | [1,449 cases](working-load.csv) cover 161 phases over one 40 degree sector, 3/6/9 MPa assumed effective tread moduli and 1/2/4 times the 4.59 N static share for a modelled 1.87 kg robot. Under 4x load, calculated peak pin bending is 47.49 MPa or less and projected bronze pressure is below 2.65 MPa. These are demands, with no claimed material ratings. The model uses unilateral tread columns, signed reactions and a simple beam. It omits friction, side impacts, wear and pin fit variation. |
| Post FEA | [Inner](p60-inner.csv), [alternate inner mesh](p60-inner-review.csv) and [outer](p60-outer.csv) post sectors use first-order 3D tetrahedra and a fixed cut face. E = 1.6 GPa and Poisson ratio = 0.38 are assumptions. Separate 20 N compression, +/-10 N transverse and 5 N outward reactions give at most 0.064 mm displacement and 11.67 MPa sampled peak von Mises stress. Across the last two target mesh sizes the volume-weighted 99th percentile changes by less than 3%, but local peaks change by up to 19.2%. The 0.265 inner mesh has unusually high element count. Peak convergence remains open. |

### Impact remains open

Even a level 200 mm landing distributes approximately 0.917 J per wheel if shared equally. The [tread-only work calculation](tread-work.csv) gives 0.007 to 0.155 J before the first local 75% compression limit or the rigid radius bound. Work includes recoverable elastic energy. This is an early warning about bottoming out. No whole-wheel impact survival rating follows from these static checks. Keep the prototype off drop duty. A separate compliant chassis stop or suspension would need its own travel and load testing.

### Rebuild from the repository

Run from TitanBot V2 with its CAD and solver environment. The archive contains shop outputs. The source modules live in compact4195. The render script uses Blender 5.3 and the mesh cache from print_pack.

```text
python -m compact4195.print_wheel
python -m compact4195.print_inspect
python -m compact4195.print_pack
python -m compact4195.print_fea
python -m compact4195.print_spin
python -m compact4195.print_service
blender --background --factory-startup --python-exit-code 1 --python compact4195/print_render.py
python -m compact4195.print_release
```

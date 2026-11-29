# Print guide

**Release label: PRINT-READY PROVISIONAL (v0.4.4; granted to v0.4.3 by the fifth independent
review, carried over under its conditions, focused re-review pending).** Every fit is
still an assumed value. Print the calibration coupons first (`calibration/`): their results set
the real clearances. Then the sector rig, then the full set (`STATUS.md`).

Nothing here has been printed or sliced. Settings are starting suggestions for PLA+ on a
0.4 mm nozzle.

Files:
- `output/release/stl/*.stl`: millimetres, already in print orientation, resting on Z = 0;
- `output/release/step/`;
- `output/release/manifest.json`: per-part dimensions, colour, settings, mass estimate,
  SHA-256;
- `output/release/plates.png`: batch layouts.

## Your printer and filament

You have an **ELEGOO Centauri Carbon 2 Combo** (CoreXY, 256 × 256 × 256 mm, multicolour
unit), **ELEGOO PLA+ white** (1 kg) and **ELEGOO Rapid PETG black** (1 kg).

- **Everything fits.** The largest part is the stand, 172 × 172 × 71 mm. The plates are laid
  out for a 195 mm bed, so on your 256 mm bed each fits with room for its brim.
- **Filament: one spool of PLA+ is enough.** The sculpture is about 443 g. The coupons, the
  sector rig (which re-uses production parts) and the spares take well under the rest of a
  1 kg spool.
- **Use the PLA+ for every part. Leave the PETG out of this build.**
  - Every clearance, the coupons and the support-free orientations are set for PLA+.
  - PETG shrinks, strings and bridges differently, so the fits would need their own coupon
    round.
  - PETG is also more flexible, which matters for the gears and the tower.
  - PLA and PETG do not bond, so the two cannot be mixed within one part.
- **Colour.** The design names five colour groups (below). They are only names: with white
  PLA+ alone, print everything white and the sculpture works the same. The renders and the
  reference picture use blue and purple bands, a charcoal stand and gray gears. To match
  them, buy blue and purple PLA+ (about 80 g each for the 12 band segments) and, if you like,
  charcoal (≈ 130 g) and gray (≈ 70 g). Every part is a single colour, so the multicolour
  unit is not needed. Load the spool for each plate, and turn the prime/purge tower off for
  single-colour plates.
- **Speed.** The printer can run very fast. For accuracy:
  - Print the precision parts at moderate speed: pinion, track ring, sleeve, rollers, pins,
    keys and coupons.
  - Outer walls at 40–60 mm/s (25–30 mm/s on the ring's and pinion's teeth), with lower
    accelerations for those plates.
  - The stand, hood, crankshaft and band segments can use the normal PLA profile.
- **Print the coupons with exactly the profile you will use for the parts:** same speeds,
  same temperatures, same line width. The fits are measured on the coupons, so a different
  profile makes the measurements meaningless.
- **Enclosure.** PLA in a closed printer can soften from trapped heat. Print PLA+ with the
  lid or door open, or as the printer's PLA profile recommends.
- **Bed.** Use the printer's stock PLA plate and settings. Let the ring and the stand cool on
  the bed before removing them.

## Parts

| Part | Qty (+spares) | Colour group | Layer | Walls | Infill | Brim | Orientation / notes |
|---|---|---|---|---|---|---|---|
| band_01 … band_12 | 1 each | blue 01–06, purple 07–12 | 0.20 | 3 | 15 % | yes | Stands on its numbered joint face; web and tenon are the first 3 mm. The two seat pads under the foot start 0.45 mm up (clear of the first layers' squash); the small V rib at the foot's far end prints sideways (45° underside). |
| track_ring | 1 | gray | 0.16 | 4 | 40 % | yes | Teeth up, plain front face on the bed. The twelve small V grooves are on the bed face: clean the first-layer squash from their mouths. **Variable layer height: 0.08 mm over the bearer lip's band** (see "Ring lip" below). Outer walls 25–30 mm/s. |
| stand | 1 | charcoal | 0.20 | 4 | 40 % recommended | no | As modelled. Infill is the sculpture's ballast: at 15 % a 1.6 N push at the top tips it; 40 % or more, or weight in the plinth, is better. |
| crank_cap (crank hood) | 1 | charcoal | 0.20 | 4 | 25 % | yes | Flat rear face on the bed, cavities open upwards. The hood key's slot runs across it as a 5.0 mm bridge. |
| roller | 2 (+1) | gray | 0.16 | 4 | 100 % | no | Flat face down; the groove's upper flank overhangs 46° (an 88° V). |
| pinion | 1 (+2) | gray | 0.16 | 4 | 100 % | yes | Collar on the bed, spigot up. Replaceable weak link. |
| crank_sleeve | 1 | gray | 0.16 | 4 | 100 % | no | Flat flange down, conical flange up. |
| crankshaft | 1 | gray | 0.20 | 4 | 100 % | yes | Lying on a hex flat. |
| knob | 1 | accent | 0.20 | 3 | 30 % | no | Open end down (the bore has a 45° roof). |
| tusk_key | 12 (+3) | accent | 0.16 | 4 | 100 % | no | Lying on its flat face. |
| key_hood (hood key) | 1 (+1) | accent | 0.16 | 4 | 100 % | no | On its side: the taper lies in the bed plane and the layers run along the key. |
| pin_shaft | 1 (+2) | accent | 0.16 | 4 | 100 % | no | Lying on its flat. |
| pin_roller | 2 (+2) | accent | 0.16 | 4 | 100 % | no | Lying on its flat. The fork's D holes key the flat (it faces along the ring). |

Mass estimate for the whole sculpture ≈ 443 g at these settings (solid volume × 1.24 g/cm³ ×
an assumed solidity per part, not from a slicer). **Print time is not estimated**: no slicer
was available, so take it from your slicer.

## Starting slicer settings

- Nozzle 0.4 mm, line width 0.42–0.45 mm. Layers 0.20 mm; 0.16 mm for gears, rollers,
  sleeve, keys and pins.
- Temperature and cooling: per your spool's recommendation (ELEGOO PLA+). Do not copy
  numbers from here.
- Outer walls first on the pinion, ring teeth, rollers and sleeve.
- Seams: "aligned/rear". On band segments put the seam on the web side.
- Elephant-foot compensation 0.1–0.2 mm. The precision faces that lie on the bed already
  carry a modelled chamfer or relief:
  - tenons, the crankshaft's hex flat, the hex bores;
  - the ring's slots and the mouths of its V grooves, the coupons.

  The first layer of each band segment is its joint face: keep it clean.
- Brim 5 mm where marked. Let parts cool on the bed before removal; the ring and the stand
  are large and flat and will warp if pulled hot.
- **No supports anywhere.** This is measured on the exported STLs (`VALIDATION_RESULTS.md`,
  "Printability"):
  - every layer rests on the one below within 1.5 mm;
  - no steep down-facing region droops over more than two layers;
  - no functional part has a wall under 0.6 mm.

  The stand's 45° faces (notch and catcher grooves, tower ramp and upper jaw, corbel, fork
  cheeks), the pinion's 45° heel cone and the bevels under the band's slat steps are
  designed for this.
- The stand and the hood keep a few **knife edges** where two cut volumes meet: a rotor
  keep-out against a roller pocket or the tower's cavities. They carry nothing and print as
  a feathered edge. Their area is listed in the results; trim any whisker with a knife.

## Batches

![plates](../output/release/plates.png)

11 plates (see `output/release/plates.json` for coordinates):

| Plate | Contents |
|---|---|
| 1 | accent small parts |
| 2 | knob |
| 3–4 | blue segments |
| 5 | stand |
| 6 | crank hood |
| 7 | gray small parts: pinions, rollers, sleeve |
| 8 | crankshaft |
| 9 | track ring |
| 10–11 | purple segments |

Print precision parts on their own plate, at the moderate speeds above. With white only,
combine plates as you like; the 256 mm bed holds more per plate.

## What to look at in the sliced preview (not done here)

- **Ring and pinion teeth:** every tooth has at least two perimeters at the tip (top lands in
  `VALIDATION_RESULTS.md`, "Minimum features": about 1.2 and 0.9 mm).
- **Ring lip** (the narrow raised ring behind the teeth, at the outer edge of the back face):
  at least two perimeters at its root. Its contact face lies on the 11° pitch cone, so in
  this print it spans only about one layer (its height band is listed in
  `VALIDATION_RESULTS.md`, "Minimum features", `ring_lip_contact_print_z_mm`, roughly
  9.5–9.8 mm above the bed). The pinion's bearer rests on the edge of that terrace, so the
  layer height sets the mesh depth to about half a layer. Give the band from 1 mm below to
  1 mm above it 0.08 mm layers (the slicer's variable layer height or a height-range
  modifier): the depth then sits within ±0.04 mm. Check the result on the rig ring (`RIG.md`).
- **Band segments:** the seam grooves are open (one wall of each is a 45° bevel); the web is
  solid; no support is generated under the slat steps.
- **Stand:**
  - the tower's V-mouth, the notch groove and the catcher groove are open, with no support
    material inside;
  - both roller forks have a clear pocket between their cheeks;
  - the four shallow rings under the plinth mark the bumper positions.
- **Crank hood:** lies on its flat rear face; its cavities open upwards; the key slot is a
  5 mm bridge across it, and the key's bearing band is the underside of that bridge: print it
  with bridge detection on, full cooling and slow bridge speed, and look at it before
  assembly (no hanging strands; trim any with a knife).
- **Rollers:** the V groove prints without support.
- No floating islands on the first layers of the stand's legs.

## Tolerances

STL export: 0.03 mm linear, 0.12 rad angular deflection. Fit clearances per side (assumed
until the coupons are measured):

| Fit | Clearance | Used for |
|---|---|---|
| rotating | 0.20 mm | crank bearings, roller bores |
| snug | 0.10 mm | tenons, roller pins (in their D holes), hood key across its slots |
| hex | 0.05 mm | pinion and sleeve on the hex shaft |
| press | 0.05 mm | knob, shaft cross pin |
| axial play | 0.15 mm | each crank end stop |

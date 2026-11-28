# Print guide

**Status: PRINT-READY PROVISIONAL.** Nothing here has been printed or sliced. Settings are
starting suggestions for PLA+ on a 0.4 mm nozzle; print the coupons and the sector rig first
(`calibration/`, `output/rig/`) and feed the results back before committing to the full set.

Files: `output/release/stl/*.stl` (millimetres, already in print orientation, resting on
Z = 0), `output/release/step/`, `output/release/manifest.json` (per-part dimensions, colour,
settings, mass estimate, SHA-256), `output/release/plates.png` (batch layouts).

## Before you start

- Confirm your printer's usable X, Y, Z. The largest footprint is the stand: 172 × 172 mm
  (plus brim). Everything is laid out for a 195 × 195 mm bed.
- One brand of PLA+ in four groups: **blue** (6 band segments), **purple** (6 segments),
  **charcoal** (stand, crank hood), **gray** (track ring, pinion, sleeve, crankshaft), plus a
  small **accent** colour (knob, tusk keys, pins). Any colours work; one colour works too.
- No AMS, no supports, no other filament, no purchased hardware.

## Parts

| Part | Qty (+spares) | Colour | Layer | Walls | Infill | Brim | Orientation / notes |
|---|---|---|---|---|---|---|---|
| band_01 … band_12 | 1 each | blue 01–06, purple 07–12 | 0.20 | 3 | 15 % | yes | Stands on its numbered joint face; web and tenon are the first 3 mm. Tallest 43 mm. |
| track_ring | 1 | gray | 0.16 | 4 | 40 % | yes | Teeth up, plain front face on the bed. Outer walls 25–30 mm/s. |
| stand | 1 | charcoal | 0.20 | 4 | 15–40 % | no | As modelled. More infill = more stabilising weight. |
| crank_cap (crank hood) | 1 | charcoal | 0.20 | 4 | 25 % | yes | Flat rear face on the bed, cavities open upwards. |
| pinion | 1 (+2) | gray | 0.16 | 4 | 100 % | yes | Collar on the bed, small end up. Replaceable weak link. |
| crank_sleeve | 1 | gray | 0.16 | 4 | 100 % | no | Flat flange down, conical flange up. |
| crankshaft | 1 | gray | 0.20 | 4 | 100 % | yes | Lying on a hex flat. |
| knob | 1 | accent | 0.20 | 3 | 30 % | no | Open end down (the bore has a 45° roof). |
| tusk_key | 12 (+3) | accent | 0.16 | 4 | 100 % | no | Lying on its flat face. |
| pin_cap | 1 (+1) | accent | 0.16 | 4 | 100 % | no | Lying on its flat. 53 mm long: let it cool flat. |
| pin_shaft | 1 (+2) | accent | 0.16 | 4 | 100 % | no | Lying on its flat. |

Mass estimate for the whole sculpture ≈ 343 g at these settings (solid volume × 1.24 g/cm³ ×
an assumed solidity per part — not from a slicer). Allow one 1 kg spool-equivalent in total
across colours, including coupons, rig and spares. **Print time is not estimated**: no slicer
was available; take it from your slicer.

## Starting slicer settings

- Nozzle 0.4 mm, line width 0.42–0.45 mm. Layers 0.20 mm; 0.16 mm for gears, sleeve, keys, pins.
- Temperature and cooling: per your spool's recommendation; do not copy numbers from here.
- Outer walls first on the pinion, ring teeth and sleeve; 25–30 mm/s outer wall on teeth.
- Seams: "aligned/rear". On band segments put the seam on the web side.
- Elephant-foot compensation 0.1–0.2 mm (or rely on the modelled bed chamfers on the
  coupons). The first layer of each band segment is its joint face: keep it clean.
- Brim 5 mm where marked; let parts cool on the bed before removal — the ring and the stand
  are large and flat and will warp if pulled hot.
- **No supports anywhere, and no part needs them.** This is measured on the exported STLs
  (`docs/VALIDATION_RESULTS.md`, "Printability"): the largest distance any layer reaches
  beyond the layer below it is under 1.5 mm on every production part. The stand's 45°
  faces (shoe grooves, tower ramp and upper jaw, corbel under the tower corner) and the
  45° bevels under the band's slat steps are designed for this.

## Batches

![plates](../output/release/plates.png)

11 plates on a 195 × 195 mm bed (see `output/release/plates.json` for coordinates): accent
small parts; knob; blue segments (two plates); stand; rear plug; track ring; gray gears and
sleeve; crankshaft; purple segments (two plates); crank hood. Print precision parts on
their own plate, slowly.

## What to look at in the sliced preview (not done here)

- Ring and pinion teeth: every tooth has at least two perimeters at the tip (top lands 1.26
  and 0.89 mm).
- Band segments: the seam grooves are open (one wall of each is a 45° bevel); the web is
  solid; no support is generated under the slat steps.
- Stand: the tower's V-mouth and the V grooves in the shoes are open, with no support
  material inside. The four shallow rings under the plinth mark the bumper positions.
- Crank hood: lies on its flat rear face; both cavities open upwards.
- No floating islands on the first layers of the stand's legs.

## Tolerances

STL export: 0.03 mm linear, 0.12 rad angular deflection. Fit clearances per side (assumed):
rotating 0.20, sliding (rim in shoes) 0.25, snug (tenons, hex, pins) 0.10, press 0.05 mm.
Change them in `src/ouroboros/config.py` (`Fits`) after the coupons and re-run
`ouroboros build`.

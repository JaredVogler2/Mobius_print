# Assembly manual

Tools: none required. Useful: small flat screwdriver (to seat and release tusk keys), a file
or 400-grit paper for first-layer flash, small pliers (to pull the cap pin), optionally dry
PTFE lubricant.
Fasteners: none purchased. 12 tusk keys, 1 shaft pin, 1 cap pin — all printed.

> **Pinch warning.** The pinion and the ring gear mesh behind the band, inside the tower
> under the hood. Keep fingers away from the back of the ring while cranking. Hand speed
> only. Not a toy.

![exploded, from the front](../output/renders/exploded.png)
![exploded, from behind](../output/renders/exploded_rear.png)

Every part in these views sits on its real assembly path: the rotor lifted out of the shoes,
the crank drawn down the ramp and back, the hood straight back, the cap pin straight up.
The same paths are collision-checked in `ouroboros validate`.

The tower, seen from the crank side:

![tower section](images/fig_tower_section.png)

## 0. Check the parts

Count against `BOM.csv`. Clean the first-layer flash from every tenon, key and pin. Each band
segment has its number (01–12) engraved on its flat joint face; the ring has the same numbers
beside its slots on the plain (front) face.

## 1. Rotor

1. Lay the track ring on the table, **teeth down**, numbers facing you.
2. Take segment 01. Push its tenon straight down into slot 01 until the shoulder sits on the
   ring. The joint face with the number points clockwise seen from above.
3. Turn the ring over just enough to see the tenon end; push a tusk key, thin end first,
   through the tenon window until it is finger tight. The key's flat side lies on the ring.
4. Repeat for 02 … 12 in order. Neighbouring segments should show an even hairline joint.
   If a segment will not sit, clean its tenon — do not force a key to make up for it.
5. Check: the band makes one half twist over the full loop and ends where it started.

## 2. Rotor into the stand

1. Hold the rotor by the ring, band towards you, leaning back like the shoes.
2. Bring it in from the **upper left** (the side away from the crank tower) and lower it
   in its own plane, down and to the right, until the V rim drops into the three shoe
   grooves. Coming straight down, the ring would meet the tower, which wraps round it.
3. Spin it by hand: it should turn freely a full turn with a faint, even rubbing sound.
   A tight spot once per turn means a high segment or flash in a groove.

## 3. Crank

1. Slide the journal sleeve on the hex shaft (flat flange towards the pinion end), then the
   pinion (small end first off the shaft end, collar towards the sleeve). Line up the pin
   holes and push the shaft pin through the collar.
2. The back of the tower is an open V: a ramp below, an overhanging jaw above. From
   **behind** the stand, bring the crank assembly in level and rest the round journal on the
   upper (narrow) ramp, the pinion over the lower (wide) ramp.
3. Slide it **forward and up the ramp** (about 12 mm, at 45°) until the journal stops in the
   corner of the V and the pinion meshes with the ring. Wiggle the crank a little so the
   teeth find each other. Do not come in from above: a bevel pinion only meshes along the
   ring's axis, which is the direction of the ramp.
4. Slide the **hood** in level from behind, over the journal and the pinion, until it closes
   flush with the tower.
5. Drop the cap pin through the hole in the top of the hood until it stops; about 2 mm
   stays proud so it can be pulled again.
6. Press the knob on the handle post.

## 4. First rotation checks

- Five turns of the crank = one turn of the band. Turn slowly both ways.
- No clicking, no tooth skipping, no rub against the tower or legs.
- Reverse direction: the band should follow within about one degree of crank.
- If anything binds, stop and look; do not push through it.

## Service

- **Replace the pinion** (the intended first-to-fail part): pull the cap pin, slide the hood
  out to the rear, draw the crank assembly down the ramp and out to the rear, push out the
  shaft pin. The rotor stays where it is.
- **Replace a segment:** lift the rotor out, push its key out from the thick end, pull the
  segment forward. No other segment needs to move.
- Lubrication is optional: a trace of dry PTFE on the V rim and the journal. Do not use
  oils or greases that attack PLA.
- Do not turn the sculpture upside down — the rotor lifts out of its shoes.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Stiff, even drag | rim tight in the shoes | sand the rim's V flanks lightly; reprint with `Fits.sliding` +0.05 |
| Tight once per turn | one segment sits high, flash in a groove | reseat the segment; clean the groove |
| Clicks at the gear | flash on teeth, pinion too deep | clean teeth; check the sleeve flange sits against the tower |
| Crank shaft rattles in the tower | hood sits loose between the jaws | reduce `stand.HOOD_FIT` by 0.05 and reprint the hood |
| Hood will not slide in | first-layer flash on the hood's rear face or the ramp | deburr; never force it against the pinion |
| Lost motion at the crank ≫ 1° | hex shaft loose in pinion or sleeve | use the next tighter hex clearance from the coupon |
| Segment wobbles | tusk key not seated or too loose | press the key further; print a key with `key_w1` +0.2 |
| Rotor lifts when cranking hard | crank force above normal | turn slower; check for a tight spot |

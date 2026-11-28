# Assembly manual

**Tools:**
- none required;
- useful: a small flat screwdriver (to seat and release tusk keys), a file or 400-grit paper
  for first-layer flash, small pliers (to pull the cap pin), three small blocks at least 6 mm
  thick (step 2), and optionally dry PTFE lubricant.

**Fasteners:** none purchased. All printed: 12 tusk keys, 1 shaft cross pin, 2 roller pins,
1 cap pin. Four self-adhesive bumper pads under the plinth are recommended (the four shallow
rings mark where).

> **Pinch warning.** The pinion and the ring gear mesh behind the band, inside the tower
> under the hood. Keep fingers away from the back of the ring while cranking. Hand speed
> only. Not a toy.

![exploded, from the front](../output/renders/exploded.png)
![exploded, from behind](../output/renders/exploded_rear.png)

Every part in these views sits on its real assembly path:
- rollers inwards out of their forks, pins backwards;
- the rotor lifted out in its own plane;
- the crank drawn down the ramp and back;
- the hood straight back, the cap pin straight up.

The same paths are collision-checked in `ouroboros validate`.

The tower, seen from the crank side:

![tower section](images/fig_tower_section.png)

## 0. Check and clean the parts

Count against `BOM.csv`: 37 parts. Then clean, with a file or fine paper:
- the first-layer edge (elephant's foot) of every tenon, key and pin;
- the crankshaft's hex flat that lay on the bed;
- the hex bores of the pinion and sleeve;
- the ring's slots on its front face.

These are precision faces; a 0.2 mm lip of flash is enough to make a fit bind. Each band
segment has its number (01–12) engraved on its flat joint face. The ring has the same numbers
beside its slots on the plain (front) face.

## 1. Rollers

1. Push each V roller into its fork from the rotor side, groove towards the ring.
2. Push a roller pin in from behind, through the rear cheek and the roller, until it stops on
   the floor of the blind hole in the front cheek.
3. Spin each roller with a finger. It should turn freely, with a little side play.

## 2. Rotor

1. Lay the track ring **teeth down on three blocks at least 6 mm thick**, placed under the
   toothed band between the slots, numbers facing you. The tenons stand out 5.4 mm behind
   the ring and the teeth only 4.4 mm, so on a flat table the tenons would hit the table
   before the shoulders seat.
2. Take segment 01. Push its tenon straight down into slot 01 until the foot sits flat on
   the ring. The joint face with the number points clockwise seen from above.
3. Push a tusk key, **thin end first**, through the tenon window under the ring until it is
   finger tight. The key's flat side lies on the ring.
4. Repeat for 02 … 12 in order. Neighbouring segments should show an even 0.4 mm joint. If a
   segment will not sit, clean its tenon; do not force a key to make up for it.
5. Check: the band makes one half twist over the full loop and ends where it started.

## 3. Rotor onto the rollers

1. Hold the rotor by the ring, band towards you, leaning back like the stand.
2. Bring it in from the **upper left**, the side away from the crank tower. Lower it in its
   own plane, down and to the right, until the V rim drops into both rollers. Coming
   straight down, the ring would meet the tower's notch, which wraps round the rim.
3. Spin it by hand. It turns freely on the rollers. Without the crank, its tower side leans
   back onto the notch, and that is expected.

## 4. Crank

1. Slide the journal sleeve onto the hex shaft, flat flange towards the pinion end. Then
   slide on the pinion, small end towards the shaft end, collar towards the sleeve.
2. Line up the holes and press the cross pin through the spigot. It is a light press fit:
   squeeze it in with pliers, or tap it. It ends just inside the surface.
3. The back of the tower is an open V: a ramp below, an overhanging jaw above. From
   **behind** the stand, bring the crank in level, and rest the spigot and the round journal
   on the ramp.
4. Slide it **forward and up the ramp** (about 12 mm, at 45°) until the journal stops in the
   corner of the V and the pinion meshes with the ring. Wiggle the crank a little so the
   teeth find each other.
   - As it goes home, the smooth cone behind the pinion's teeth (the bearer) meets the lip on
     the back of the ring and lifts the rotor off the notch. You can see the rotor rise a
     fraction of a millimetre.
   - Do not come in from above: a bevel pinion only meshes along the ring's axis, which is
     the direction of the ramp.
5. Slide the **hood** in level from behind, over the journal and the pinion, until it closes
   flush with the tower.
6. Drop the cap pin through the hole in the top of the hood and push it down until it stops.
   About 4 mm stays proud so it can be pulled again.
7. Press the knob on the handle post.

## 5. First rotation checks

- Five turns of the crank = one turn of the band. Turn slowly both ways.
- **The rotor rides on the pinion, not on the notch.** Look at the rim where it passes
  through the notch on the tower. Once the hood has settled, the gap is uneven: about
  0.7 mm or more at the front flank, and as little as 0.15–0.2 mm at the rear flank. The rim
  must not touch either flank. If it does, see Troubleshooting. This margin is one of the
  open items for v0.4.1 (`FINAL_REPORT.md`).
- No clicking, no tooth skipping, no rub against the tower, forks or legs.
- Reverse direction: the band follows within about one degree of crank.
- If anything binds, stop and look; do not push through it.
- After the first week, press every tusk key home again; PLA relaxes a little at first.

## Service

- **Replace the pinion** (the intended first-to-fail part):
  1. Pull the cap pin.
  2. Slide the hood out to the rear.
  3. Draw the crank down the ramp and out to the rear; the rotor settles back onto the notch.
  4. Push out the cross pin.
- **Replace a segment:**
  1. Pull the cap pin and slide the hood out to the rear.
  2. Draw the crank down the ramp and out to the rear. The rotor cannot come out while the
     pinion is in mesh.
  3. Lift the rotor out in its own plane, up and to the left.
  4. Lay it teeth down on the blocks.
  5. Push the segment's key out by its **thin end**, which stands about 2 mm out of the
     tenon on one side.
  6. Pull the segment forward. No other segment needs to move.
- **Lubrication** is optional: a trace of dry PTFE on the roller pins and the crank journals.
  Do not use oils or greases that attack PLA.
- Do not turn the sculpture upside down: the rotor lifts out of its rollers.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Stiff, even drag | roller tight on its pin, or flash in a groove | clean the pin and bore; use the next looser hole from the coupon |
| Tight once per turn | one segment sits high, or flash on the rim | reseat the segment; clean the rim's V |
| Rim touches the notch while cranking | hood or crank sits lower than modelled; rotor not on the bearer | check the pinion is fully home up the ramp; clean the bearer cone and the ring lip |
| Clicks at the gear | flash on the teeth, or on the bearer | clean the teeth, the bearer cone and the lip |
| Crank shaft rattles in the tower | hood loose between the jaws | reduce `stand.HOOD_FIT` by 0.05 and reprint the hood |
| Hood will not slide in | first-layer flash on the hood's rear face or the ramp | deburr; never force it against the pinion |
| Lost motion at the crank ≫ 1° | hex shaft loose in pinion or sleeve | use the next tighter hex clearance from the coupon |
| Uneven seams, a segment wobbles | tusk key not seated, or too loose | press the key further; print a key with `key_w1` +0.2 |
| Rotor lifts when cranking hard | crank force well above normal | turn slower; look for a tight spot |

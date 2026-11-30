# Assembly manual

**Tools:**
- none required;
- useful: a small flat screwdriver (to seat and release tusk keys), a file or 400-grit paper
  for first-layer flash, a straightened paper clip (to pull the hood key by the hole in its
  head), three small blocks at least 6 mm thick (step 2), and optionally dry PTFE lubricant.

**Fasteners:** none purchased. All printed: 12 tusk keys, 1 shaft cross pin, 2 roller pins,
1 hood key. Four self-adhesive bumper pads under the plinth are recommended (the four shallow
rings mark where).

> **Pinch warning.** The pinion and the ring gear mesh behind the band, inside the tower
> under the hood. Keep fingers away from the back of the ring while cranking. Hand speed
> only. Not a toy.

![exploded, from the front](../output/renders/exploded.png)
![exploded, from behind](../output/renders/exploded_rear.png)

Every part in these views sits on its real assembly path:
- rollers inwards out of their forks, pins forwards (they come out to the front);
- the rotor lifted out in its own plane;
- the crank drawn down the ramp and back;
- the hood straight back, the hood key straight up.

The same paths are collision-checked in `ouroboros validate`.

The tower, seen from the crank side:

![tower section](images/fig_tower_section.png)

## 0. Check and clean the parts

Count against `BOM.csv`: 37 parts. Then clean, with a file or fine paper:
- the first-layer edge (elephant's foot) of every tenon, key and pin;
- the crankshaft's hex flat that lay on the bed;
- the hex bores of the pinion and sleeve (they are close fits);
- the ring's slots and the twelve small V grooves on its front face (the face that lay on the
  bed);
- under each band segment's foot: the V rib at its far end and the two small seat pads at its
  joint end, either side of the tenon;
- the hood's front faces at both ends (where it sits against the tower's jaws), the hood key
  and its slot.

These are precision faces; a 0.2 mm lip of flash is enough to make a fit bind. Each band
segment has its number (01–12) engraved on its flat joint face. The ring has the same numbers
beside its slots on the plain (front) face.

## 1. Rollers

1. Push each V roller into its fork from the rotor side, groove towards the ring.
2. Push a roller pin in **from the front**, through the front cheek and the roller, until it
   rests on the floor of the blind hole in the rear cheek. The holes are D-shaped: turn the pin
   so its flat lies against the flat of the hole (the flat faces along the ring, so the roller's
   load never bears on it). The stand leans back, so the pin's own weight keeps it there.
3. Spin each roller with a finger. It should turn freely, with a little side play.

## 2. Rotor

1. Lay the track ring **teeth down on three blocks at least 6 mm thick**, placed under the
   toothed band between the slots, numbers facing you. The tenons stand out 5.4 mm behind
   the ring and the teeth only 4.4 mm, so on a flat table the tenons would hit the table
   before the shoulders seat.
2. Take segment 01. Push its tenon straight down into slot 01. The small V rib under the far
   end of its foot drops into its V groove in the ring; the two small pads at the foot's joint
   end rest on the ring face, either side of the slot. The rest of the foot stays a hair
   (0.3 mm) off the ring. The joint face with the number points clockwise seen from above.
3. Push a tusk key, **thin end first**, through the tenon window under the ring until it is
   finger tight. Its pull acts between the pads and the rib, so both are pressed down: the rib
   fixes the segment along the ring and against turning, pads and rib fix its tilt. The key's
   flat side lies on the ring.
4. Repeat for 02 … 12 in order. Neighbouring segments should show an even 1.0 mm joint, as wide
   as the seams between the slats. If a segment will not sit, clean its tenon, its rib, its pads
   and the groove's mouth; do not force a key to make up for it.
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
   slide on the pinion, small end towards the shaft end, collar towards the sleeve. Both are
   close fits on the hex (that keeps the pinion square): firm hand pressure, no rattle. If
   either rattles, use the next tighter hex size from the coupon.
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
5. Slide the **hood** in level from behind, over the journal and the pinion, until it meets
   both jaws of the tower.
6. Drop the **hood key** into the slot in the top of the hood, its sloping face towards the
   front (towards the band), and push it down hard: **about 3 kg**. Press a kitchen scale first
   to feel 3 kg. Press with the end of a screwdriver handle if your thumb hurts; do not hammer
   it. It is a wedge: its sloping face presses on the hood just above the ramp and its flat back
   on the tower behind, so it drives the hood forward into the tower's V and holds it there.
   The hood then sits on two pads, the spigot cheek and the outer 2 mm of the journal wall; it
   does not touch the jaws anywhere else. The key's tail goes into a narrow channel in the
   tower, so the tower, not the hood, holds the key upright. Its head's underside should end
   a few millimetres above the hood's roof, about 3–10 mm (lower with low friction, which gives
   more clamp; higher with high; print scatter widens it), with the pull hole above the roof.
   Do not lubricate the key.
7. Press the knob on the handle post.

## 5. First rotation checks

- Five turns of the crank = one turn of the band. Turn slowly both ways.
- **The rotor rides on the pinion, not on the notch.** Look at the rim where it passes
  through the notch on the tower. The notch is deliberately uneven: about 0.75 mm at its front
  flank and 1.4 mm at its rear flank as drawn. The model keeps at least 0.3 mm on either side in
  every crank position, with every clearance 0.05 mm larger than drawn (`VALIDATION_RESULTS.md`).
  The rim must not touch either flank. If it does, see Troubleshooting.
- **The rim never touches the bottom catcher** (the V groove on the post under the rotor):
  about 0.6 mm with the rollers sitting back in their fits.
- **The hood is solid:** push the knob sideways, up and down, and towards the rear and up
  (about 0.5 kg; cranking needs about 0.04 kg). The crank may move a little in its bearings,
  but the hood must not move. If it does, push the hood key further down (about 3 kg). Do not
  lean on the knob: in its weakest direction (rearwards, up and along the crank) the clamp is
  modelled to hold about 0.7 kg, and less if the key was pushed home with less than 3 kg.
- No clicking, no tooth skipping, no rub against the tower, forks or legs.
- Reverse direction: the crank turns about 1.2° before the band follows (the backlash).
- If anything binds, stop and look; do not push through it.
- After the first week, press every tusk key and the hood key home again; PLA relaxes a little
  at first.

## Service

- **Replace the pinion** (the intended first-to-fail part):
  1. Pull the hood key: hook a paper clip through the hole under its head and pull straight
     up, about 2.5–2.9 kg (or lever it up under the head with a screwdriver).
  2. Slide the hood out to the rear.
  3. Draw the crank down the ramp and out to the rear; the rotor settles back onto the notch.
  4. Push out the cross pin.
- **Replace a segment:**
  1. Pull the hood key and slide the hood out to the rear.
  2. Draw the crank down the ramp and out to the rear. The rotor cannot come out while the
     pinion is in mesh.
  3. Lift the rotor out in its own plane, up and to the left.
  4. Lay it teeth down on the blocks.
  5. Push the segment's key out by its **thin end**, which stands about 2 mm out of the
     tenon on one side.
  6. Pull the segment forward. No other segment needs to move.
- **Replace a roller:** lift the rotor out (above), then tip the stand forward, more than 45°,
  until the roller pin slides out of the front cheek (it is smooth and ends just inside the
  cheek, so pliers cannot grip it); catch it. Take the roller out towards the ring.
- **Lubrication** is optional: a trace of dry PTFE on the roller pins and the crank journals.
  Do not use oils or greases that attack PLA.
- Do not turn the sculpture upside down: the rotor lifts out of its rollers. Do not tip it
  forward beyond 45° either: the roller pins are held by their own weight and slide out.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Stiff, even drag | roller tight on its pin, or flash in a groove | clean the pin and bore; use the next looser hole from the coupon |
| Tight once per turn | one segment sits high, or flash on the rim | reseat the segment; clean the rim's V |
| Rim touches the notch while cranking | hood or crank sits lower than modelled; rotor not on the bearer | check the pinion is fully home up the ramp; clean the bearer cone and the ring lip; check the hood is pushed fully home |
| Clicks at the gear | flash on the teeth, or on the bearer | clean the teeth, the bearer cone and the lip |
| Crank shaft rattles in the tower, hood moves | hood key not pushed home | push the key down with about 3 kg; if its head ends below 3 mm above the roof, print a key with `crank.key_fit` +0.1 (it stops about 1.2 mm higher) |
| Hood will not slide in | first-layer flash on the hood's rear face or the ramp | deburr; never force it against the pinion |
| Lost motion at the crank ≫ 1.2° | hex shaft loose in pinion or sleeve | use the next tighter hex clearance from the coupon |
| Uneven seams, a segment wobbles | rib or pads not down (flash on the groove's mouth or a pad), or tusk key not seated | clean the groove's mouth, the rib and the pads; press the key further; print a key with `key_w1` +0.2 |
| Rotor lifts when cranking hard | crank force well above normal | turn slower; look for a tight spot |

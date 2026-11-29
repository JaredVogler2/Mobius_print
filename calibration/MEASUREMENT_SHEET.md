# Calibration coupons — what to print and what to measure

**Prototype parts, not part of the sculpture.** Print these first, as modelled (they are
already oriented), with **exactly** the same printer profile you will use for the real parts
(on your Centauri Carbon 2: the same PLA+ profile, speeds and line width; see
`docs/PRINT_GUIDE.md`). Numbers engraved
on the ladders are the clearance per side in hundredths of a millimetre (15 = 0.15 mm).

| File | What it is | How to test | Feeds |
|---|---|---|---|
| `coupon_hole_ladder` + `coupon_gauge_pin` | Ø10 + 2c vertical bores, c = 0.10 … 0.45 | find the smallest bore the pin **turns in freely**, and the smallest it enters | `Fits.rotating` (crank journal) |
| `coupon_hole_ladder_horizontal` | same bores printed with a horizontal axis, c = 0.10 … 0.40 | same test — the tower's journal seat and the hood's cavity have a horizontal axis | `Fits.rotating` |
| `coupon_tenon_ladder` + `coupon_tenon_stub` + one `tusk_key` | production tenon slots, c = 0.05 … 0.20, in ring-thick plate | tightest slot the stub enters by hand; push the key through the window: does it lock? | `Fits.snug`, `Strut.key_w0/w1` |
| `coupon_hex_ladder` + `coupon_hex_stub` | hex bores 6 mm A/F + 2c | tightest bore the stub enters by hand | `Fits.hex` (pinion, sleeve: their play tilts the pinion, so take the tightest), `Fits.press` (knob) |
| `coupon_fork` + one `roller` + one `pin_roller` | one production roller fork (cheeks, thrust bosses, blind D-shaped pin hole) on a flat foot | push the pin through the fork and roller, its flat against the hole's flat: does it hold snug, and does the roller turn freely with a little side play? | `Fits.snug` (pin in the cheeks), `Fits.rotating` (roller bore) |
| `coupon_rim` + the fork coupon | 30° of the real V rim | roll the rim through the roller's groove by hand: smooth, tight, or ticking? | rim and groove profile |

Record the answers in `measurements.yaml` and send it back; I then set the clearances,
regenerate, and tell you which files changed.

The gear mesh, the bearer, the crank bearings (tower V-mouth + hood), the crank's end stops
and the hood's seat under its key are tested on the sector rig (`output/rig/`). It
contains the real ring teeth and lip, the real pinion, a real roller, the real tower with its
notch and the real hood, all at the real centre geometry.

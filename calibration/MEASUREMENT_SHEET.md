# Calibration coupons — what to print and what to measure

**Prototype parts, not part of the sculpture.** Print these first, as modelled (they are
already oriented), with the same settings you will use for the real parts. Numbers engraved
on the ladders are the clearance per side in hundredths of a millimetre (15 = 0.15 mm).

| File | What it is | How to test | Feeds |
|---|---|---|---|
| `coupon_hole_ladder` + `coupon_gauge_pin` | Ø10 + 2c vertical bores, c = 0.10 … 0.45 | find the smallest bore the pin **turns in freely**, and the smallest it enters | `Fits.rotating` (crank journal) |
| `coupon_hole_ladder_horizontal` | same bores printed with a horizontal axis, c = 0.10 … 0.40 | same test — the tower's journal seat and the hood's cavity have a horizontal axis | `Fits.rotating` |
| `coupon_tenon_ladder` + `coupon_tenon_stub` + one `tusk_key` | production tenon slots, c = 0.05 … 0.20, in ring-thick plate | tightest slot the stub enters by hand; push the key through the window: does it lock? | `Fits.snug`, `Strut.key_w0/w1` |
| `coupon_hex_ladder` + `coupon_hex_stub` | hex bores 6 mm A/F + 2c | tightest bore the stub enters by hand | `Fits.snug` (pinion, sleeve), `Fits.press` (knob) |
| `coupon_rim` + `coupon_shoe` | 30° of the real V rim and one real shoe | slide the rim through the shoe groove | `Fits.sliding` |

Record the answers in `measurements.yaml` and send it back; I then set the clearances,
regenerate, and tell you which files changed.

The gear mesh, the crank bearing (tower V-mouth + hood) and the hood's fit between the tower
jaws are tested on the sector rig (`output/rig/`), which contains the real ring teeth, the
real pinion, the real tower and the real hood at the real centre geometry.

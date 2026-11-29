"""Fixed parts (world frame): plinth, two A-frame roller forks, the bottom
catcher post, the crank tower, the crank hood (rear bearing half + pinion
guard), the hood key, and the two V rollers with their pins.

How the rotor is held (exact constraint, nothing slides in service):
  * two V rollers at +/-40 deg from the bottom take the rim: each fixes the
    rim radially and axially at its contact (four constraints);
  * the fifth constraint is the pinion's bearer cone, on which the ring's
    bearer lip rests (gravity tips the rotor back onto it);
  * a V notch in the tower at the mesh and a V groove on the bottom post
    stand off the rim with running clearance: safety stops only (rotor
    tipped forward, crank removed, a knock)."""
from __future__ import annotations

import math
from functools import lru_cache

import cadquery as cq
import numpy as np

from . import drive as D
from . import frames as F
from . import track as T
from .config import CFG, Config

V = cq.Vector


def to_world(shape: cq.Shape, cfg: Config = CFG) -> cq.Shape:
    return shape.moved(F.to_location(F.rotor_to_world(cfg)))


def _box(x0, x1, y0, y1, z0, z1) -> cq.Workplane:
    return (cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0)
            .translate((0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1))))


def _xcyl(x0, x1, y, z, r) -> cq.Shape:
    return cq.Solid.makeCylinder(r, x1 - x0, V(x0, y, z), V(1, 0, 0))


def ring_outer_radius(cfg: Config = CFG) -> float:
    """Largest radius of the ring body outside the rim (the bearer lip)."""
    return max(cfg.track.r_out, T.lip_outer_radius(cfg))


@lru_cache(maxsize=None)
def rotor_keepout(cfg: Config = CFG, margin: float = 1.6) -> cq.Shape:
    """Solid of revolution (rotor frame) enclosing everything that turns
    with the band, grown by ``margin``.  Tower, legs and plinth are cut by
    it; the catcher and the notch (the only stand surfaces meant to run
    close to the ring) are added afterwards with their own clearance."""
    b, s = cfg.band, cfg.strut
    z_back = cfg.ring_land_z - s.tenon_out - margin
    r_core = ring_outer_radius(cfg) + margin
    core = (cq.Workplane("XZ")
            .polyline([(0.0, z_back), (r_core, z_back), (r_core, 0.0), (0.0, 0.0)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())
    torus = cq.Solid.makeTorus(b.r, b.tip_radius + margin)
    return core.fuse(torus)


@lru_cache(maxsize=None)
def rim_keepout(cfg: Config = CFG, margin: float = 1.2) -> cq.Shape:
    """The V rim grown by ``margin`` (everything except the catcher and the
    notch stays clear of it)."""
    t = cfg.track
    hw, h = 0.5 * t.rim_w + margin, t.rim_h + margin
    return (cq.Workplane("XZ")
            .polyline([(t.r_out - 1.0, cfg.rim_z - hw), (t.r_out + h, cfg.rim_z - hw),
                       (t.r_out + h, cfg.rim_z + hw), (t.r_out - 1.0, cfg.rim_z + hw)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())


# ---------------------------------------------------------------- rollers
def roller_polar(k: int, cfg: Config = CFG) -> float:
    """Polar angle (rotor frame) of roller k; angles are given from the bottom."""
    return F.bottom_angle() + math.radians(cfg.roller.angles_deg[k])


def roller_radius_rt(cfg: Config = CFG) -> float:
    """Distance of a roller axis from the rotor axis."""
    ro = cfg.roller
    return cfg.track.r_out + ro.flange_clear + ro.r_wheel


def roller_pose(k: int, cfg: Config = CFG) -> np.ndarray:
    """Roller k: part-local -> world (local Z = roller axis = rotor axis
    direction, local origin on the axis in the rim plane)."""
    th = roller_polar(k, cfg)
    c = roller_radius_rt(cfg) * F.e_r(th) + cfg.rim_z * F.E_Z
    return F.rotor_to_world(cfg) @ F.frame(c, F.e_r(th), F.e_t(th))


def roller_profile(cfg: Config = CFG) -> list[tuple[float, float]]:
    """(rho, z) outline of a V roller about its own axis.  The groove is the
    rim's V mapped through rho = r_c - r, so the two run together on the
    whole flank; the rim's flattened tip clears the groove bottom."""
    ro, t = cfg.roller, cfg.track
    rc = roller_radius_rt(cfg)
    hw, h = 0.5 * t.rim_w, t.rim_h
    rb = 0.5 * ro.pin_d + cfg.fits.rotating
    zm = hw - (rc - ro.r_wheel - t.r_out) * hw / h           # groove mouth half width
    rho_apex = rc - (t.r_out + h)
    w, ch = 0.5 * ro.width, cfg.fits.elephant_foot
    return [(rb + ch, -w), (ro.r_wheel - ch, -w), (ro.r_wheel, -w + ch), (ro.r_wheel, -zm),
            (rho_apex, 0.0), (ro.r_wheel, zm), (ro.r_wheel, w - 0.3), (ro.r_wheel - 0.3, w),
            (rb + 0.3, w), (rb, w - 0.3), (rb, -w + ch)]


@lru_cache(maxsize=None)
def roller(cfg: Config = CFG) -> cq.Shape:
    """V roller (local frame: axis Z, rim plane z = 0).  Prints flat."""
    return (cq.Workplane("XZ").polyline(roller_profile(cfg)).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val())


def roller_pin_len(cfg: Config = CFG) -> float:
    """From the floor of the blind hole in the rear cheek, through the inner
    span, to 0.2 mm inside the front cheek's face."""
    ro = cfg.roller
    return ro.width + 2 * (ro.side_play + ro.boss_h) + ro.cheek_t + (ro.cheek_t - PIN_FLOOR - 0.2)


def roller_pin_pose(k: int, cfg: Config = CFG, shift: float = 0.0) -> np.ndarray:
    """Pin k (part frame: axis X from its lower end).  It enters from the
    front through the front cheek and rests on the floor of a blind hole in
    the rear cheek: the rotor axis leans back, so the pin's own weight
    keeps it home (no head, no press fit to wear out).  ``shift`` moves it
    radially outwards in its holes (``tolerance.roller_seat``)."""
    ro = cfg.roller
    z_floor = -(0.5 * ro.width + ro.side_play + ro.boss_h + ro.cheek_t) + PIN_FLOOR
    return roller_pose(k, cfg) @ F.frame([shift, 0, z_floor], [0, 0, 1], [1, 0, 0])


def _fork(k: int, cfg: Config) -> tuple[cq.Shape, cq.Shape, list]:
    """(block, pocket, bosses) of the fork for roller k, in the rotor frame."""
    ro = cfg.roller
    th = roller_polar(k, cfg)
    rc = roller_radius_rt(cfg)
    m = F.frame(rc * F.e_r(th) + cfg.rim_z * F.E_Z, F.e_r(th), F.e_t(th))
    zi = 0.5 * ro.width + ro.side_play + ro.boss_h            # cheek inner faces
    zo = zi + ro.cheek_t
    block = (cq.Workplane("XY").box(ro.r_wheel + 11.0, 14.0, 2 * zo)
             .translate((0.5 * (ro.r_wheel + 11.0) - 5.5, 0, 0)).edges("|Z").fillet(2.0).val())
    pocket = cq.Solid.makeCylinder(ro.r_wheel + 0.6, 2 * zi, V(0, 0, -zi), V(0, 0, 1))
    pocket = pocket.fuse(cq.Workplane("XY").box(ro.r_wheel + 0.6, 2 * (ro.r_wheel + 0.6), 2 * zi)
                         .translate((-0.5 * (ro.r_wheel + 0.6), 0, 0)).val())
    bosses = []
    for sgn in (-1, 1):
        z0 = sgn * zi
        ring = (cq.Workplane("XY").circle(ro.boss_r).circle(0.5 * ro.pin_d + 0.2)
                .extrude(ro.boss_h).val())
        ring = ring.translate(V(0, 0, z0 if sgn < 0 else z0 - ro.boss_h))
        bosses.append(ring.moved(F.to_location(m)))
    return block.moved(F.to_location(m)), pocket.moved(F.to_location(m)), bosses


PIN_FLOOR = 0.8           # rear cheek left under the blind roller-pin hole (the pin's stop)


PIN_FLAT = 0.25          # print flat of a printed pin (drive.pin)


def _roller_pin_hole(k: int, cfg: Config) -> cq.Shape:
    """Snug D hole: through the front cheek, blind in the rear cheek with a
    ``PIN_FLOOR`` floor.  Its flat keys the pin's print flat so that it faces
    along the ring (``-e_t``): the roller's load is radial, so it bears on
    the pin's round part only and the flat never sets the ring's height."""
    ro = cfg.roller
    th = roller_polar(k, cfg)
    rc = roller_radius_rt(cfg)
    zi = 0.5 * ro.width + ro.side_play + ro.boss_h
    z0, z1 = -(zi + ro.cheek_t - PIN_FLOOR), zi + ro.cheek_t + 1.0
    c = rc * F.e_r(th) + cfg.rim_z * F.E_Z
    rh = 0.5 * ro.pin_d + cfg.fits.snug
    hole = cq.Solid.makeCylinder(rh, z1 - z0, V(*(c + z0 * F.E_Z)), V(0, 0, 1))
    d_flat = 0.5 * ro.pin_d - PIN_FLAT + cfg.fits.snug          # flat of the hole, off the axis
    slab = (cq.Workplane("XY").box(4.0 * rh, 2.0 * rh, z1 - z0 + 2.0)
            .translate((0.0, -(d_flat + rh), 0.5 * (z0 + z1))).val())     # local: X = e_r, Y = e_t
    m = F.frame(c, F.e_r(th), F.e_t(th))
    return hole.cut(slab.moved(F.to_location(m)))


# ---------------------------------------------------- catcher and notch
def shoe_polar(cfg: Config = CFG) -> float:
    return F.bottom_angle() + math.radians(cfg.track.catcher_deg)


def shoe_center_world(cfg: Config = CFG) -> np.ndarray:
    t = cfg.track
    rho = t.r_out + t.rim_h + 0.5 * t.shoe_wall
    p = rho * F.e_r(shoe_polar(cfg)) + cfg.rim_z * F.E_Z
    return F.apply(F.rotor_to_world(cfg), p)


def _groove_block(polar: float, clear: float, arc_deg: float, cfg: Config,
                  grow: float = 0.0, clear_out: float | None = None) -> cq.Shape:
    """Envelope of a V-groove block at ``polar`` (rotor frame): its inner
    face ``clear`` off the ring's outer cylinder, its outer face a wall
    beyond the groove bottom (``clear_out``, default ``clear``), optionally
    grown by ``grow`` on every side (to select its surfaces for checks)."""
    t = cfg.track
    clear_out = clear if clear_out is None else clear_out
    hz = 0.5 * t.rim_w + 2.4
    r0, r1 = t.r_out + clear - grow, t.r_out + t.rim_h + t.shoe_wall + clear_out + grow
    z_rear = max(cfg.rim_z - hz, cfg.ring_land_z + 0.5) - grow   # clear of the bearer lip
    block = (cq.Workplane("XZ")
             .polyline([(r0, z_rear), (r1, z_rear), (r1, cfg.rim_z + hz + grow),
                        (r0, cfg.rim_z + hz + grow)])
             .close().revolve(arc_deg + 2.0 * math.degrees(grow / r0), (0, 0, 0), (0, 1, 0)).val())
    c = block.Center()
    a_now = math.degrees(math.atan2(c.y, c.x))
    return block.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(polar) - a_now)


def _groove_shoe(polar: float, clears: tuple, arc_deg: float, cfg: Config) -> cq.Shape:
    """V-groove block at ``polar`` (rotor frame) standing ``clears`` =
    (inner face, rear flank, front flank) off the rim, trimmed behind so it
    stays clear of the bearer lip."""
    inner, rear, front = clears
    prof = T.rim_offset_profile(cfg, rear, front, rho_lo=cfg.track.r_out - 1.0)
    groove = (cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0)).val())
    return _groove_block(polar, inner, arc_deg, cfg, clear_out=max(rear, front)).cut(groove)


def notch_clears(cfg: Config = CFG) -> tuple:
    """(inner face, rear flank, front flank) clearances of the tower notch."""
    t = cfg.track
    return (t.notch_clear, t.notch_clear_rear, t.notch_clear)


def catcher_clears(cfg: Config = CFG) -> tuple:
    t = cfg.track
    return (t.catcher_clear,) * 3


def notch_block(cfg: Config = CFG, grow: float = 0.0) -> cq.Shape:
    t = cfg.track
    return _groove_block(0.0, t.notch_clear, 2.0 * t.shoe_arc_deg, cfg, grow,
                         clear_out=max(notch_clears(cfg)[1:]))


def guard_region(cfg: Config = CFG) -> cq.Shape:
    """World region holding the catcher and the notch (grown 0.6 mm): the
    stand surfaces that are MEANT to stand close to the rim.  Clearance
    checks treat the stand inside it separately (``stand@guards``)."""
    t = cfg.track
    return to_world(_groove_block(shoe_polar(cfg), t.catcher_clear, t.shoe_arc_deg, cfg, 0.6)
                    .fuse(notch_block(cfg, 0.6)), cfg)


@lru_cache(maxsize=None)
def catcher(cfg: Config = CFG) -> cq.Shape:
    """Safety V groove on the bottom post (rotor frame): never touches the
    rim in service; catches the ring if it is knocked off a roller."""
    return _groove_shoe(shoe_polar(cfg), catcher_clears(cfg), cfg.track.shoe_arc_deg, cfg)


@lru_cache(maxsize=None)
def notch(cfg: Config = CFG) -> cq.Shape:
    """V notch round the rim at the mesh (rotor frame), the part of the
    tower closest to the ring: running clearance on both flanks.  It stops
    the ring from tipping forward off the bearer and holds it close to its
    seat while the crank is out."""
    return _groove_shoe(0.0, notch_clears(cfg), 2.0 * cfg.track.shoe_arc_deg, cfg)


def _leg(foot, top, foot_size, top_size) -> cq.Shape:
    """Ruled loft between two horizontal rectangles (world frame)."""
    def rect(c, size):
        hx, hy = 0.5 * size[0], 0.5 * size[1]
        pts = [V(c[0] - hx, c[1] - hy, c[2]), V(c[0] + hx, c[1] - hy, c[2]),
               V(c[0] + hx, c[1] + hy, c[2]), V(c[0] - hx, c[1] + hy, c[2])]
        return cq.Wire.makePolygon(pts + [pts[0]])
    return cq.Solid.makeLoft([rect(foot, foot_size), rect(top, top_size)], ruled=True)


def ramp_normal(cfg: Config = CFG) -> np.ndarray:
    """World unit normal of the tower ramp the hood rests on (rear and up;
    the ramp holds the load direction ``load_dir``)."""
    m = F.frame([0.0, 0.0, 0.0], [1, 0, 0], load_dir(cfg))
    return m[:3, 2]


def load_dir(cfg: Config = CFG) -> np.ndarray:
    """World direction in which the crank assembly is WITHDRAWN from mesh:
    along the rotor axis, away from the ring (rear and down).  A bevel pair
    can only be engaged along the ring gear's axis."""
    return -F.rotor_to_world(cfg)[:3, 2]


# Assembly paths (checked on the meshes by ``fastcheck.assembly_paths``)
ROTOR_PATH_DEG = 30.0        # rotor lift direction, off the in-plane vertical
CRANK_SLOT_TRAVEL = 12.0     # travel down the tower ramp that takes the bevel teeth out of mesh


def rotor_path_dir(cfg: Config = CFG) -> np.ndarray:
    """World direction in which the assembled rotor is LIFTED off the
    rollers: in its own plane, upwards and ``ROTOR_PATH_DEG`` away from the
    crank tower (the tower's notch wraps round the rim on the +x side)."""
    a = math.radians(ROTOR_PATH_DEG)
    RW = F.rotor_to_world(cfg)
    return -math.sin(a) * RW[:3, 0] + math.cos(a) * RW[:3, 1]


def crank_explode_offset(cfg: Config = CFG) -> np.ndarray:
    """Where the crank assembly sits once withdrawn: down the ramp, then
    straight back (the real approach path, used for exploded views)."""
    return CRANK_SLOT_TRAVEL * load_dir(cfg) + np.array([0.0, 48.0, 0.0])


def tower_box(cfg: Config = CFG) -> dict:
    """World extents of the crank tower (stand part + hood)."""
    c, f = cfg.crank, cfg.fits
    st = D.stations(cfg)
    ax = F.crank_axis_world(cfg)
    rj = 0.5 * c.journal_d + f.rotating
    rs = c.spigot_r + f.rotating
    rp = D.pinion_max_radius(cfg) + 1.6
    z_top = ax[2] + rp + 3.0                      # 3 mm roof over the pinion
    return dict(x0=st["cheek0"], x1=st["tower1"], xc=st["cheek1"], xt=st["tower0"],
                y0=ax[1] - rp - 3.0, y1=ax[1] + rp + TOWER_REAR, yc=ax[1], zc=ax[2],
                z_top=z_top, rj=rj, rs=rs, rp=rp)


TOWER_REAR = 5.1          # tower (and hood) behind the pinion tray: room for the hood key
HOOD_FIT = 0.15           # hood to the tower's steps along the crank axis, per face
HOOD_PAD = 0.02           # hood to both jaws at its two seat pads (a CAD offset: they touch)
HOOD_RELIEF = 0.5         # hood to the jaws everywhere else: it never bears there

# The hood key.  A wedge driven down through the hood and into the stand
# behind it: its rear face bears on the stand below the ramp, its tapered
# front face on a band of the hood just above it, so driving it pushes the
# hood forward into the tower's 90 deg V.  The hood then sits on two seat
# pads -- the spigot cheek, and the outer end of the journal wall, beyond
# the key -- with the key's preload shared between them (the cheek pad
# takes a fifth of it).  Self-locking (1:12), it takes up every clearance,
# so neither the crank load nor the hood's weight can move the hood.
KEY_SLACK = 0.6           # clearance round the key wherever it does not bear
KEY_BELOW = 8.5           # the key's tip sits this far below the ramp under its rear face
KEY_TRAVEL = 5.0          # the stand's slot runs on below the tip (room to drive it home)
KEY_BAND = 4.0            # height of the hood's bearing band above the hood's bottom face
KEY_TAPER_LEN = 18.0      # the key's front face tapers over its lower 18 mm
KEY_PROUD = 4.0           # key head above the roof (a 2 mm hole through it to pull it)
KEY_WALL = 1.0            # stand between the key's slot and the pinion tray (the key sits as
                          # close to the cheek as it can: the cheek pad's share grows)
HOOD_PAD_W = 2.0          # the hood's outer seat pad: the last 2 mm of the journal wall (as far
                          # beyond the key as it goes, for the same reason)


def key_geom(cfg: Config = CFG) -> dict:
    """Where the hood key sits (world): x of its centre plane, y of its rear
    face, z of its tip, its thickness law and the hood's bearing band."""
    c, f = cfg.crank, cfg.fits
    tb = tower_box(cfg)
    ax = F.crank_axis_world(cfg)
    rj, r2 = tb["rj"], math.sqrt(2.0)
    # the hood's front face (relieved off the upper jaw) leaves the roof at y_front
    y_front = ax[1] + (tb["z_top"] - ax[2]) - rj * r2 + HOOD_RELIEF * r2
    y_r = y_front + 1.2 + KEY_SLACK + c.key_t
    x = tb["xt"] + KEY_WALL + 0.5 * c.key_w + f.snug  # KEY_WALL of stand to the pinion tray

    def z_ramp(y, gap=0.0):                           # journal-wall ramp (or the hood's
        return ax[2] + ax[1] - y - (rj - gap) * r2    # bottom face, ``gap`` above it)
    z0 = z_ramp(y_r) - KEY_BELOW
    t_tip = c.key_t - c.key_taper * KEY_TAPER_LEN

    def t(z):                                         # key thickness at world height z
        return min(c.key_t, t_tip + c.key_taper * max(z - z0, 0.0))
    yf = y_r - t(z_ramp(y_r - c.key_t, HOOD_RELIEF))
    band0 = z_ramp(yf, HOOD_RELIEF)                   # the hood's bottom face at the key
    return dict(x=x, y_r=y_r, z0=z0, t_tip=t_tip, t=t, band=(band0, band0 + KEY_BAND),
                length=tb["z_top"] + KEY_PROUD - z0, z_ramp_rear=z_ramp(y_r),
                x_pad=tb["x1"] - HOOD_PAD_W)


@lru_cache(maxsize=None)
def hood_key(cfg: Config = CFG) -> cq.Shape:
    """The hood key (wedge).  Local frame = world axes, origin at the middle
    of its tip's rear edge: X across, rear face y = 0, front face tapering
    from ``t_tip`` at the tip to ``key_t``, Z up.  Prints on its side."""
    c = cfg.crank
    kg = key_geom(cfg)
    L = kg["length"]
    prof = [(0.0, 0.0), (0.0, L), (-c.key_t, L), (-c.key_t, KEY_TAPER_LEN), (-kg["t_tip"], 0.0)]
    body = (cq.Workplane("YZ").polyline(prof).close().extrude(c.key_w)
            .translate((-0.5 * c.key_w, 0.0, 0.0)).edges("|X").chamfer(0.3))
    hole = (cq.Workplane("YZ").center(-0.5 * c.key_t, L - 0.5 * KEY_PROUD).circle(1.0)
            .extrude(c.key_w + 2.0).translate((-0.5 * c.key_w - 1.0, 0.0, 0.0)))
    return body.cut(hole).val()


def _key_slot_stand(cfg: Config) -> cq.Shape:
    """The key's slot in the stand, under the ramp: its rear wall carries the
    key; the front stands ``KEY_SLACK`` off."""
    c, f = cfg.crank, cfg.fits
    kg = key_geom(cfg)
    y0, y1 = kg["y_r"] - c.key_t - KEY_SLACK, kg["y_r"] + VSEAT_OFFSET
    z0, z1 = kg["z0"] - KEY_TRAVEL, kg["z_ramp_rear"] + c.key_t + 2.0
    return _box(kg["x"] - 0.5 * c.key_w - f.snug, kg["x"] + 0.5 * c.key_w + f.snug,
                y0, y1, z0, z1).val()


VSEAT_OFFSET = 0.02       # CAD offset of a bearing contact (no boolean contact)


def _key_slot_hood(cfg: Config) -> cq.Shape:
    """The key's slot through the hood: up to the top of the bearing band
    its front wall follows the key's taper (the band bears); above it the
    slot stands ``KEY_SLACK`` off the key all round."""
    c, f = cfg.crank, cfg.fits
    kg = key_geom(cfg)
    tb = tower_box(cfg)
    xa, xb = kg["x"] - 0.5 * c.key_w - f.snug, kg["x"] + 0.5 * c.key_w + f.snug
    yr = kg["y_r"] + KEY_SLACK
    zb, zt = kg["z0"] - KEY_TRAVEL, kg["band"][1]

    def yw(z):
        return kg["y_r"] - kg["t"](z) - VSEAT_OFFSET
    lower = (cq.Workplane("YZ").polyline([(yw(zb), zb), (yr, zb), (yr, zt), (yw(zt), zt)]).close()
             .extrude(xb - xa).translate((xa, 0.0, 0.0)).val())
    upper = _box(xa, xb, kg["y_r"] - c.key_t - KEY_SLACK, yr, zt, tb["z_top"] + 5.0).val()
    return lower.fuse(upper)


def _hood_sections(cfg: Config):
    """(x_from, x_to, seat radius, gap to the jaws) of the hood: seat pads at
    the spigot cheek and at the outer end of the journal wall (beyond the
    key), relieved in between."""
    tb, kg = tower_box(cfg), key_geom(cfg)
    return [(tb["x0"], tb["xc"], tb["rs"], HOOD_PAD), (tb["xc"], tb["xt"], tb["rp"], HOOD_RELIEF),
            (tb["xt"], kg["x_pad"], tb["rj"], HOOD_RELIEF), (kg["x_pad"], tb["x1"], tb["rj"], HOOD_PAD)]


def _sn_box(xa, xb, s0, s1, n0, n1, cfg: Config) -> cq.Shape:
    """Box in the crank frame: x in [xa, xb]; s (along ``load_dir``, rear and
    down) in [s0, s1]; n (rear and up, normal to the ramp) in [n0, n1]."""
    ax = F.crank_axis_world(cfg)
    m = F.frame([0.0, ax[1], ax[2]], [1, 0, 0], load_dir(cfg))
    return (cq.Workplane("XY").box(xb - xa, s1 - s0, n1 - n0)
            .translate((0.5 * (xa + xb), 0.5 * (s0 + s1), 0.5 * (n0 + n1)))
            .val().moved(F.to_location(m)))


def _tower_block(cfg: Config) -> cq.Shape:
    tb, lay = tower_box(cfg), cfg.layout
    return (_box(tb["x0"], tb["x1"], tb["y0"], tb["y1"], lay.plinth_h - 1.0, tb["z_top"])
            .edges("|Z").fillet(2.0).val())


def _sections(cfg: Config):
    """(x_from, x_to, seat radius): spigot cheek, pinion tray, journal wall."""
    tb = tower_box(cfg)
    return [(tb["x0"], tb["xc"], tb["rs"]), (tb["xc"], tb["xt"], tb["rp"]),
            (tb["xt"], tb["x1"], tb["rj"])]


CHEEK_RELIEF = 0.3        # the cheek face stands back this far outside the pinion's end face, so
CHEEK_RELIEF_R = 9.6      # the toe corners of the tilted pinion's teeth (r ~12) clear it; the end
                          # face (r < 9.13) still stops against the face inside this radius


def _seat_cuts(cfg: Config) -> list:
    """Cavities on the crank axis: spigot bore, pinion tray (with the cheek
    face's relief outside the pinion's end face), journal bore."""
    tb = tower_box(cfg)
    relief = (_xcyl(tb["xc"] - CHEEK_RELIEF, tb["xc"] + 0.01, tb["yc"], tb["zc"], tb["rp"])
              .cut(_xcyl(tb["xc"] - CHEEK_RELIEF - 1.0, tb["xc"] + 1.0, tb["yc"], tb["zc"],
                         CHEEK_RELIEF_R)))
    return [_xcyl(tb["x0"] - 1, tb["xc"], tb["yc"], tb["zc"], tb["rs"]),
            _xcyl(tb["xc"], tb["xt"], tb["yc"], tb["zc"], tb["rp"]),
            relief,
            _xcyl(tb["xt"] - 1, tb["x1"] + 1, tb["yc"], tb["zc"], tb["rj"])]


def _tower_stand(cfg: Config) -> cq.Shape:
    """Stand part of the crank tower.

    Seen along the crank axis the tower is split by a 90 deg V-mouth that
    opens straight to the rear, its corner on the crank axis:
      * lower jaw  n <= -r : a 45 deg ramp (the crank slides up it into mesh),
      * upper jaw  s <= -r : a 45 deg overhang that grows out of the front
        wall (printable without support),
      * the seat: the quarter round between them.
    Three sections along the axis: the cheek (spigot bearing, it also stops
    the pinion end face), the pinion tray, the journal wall.  Everything
    behind the mouth belongs to the removable hood."""
    L = 150.0
    keep = []
    for xa, xb, r in _sections(cfg):
        keep += [_sn_box(xa, xb, -L, -r, -L, L, cfg),            # upper jaw / front wall
                 _sn_box(xa, xb, -L, L, -L, -r, cfg),            # lower jaw (ramp)
                 _sn_box(xa, xb, -r, 0.0, -r, 0.0, cfg)]         # seat corner
    body = _tower_block(cfg).intersect(keep[0].fuse(*keep[1:]))
    return body.cut(*_seat_cuts(cfg))


def _corbel(cfg: Config) -> cq.Shape:
    """45 deg corbel under the tower corner that stands out beyond the
    plinth rim (otherwise a flat unsupported overhang)."""
    tb, lay = tower_box(cfg), cfg.layout
    rp = 0.5 * lay.plinth_d
    z_block = lay.plinth_h - 1.0
    reach = max(math.hypot(x, y - lay.plinth_y) for x in (tb["x0"], tb["x1"])
                for y in (tb["y0"], tb["y1"])) - rp
    if reach <= 0:
        return None
    z0 = z_block - reach - 0.4
    cone = (cq.Workplane("XZ")
            .polyline([(rp - 3.0, z0 - 3.0), (rp + reach + 2.0, z0 + reach + 2.0),
                       (rp - 3.0, z0 + reach + 2.0)]).close()
            .revolve(360, (0, 0, 0), (0, 1, 0)).val().translate(V(0, lay.plinth_y, 0)))
    foot = (_box(tb["x0"], tb["x1"], tb["y0"], tb["y1"], max(z0 - 4.0, 0.0), z_block + 0.5)
            .edges("|Z").fillet(2.0).val())
    return foot.intersect(cone)                 # never below the desk (z >= 0)


def _fork_legs(k: int, cfg: Config) -> list:
    """A-frame of fork k: two splayed legs from the plinth to the fork."""
    lay, ro = cfg.layout, cfg.roller
    th = roller_polar(k, cfg)
    rc = roller_radius_rt(cfg)
    p = F.apply(F.rotor_to_world(cfg), (rc + 0.5 * ro.r_wheel) * F.e_r(th) + cfg.rim_z * F.E_Z)
    zf = lay.plinth_h - 1.0
    top = (p[0], p[1], p[2])
    return [_leg((p[0] + dx, p[1] + 4.0, zf), top, (lay.leg_w + 2.0, lay.leg_w + 4.0),
                 (lay.leg_w, 9.0)) for dx in (-13.0, 13.0)]


@lru_cache(maxsize=None)
def stand(cfg: Config = CFG) -> cq.Shape:
    lay, t = cfg.layout, cfg.track
    plinth = (cq.Workplane("XY").circle(0.5 * lay.plinth_d).extrude(lay.plinth_h)
              .translate((0, lay.plinth_y, 0))
              .faces(">Z").edges().chamfer(1.8).faces("<Z").edges().chamfer(0.8).val())
    parts = []
    # bottom post with the safety catcher
    p = shoe_center_world(cfg)
    parts.append(_leg((p[0], p[1] + 2.0, lay.plinth_h - 1.0), (p[0], p[1], p[2] - 1.0),
                      (22.0, 12.0), (13.0, 8.0)))
    forks, pockets, bosses = [], [], []
    for k in range(len(cfg.roller.angles_deg)):
        blk, pk, bs = _fork(k, cfg)
        forks.append(to_world(blk, cfg))
        pockets.append(to_world(pk, cfg))
        bosses += [to_world(b, cfg) for b in bs]
        parts += _fork_legs(k, cfg)
    parts += forks
    parts.append(_tower_stand(cfg))
    corbel = _corbel(cfg)
    if corbel is not None:
        parts.append(corbel)
    body = plinth.fuse(*parts).clean()
    body = body.cut(_key_slot_stand(cfg))
    body = body.cut(to_world(rotor_keepout(cfg), cfg))
    body = body.cut(to_world(rim_keepout(cfg), cfg))
    tower = _tower_block(cfg)
    body = body.fuse(to_world(catcher(cfg), cfg),
                     to_world(notch(cfg), cfg).intersect(tower)).clean()
    body = body.cut(*pockets).fuse(*bosses)
    body = body.cut(*[to_world(_roller_pin_hole(k, cfg), cfg)
                      for k in range(len(cfg.roller.angles_deg))])
    body = body.cut(*_seat_cuts(cfg))                          # the notch must not close a seat
    for a in (45, 135, 225, 315):                # bumper locator rings (0.4 mm deep)
        r = 0.5 * lay.plinth_d - 16.0
        ring = (cq.Workplane("XY").circle(6.9).circle(6.1).extrude(0.4)
                .translate((r * math.cos(math.radians(a)),
                            lay.plinth_y + r * math.sin(math.radians(a)), 0)).val())
        body = body.cut(ring)
    solids = sorted(body.clean().Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1 and sum(q.Volume() for q in solids[1:]) > 0.01 * solids[0].Volume():
        raise ValueError("stand is split by the rotor keep-out")
    return solids[0]


@lru_cache(maxsize=None)
def crank_cap(cfg: Config = CFG) -> cq.Shape:
    """Crank hood: the wedge that fills the tower's V-mouth from behind.

    It is the rear half of the spigot and journal bearings and the guard
    over the pinion; it carries the crank's load (the bearer and tooth
    forces push the pinion away from the ring, i.e. into the hood).  It
    slides in level from the rear into the 90 deg V and the hood key drives
    it home: it sits on two seat pads (``_hood_sections``) and is relieved
    elsewhere, so its seat is defined, and the key's preload holds it there.
    Its cavities are level slots, open to the front, so it passes over the
    seated crank."""
    tb = tower_box(cfg)
    L = 150.0
    secs = _sections(cfg)
    hsecs = _hood_sections(cfg)
    regions = []
    for i, (xa, xb, r, c) in enumerate(hsecs):
        # a section wider than its neighbour stops HOOD_FIT short of the step
        # (the neighbour's ramp is higher); a narrower one runs on into it (fuse)
        xa_, xb_ = xa, xb
        if i > 0:
            xa_ = xa + HOOD_FIT if r > hsecs[i - 1][2] else xa - HOOD_FIT - 0.01
        if i < len(hsecs) - 1:
            xb_ = xb - HOOD_FIT if r > hsecs[i + 1][2] else xb + HOOD_FIT + 0.01
        regions += [_sn_box(xa_, xb_, c, L, -r + c, L, cfg),          # behind the axis
                    _sn_box(xa_, xb_, -r + c, c, c, L, cfg)]          # above the seat
    body = _tower_block(cfg).intersect(regions[0].fuse(*regions[1:]))
    y_front = tb["y0"] - 5.0
    cuts = _seat_cuts(cfg)
    for xa, xb, r in secs:
        cuts.append(_box(xa - (1 if xa == tb["x0"] else 0), xb + (1 if xb == tb["x1"] else 0),
                         y_front, tb["yc"], tb["zc"] - r, tb["zc"] + r).val())
    cuts.append(_key_slot_hood(cfg))
    body = body.cut(*cuts)
    # blunt the 45 deg wedge tips that run forward past the crank axis (they
    # would end in knife edges); the tangent lines on the bearings stay
    y_tip = tb["yc"] - 0.8
    for xa, xb, r in secs:
        z_hi = tb["z_top"] + 1 if r < tb["rp"] else tb["zc"] - r + 0.01
        body = body.cut(_box(xa - 0.2, xb + 0.2, y_front, y_tip, 0.0, z_hi).val())
    body = body.cut(to_world(rotor_keepout(cfg), cfg))
    body = body.cut(to_world(rim_keepout(cfg), cfg))
    body = body.cut(to_world(notch_block(cfg, HOOD_FIT), cfg)).clean()   # clear of the notch block
    solids = sorted(body.Solids(), key=lambda q: -q.Volume())
    if len(solids) > 1 and sum(q.Volume() for q in solids[1:]) > 0.02 * solids[0].Volume():
        raise ValueError("crank hood is split")
    return solids[0]

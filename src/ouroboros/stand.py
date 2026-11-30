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


TOWER_REAR = 9.0          # tower (and hood) behind the pinion tray: room for the hood key, 6 mm of
                          # stand behind it, and long ramp pads (v0.4.3: was 5.1)
HOOD_FIT = 0.15           # hood to the tower's steps along the crank axis, per face
HOOD_PAD = 0.02           # hood to both jaws at its two seat pads (a CAD offset: they touch)
HOOD_FLOOR_CLEAR = 0.3    # hood above the plinth's top (it slides out level over it)
HOOD_RELIEF = 0.5         # hood to the jaws everywhere else: it never bears there

# The hood key (v0.4.3).  A wedge pushed down through the hood into a slot in
# the stand under the ramp.  Its tapered front face bears on a band of the
# hood just above the ramp, so pushing it drives the hood forward into the
# tower's 90 deg V, onto its two seat pads (the spigot cheek, and the outer
# end of the journal wall beyond the key).  The key's own tipping moment is
# carried by the stand alone: its flat back bears on the stand at the
# ramp's edge, and its tail (below the taper, a vertical front face) on the
# front wall of a narrow channel lower down.  It never touches the hood's
# slot behind it (``KEY_ROOF_GAP``), so the hood feels only the band's push,
# which acts inside the band of lines the V's two faces can react without
# friction.  Self-locking (1:12).  The key is drawn where it first touches
# the band; pushing it home with about 3 kg takes it down by a stroke of up
# to ``KEY_STROKE`` (compliance and print scatter, see ``hoodkey``), and its
# T-head and pull hole stay above the roof down to the end of that stroke.
KEY_SLACK = 0.6           # clearance round the key wherever it does not bear (front)
KEY_ROOF_GAP = 1.5        # the key's back to the hood's slot: it never leans on the hood
KEY_T_TAIL = 4.2          # tail thickness (front face vertical, below the taper)
                          # (the tail's clearance to the channel's front wall is Fits.snug)
KEY_STROKE = 9.5          # design stroke below the drawn position: the gaps the key closes
                          # first, its compliance at every friction and print scatter, with
                          # margin (v0.4.4; 7.5 in v0.4.3 left out the gaps)
KEY_BAND = 4.0            # height of the hood's bearing band
KEY_BAND_LIFT = 0.9       # the band starts this far above the hood's bottom face: its lowest
                          # edge has 0.64 mm of hood behind it, square to that face (no knife
                          # edge on a bearing face)
KEY_TAPER_BELOW = 0.5     # the taper starts this far below the band (drawn position), so the
                          # taper covers the band for 10.5 mm of travel (v0.4.3: 2.3, 8.7 mm)
KEY_TAIL_IN = 8.0         # tail engaged in the narrow channel at the drawn position (the longer
                          # the tail's lever below the edge, the stiffer the seat)
KEY_HEAD_H = 2.5          # T-head height
KEY_HEAD_W = 8.0          # T-head width (front to back)
KEY_HEAD_GAP = 3.0        # the head's underside above the roof at the end of the stroke
KEY_HOLE_D = 1.8          # pull hole through the body just under the head (a paper clip)
KEY_FIT_RUN = 2.0         # a key_fit runs in over this length below the taper (far above the
                          # channel; a step would be too short for the edge chamfer)
KEY_EDGE_LAND = 0.65      # the ramp's edge behind the key is cut to a level land this far down:
                          # the key's back bears on the land's front edge, a square corner with
                          # 0.65 mm of stand behind it at its level and more below (no wall
                          # under 0.6 mm; a 45 deg knife edge otherwise)
HOOD_EDGE_RELIEF = 0.3    # the hood's seat pads stand this far off (square to the face) over
HOOD_BED_RELIEF = 0.5     # the last 0.5 mm of the bottom face before the rear face (the first
HOOD_ROOF_RELIEF = 0.45   # layers in print: elephant's foot, a 45 deg feather edge) and the
                          # top 0.45 mm of the front face (where the stand's jaw is a knife
                          # edge thinner than 0.6 mm)
KEY_WALL = 1.0            # stand between the key's slot and the pinion tray (the key sits as
                          # close to the cheek as it can: the cheek pad's share grows)
HOOD_PAD_W = 2.0          # the hood's outer seat pad: the last 2 mm of the journal wall (as far
                          # beyond the key as it goes, for the same reason)


def key_geom(cfg: Config = CFG) -> dict:
    """Where the hood key sits (world, drawn at first touch): x of its centre
    plane, y of its back, the heights of its tip, taper and head, its
    thickness law, the hood's bearing band, the stand's ramp edge behind the
    key and the narrow channel that holds its tail."""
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
    taper_len = (c.key_t - KEY_T_TAIL) / c.key_taper
    # the band: on the hood above its bottom face at the key's front; the key's
    # front there is in its taper (fixed point: the band's height depends on t)
    band0 = z_ramp(y_r - c.key_t, HOOD_RELIEF) + KEY_BAND_LIFT
    for _ in range(4):
        z_ts = band0 - KEY_TAPER_BELOW

        def t(z, z_ts=z_ts):                          # key thickness at world height z
            return min(c.key_t, KEY_T_TAIL + c.key_taper * max(z - z_ts, 0.0))
        band0 = z_ramp(y_r - t(band0), HOOD_RELIEF) + KEY_BAND_LIFT
    z_ts = band0 - KEY_TAPER_BELOW
    z_te = z_ts + taper_len

    def t(z):
        return min(c.key_t, KEY_T_TAIL + c.key_taper * max(z - z_ts, 0.0))
    z_edge = z_ramp(y_r)                              # the ramp meets the slot's back wall
    z_w = z_ts - KEY_STROKE - 0.5                     # top of the narrow channel (the taper
    z_tip = z_w - KEY_TAIL_IN                         # never reaches it)
    z_floor = z_tip - KEY_STROKE - 1.0
    z_head = tb["z_top"] + KEY_STROKE + KEY_HEAD_GAP + KEY_HEAD_H
    # a key printed ``key_fit`` thicker from its taper's start up touches the band
    # key_fit / key_taper higher: the printed key's tip at first touch (stand and hood
    # geometry above do not depend on key_fit)
    z_key = z_tip + c.key_fit / c.key_taper
    return dict(x=x, y_r=y_r, z0=z_key, z_key=z_key, z_tip=z_tip, z_ts=z_ts, z_te=z_te,
                t_tail=KEY_T_TAIL, t_tip=KEY_T_TAIL, t=t, band=(band0, band0 + KEY_BAND),
                z_edge=z_edge, z_ramp_rear=z_edge, z_w=z_w, z_floor=z_floor, z_head=z_head,
                length=z_head - z_tip, taper_len=taper_len, x_pad=tb["x1"] - HOOD_PAD_W,
                tail_clear=f.snug, cover_mm=taper_len - KEY_TAPER_BELOW - KEY_BAND,
                channel_mm=z_ts - z_w)


@lru_cache(maxsize=None)
def hood_key(cfg: Config = CFG) -> cq.Shape:
    """The hood key.  Local frame = world axes, origin at the middle of its
    tip's back edge: X across, back face y = 0, Z up.  Tail (front face
    vertical), 1:12 taper, body, T-head; a pull hole through the body just
    under the head.  Prints on its side."""
    c = cfg.crank
    kg = key_geom(cfg)
    L = kg["length"]
    zs, ze = kg["z_ts"] - kg["z_tip"], kg["z_te"] - kg["z_tip"]
    zh = L - KEY_HEAD_H
    over = 0.5 * (KEY_HEAD_W - c.key_t)               # the head stands out this far each way
    kf = c.key_fit                                    # taper and body thicker by key_fit, run
    prof = [(0.0, 0.0), (0.0, zh), (over, zh), (over, L), (-c.key_t - over, L),   # in over
            (-c.key_t - over, zh), (-c.key_t - kf, zh), (-c.key_t - kf, ze),     # KEY_FIT_RUN
            (-KEY_T_TAIL - kf, zs)] + (                                           # below the taper
        [(-KEY_T_TAIL, zs - KEY_FIT_RUN)] if abs(kf) > 1e-9 else []) + [(-KEY_T_TAIL, 0.0)]
    body = (cq.Workplane("YZ").polyline(prof).close().extrude(c.key_w)
            .translate((-0.5 * c.key_w, 0.0, 0.0)).edges("|X").chamfer(0.3))
    z_hole = L - KEY_HEAD_H - 0.4 - 0.5 * KEY_HOLE_D   # through the body, just under the head
    hole = (cq.Workplane("YZ").center(-0.5 * c.key_t, z_hole).circle(0.5 * KEY_HOLE_D)
            .extrude(c.key_w + 2.0).translate((-0.5 * c.key_w - 1.0, 0.0, 0.0)))
    return body.cut(hole).val()


def _key_slot_stand(cfg: Config) -> cq.Shape:
    """The key's slot in the stand, under the ramp: its back wall carries the
    key (at the ramp's edge, chamfered); a narrow channel at the bottom holds
    the tail ``Fits.snug`` off its front wall; above the channel the
    front stands ``KEY_SLACK`` off the taper and body."""
    c, f = cfg.crank, cfg.fits
    kg = key_geom(cfg)
    xa, xb = kg["x"] - 0.5 * c.key_w - f.snug, kg["x"] + 0.5 * c.key_w + f.snug
    yb = kg["y_r"] + VSEAT_OFFSET                     # back wall (bears)
    yn = kg["y_r"] - KEY_T_TAIL - kg["tail_clear"]    # channel front wall (bears on the tail)
    yw = kg["y_r"] - c.key_t - KEY_SLACK              # front above the channel
    zf, zw = kg["z_floor"], kg["z_w"]
    zt = kg["z_edge"] + c.key_t + 2.0
    lead = yn - yw                                    # 45 deg lead-in from the channel up
    prof = [(yn, zf), (yb, zf), (yb, zt), (yw, zt), (yw, zw + lead), (yn, zw)]
    slot = (cq.Workplane("YZ").polyline(prof).close().extrude(xb - xa)
            .translate((xa, 0.0, 0.0)).val())
    ch = KEY_EDGE_LAND                                # level land under the ramp's edge
    ze = kg["z_edge"]
    land = (cq.Workplane("YZ").polyline([(yb - 0.01, ze - ch), (yb + ch + 1.0, ze - ch),
                                         (yb + ch + 1.0, ze + 1.0), (yb - 0.01, ze + 1.0)]).close()
            .extrude(xb - xa).translate((xa, 0.0, 0.0)).val())
    return slot.fuse(land)


def _pad_edge_reliefs(cfg: Config) -> list:
    """Cuts that set the hood's two seat pads ``HOOD_EDGE_RELIEF`` back
    (square to the face) over the last ``HOOD_BED_RELIEF`` of the bottom
    face before the rear face and the top ``HOOD_ROOF_RELIEF`` of the front
    face under the roof, so no bearing rests on a first-layer edge or on the
    stand jaw's knife edge.  The cheek pad's cuts stop at the tray section
    (whose faces lie much further out)."""
    tb = tower_box(cfg)
    ax = F.crank_axis_world(cfg)
    ay, az = ax[1], ax[2]
    r2 = math.sqrt(2.0)
    secs = _hood_sections(cfg)
    out = []
    for i, (xa, xb, r, c) in enumerate(secs):
        if c != HOOD_PAD:
            continue
        x0, x1 = (xa - 1.0, xb) if i == 0 else (xa - 0.2, xb + 1.0)
        d = (-r + c + HOOD_EDGE_RELIEF) * r2

        def zr(y, d=d):                       # bottom face moved HOOD_EDGE_RELIEF into the hood
            return az + ay - y + d

        def yr(z, d=d):                       # front face moved HOOD_EDGE_RELIEF into the hood
            return ay + (z - az) + d
        ya, yb_ = tb["y1"] - HOOD_BED_RELIEF, tb["y1"] + 1.0
        za, zb_ = tb["z_top"] - HOOD_ROOF_RELIEF, tb["z_top"] + 1.0
        for poly in ([(ya, zr(ya)), (yb_, zr(yb_)), (yb_, zr(yb_) - 6.0), (ya, zr(ya) - 6.0)],
                     [(yr(za) - 6.0, za), (yr(za), za), (yr(zb_), zb_), (yr(zb_) - 6.0, zb_)]):
            out.append(cq.Workplane("YZ").polyline(poly).close().extrude(x1 - x0)
                       .translate((x0, 0.0, 0.0)).val())
    return out


VSEAT_OFFSET = 0.02       # CAD offset of a bearing contact (no boolean contact)


def _key_slot_hood(cfg: Config) -> cq.Shape:
    """The key's slot through the hood: over the bearing band its front wall
    lies on the key's 1:12 taper (``VSEAT_OFFSET`` off); below the band and
    above it the slot stands ``KEY_SLACK`` off the key's front; its back wall
    stands ``KEY_ROOF_GAP`` off the key's back all the way up."""
    c, f = cfg.crank, cfg.fits
    kg = key_geom(cfg)
    tb = tower_box(cfg)
    xa, xb = kg["x"] - 0.5 * c.key_w - f.snug, kg["x"] + 0.5 * c.key_w + f.snug
    yr = kg["y_r"] + KEY_ROOF_GAP
    b0, b1 = kg["band"]
    zb = kg["z_floor"]
    ztop = tb["z_top"] + 5.0

    def yw(z):
        return kg["y_r"] - kg["t"](z) - VSEAT_OFFSET
    y_lo = kg["y_r"] - KEY_T_TAIL - KEY_SLACK         # below the band: well clear
    y_hi = kg["y_r"] - c.key_t - KEY_SLACK            # above it
    # under the band a 45 deg lead runs down and forward, square to the hood's
    # bottom face, until it is below it (no knife edge at the slot's mouth)
    y_m = y_lo - 1.0
    prof = [(y_m, zb), (yr, zb), (yr, ztop), (y_hi, ztop), (y_hi, b1 + 0.6), (yw(b1), b1),
            (yw(b0), b0), (y_m, b0 - (yw(b0) - y_m))]
    return (cq.Workplane("YZ").polyline(prof).close().extrude(xb - xa)
            .translate((xa, 0.0, 0.0)).val())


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
    # the tray section's bottom runs down the ramp below the plinth's top at
    # the tower's rear: keep the hood HOOD_FLOOR_CLEAR above the plinth so it
    # slides out level over it (that corner carries nothing)
    lay = cfg.layout
    body = body.cut(_box(tb["x0"] - 5.0, tb["x1"] + 5.0, tb["y0"] - 5.0, tb["y1"] + 5.0, -1.0,
                         lay.plinth_h + HOOD_FLOOR_CLEAR).val())
    y_front = tb["y0"] - 5.0
    cuts = _seat_cuts(cfg)
    for xa, xb, r in secs:
        cuts.append(_box(xa - (1 if xa == tb["x0"] else 0), xb + (1 if xb == tb["x1"] else 0),
                         y_front, tb["yc"], tb["zc"] - r, tb["zc"] + r).val())
    cuts.append(_key_slot_hood(cfg))
    cuts += _pad_edge_reliefs(cfg)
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

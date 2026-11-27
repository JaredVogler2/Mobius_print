"""Central typed configuration for OUROBOROS.

Units: millimetres and radians internally (``*_deg`` fields are degrees and
are converted through properties).  Every dimension used by geometry,
kinematics, tests and documentation is defined here exactly once.

Coordinate systems (all right handed) -- see ``frames.py``:
  W   world:   +X viewer's right, +Y away from viewer, +Z up, desk at Z = 0.
  RG  ring:    origin at ring centre, +x = +X, +y in-plane "up",
               +z ring axis pointing at the viewer (front normal).
  ST  station: origin at station centre, X = tangent (vane axis),
               Y = outward radial, Z = X x Y.
  GL  gear:    origin at the pitch-cone apex (a polygon vertex), +Z along the
               shaft from the apex into the gear body.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict

DEG = math.pi / 180.0


@dataclass(frozen=True)
class Fits:
    """Clearances PER SIDE (mm).  PROVISIONAL until coupon feedback (G2)."""
    rotating: float = 0.20        # journal in bearing bore, radial
    sliding: float = 0.25         # parts that slide together by hand
    snug: float = 0.10            # locating fit, hand press (slots, keys)
    press: float = 0.05           # light interference-free "tap" fit
    axial_play: float = 0.15      # per side axial float of a rotating part
    elephant_foot: float = 0.40   # bed-side chamfer on precision faces
    source: str = "ASSUMED baseline (no coupon measurements yet)"


@dataclass(frozen=True)
class PrintProfile:
    material: str = "PLA+"
    density_g_cm3: float = 1.24   # typical PLA+; assumption, spool dependent
    nozzle: float = 0.40
    layer: float = 0.20
    layer_fine: float = 0.16      # gears / precision parts
    bed_x: float = 195.0          # target usable bed (hard limit 203.2)
    bed_y: float = 195.0
    bed_z: float = 195.0
    bed_hard_limit: float = 203.2
    brim: float = 5.0
    min_wall: float = 2.0
    stl_linear_tol: float = 0.03
    stl_angular_tol: float = 0.12  # rad


@dataclass(frozen=True)
class Ring:
    n: int = 12                   # stations (rigid vanes)
    r_vertex: float = 64.0        # polygon circumradius (bevel apex circle)
    tilt_deg: float = 20.0        # ring leans back from vertical by this

    @property
    def eta(self) -> float:       # half the polygon exterior angle
        return math.pi / self.n

    @property
    def edge(self) -> float:      # vertex to vertex along a vane axis
        return 2.0 * self.r_vertex * math.sin(self.eta)

    @property
    def r_station(self) -> float:  # apothem: station-centre radius
        return self.r_vertex * math.cos(self.eta)

    @property
    def tilt(self) -> float:
        return self.tilt_deg * DEG


@dataclass(frozen=True)
class Vane:
    """Helically twisted, ribbed blade (one rigid part per station)."""
    width: float = 34.0           # across the ribbon (s direction)
    t_center: float = 5.0         # thickness on the axis
    t_edge: float = 2.4           # edge roll diameter (2 x edge radius)
    end_gap: float = 0.30         # axial float between vane end and pocket floor
    end_chamfer: float = 0.6      # 45 deg chamfer on both end perimeters
    notch_w: float = 7.0          # centred key notch in each end face
    notch_d: float = 2.0
    groove_w: float = 1.2         # decorative slat grooves across the blade
    groove_d: float = 0.6
    n_slats: int = 3              # visual slats between the two insert wings


@dataclass(frozen=True)
class Bevel:
    """Crown-type straight bevel pair coupling adjacent vane shafts 1:1."""
    z: int = 12                   # teeth (must be even for Mobius closure)
    m_outer: float = 1.5          # module at the outer pitch radius
    pressure_deg: float = 20.0
    r_pitch_inner: float = 6.3    # inner end of the face (pitch radius)
    ha: float = 1.0               # addendum coefficient (x module)
    hf: float = 1.25              # dedendum coefficient
    backlash: float = 0.16        # circular backlash at outer pitch circle
    tip_relief: float = 0.0

    @property
    def r_pitch(self) -> float:
        return 0.5 * self.z * self.m_outer

    @property
    def pressure(self) -> float:
        return self.pressure_deg * DEG


@dataclass(frozen=True)
class Insert:
    """Gear insert: crown bevel teeth + captured journal + fork slot.

    All ``*_z`` values are distances from the polygon vertex (bevel apex)
    along the shaft, i.e. gear-local +Z.
    """
    r_body: float = 10.5
    land_z: float = 4.35          # front land outside the toothed zone
    slot_floor_z: float = 5.5     # fork slot floor
    slot_depth: float = 3.0       # engagement of the vane end in the fork
    journal_d: float = 4.4        # journal neck diameter
    flange_d: float = 6.0         # captured thrust flange diameter
    flange_tip_z: float = 1.3     # flange free face
    flange_cyl: float = 0.5       # cylindrical land of the flange
    thrust_z: float = 4.2         # thrust shoulder (recess floor)
    recess_r: float = 5.1         # clearance pocket around the knuckle
    rib_h: float = 0.22           # crush rib height in the fork slot
    rib_w: float = 0.6
    mark_w: float = 0.9           # timing groove width
    mark_depth: float = 0.6
    edge_chamfer: float = 0.5
    back_chamfer: float = 1.2     # bed-side chamfer of the standard insert
    wing_z0: float = 5.7          # slat cuff (integrated bar) starts here
    cuff_wall: float = 1.2        # cuff wall around the vane end


@dataclass(frozen=True)
class Hoop:
    """Split outer frame ("crankcase"): two half rings meeting on z_r = 0."""
    clearance: float = 2.3        # vane corner to hoop inner wall
    radial_w: float = 6.5
    half_t: float = 4.0           # thickness of each half (total 2x)
    fin_t_neck: float = 2.0       # fin thickness between the gear tips
    fin_t_root: float = 3.0       # fin thickness outside the gear radius
    fin_neck_half_h: float = 2.6  # half height (z) of fin at the gear zone
    knuckle_r: float = 4.5        # outer radius of the split bearing block
    # bow-tie keys locking the two halves (inserted radially from outside);
    # positions are fractions of a turn, snapped to station angles
    key_fracs: tuple = (1 / 8, 5 / 16, 1 / 2, 11 / 16, 7 / 8)
    key_neck: float = 3.0         # key width on the split plane
    key_wide: float = 5.2         # key width at +/- key_half_h
    key_half_h: float = 2.6
    key_depth: float = 5.0        # radial engagement
    # alignment pegs (front half) / sockets (rear half)
    peg_fracs: tuple = (1 / 16, 1 / 4, 7 / 16, 9 / 16, 3 / 4, 15 / 16)
    peg_d: float = 3.0
    peg_h: float = 1.6
    # mounting lug at the bottom of the hoop (station 0 direction)
    lug_w: float = 24.0
    lug_h: float = 9.0            # radial projection beyond the hoop OD
    lug_pin_d: float = 5.0


@dataclass(frozen=True)
class Drive:
    """Crank -> pinion -> spur ring on the drive insert (station 0, + end)."""
    m: float = 1.25
    z_pinion: int = 12
    z_ring: int = 24
    x_pinion: float = 0.30        # profile shift (avoids undercut at z=12)
    x_ring: float = 0.0
    pressure_deg: float = 20.0
    backlash: float = 0.15        # circular, at pitch
    face_ring: float = 3.0
    face_pinion: float = 4.0
    shaft_af: float = 6.0         # hex shaft across flats
    journal_d: float = 9.0        # sleeve journal diameter
    bearing1_gap: float = 0.75    # pinion face to bearing-1 block
    bearing1_len: float = 7.0
    sleeve_tail: float = 3.6      # sleeve beyond bearing 1 (cross-pin zone)
    xpin_d: float = 2.2           # cross pin: sleeve to crankshaft
    cover_pin_d: float = 3.0
    flange_d: float = 13.0        # side sleeve flanges
    flange_t: float = 1.2
    crank_r: float = 16.0
    knob_d: float = 10.0
    knob_len: float = 14.0

    @property
    def ratio(self) -> float:     # crank turns per vane turn
        return self.z_ring / self.z_pinion

    @property
    def pressure(self) -> float:
        return self.pressure_deg * DEG


@dataclass(frozen=True)
class Layout:
    """World placement.  Desk is Z = 0; ring centre is above the origin."""
    axis0_height: float = 44.0    # height of the station-0 (bottom) vane axis
    crank_dr: float = 0.0         # crank axis offset from station-0 axis,
                                  # along outward radial (ring coords) ...
    # ... the remaining offset (behind the ring, -z_r) follows from the
    # working centre distance of the crank stage.
    ped_x: float = 156.0          # pedestal footprint
    ped_y: float = 118.0
    ped_deck: float = 12.0        # deck height
    ped_corner_r: float = 44.0
    ped_y_center: float = 4.0     # footprint centre (world Y)
    wall_x: float = 66.0          # inner face of the crank-side bearing wall
    wall_t: float = 7.0
    crank_arm_x: float = 76.3     # inner face of the crank arm
    crank_arm_t: float = 5.0
    saddle_half_x: float = 32.0   # hoop saddle half width
    saddle_wall: float = 4.0      # cheek thickness each side of the hoop
    saddle_r_top: float = 82.3    # cheeks start at this ring radius
    rest_angle_deg: float = 52.0  # rear cradle spans +/- this (ring angle)
    cradle_half_x: float = 68.0   # ... but never wider than this
    cradle_rim: float = 6.5       # cradle material kept beyond the hoop OD
    window_x0: float = 34.0       # inner edge of the A-frame windows
    keepout: float = 1.6          # min designed gap to any moving sweep


@dataclass(frozen=True)
class Colors:
    """Physical colour groups (separate single-colour prints, no AMS)."""
    blue: tuple = (0.10, 0.33, 0.85)
    purple: tuple = (0.48, 0.20, 0.80)
    charcoal: tuple = (0.13, 0.14, 0.16)
    gray: tuple = (0.62, 0.64, 0.67)
    accent: tuple = (0.80, 0.66, 0.25)


@dataclass(frozen=True)
class Config:
    ring: Ring = field(default_factory=Ring)
    vane: Vane = field(default_factory=Vane)
    bevel: Bevel = field(default_factory=Bevel)
    insert: Insert = field(default_factory=Insert)
    hoop: Hoop = field(default_factory=Hoop)
    drive: Drive = field(default_factory=Drive)
    layout: Layout = field(default_factory=Layout)
    fits: Fits = field(default_factory=Fits)
    prn: PrintProfile = field(default_factory=PrintProfile)
    colors: Colors = field(default_factory=Colors)
    envelope_target: float = 195.0
    envelope_limit: float = 203.2
    version: str = "0.1.0"

    # ---- derived quantities used by several modules -------------------
    @property
    def gamma(self) -> float:
        """Pitch cone half angle of the crown bevels (rad)."""
        return 0.5 * math.pi - self.ring.eta

    @property
    def cone_dist_outer(self) -> float:
        return self.bevel.r_pitch / math.sin(self.gamma)

    @property
    def cone_dist_inner(self) -> float:
        return self.bevel.r_pitch_inner / math.sin(self.gamma)

    @property
    def insert_back_z(self) -> float:
        """Insert back face distance from the vertex along the shaft."""
        return self.insert.slot_floor_z + self.insert.slot_depth

    @property
    def vane_end_z(self) -> float:
        """Vane end face distance from the vertex (nominal, centred)."""
        return self.insert.slot_floor_z + self.vane.end_gap

    @property
    def vane_length(self) -> float:
        return self.ring.edge - 2.0 * self.vane_end_z

    @property
    def twist_rate(self) -> float:
        """Reference-surface twist per mm of polygon edge (rad/mm): the
        half twist pi is shared equally by the N edges."""
        return (math.pi / self.ring.n) / self.ring.edge

    @property
    def vane_end_twist(self) -> float:
        """Orientation offset (rad, in alpha) of the vane END sections --
        and of the insert pockets/wings that hold them -- from the vane
        mid-section: kappa = twist_rate * L/2."""
        return self.twist_rate * 0.5 * self.vane_length

    @property
    def vane_corner_radius(self) -> float:
        """Largest distance of any moving ribbon point from the ring axis
        (insert wing tips, which sit closest to the polygon vertices)."""
        r = self.ring.r_station + self.ribbon_half_width
        return math.hypot(r, 0.5 * self.ring.edge - self.insert.wing_z0)

    @property
    def ribbon_half_width(self) -> float:
        """Half width of the widest moving ribbon element (the cuffs)."""
        return 0.5 * self.vane.width + self.insert.cuff_wall

    @property
    def hoop_r_in(self) -> float:
        return self.vane_corner_radius + self.hoop.clearance

    @property
    def hoop_r_out(self) -> float:
        return self.hoop_r_in + self.hoop.radial_w

    @property
    def twist_step(self) -> float:
        """Orientation increment between neighbouring vanes (rad)."""
        return math.pi / self.ring.n

    @property
    def insert_tooth_phase(self) -> float:
        """Azimuth of a tooth centre from the insert pocket (vane-end) plane.

        One insert design is used mirrored on both shaft ends; the pockets
        are rotated by -/+ kappa (``vane_end_twist``) from the vane
        mid-plane.  Neighbouring vanes then differ by pi/N iff
            zeta = pi/(2N) - kappa - pi/(2z)   (mod pi/z)
        (derivation in docs/ARCHITECTURE.md, verified on the solids)."""
        pz = math.pi / self.bevel.z
        z = math.pi / (2 * self.ring.n) - self.vane_end_twist - 0.5 * pz
        return z % pz

    @property
    def timing_mark_angle(self) -> float:
        """Azimuth of the timing reference from the pocket plane:
        mu = pi/(2N) - kappa; grooves are cut at mu +/- 90 deg."""
        return math.pi / (2 * self.ring.n) - self.vane_end_twist

    def _snap(self, fracs) -> tuple:
        n = self.ring.n
        return tuple(sorted({int(round(f * n)) % n for f in fracs}))

    @property
    def key_stations(self) -> tuple:
        return self._snap(self.hoop.key_fracs)

    @property
    def peg_stations(self) -> tuple:
        return self._snap(self.hoop.peg_fracs)

    @property
    def key_angles_deg(self) -> tuple:
        return tuple(360.0 * i / self.ring.n for i in self.key_stations)

    @property
    def peg_angles_deg(self) -> tuple:
        return tuple(360.0 * i / self.ring.n for i in self.peg_stations)

    def as_dict(self) -> dict:
        return asdict(self)


CFG = Config()

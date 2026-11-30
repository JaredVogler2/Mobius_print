"""Central typed configuration for OUROBOROS (knot-band rotor).

Units: millimetres and radians internally (``*_deg`` fields are degrees).
Every dimension used by geometry, kinematics, tests and documentation is
defined here exactly once.

Coordinate systems (all right handed) -- see ``frames.py``:
  W   world:  +X viewer's right, +Y away from viewer, +Z up, desk at Z = 0.
  RT  rotor:  origin at the band centre, +z = rotation axis pointing at the
              viewer and upward, +x = world +X at rotor angle 0.
  GL  gear:   origin at the common bevel apex, +Z from the apex into the
              gear body.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict

DEG = math.pi / 180.0


@dataclass(frozen=True)
class Fits:
    """Clearances PER SIDE (mm).  PROVISIONAL until coupon feedback (G2)."""
    rotating: float = 0.20        # journal in bearing bore, radial
    sliding: float = 0.25         # (unused since the rollers replaced the sliding shoes)
    snug: float = 0.10            # locating fit, hand press (tenons, keys)
    press: float = 0.05           # light tap fit
    hex: float = 0.05             # pinion and sleeve on the hex shaft: the closest hand fit (the
                                  # pinion is cross-pinned; any play here tilts the pinion)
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
class Band:
    """The knot: a Mobius band  C(theta) + s*u(theta),  |s| <= half_w,
    u = cos(alpha) e_r + sin(alpha) e_z,  alpha = theta/2 + alpha0."""
    r: float = 52.0               # centreline radius R
    half_w: float = 34.0          # half width a  (a/R = 0.65: "knot" look)
    t: float = 7.0                # constant thickness
    corner_r: float = 2.2         # section corner radius
    alpha0_deg: float = 90.0      # band orientation at theta = 0
    n_seg: int = 12               # printed segments
    n_slats: int = 60             # visual slats (must be a multiple of n_seg)
    groove_w: float = 1.0         # slat seam grooves
    groove_d: float = 0.8
    joint_gap: float = 1.00       # constant gap between neighbouring segments (offset planes): as
                                  # wide as a slat seam, so the 60 seams read alike and a joint
                                  # stays open at twice the tilt a seat print error gives

    @property
    def alpha0(self) -> float:
        return self.alpha0_deg * DEG

    @property
    def tip_radius(self) -> float:
        """Largest distance of a band point from the centreline."""
        return math.hypot(self.half_w, 0.5 * self.t)


@dataclass(frozen=True)
class Strut:
    """Web + tusk tenon that fixes every band segment to the track ring."""
    plate_t: float = 3.0          # web thickness (first layers of the print)
    web_span: float = 24.0        # length of slat the web grows out of
    shoulder_w: float = 15.0      # shoulder bearing on the ring front face
    foot_t: float = 12.0          # tangential length of the clamped foot on the ring face: the
                                  # seat pads at its joint end and the V rib at its far end are
                                  # ~10 mm apart, so a rib seat error tilts it little
    foot_h: float = 2.0           # its height off the ring face (inside the 4 mm gap)
    tenon_w: float = 7.0          # radial width of the tenon
    tenon_r: float = 48.6         # tenon centre radius on the ring (leaves a seat pad inside the slot)
    tenon_out: float = 5.4        # projection behind the ring rear land
    key_h: float = 3.0            # tusk key height (radial)
    key_w0: float = 2.6           # tusk key width, thin end
    key_w1: float = 3.4           # ... thick end (wedge)
    key_len: float = 11.0


@dataclass(frozen=True)
class Gear:
    """Bevel stage: pinion on the crank shaft, ring gear on the rotor."""
    z_ring: int = 80
    z_pinion: int = 16
    m_outer: float = 1.5          # module at the outer pitch radius
    face: float = 6.0             # face width measured on the ring pitch radius
    pressure_deg: float = 20.0
    ha_ring: float = 0.90         # addendum coefficients (stub ring: no
    ha_pinion: float = 1.00       # involute interference at z_pinion = 16)
    clearance: float = 0.25       # tip clearance coefficient
    backlash: float = 0.25        # circular backlash at the outer pitch circle (1.2 deg at the crank)
    toe_relief: float = 0.15      # pinion teeth crowned: thinned towards the toe (mm at the inner end)
    heel_relief: float = 0.10     # ... and towards the heel (mm at the outer end), full thickness at
                                  # the middle of the ring's face: the teeth tolerate the crank's yaw
    toe_tip_relief: float = 0.15  # both gears' tips lowered at the toe (mm), nothing at mid-face:
                                  # a crank tilted towards the toe keeps its tip clearance
    ring_trim_heel: float = 0.35  # ring teeth end this far (cone distance) inside the face at the
    ring_trim_toe: float = 0.25   # heel and at the toe: the pinion's teeth run on past both ends,
                                  # so the crank's float and tilt never bring a ring tooth end onto
                                  # the pinion's bearer step or root cone

    @property
    def pressure(self) -> float:
        return self.pressure_deg * DEG

    @property
    def ratio(self) -> float:     # crank turns per rotor turn
        return self.z_ring / self.z_pinion

    @property
    def r_ring(self) -> float:
        return 0.5 * self.m_outer * self.z_ring

    @property
    def r_pinion(self) -> float:
        return 0.5 * self.m_outer * self.z_pinion

    @property
    def gamma_ring(self) -> float:
        return math.atan2(self.z_ring, self.z_pinion)

    @property
    def gamma_pinion(self) -> float:
        return math.atan2(self.z_pinion, self.z_ring)

    @property
    def cone_dist(self) -> float:
        return self.r_ring / math.sin(self.gamma_ring)

    @property
    def cone_dist_inner(self) -> float:
        return (self.r_ring - self.face) / math.sin(self.gamma_ring)

    @property
    def ring_a_in(self) -> float:
        """Cone distance where the ring's (trimmed) teeth start, at the toe."""
        return self.cone_dist_inner + self.ring_trim_toe

    @property
    def ring_a_out(self) -> float:
        """Cone distance where the ring's (trimmed) teeth end, at the heel."""
        return self.cone_dist - self.ring_trim_heel

    @property
    def face_eff(self) -> float:
        """Working face width (on the ring pitch radius) of the trimmed teeth."""
        return (self.ring_a_out - self.ring_a_in) * math.sin(self.gamma_ring)


@dataclass(frozen=True)
class Bearer:
    """Pitch-cone bearer.  A smooth cone on the pinion, beyond the heel of
    its teeth, lies exactly on the pinion pitch cone; a lip on the back of
    the ring lies on the ring pitch cone.  Pitch cones roll on each other
    without slip, so the ring can rest on the pinion: the mesh depth is set
    by the two gears themselves, not by the stack of bearing clearances.
    Cone distances (mm from the common apex)."""
    pinion_a0: float = 61.45      # pinion teeth run to here, bearer starts (0.61 past the ring's
                                  # trimmed heel)
    pinion_a1: float = 63.6
    ring_a0: float = 62.55        # ring lip contact starts 1.1 past the pinion tooth ends: the
                                  # crank's end float and tilt slide the bearer up to 0.75 under it
                                  # (v0.4.2: was 62.35, 0.16 mm from the tooth heels at the envelope)
    ring_a1: float = 63.2
    collar_r: float = 11.0        # pinion collar radius below the 45 deg cone
    collar_len: float = 1.0


@dataclass(frozen=True)
class Roller:
    """Two V rollers carry the rotor (rolling instead of sliding): with the
    bearer they are an exact five-point constraint of the ring."""
    angles_deg: tuple = (-40.0, 40.0)   # from the bottom: low enough that the bearer carries
                                        # ~0.3 of the axial weight, high enough that the far
                                        # roller's front flank stays loaded (statics.seating)
    r_wheel: float = 16.0         # flange radius (large: pin and thrust friction act on a short lever;
                                  # with tooth friction along the profile the rotor stays seated to
                                  # mu 0.53, not 0.50 as with 14 mm)
    flange_clear: float = 0.30    # flange edge to the ring's outer cylinder
    tip_relief: float = 0.35      # groove bottom beyond the rim tip
    width: float = 7.0
    pin_d: float = 2.5
    cheek_t: float = 3.0
    side_play: float = 0.15       # axial play per side between the fork cheeks
    boss_r: float = 2.3           # thrust bosses on the cheeks (small friction radius)
    boss_h: float = 0.40


@dataclass(frozen=True)
class Track:
    """Hidden rear ring: bevel ring gear + V rim on two V rollers, bearer
    lip at the heel of the teeth."""
    gap_to_band: float = 4.0      # ring front face to the band sweep
    thickness: float = 8.0        # land to front face
    r_in: float = 43.0
    r_out: float = 61.0           # rim base radius
    rim_h: float = 2.2            # V rim height
    rim_w: float = 4.2            # V rim base width: an 88 deg V, so a roller can take as much
                                  # axial load as radial load
    catcher_deg: float = 0.0      # safety catcher on the bottom post (from the bottom)
    catcher_clear: float = 1.00   # normal clearance: never touches in service, even with both
                                  # rollers back in their fits (ring 0.4-0.5 mm lower)
    notch_clear: float = 0.75     # tower notch at the mesh: normal clearance of its front flank
                                  # and inner face.  A safety stop only
    notch_clear_rear: float = 1.40  # ... and of its rear flank: in service the hood settles down
                                  # its ramp and turns on its pin, the pinion sits up to 1 mm low
                                  # and the rotor follows it on the bearer, tipping its rim here
    shoe_arc_deg: float = 14.0
    shoe_wall: float = 3.2


@dataclass(frozen=True)
class Crank:
    shaft_af: float = 6.0         # hex shaft across flats
    journal_d: float = 10.0       # sleeve journal diameter
    tower_x0: float = 65.0        # bearing tower, inner face
    tower_t: float = 11.0
    flange_d: float = 15.0
    flange_t: float = 1.4
    arm_gap: float = 0.6          # tower sleeve to crank arm (no longer an axial stop)
    cheek_t: float = 3.5          # inboard bearing wall (spigot of the pinion)
    spigot_r: float = 4.8
    spigot_ext: float = 4.6       # spigot beyond the cheek (carries the cross pin, 1.15 mm each side)
    arm_t: float = 5.0
    crank_r: float = 18.0
    knob_d: float = 10.0
    knob_len: float = 15.0
    xpin_d: float = 2.2           # cross pin pinion <-> shaft
    key_w: float = 4.8            # hood key (wedge): width along the crank axis (its slot in the
                                  # hood is a 5.0 mm bridge in print)
    key_t: float = 5.45           # ... thickness (front to rear) above its taper (v0.4.3: the
                                  # taper runs 15.0 mm from a 4.2 mm tail: over the band for its whole stroke)
    key_taper: float = 1.0 / 12.0 # ... taper of its front face (self-locking: < mu 0.15)
    key_fit: float = 0.0          # extra thickness of the printed key from its taper's start up
                                  # (the tail is unchanged): +0.1 makes it stop 1.2 mm higher in
                                  # the same hood and stand.  Set it to reprint a key whose head
                                  # ends too low or too high (COMMISSIONING.md); 0 as designed


@dataclass(frozen=True)
class Layout:
    """World placement.  Desk is Z = 0."""
    tilt_deg: float = 45.0        # rotor plane leans back from vertical
    plinth_d: float = 172.0
    plinth_h: float = 12.0
    plinth_y: float = 8.0         # plinth centre (world Y)
    ground_clear: float = 13.0    # lowest band sweep above the plinth top
    leg_w: float = 9.0

    @property
    def tilt(self) -> float:
        return self.tilt_deg * DEG


@dataclass(frozen=True)
class Colors:
    """Physical colour groups (separate single-colour prints, no AMS)."""
    blue: tuple = (0.10, 0.30, 0.86)
    purple: tuple = (0.50, 0.18, 0.80)
    charcoal: tuple = (0.13, 0.14, 0.16)
    gray: tuple = (0.62, 0.64, 0.67)
    accent: tuple = (0.80, 0.66, 0.25)
    # band colour group per segment index (length n_seg, cycled if shorter)
    band_groups: tuple = ("blue",) * 6 + ("purple",) * 6


@dataclass(frozen=True)
class Config:
    band: Band = field(default_factory=Band)
    strut: Strut = field(default_factory=Strut)
    gear: Gear = field(default_factory=Gear)
    track: Track = field(default_factory=Track)
    bearer: Bearer = field(default_factory=Bearer)
    roller: Roller = field(default_factory=Roller)
    crank: Crank = field(default_factory=Crank)
    layout: Layout = field(default_factory=Layout)
    fits: Fits = field(default_factory=Fits)
    prn: PrintProfile = field(default_factory=PrintProfile)
    colors: Colors = field(default_factory=Colors)
    envelope_target: float = 195.0
    envelope_limit: float = 203.2
    version: str = "0.4.4"
    # DIGITAL PROTOTYPE | PRINT-READY PROVISIONAL | PHYSICALLY VERIFIED (only after the owner's G5)
    release_label: str = "PRINT-READY PROVISIONAL"   # fifth independent review (v0.4.3)

    # ---- band ---------------------------------------------------------
    @property
    def seg_angle(self) -> float:
        return 2.0 * math.pi / self.band.n_seg

    @property
    def slats_per_seg(self) -> int:
        return self.band.n_slats // self.band.n_seg

    @property
    def sweep_r_max(self) -> float:
        """Largest radius reached by the band (from the rotor axis)."""
        return self.band.r + self.band.tip_radius

    # ---- track ring axial stations (rotor z) ----------------------------
    @property
    def ring_front_z(self) -> float:
        return -(self.band.tip_radius + self.track.gap_to_band)

    @property
    def ring_land_gl(self) -> float:
        """Rear land of the ring in gear-local Z: level with the tooth
        roots at the outer end of the face."""
        g = self.gear
        gamma_f = g.gamma_ring - math.atan((g.ha_pinion + g.clearance) * g.m_outer / g.cone_dist)
        return round(g.cone_dist * math.cos(gamma_f) + 0.15, 2)

    @property
    def apex_z(self) -> float:
        """Rotor z of the bevel apex = of the crank axis."""
        return self.ring_front_z - self.track.thickness - self.ring_land_gl

    @property
    def ring_land_z(self) -> float:
        return self.apex_z + self.ring_land_gl

    @property
    def rim_z(self) -> float:
        """Rotor z of the V-rim apex plane."""
        return self.ring_front_z - 0.5 * self.track.thickness + 0.4

    # ---- world layout ---------------------------------------------------
    @property
    def rotor_center_z(self) -> float:
        """Height of the band centre: lowest swept point sits
        ``ground_clear`` above the plinth."""
        lay, b = self.layout, self.band
        return lay.plinth_h + lay.ground_clear + b.r * math.cos(lay.tilt) + b.tip_radius

    def as_dict(self) -> dict:
        return asdict(self)


CFG = Config()

# Procedural sprite renderer for "Jesus" (eZeus custom protector god).
# Renders frames for 8 directions: walk / fight / bless, plus disappear.
import math, sys, os
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

TILE_W, TILE_H, ZS = 120, 60, 52.0
SS = 3
CW, CH = 230, 300                 # cell at s60
FX, FY = 115, 268                 # feet point inside the cell (s60 px)
HEIGHT_PX = 168.0                 # standing figure height (s60 px)
M = HEIGHT_PX / ZS / 1.80         # world units per "meter"
LIGHT = np.array([-0.35, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT)
CAMZ = 2 * (TILE_H / 2) / ZS
CAM = np.array([1.0, 1.0, CAMZ]); CAMN = CAM / np.linalg.norm(CAM)

# materials
SKIN, ROBE, MANTLE, HAIR, BEARD, GOLD, SANDAL, EYE, SLEEVE = range(1, 10)
ALB = {SKIN: (226, 176, 138), ROBE: (246, 243, 236), MANTLE: (176, 32, 40), HAIR: (92, 58, 34),
       BEARD: (98, 62, 36), GOLD: (236, 190, 80), SANDAL: (120, 72, 40), EYE: (40, 30, 30),
       SLEEVE: (240, 236, 228)}
SPEC = {GOLD: 0.9, MANTLE: 0.12, ROBE: 0.06, SLEEVE: 0.06, SKIN: 0.1, HAIR: 0.15}

class Mesh:
    def __init__(self):
        self.t = []   # (a,b,c,na,nb,nc,mat)
    def tri(self, a, b, c, mat, na=None, nb=None, nc=None):
        a, b, c = np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)
        if na is None:
            n = np.cross(b - a, c - a); l = np.linalg.norm(n)
            if l < 1e-12: return
            na = nb = nc = n / l
        self.t.append((a, b, c, np.asarray(na, float), np.asarray(nb, float), np.asarray(nc, float), mat))

    def ellipsoid(self, c, r, mat, seg=20, rings=12, frame=None):
        c = np.asarray(c, float); r = np.asarray(r, float)
        R = np.eye(3) if frame is None else frame
        def pt(i, j):
            a = 2 * math.pi * i / seg; t = math.pi * j / rings - math.pi / 2
            d = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)])
            p = c + R @ (d * r)
            n = R @ (d / r); n /= np.linalg.norm(n)
            return p, n
        for i in range(seg):
            for j in range(rings):
                (a, na), (b, nb) = pt(i, j), pt(i + 1, j)
                (cc, nc), (d, nd) = pt(i + 1, j + 1), pt(i, j + 1)
                self.tri(a, b, cc, mat, na, nb, nc); self.tri(a, cc, d, mat, na, nc, nd)

    def capsule(self, p0, p1, r0, r1, mat, seg=14):
        p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
        ax = p1 - p0; L = np.linalg.norm(ax)
        if L < 1e-6: return
        ax /= L
        tmp = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
        e1 = np.cross(ax, tmp); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
        for i in range(seg):
            a0 = 2 * math.pi * i / seg; a1 = 2 * math.pi * (i + 1) / seg
            d0 = e1 * math.cos(a0) + e2 * math.sin(a0); d1 = e1 * math.cos(a1) + e2 * math.sin(a1)
            self.tri(p0 + d0 * r0, p0 + d1 * r0, p1 + d1 * r1, mat, d0, d1, d1)
            self.tri(p0 + d0 * r0, p1 + d1 * r1, p1 + d0 * r1, mat, d0, d1, d0)
        self.ellipsoid(p0, (r0, r0, r0), mat, 10, 6); self.ellipsoid(p1, (r1, r1, r1), mat, 10, 6)

    def loft(self, rings, mat_fn, seg=36):
        """rings: list of (z, cx, cy, rx(fwd), ry(side)). mat_fn(angle, k) -> mat or 0 (skip)."""
        P = []
        for (z, cx, cy, rx, ry) in rings:
            row = []
            for i in range(seg + 1):
                a = 2 * math.pi * i / seg
                row.append(np.array([cx + rx * math.cos(a), cy + ry * math.sin(a), z]))
            P.append(row)
        for k in range(len(rings) - 1):
            for i in range(seg):
                a = 2 * math.pi * (i + 0.5) / seg
                m = mat_fn(a, k)
                if not m: continue
                p00, p01, p11, p10 = P[k][i], P[k][i + 1], P[k + 1][i + 1], P[k + 1][i]
                # outward normal approximations
                def nrm(p, kk):
                    z, cx, cy, rx, ry = rings[kk]
                    d = np.array([(p[0] - cx) / max(rx, 1e-4) ** 2, (p[1] - cy) / max(ry, 1e-4) ** 2, 0.0])
                    if kk + 1 < len(rings):
                        dz = rings[kk + 1][0] - z; dr = (rings[kk + 1][3] - rx)
                        d[2] = -dr / max(dz, 1e-4) * np.linalg.norm(d[:2]) * 0.6
                    l = np.linalg.norm(d); return d / l if l > 0 else np.array([0, 0, 1.0])
                self.tri(p00, p01, p11, m, nrm(p00, k), nrm(p01, k), nrm(p11, min(k + 1, len(rings) - 2)))
                self.tri(p00, p11, p10, m, nrm(p00, k), nrm(p11, min(k + 1, len(rings) - 2)), nrm(p10, min(k + 1, len(rings) - 2)))

def rotz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

def rot_axis(ax, a):
    ax = np.asarray(ax, float); ax /= np.linalg.norm(ax)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K

# ------------------------------------------------------------------ model ---
def build(pose):
    """Local frame: +x forward, +y left, +z up; meters. pose: dict of params."""
    m = Mesh()
    ph = pose.get('phase', 0.0)            # walk phase 0..1
    walk = pose.get('walk', 0.0)
    bob = 0.025 * walk * abs(math.sin(2 * math.pi * ph))
    sway = 0.04 * walk * math.sin(2 * math.pi * ph)
    lean = pose.get('lean', 0.0)
    z0 = pose.get('float', 0.0)

    # robe rings: hem swings with the stride
    hem_dx = 0.07 * walk * math.sin(2 * math.pi * ph)
    rings = []
    prof = [(0.03, 0.27, 0.31), (0.18, 0.24, 0.28), (0.45, 0.2, 0.235), (0.75, 0.165, 0.2), (0.98, 0.15, 0.185),
            (1.1, 0.16, 0.2), (1.28, 0.165, 0.215), (1.40, 0.15, 0.22), (1.47, 0.09, 0.13), (1.5, 0.05, 0.06)]
    zs = np.linspace(prof[0][0], prof[-1][0], 34)
    pz = [q[0] for q in prof]
    prof = [(z, float(np.interp(z, pz, [q[1] for q in prof])), float(np.interp(z, pz, [q[2] for q in prof]))) for z in zs]
    for (z, rx, ry) in prof:
        t = 1 - min(z / 1.0, 1)
        cx = hem_dx * t ** 1.5 + lean * (z - 1.0) * 0.3
        rings.append((z0 + z + bob * (z / 1.5), cx, sway * (1 - t) * 0.3, rx, ry))
    # hem wave via angular mat function (whole robe drawn)
    m.loft(rings, lambda a, k: ROBE, seg=72)
    # mantle: covers back and drapes over the left shoulder diagonally
    mrings = [(z + 0.0, cx - 0.004, cy, rx + 0.018, ry + 0.018) for (z, cx, cy, rx, ry) in rings]
    def mantle_fn(a, k):
        z = prof[k][0]
        ad = (math.degrees(a) % 360)
        back = 100 < ad < 260
        diag_z = 0.35 + (ad if ad < 180 else 360 - ad) / 180 * 0.0
        if z > 1.44: return 0
        if back and z > 0.2: return MANTLE
        # front sash from left shoulder (y+) down to right hip
        if False:
            # parametrize front angle: left side = 90deg, front = 0, right = -90 (270)
            s = ad if ad <= 180 else ad - 360          # -180..180, + = left
            line = 95 - (1.42 - z) / (1.42 - 0.55) * 160    # from left shoulder to right hip
            if abs(s - line) < 24 + 10 * (z - 0.55) and -100 < s < 110: return MANTLE
        return 0
    m.loft(mrings, mantle_fn, seg=96)
    # gold belt
    bz = z0 + 0.98 + bob * 0.65
    m.loft([(bz - 0.025, rings[4][1], rings[4][2], 0.156, 0.19), (bz + 0.025, rings[4][1], rings[4][2], 0.158, 0.192)],
           lambda a, k: GOLD, seg=36)

    # sandals peeking out under the hem
    for side, sg in ((1, 1), (-1, -1)):
        fwd = 0.1 * walk * math.sin(2 * math.pi * ph + (0 if side > 0 else math.pi))
        m.ellipsoid((0.16 + fwd + hem_dx * 0.5, 0.075 * side, z0 + 0.03), (0.085, 0.04, 0.03), SANDAL, 12, 6)
        m.ellipsoid((0.17 + fwd + hem_dx * 0.5, 0.075 * side, z0 + 0.055), (0.07, 0.034, 0.022), SKIN, 12, 6)

    # neck + head
    top = z0 + 1.5 + bob
    hx = lean * 0.25 + 0.01
    m.capsule((hx - 0.01, 0, top - 0.02), (hx, 0, top + 0.07), 0.045, 0.045, SKIN, 10)
    head_c = np.array([hx + 0.01, 0, top + 0.17])
    m.ellipsoid(head_c, (0.095, 0.085, 0.112), SKIN, 22, 14)
    # nose
    m.ellipsoid(head_c + (0.093, 0, -0.005), (0.02, 0.012, 0.025), SKIN, 8, 6)
    # eyes
    for s in (1, -1):
        m.ellipsoid(head_c + (0.083, 0.032 * s, 0.022), (0.008, 0.012, 0.007), EYE, 8, 5)
    # hair: cap + long back + sides
    m.ellipsoid(head_c + (-0.012, 0, 0.022), (0.098, 0.094, 0.105), HAIR, 22, 14,
                frame=None)
    # cut the front of the cap: overlay a skin face patch slightly in front (simple trick)
    m.ellipsoid(head_c + (0.022, 0, -0.012), (0.081, 0.078, 0.092), SKIN, 20, 12)
    m.ellipsoid(head_c + (-0.06, 0, -0.12), (0.06, 0.1, 0.16), HAIR, 16, 10)      # long hair behind
    for s in (1, -1):
        m.ellipsoid(head_c + (-0.005, 0.078 * s, -0.08), (0.035, 0.03, 0.12), HAIR, 12, 8)
    # beard
    m.ellipsoid(head_c + (0.06, 0, -0.085), (0.05, 0.065, 0.06), BEARD, 14, 10)
    m.ellipsoid(head_c + (0.074, 0, -0.04), (0.02, 0.05, 0.012), BEARD, 10, 6)   # moustache

    # arms (sleeves wide white, hands skin)
    sh_z = top - 0.08
    for side in (1, -1):
        key = 'L' if side > 0 else 'R'
        sh = np.array([0.0 + lean * 0.12, 0.205 * side, sh_z])
        upa = pose.get('up' + key, 0.0)        # raise angle (rad) forward/up
        out = pose.get('out' + key, 0.06)       # abduction
        swing = pose.get('swing', 0.0) * math.sin(2 * math.pi * ph + (math.pi if side > 0 else 0))
        el = pose.get('el' + key, 0.35)
        d_up = np.array([0, 0, -1.0])
        R1 = rot_axis((0, 1, 0), -(upa + swing)) @ rot_axis((1, 0, 0), out * side)
        elbow = sh + R1 @ d_up * 0.31
        R2 = rot_axis((0, 1, 0), -(upa + swing + el)) @ rot_axis((1, 0, 0), out * side * 0.6)
        hand = elbow + R2 @ d_up * 0.29
        m.capsule(sh, elbow, 0.052, 0.056, SLEEVE, 14)
        wrist = hand - (hand - elbow) * 0.22
        m.capsule(elbow, wrist, 0.056, 0.072, SLEEVE, 14)
        m.capsule(wrist, hand, 0.03, 0.036, SKIN, 10)
        m.ellipsoid(hand + (hand - elbow) * 0.08, (0.04, 0.03, 0.045), SKIN, 12, 8)
    return m, head_c

# ------------------------------------------------------------- rendering ---
def raster(mesh_t, width, height, proj, attrs=True):
    depth = np.full((height, width), -1e9)
    mat = np.zeros((height, width), np.int16)
    pos = np.zeros((height, width, 3)); nrm = np.zeros((height, width, 3))
    for (a, b, c, na, nb, nc, m) in mesh_t:
        P = np.stack([a, b, c]); xs, ys, ds = proj(P)
        x0 = int(max(0, math.floor(xs.min()))); x1 = int(min(width - 1, math.ceil(xs.max())))
        y0 = int(max(0, math.floor(ys.min()))); y1 = int(min(height - 1, math.ceil(ys.max())))
        if x0 > x1 or y0 > y1: continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        ins = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not ins.any(): continue
        dd = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sub = depth[y0:y1 + 1, x0:x1 + 1]; upd = ins & (dd > sub)
        if not upd.any(): continue
        sub[upd] = dd[upd]
        if attrs:
            mat[y0:y1 + 1, x0:x1 + 1][upd] = m
            for k in range(3):
                pos[y0:y1 + 1, x0:x1 + 1, k][upd] = (w0 * a[k] + w1 * b[k] + w2 * c[k])[upd]
                nrm[y0:y1 + 1, x0:x1 + 1, k][upd] = (w0 * na[k] + w1 * nb[k] + w2 * nc[k])[upd]
    return depth, mat, pos, nrm

_noise = {}
def noise(shape, cell, seed):
    key = (shape, cell, seed)
    if key in _noise: return _noise[key]
    r = np.random.default_rng(seed)
    gh, gw = shape[0] // cell + 2, shape[1] // cell + 2
    g = r.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((gw * cell, gh * cell), Image.BICUBIC)
    v = np.asarray(im, np.float32)[:shape[0], :shape[1]] / 255.0
    _noise[key] = v; return v

DIRS = [(0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]

def render_frame(pose, dir_id, glow=0.0, fade=1.0, t=0.0, burst=0.0, bless=0.0):
    mesh, head_local = build(pose)
    dx, dy = DIRS[dir_id]
    ang = math.atan2(dy, dx)
    R = rotz(ang) * 1.0
    S = M
    WS, HS = CW * SS, CH * SS
    tris = []
    for (a, b, c, na, nb, nc, mm) in mesh.t:
        tris.append((R @ a * S, R @ b * S, R @ c * S, R @ na, R @ nb, R @ nc, mm))
    def proj(P):
        sx = ((P[:, 0] - P[:, 1]) * (TILE_W / 2) + FX) * SS
        sy = ((P[:, 0] + P[:, 1]) * (TILE_H / 2) - P[:, 2] * ZS + FY) * SS
        d = P[:, 0] + P[:, 1] + P[:, 2] * CAMZ
        return sx, sy, d
    depth, mat, pos, nrm = raster(tris, WS, HS, proj)
    cov = mat > 0
    n = nrm / np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-6)
    alb = np.zeros((HS, WS, 3), np.float32); spk = np.zeros((HS, WS), np.float32)
    for k, v in ALB.items():
        mk = mat == k
        alb[mk] = np.array(v, np.float32) / 255
        spk[mk] = SPEC.get(k, 0.05)
    N1 = noise((HS, WS), 9 * SS, 3); N2 = noise((HS, WS), 2 * SS, 5)
    # smooth diagonal sash (left shoulder -> right hip) painted in local coordinates
    loc = (pos.reshape(-1, 3) / S) @ R          # == R^T applied to each point
    loc = loc.reshape(HS, WS, 3)
    z0f = pose.get('float', 0.0)
    lz = loc[..., 2] - z0f
    sa = np.degrees(np.arctan2(loc[..., 1], loc[..., 0] - pose.get('_hemdx', 0.0) * 0))
    line = 95 - (1.42 - lz) / (1.42 - 0.55) * 160
    width = 22 + 10 * (lz - 0.55)
    sash = (mat == ROBE) & (lz > 0.5) & (lz < 1.43) & (np.abs(sa - line) < width) & (sa > -105) & (sa < 112)
    alb[sash] = np.array(ALB[MANTLE], np.float32) / 255
    border = (mat == ROBE) & (lz > 0.5) & (lz < 1.43) & (np.abs(np.abs(sa - line) - width) < 2.2) & (sa > -105) & (sa < 112)
    alb[border] = np.array(ALB[GOLD], np.float32) / 255
    spk[border] = 0.6
    # cloth folds: vertical streaks on robe/mantle
    cloth = (mat == ROBE) | (mat == MANTLE) | (mat == SLEEVE)
    ang_world = np.arctan2(pos[..., 1], pos[..., 0])
    folds = 0.5 + 0.5 * np.sin(ang_world * 14 + pos[..., 2] * 2.0)
    alb[cloth] *= (0.78 + 0.26 * folds[cloth] ** 1.5 + 0.06 * N1[cloth])[..., None]
    hairm = (mat == HAIR) | (mat == BEARD)
    strands = 0.5 + 0.5 * np.sin((pos[..., 0] * 40 + pos[..., 1] * 90 + pos[..., 2] * 25))
    alb[hairm] *= (0.8 + 0.3 * strands[hairm] * N2[hairm] + 0.1)[..., None]
    alb[mat == GOLD] *= (0.9 + 0.2 * N2[mat == GOLD])[..., None]
    ndl = np.clip((n * LIGHT).sum(2), 0, 1)
    amb = np.array([0.62, 0.64, 0.82], np.float32)
    sun = np.array([1.08, 1.0, 0.9], np.float32)
    light = amb * (0.6 + 0.4 * np.clip(n[..., 2], 0, 1))[..., None] + sun * (ndl * 0.75)[..., None]
    col = alb * light
    Hh = LIGHT + CAMN; Hh /= np.linalg.norm(Hh)
    col += ((np.clip((n * Hh).sum(2), 0, 1) ** 30) * spk)[..., None] * np.array([1, 0.95, 0.8])
    # divine rim light (toward camera edges)
    rim = (1 - np.clip((n * CAMN).sum(2), 0, 1)) ** 3
    col += (rim * 0.35)[..., None] * np.array([1.0, 0.92, 0.6]) * cov[..., None]
    col = np.clip(col, 0, 1)
    # soft dark outline
    edge = cov & ~(np.roll(cov, 1, 0) & np.roll(cov, -1, 0) & np.roll(cov, 1, 1) & np.roll(cov, -1, 1))
    col[edge] = col[edge] * 0.55 + np.array([0.18, 0.16, 0.3]) * 0.45
    alpha = cov.astype(np.float32) * fade

    # ---- compose layers: aura glow + halo + cloud, then figure
    base = np.zeros((HS, WS, 4), np.float32)
    # cloud of light under the feet
    cloud = Image.new('L', (WS, HS), 0); cd = ImageDraw.Draw(cloud)
    rr = np.random.default_rng(int(t * 1000) % 100000 + dir_id)
    for i in range(34):
        a = rr.random() * 2 * math.pi; r = (0.35 + 0.65 * rr.random())
        ex = FX * SS + math.cos(a + t * 2 * math.pi) * 52 * SS * r
        ey = (FY - 6) * SS + math.sin(a + t * 2 * math.pi) * 22 * SS * r
        s = (13 + 16 * rr.random()) * SS
        cd.ellipse((ex - s, ey - s * 0.7, ex + s, ey + s * 0.7), fill=int(120 + 90 * rr.random()))
    cloud = np.asarray(cloud.filter(ImageFilter.GaussianBlur(5 * SS)), np.float32) / 255
    cl_col = np.array([1.0, 0.96, 0.82])
    # aura from figure alpha
    aura = np.asarray(Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9 * SS)), np.float32) / 255
    aura = np.clip(aura * (1.3 + glow), 0, 1) * 0.55
    # halo behind head (screen space)
    hc = R @ head_local * S
    hsx = ((hc[0] - hc[1]) * (TILE_W / 2) + FX) * SS
    hsy = ((hc[0] + hc[1]) * (TILE_H / 2) - hc[2] * ZS + FY) * SS
    back = -np.array([dx, dy]) / math.hypot(dx, dy)          # behind the head
    bsx = (back[0] - back[1]) * 0.5 * 9 * SS; bsy = (back[0] + back[1]) * 0.25 * 9 * SS
    halo = Image.new('L', (WS, HS), 0); hd = ImageDraw.Draw(halo)
    HR = 26 * SS
    cx, cy = hsx + bsx, hsy + bsy - 6 * SS
    hd.ellipse((cx - HR, cy - HR, cx + HR, cy + HR), fill=255)
    halo_disc = np.asarray(halo.filter(ImageFilter.GaussianBlur(1.2 * SS)), np.float32) / 255
    ring = Image.new('L', (WS, HS), 0); rd2 = ImageDraw.Draw(ring)
    rd2.ellipse((cx - HR, cy - HR, cx + HR, cy + HR), outline=255, width=int(3.2 * SS))
    halo_ring = np.asarray(ring.filter(ImageFilter.GaussianBlur(0.8 * SS)), np.float32) / 255
    halo_glow = np.asarray(halo.filter(ImageFilter.GaussianBlur(10 * SS)), np.float32) / 255
    # rays inside the halo
    yy, xx = np.mgrid[0:HS, 0:WS]
    ra = np.arctan2(yy - cy, xx - cx)
    rays = (0.5 + 0.5 * np.cos(ra * 12 + t * 3)) ** 4
    # light burst (fight) / blessing sparkle
    bst = np.zeros((HS, WS), np.float32)
    if burst > 0 or bless > 0:
        hand_pts = pose.get('_hands', [])
    # accumulate
    def over(dst, rgb, a):
        a = np.clip(a, 0, 1)[..., None]
        dst[..., :3] = dst[..., :3] * (1 - a) + np.asarray(rgb) * a
        dst[..., 3:4] = dst[..., 3:4] * (1 - a) + a
    over(base, cl_col, np.clip(cloud * 1.7, 0, 1) * 0.95 * fade)
    over(base, np.array([1.0, 0.9, 0.55]), aura * fade)
    over(base, np.array([1.0, 0.86, 0.4]), halo_glow * 0.55 * fade)
    halo_rgb = np.dstack([np.full((HS, WS), 1.0), 0.88 + 0.1 * rays, 0.5 + 0.35 * rays])
    hd_a = halo_disc * (0.55 + 0.3 * rays) * fade
    a3 = hd_a[..., None]
    base[..., :3] = base[..., :3] * (1 - a3) + halo_rgb * a3
    base[..., 3:4] = base[..., 3:4] * (1 - a3) + a3
    over(base, np.array([0.95, 0.72, 0.22]), halo_ring * fade)
    if burst > 0:
        # radiant burst around the raised hands (top of figure)
        bx_, by_ = FX * SS, (FY - HEIGHT_PX * 1.05) * SS
        d = np.hypot(xx - bx_, yy - by_)
        star = (0.5 + 0.5 * np.cos(np.arctan2(yy - by_, xx - bx_) * 8)) ** 6
        b = np.exp(-(d / (38 * SS * burst + 1)) ** 2) * (0.7 + 0.6 * star)
        over(base, np.array([1.0, 0.97, 0.8]), b * burst)
    # figure on top
    over(base, col, alpha)
    if bless > 0:
        sp = np.random.default_rng(int(t * 997) % 9999).random((HS, WS)) > 0.9993
        spi = np.asarray(Image.fromarray((sp * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
        mask = np.hypot(xx - FX * SS, yy - (FY - 120) * SS) < 90 * SS
        over(base, np.array([1, 0.95, 0.7]), spi * 3 * bless * mask)
    img = base
    # downsample (premultiplied)
    pm = img.copy(); pm[..., :3] *= pm[..., 3:4]
    big = Image.fromarray((np.clip(pm, 0, 1) * 255).astype(np.uint8), 'RGBA')
    return big

def unpremul(im):
    a = np.asarray(im, np.float32) / 255
    rgb = a[..., :3] / np.maximum(a[..., 3:4], 1e-4)
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a[..., 3:4]]) * 255).astype(np.uint8), 'RGBA')

def poses(kind, i, n):
    f = i / n
    if kind == 'walk':
        return dict(walk=1.0, phase=f, swing=0.16, upL=0.12, upR=0.12, elL=0.55, elR=0.55), dict(t=f)
    if kind == 'fight':
        # raise both arms, push light forward, back down
        k = math.sin(math.pi * f)
        return dict(walk=0, upL=0.4 + 2.3 * k, upR=0.4 + 2.3 * k, outL=0.25 + 0.2 * k, outR=0.25 + 0.2 * k,
                    elL=0.5 - 0.4 * k, elR=0.5 - 0.4 * k, lean=-0.1 * k), dict(t=f, burst=max(0, (k - 0.5) * 2), glow=k)
    if kind == 'bless':
        k = min(1.0, f * 3) if f < 0.8 else (1 - f) * 5
        return dict(walk=0, upR=1.6 * k + 0.1, elR=1.4 * k + 0.3, outR=0.2, upL=0.15, elL=0.5), dict(t=f, bless=k, glow=0.5 * k)
    if kind == 'disappear':
        return dict(walk=0, float=0.6 * f, upL=0.4 * f, upR=0.4 * f), dict(t=f, fade=max(0.0, 1 - f * 1.1), glow=f * 2)
    raise ValueError(kind)

SIZES = (('60', 1.0), ('45', 0.75), ('30', 0.5), ('15', 0.25))

if __name__ == '__main__':
    out = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else 'preview'
    os.makedirs(out, exist_ok=True)
    if mode == 'preview':
        cells = []
        for d in range(8):
            p, kw = poses('walk', 2, 16)
            cells.append(unpremul(render_frame(p, d, **kw).resize((CW, CH), Image.LANCZOS)))
        p, kw = poses('fight', 8, 16); cells.append(unpremul(render_frame(p, 3, **kw).resize((CW, CH), Image.LANCZOS)))
        p, kw = poses('bless', 6, 16); cells.append(unpremul(render_frame(p, 3, **kw).resize((CW, CH), Image.LANCZOS)))
        sheet = Image.new('RGBA', (CW * 5, CH * 2), (110, 140, 90, 255))
        for i, c in enumerate(cells):
            sheet.paste(c, ((i % 5) * CW, (i // 5) * CH), c)
        sheet.save(os.path.join(out, 'jesus_preview.png'))
        print('preview saved')
    else:
        # full render: kind, count; strips per direction, all sizes
        plan = [('walk', 16, 8), ('fight', 16, 8), ('bless', 16, 8), ('disappear', 20, 1)]
        for kind, cnt, nd in plan:
            for d in range(nd):
                dd = d if nd == 8 else 3
                frames = []
                for i in range(cnt):
                    p, kw = poses(kind, i, cnt)
                    frames.append(render_frame(p, dd, **kw).resize((CW, CH), Image.LANCZOS))
                for sname, sc in SIZES:
                    w, h = int(round(CW * sc)), int(round(CH * sc))
                    strip = Image.new('RGBA', (w * cnt, h), (0, 0, 0, 0))
                    for i, fr in enumerate(frames):
                        f2 = fr if sc == 1.0 else fr.resize((w, h), Image.LANCZOS)
                        strip.paste(unpremul(f2), (i * w, 0))
                    strip.save(os.path.join(out, f'jesus_{kind}_{d}_{sname}.png'))
                print('done', kind, d, flush=True)

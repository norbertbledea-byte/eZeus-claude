# Procedural isometric renderer for the "Church of Jesus" building (eZeus, 4x4 tiles).
# World: u = tile x (screen down-right), v = tile y (screen down-left), z = up (tile units).
import math, sys
import numpy as np
from PIL import Image, ImageFilter

TILE_W, TILE_H = 120, 60          # s60 tile
ZS = 52.0                          # screen px per vertical tile unit (s60)
SS = 3                             # supersampling
SPAN = 6
K = 1.5                            # scale of the 4x4 design onto 6x6
W = SPAN * TILE_W                  # 480
TOP = 420                          # head room above the footprint
H = SPAN * TILE_H + TOP            # 540
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- geometry ---
tris = []   # (p0,p1,p2, n0,n1,n2, mat, obj)
OBJ = [0]
def newobj():
    OBJ[0] += 1
    return OBJ[0]

def tri(a, b, c, mat, obj, na=None, nb=None, nc=None):
    a, b, c = np.array(a, float) * K, np.array(b, float) * K, np.array(c, float) * K
    if na is None:
        n = np.cross(b - a, c - a)
        l = np.linalg.norm(n)
        if l < 1e-12: return
        n = n / l
        na = nb = nc = n
    tris.append((a, b, c, np.array(na, float), np.array(nb, float), np.array(nc, float), mat, obj))

def quad(a, b, c, d, mat, obj):
    tri(a, b, c, mat, obj); tri(a, c, d, mat, obj)

def box(u0, v0, z0, u1, v1, z1, mat, obj=None, top=True, mat_top=None):
    obj = obj or newobj()
    p = lambda u, v, z: (u, v, z)
    # +u face, +v face, -u, -v, top  (outward ccw normals)
    quad(p(u1, v0, z0), p(u1, v1, z0), p(u1, v1, z1), p(u1, v0, z1), mat, obj)
    quad(p(u1, v1, z0), p(u0, v1, z0), p(u0, v1, z1), p(u1, v1, z1), mat, obj)
    quad(p(u0, v1, z0), p(u0, v0, z0), p(u0, v0, z1), p(u0, v1, z1), mat, obj)
    quad(p(u0, v0, z0), p(u1, v0, z0), p(u1, v0, z1), p(u0, v0, z1), mat, obj)
    if top:
        quad(p(u0, v0, z1), p(u1, v0, z1), p(u1, v1, z1), p(u0, v1, z1), mat_top or mat, obj)
    return obj

def cylinder(cu, cv, z0, z1, r, mat, seg=40, obj=None, cap=True, mat_cap=None):
    obj = obj or newobj()
    for i in range(seg):
        a0 = 2 * math.pi * i / seg; a1 = 2 * math.pi * (i + 1) / seg
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        P = lambda c, s, z: (cu + r * c, cv + r * s, z)
        n0, n1 = (c0, s0, 0), (c1, s1, 0)
        tri(P(c0, s0, z0), P(c1, s1, z0), P(c1, s1, z1), mat, obj, n0, n1, n1)
        tri(P(c0, s0, z0), P(c1, s1, z1), P(c0, s0, z1), mat, obj, n0, n1, n0)
        if cap:
            tri((cu, cv, z1), P(c0, s0, z1), P(c1, s1, z1), mat_cap or mat, obj)
    return obj

def dome(cu, cv, z0, r, hz, mat, seg=48, rings=18, obj=None, onion=0.0):
    """Hemisphere (scaled height hz) - onion>0 gives a slight Byzantine bulge."""
    obj = obj or newobj()
    def pt(i, j):
        a = 2 * math.pi * i / seg
        t = (math.pi / 2) * j / rings
        rr = r * math.cos(t) * (1 + onion * math.sin(2 * t))
        z = z0 + hz * math.sin(t)
        # normal of ellipsoid approx
        n = np.array([math.cos(t) * math.cos(a) / r, math.cos(t) * math.sin(a) / r, math.sin(t) / hz])
        n /= np.linalg.norm(n)
        return (cu + rr * math.cos(a), cv + rr * math.sin(a), z), n
    for i in range(seg):
        for j in range(rings):
            (a, na), (b, nb) = pt(i, j), pt(i + 1, j)
            (c, nc), (d, nd) = pt(i + 1, j + 1), pt(i, j + 1)
            tri(a, b, c, mat, obj, na, nb, nc)
            tri(a, c, d, mat, obj, na, nc, nd)
    return obj

def barrel(u0, u1, v0, v1, zb, hz, mat, seg=24, obj=None, mat_end=None):
    """Flattened barrel vault running along v, spanning u0..u1, springing at zb."""
    obj = obj or newobj()
    cu, r = (u0 + u1) / 2, (u1 - u0) / 2
    def P(k, v):
        t = math.pi * k / seg
        return (cu + r * math.cos(t), v, zb + hz * math.sin(t))
    def N(k):
        t = math.pi * k / seg
        n = np.array([math.cos(t) / r, 0, math.sin(t) / hz]); return n / np.linalg.norm(n)
    for k in range(seg):
        tri(P(k, v0), P(k + 1, v0), P(k + 1, v1), mat, obj, N(k), N(k + 1), N(k + 1))
        tri(P(k, v0), P(k + 1, v1), P(k, v1), mat, obj, N(k), N(k + 1), N(k))
        # gable ends (front v1 and back v0) - flat half-ellipses
        tri((cu, v1, zb), P(k + 1, v1), P(k, v1), mat_end or mat, obj, (0, 1, 0), (0, 1, 0), (0, 1, 0))
        tri((cu, v0, zb), P(k, v0), P(k + 1, v0), mat_end or mat, obj, (0, -1, 0), (0, -1, 0), (0, -1, 0))
    return obj

def cone(cu, cv, z0, z1, r, mat, seg=28, obj=None, bulge=0.0, wobble=0.0):
    """Cypress: tall bulged cone."""
    obj = obj or newobj()
    rings = 14
    def pt(i, j):
        a = 2 * math.pi * i / seg
        t = j / rings
        rr = r * (math.sin(math.pi * (0.15 + 0.85 * t)) ** 0.8) * (1 - t) ** 0.35 if j < rings else 0.0
        rr *= 1 + wobble * math.sin(5 * a + 3 * j)
        z = z0 + (z1 - z0) * t
        n = np.array([math.cos(a), math.sin(a), 0.35]); n /= np.linalg.norm(n)
        return (cu + rr * math.cos(a), cv + rr * math.sin(a), z), n
    for i in range(seg):
        for j in range(rings):
            (a, na), (b, nb) = pt(i, j), pt(i + 1, j)
            (c, nc), (d, nd) = pt(i + 1, j + 1), pt(i, j + 1)
            tri(a, b, c, mat, obj, na, nb, nc)
            tri(a, c, d, mat, obj, na, nc, nd)
    return obj

def sphere(cu, cv, cz, r, mat, seg=24, rings=12, obj=None, sq=1.0):
    obj = obj or newobj()
    def pt(i, j):
        a = 2 * math.pi * i / seg
        t = math.pi * j / rings - math.pi / 2
        n = np.array([math.cos(t) * math.cos(a), math.cos(t) * math.sin(a), math.sin(t)])
        return (cu + r * n[0], cv + r * n[1], cz + r * sq * n[2]), n
    for i in range(seg):
        for j in range(rings):
            (a, na), (b, nb) = pt(i, j), pt(i + 1, j)
            (c, nc), (d, nd) = pt(i + 1, j + 1), pt(i, j + 1)
            tri(a, b, c, mat, obj, na, nb, nc)
            tri(a, c, d, mat, obj, na, nc, nd)
    return obj

def cross(cu, cv, z0, h, mat, obj=None):
    """Golden cross facing the viewer diagonal (+u+v), with ball at the foot."""
    obj = obj or newobj()
    t = h * 0.085                      # bar thickness
    arm = h * 0.36
    # vertical bar along z; horizontal bar along (u - v) direction so it reads frontally
    # build in local frame: e = (1,-1)/sqrt2 is screen-horizontal
    e = np.array([1, -1, 0]) / math.sqrt(2)
    f = np.array([1, 1, 0]) / math.sqrt(2)
    c0 = np.array([cu, cv, z0])
    def bx(e0, e1, f0, f1, z_0, z_1):
        pts = lambda a, b, z: tuple(c0 + e * a + f * b + np.array([0, 0, z]))
        P = [pts(e0, f0, z_0), pts(e1, f0, z_0), pts(e1, f1, z_0), pts(e0, f1, z_0),
             pts(e0, f0, z_1), pts(e1, f0, z_1), pts(e1, f1, z_1), pts(e0, f1, z_1)]
        F = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
        for a, b, c, d in F:
            quad(P[a], P[b], P[c], P[d], mat, obj)
    bx(-t / 2, t / 2, -t / 2, t / 2, 0, h)
    bx(-arm, arm, -t / 2, t / 2, h * 0.62, h * 0.62 + t)
    sphere(cu, cv, z0, t * 1.15, mat, obj=obj, seg=16, rings=8)
    return obj

# ---------------------------------------------------------------- materials --
M_GRASS, M_PAVE, M_STONE, M_WALL, M_ROOF, M_DOME, M_GOLD, M_DRUM, M_TREE, M_BUSH, \
    M_BLUE, M_COL, M_TOWER, M_FLOWER, M_PATH = range(1, 16)

# ---------------------------------------------------------------- scene -----
G = newobj()
quad((0, 0, 0), (4, 0, 0), (4, 4, 0), (0, 4, 0), M_GRASS, G)  # scaled by K
# marble plaza and path to the front edge
P1 = newobj()
quad((0.35, 0.3, 0.004), (3.7, 0.3, 0.004), (3.7, 3.75, 0.004), (0.35, 3.75, 0.004), M_PAVE, P1)
quad((1.55, 3.75, 0.004), (2.45, 3.75, 0.004), (2.6, 4.0, 0.004), (1.4, 4.0, 0.004), M_PATH, P1)

# stepped marble platform (krepidoma)
box(0.6, 0.45, 0.0, 3.4, 3.45, 0.07, M_STONE)
box(0.7, 0.55, 0.07, 3.3, 3.35, 0.14, M_STONE)
# front steps to the door
box(1.6, 3.35, 0.0, 2.4, 3.62, 0.045, M_STONE)
box(1.65, 3.35, 0.045, 2.35, 3.5, 0.095, M_STONE)

NU0, NU1, NV0, NV1 = 0.9, 3.1, 0.75, 3.05     # nave
WALL_H = 1.38
Z0 = 0.14
nave = box(NU0, NV0, Z0, NU1, NV1, Z0 + WALL_H, M_WALL, top=False)
# cornice band
box(NU0 - 0.04, NV0 - 0.04, Z0 + WALL_H, NU1 + 0.04, NV1 + 0.04, Z0 + WALL_H + 0.07, M_GOLD, mat_top=M_WALL)
# plinth band
box(NU0 - 0.03, NV0 - 0.03, Z0, NU1 + 0.03, NV1 + 0.03, Z0 + 0.1, M_BLUE)
# barrel vault roof
barrel(NU0 - 0.02, NU1 + 0.02, NV0 - 0.04, NV1 + 0.04, Z0 + WALL_H + 0.07, 0.42, M_ROOF, mat_end=M_WALL)
ROOF_TOP = Z0 + WALL_H + 0.07 + 0.42

# apse at the back (semicircle on -v side)
cylinder(2.0, NV0, Z0, Z0 + 0.9, 0.62, M_WALL, seg=40, cap=False)
dome(2.0, NV0, Z0 + 0.9, 0.62, 0.38, M_DOME, seg=40, rings=10)

# central drum + dome (sits on the vault crown)
DU, DV = 2.0, 1.75
DR = 0.6
drum_z0 = ROOF_TOP - 0.18
drum_z1 = drum_z0 + 0.58
box(DU - 0.7, DV - 0.7, ROOF_TOP - 0.25, DU + 0.7, DV + 0.7, ROOF_TOP - 0.02, M_WALL)   # square base
cylinder(DU, DV, drum_z0, drum_z1, DR, M_DRUM, seg=48, cap=False)
cylinder(DU, DV, drum_z1, drum_z1 + 0.06, DR + 0.05, M_GOLD, seg=48)
dome(DU, DV, drum_z1 + 0.06, DR + 0.02, 0.62, M_DOME, seg=56, rings=22, onion=0.05)
dome_top = drum_z1 + 0.06 + 0.62
cylinder(DU, DV, dome_top - 0.03, dome_top + 0.12, 0.1, M_GOLD, seg=20)
sphere(DU, DV, dome_top + 0.15, 0.07, M_GOLD)
cross(DU, DV, dome_top + 0.18, 0.95, M_GOLD)

# bell tower over the front-left corner
TU0, TU1, TV0, TV1 = 0.78, 1.5, 2.45, 3.17
TH = 2.75
tower = box(TU0, TV0, Z0, TU1, TV1, Z0 + TH, M_TOWER, top=False)
box(TU0 - 0.04, TV0 - 0.04, Z0 + 1.6, TU1 + 0.04, TV1 + 0.04, Z0 + 1.67, M_GOLD)  # band
box(TU0 - 0.05, TV0 - 0.05, Z0 + TH, TU1 + 0.05, TV1 + 0.05, Z0 + TH + 0.07, M_GOLD, mat_top=M_WALL)
tcu, tcv = (TU0 + TU1) / 2, (TV0 + TV1) / 2
cylinder(tcu, tcv, Z0 + TH + 0.07, Z0 + TH + 0.22, 0.3, M_WALL, seg=32, cap=False)
dome(tcu, tcv, Z0 + TH + 0.22, 0.31, 0.36, M_DOME, seg=36, rings=14, onion=0.06)
sphere(tcu, tcv, Z0 + TH + 0.6, 0.05, M_GOLD)
cross(tcu, tcv, Z0 + TH + 0.62, 0.55, M_GOLD)

# porch columns flanking the door
for cu in (1.72, 2.28):
    cylinder(cu, NV1 + 0.18, Z0, Z0 + 0.78, 0.055, M_COL, seg=18)
    box(cu - 0.08, NV1 + 0.10, Z0 + 0.78, cu + 0.08, NV1 + 0.26, Z0 + 0.84, M_GOLD)
    box(cu - 0.08, NV1 + 0.10, Z0, cu + 0.08, NV1 + 0.26, Z0 + 0.05, M_STONE)
# porch lintel + small blue pediment-arch
box(1.62, NV1, Z0 + 0.84, 2.38, NV1 + 0.28, Z0 + 0.92, M_WALL, mat_top=M_GOLD)
barrel(1.62, 2.38, NV1, NV1 + 0.28, Z0 + 0.92, 0.2, M_DOME, seg=16, mat_end=M_GOLD)

# cypress trees and bushes
for (cu, cv, h) in ((0.42, 0.55, 1.9), (3.55, 0.5, 2.1), (0.45, 1.25, 1.55), (3.6, 1.3, 1.7)):
    cone(cu, cv, 0.0, h, 0.22, M_TREE, wobble=0.08)
for (cu, cv, r) in ((3.55, 3.55, 0.22), (3.65, 3.1, 0.17), (0.5, 3.6, 0.2), (1.25, 3.7, 0.13), (2.8, 3.72, 0.13)):
    sphere(cu, cv, r * 0.7, r, M_BUSH, sq=0.8)
for (cu, cv) in ((3.62, 2.2), (3.62, 2.55), (3.6, 1.85), (0.42, 2.0), (0.42, 2.4), (0.45, 2.85), (2.95, 3.7), (1.05, 3.72)):
    sphere(cu, cv, 0.05, 0.1, M_FLOWER, sq=0.6)

print('triangles:', len(tris))

# ------------------------------------------------------------ projection ----
CAM = np.array([1.0, 1.0, 2 * (TILE_H / 2) / ZS])        # view direction toward camera
LIGHT = np.array([-0.35, 0.95, 1.25]); LIGHT /= np.linalg.norm(LIGHT)

def to_screen(p, s=SS):
    sx = ((p[..., 0] - p[..., 1]) * (TILE_W / 2) + W / 2) * s
    sy = ((p[..., 0] + p[..., 1]) * (TILE_H / 2) - p[..., 2] * ZS + TOP) * s
    d = p[..., 0] + p[..., 1] + p[..., 2] * CAM[2]
    return sx, sy, d

# light-space basis for shadow map
lz = LIGHT
lx = np.cross([0, 0, 1], lz); lx /= np.linalg.norm(lx)
ly = np.cross(lz, lx)
SM = 2048
def to_light(p):
    return (p @ lx) , (p @ ly), (p @ lz)

def raster(width, height, proj, want_attr=True):
    depth = np.full((height, width), -1e9)
    if want_attr:
        mat = np.zeros((height, width), np.int16)
        obj = np.zeros((height, width), np.int16)
        pos = np.zeros((height, width, 3))
        nrm = np.zeros((height, width, 3))
    for (a, b, c, na, nb, nc, m, o) in tris:
        P = np.stack([a, b, c])
        xs, ys, ds = proj(P)
        x0 = int(max(0, math.floor(xs.min()))); x1 = int(min(width - 1, math.ceil(xs.max())))
        y0 = int(max(0, math.floor(ys.min()))); y1 = int(min(height - 1, math.ceil(ys.max())))
        if x0 > x1 or y0 > y1: continue
        den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
        if abs(den) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / den
        w1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / den
        w2 = 1 - w0 - w1
        inside = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not inside.any(): continue
        dd = w0 * ds[0] + w1 * ds[1] + w2 * ds[2]
        sub = depth[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (dd > sub)
        if not upd.any(): continue
        sub[upd] = dd[upd]
        if want_attr:
            mat[y0:y1 + 1, x0:x1 + 1][upd] = m
            obj[y0:y1 + 1, x0:x1 + 1][upd] = o
            for k in range(3):
                pos[y0:y1 + 1, x0:x1 + 1, k][upd] = (w0 * a[k] + w1 * b[k] + w2 * c[k])[upd]
                nrm[y0:y1 + 1, x0:x1 + 1, k][upd] = (w0 * na[k] + w1 * nb[k] + w2 * nc[k])[upd]
    if want_attr:
        return depth, mat, obj, pos, nrm
    return depth

# shadow map extents
allp = np.array([t[i] for t in tris for i in range(3)])
LX, LY, LZ = to_light(allp)
lxmin, lxmax, lymin, lymax = LX.min(), LX.max(), LY.min(), LY.max()
lscale = (SM - 4) / max(lxmax - lxmin, lymax - lymin)
def lproj(P):
    X, Y, Z = to_light(P)
    return (X - lxmin) * lscale + 2, (lymax - Y) * lscale + 2, Z
print('shadow map...')
sdepth = raster(SM, SM, lproj, want_attr=False)
print('main pass...')
WS, HS = W * SS, H * SS
depth, mat, obj, pos, nrm = raster(WS, HS, lambda P: to_screen(P))
cov = mat > 0

# ------------------------------------------------------------ shading -------
def vnoise(shape, cell, seed):
    r = np.random.default_rng(seed)
    gh, gw = shape[0] // cell + 2, shape[1] // cell + 2
    g = r.random((gh, gw)).astype(np.float32)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize((gw * cell, gh * cell), Image.BICUBIC)
    return np.asarray(im, np.float32)[:shape[0], :shape[1]] / 255.0

def fbm(shape, seed, cells=(64, 24, 9, 3)):
    acc = np.zeros(shape, np.float32); amp = 1.0; tot = 0
    for i, c in enumerate(cells):
        acc += amp * vnoise(shape, max(1, c * SS // 2), seed + i); tot += amp; amp *= 0.55
    return acc / tot

N1 = fbm((HS, WS), 11)
N2 = fbm((HS, WS), 23, (12, 5, 2))
N3 = vnoise((HS, WS), 1, 99)  # per-pixel grain

n = nrm / np.maximum(np.linalg.norm(nrm, axis=2, keepdims=True), 1e-6)
ndl = np.clip((n * LIGHT).sum(2), 0, 1)

# shadows
X, Y, Z = to_light(pos.reshape(-1, 3))
sx = np.clip(((X - lxmin) * lscale + 2).astype(int), 0, SM - 1)
sy = np.clip(((lymax - Y) * lscale + 2).astype(int), 0, SM - 1)
occ = sdepth[sy, sx] > Z + 0.012
shadow = (~occ).reshape(HS, WS).astype(np.float32)
shadow = np.asarray(Image.fromarray((shadow * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2 * SS)), np.float32) / 255
shadow = np.where(cov, shadow, 1)

U, V, Zw = pos[..., 0] / K, pos[..., 1] / K, pos[..., 2] / K
albedo = np.zeros((HS, WS, 3), np.float32)
spec_k = np.zeros((HS, WS), np.float32)
emiss = np.zeros((HS, WS, 3), np.float32)

def setm(mask, rgb):
    albedo[mask] = np.array(rgb, np.float32) / 255.0

def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]

# grass / dry ground like the game's sandy meadow
m = mat == M_GRASS
g1 = np.array([196, 178, 96]) / 255; g2 = np.array([132, 140, 64]) / 255; g3 = np.array([214, 196, 130]) / 255
t = np.clip(N1 * 1.6 - 0.35, 0, 1)
col = mix(np.broadcast_to(g1, (HS, WS, 3)), np.broadcast_to(g2, (HS, WS, 3)), t)
col = mix(col, np.broadcast_to(g3, (HS, WS, 3)), np.clip(N2 * 2 - 1.2, 0, 1))
col *= (0.88 + 0.24 * N3)[..., None]
albedo[m] = col[m]

# marble paving slabs
for mm, cell in ((M_PAVE, 0.22), (M_PATH, 0.16)):
    m = mat == mm
    iu, iv = np.floor(U / cell), np.floor(V / cell + 0.5 * (np.floor(U / cell) % 2))
    fu, fv = U / cell - iu, (V / cell + 0.5 * (np.floor(U / cell) % 2)) - iv
    h = (np.sin(iu * 12.9898 + iv * 78.233) * 43758.5453) % 1.0
    base = np.array([236, 226, 202]) / 255
    tint = np.stack([0.96 + 0.06 * h, 0.95 + 0.05 * h, 0.92 + 0.06 * (1 - h)], -1)
    col = base * tint * (0.93 + 0.12 * N2)[..., None]
    grout = (np.minimum(np.minimum(fu, 1 - fu), np.minimum(fv, 1 - fv)) < 0.06)
    col[grout] = np.array([168, 160, 150]) / 255
    albedo[m] = col[m]

# stone platform / steps: warm marble with edge darkening
m = mat == M_STONE
col = np.array([228, 216, 190]) / 255 * (0.9 + 0.15 * N2)[..., None]
albedo[m] = col[m]

# columns
m = mat == M_COL
albedo[m] = (np.array([246, 242, 232]) / 255 * (0.95 + 0.08 * N2)[..., None])[m]
spec_k[m] = 0.15

# whitewashed walls with subtle plaster
for mm in (M_WALL, M_TOWER, M_DRUM):
    m = mat == mm
    col = np.array([248, 244, 234]) / 255 * (0.93 + 0.1 * N1 + 0.03 * N3)[..., None]
    albedo[m] = col[m]

# roof: white vault with soft course lines
m = mat == M_ROOF
lines = (np.abs(((Zw * 14) % 1.0) - 0.5) < 0.06)
col = np.array([244, 240, 228]) / 255 * (0.92 + 0.1 * N1)[..., None]
col[lines] *= 0.9
albedo[m] = col[m]

# blue domes with gold ribs
m = mat == M_DOME
ang = np.arctan2(V - DV, U - DU)
col = np.array([38, 92, 178]) / 255 * (0.9 + 0.15 * N2)[..., None]
albedo[m] = col[m]
spec_k[m] = 0.55
rib = m & (np.abs(((ang / (2 * np.pi) * 16) % 1.0) - 0.5) > 0.46) & (np.hypot(U - DU, V - DV) < DR + 0.1)
albedo[rib] = np.array([226, 182, 76]) / 255
spec_k[rib] = 0.9

# gold
m = mat == M_GOLD
albedo[m] = (np.array([232, 184, 72]) / 255 * (0.92 + 0.12 * N2)[..., None])[m]
spec_k[m] = 1.0

# blue trim
m = mat == M_BLUE
albedo[m] = (np.array([58, 102, 172]) / 255 * (0.92 + 0.1 * N2)[..., None])[m]

# vegetation
m = mat == M_TREE
leaf = np.clip(N2 * 1.8 - 0.4, 0, 1)
col = mix(np.broadcast_to(np.array([30, 74, 40]) / 255, (HS, WS, 3)),
          np.broadcast_to(np.array([88, 132, 58]) / 255, (HS, WS, 3)), leaf)
albedo[m] = col[m]
m = mat == M_BUSH
col = mix(np.broadcast_to(np.array([44, 96, 42]) / 255, (HS, WS, 3)),
          np.broadcast_to(np.array([110, 156, 64]) / 255, (HS, WS, 3)), leaf)
albedo[m] = col[m]
m = mat == M_FLOWER
fr = np.random.default_rng(5).random((HS, WS))
col = np.zeros((HS, WS, 3), np.float32) + np.array([56, 116, 48]) / 255
col[fr > 0.55] = np.array([232, 72, 96]) / 255
col[fr > 0.75] = np.array([250, 240, 230]) / 255
col[fr > 0.88] = np.array([250, 200, 60]) / 255
albedo[m] = col[m]

# ---- decals: arched windows / door / belfry openings on wall faces ----------
def arch_mask(s, z, s0, s1, z0, z1):
    """Inside an arched opening: rectangle with semicircular top."""
    cs = (s0 + s1) / 2; r = (s1 - s0) / 2
    zc = z1 - r
    inrect = (s >= s0) & (s <= s1) & (z >= z0) & (z <= zc)
    inarc = ((s - cs) ** 2 + (z - zc) ** 2 <= r * r) & (z > zc)
    return inrect | inarc

def frame_of(s, z, s0, s1, z0, z1, w):
    return arch_mask(s, z, s0 - w, s1 + w, z0 - w, z1 + w) & ~arch_mask(s, z, s0, s1, z0, z1)

GLASS = np.array([30, 44, 92]) / 255
def window(face_mask, s, z, s0, s1, z0, z1, kind='glass'):
    inner = face_mask & arch_mask(s, z, s0, s1, z0, z1)
    fr = face_mask & frame_of(s, z, s0, s1, z0, z1, 0.035)
    albedo[fr] = np.array([224, 178, 70]) / 255; spec_k[fr] = 0.7
    if kind == 'glass':
        col = GLASS * (0.8 + 0.4 * N2)[..., None]
        # stained-glass: vertical mullion + a few coloured panes
        cs = (s0 + s1) / 2
        mull = np.abs(s - cs) < 0.012
        pane = (np.floor(z * 9) + np.floor(s * 9)) % 3
        col = np.where((pane == 0)[..., None], col * np.array([1.0, 1.6, 2.2]), col)
        col = np.where((pane == 1)[..., None], col * np.array([2.4, 2.0, 0.9]), col)
        albedo[inner] = col[inner]
        albedo[inner & mull] = np.array([200, 160, 70]) / 255
        emiss[inner] = (col * 0.25)[inner]
    elif kind == 'door':
        plank = (np.abs(((s * 18) % 1.0) - 0.5) > 0.44)
        col = np.array([122, 58, 30]) / 255 * (0.85 + 0.25 * N2)[..., None]
        col[plank] *= 0.7
        cs = (s0 + s1) / 2
        col[np.abs(s - cs) < 0.008] = np.array([60, 28, 14]) / 255
        studs = (np.abs(((s * 18) % 1.0) - 0.5) < 0.12) & (np.abs(((z * 9) % 1.0) - 0.5) < 0.12)
        col[studs] = np.array([230, 186, 80]) / 255
        albedo[inner] = col[inner]
    elif kind == 'belfry':
        albedo[inner] = np.array([22, 26, 52]) / 255
        cs = (s0 + s1) / 2
        bell = inner & (((s - cs) / 0.09) ** 2 + ((z - (z0 + (z1 - z0) * 0.55)) / 0.13) ** 2 < 1) & \
               (z < z0 + (z1 - z0) * 0.68)
        albedo[bell] = np.array([214, 168, 66]) / 255; spec_k[bell] = 0.8
    return inner

eps = 0.004
# nave +u wall (shaded side, visible): 3 tall windows
fu = (np.abs(U - NU1) < eps) & (mat == M_WALL) & (V > NV0) & (V < NV1)
for vc in (1.15, 1.85, 2.55):
    window(fu, V, Zw, vc - 0.13, vc + 0.13, Z0 + 0.42, Z0 + 1.18)
# nave +v facade: door + rose window + small side windows
fv = (np.abs(V - NV1) < eps) & (mat == M_WALL) & (U > NU0) & (U < NU1)
window(fv, U, Zw, 1.8, 2.2, Z0, Z0 + 0.7, 'door')
fg = (np.abs(V - (NV1 + 0.04)) < 0.01) & (mat == M_WALL)
rose = fg & (((U - 2.0) ** 2 + (Zw - (Z0 + WALL_H + 0.24)) ** 2) < 0.15 ** 2)
rr = np.hypot(U - 2.0, Zw - (Z0 + WALL_H + 0.24))
ra = np.arctan2(Zw - (Z0 + WALL_H + 0.24), U - 2.0)
albedo[rose] = (GLASS * 1.3)[None, :].repeat(1, 0)
petal = rose & (np.abs(((ra / (2 * np.pi) * 8) % 1.0) - 0.5) < 0.12)
albedo[petal] = np.array([210, 70, 60]) / 255
ring = fg & (np.abs(rr - 0.15) < 0.025)
albedo[ring] = np.array([226, 182, 74]) / 255; spec_k[ring] = 0.8
albedo[rose & (rr < 0.04)] = np.array([236, 196, 90]) / 255
emiss[rose] = albedo[rose] * 0.3
for uc in (2.72,):
    window(fv, U, Zw, uc - 0.11, uc + 0.11, Z0 + 0.42, Z0 + 1.1)
# golden icon panel with a cross above the porch
ipan = fv & arch_mask(U, Zw, 1.78, 2.22, Z0 + 1.0, Z0 + 1.33)
albedo[ipan] = (np.array([228, 182, 70]) / 255 * (0.9 + 0.15 * N2)[..., None])[ipan]; spec_k[ipan] = 0.6
ifr = fv & frame_of(U, Zw, 1.78, 2.22, Z0 + 1.0, Z0 + 1.33, 0.03)
albedo[ifr] = np.array([58, 102, 172]) / 255
icr = ipan & (((np.abs(U - 2.0) < 0.022) & (Zw > Z0 + 1.04) & (Zw < Z0 + 1.29)) | ((np.abs(Zw - (Z0 + 1.2)) < 0.02) & (np.abs(U - 2.0) < 0.1)))
albedo[icr] = np.array([150, 30, 30]) / 255; spec_k[icr] = 0.2
# gable end of the vault on the facade gets a gold trim along its curve
m_end = (np.abs(V - (NV1 + 0.04)) < 0.01) & (mat == M_WALL) & (Zw > Z0 + WALL_H + 0.06)
cu, r = 2.0, (NU1 - NU0 + 0.04) / 2
ell = ((U - cu) / r) ** 2 + ((Zw - (Z0 + WALL_H + 0.07)) / 0.42) ** 2
albedo[m_end & (ell > 0.86)] = np.array([226, 182, 74]) / 255

# drum windows (cylindrical)
md = mat == M_DRUM
ang = np.arctan2(V - DV, U - DU)
sd = ang * DR
for k in range(12):
    a0 = k * 2 * np.pi / 12
    s0 = (a0 - 0.11) * DR; s1 = (a0 + 0.11) * DR
    window(md, sd, Zw, s0, s1, drum_z0 + 0.1, drum_z1 - 0.06)

# tower: belfry openings on visible faces, small windows lower
ftu = (np.abs(U - TU1) < eps) & (mat == M_TOWER)
ftv = (np.abs(V - TV1) < eps) & (mat == M_TOWER)
for face, s in ((ftu, V), (ftv, U)):
    c = (TV0 + TV1) / 2 if face is ftu else (TU0 + TU1) / 2
    window(face, s, Zw, c - 0.2, c + 0.2, Z0 + 1.95, Z0 + 2.6, 'belfry')
    window(face, s, Zw, c - 0.07, c + 0.07, Z0 + 0.95, Z0 + 1.35)
    # gold cross relief under the belfry band
# blue trim band around tower bottom and the nave top
for mm in (M_WALL, M_TOWER):
    m = (mat == mm) & (Zw > Z0) & (Zw < Z0 + 0.1)
    albedo[m] = np.array([58, 102, 172]) / 255

# ------------------------------------------------------------- lighting -----
amb = np.array([0.60, 0.64, 0.86], np.float32)       # cool blue ambient (game style)
sun = np.array([1.06, 0.98, 0.86], np.float32)       # warm sun
# simple AO: darken near ground for vertical surfaces & near walls on ground
ao = np.ones((HS, WS), np.float32)
vert = np.abs(n[..., 2]) < 0.5
ao[vert] *= np.clip(0.72 + Zw[vert] * 0.9, 0.72, 1.0)
diff = ndl * shadow
light = amb[None, None, :] * (0.55 + 0.45 * np.clip(n[..., 2], 0, 1))[..., None] + sun[None, None, :] * diff[..., None] * 0.78
col = albedo * light * ao[..., None]
# specular (Blinn) toward the camera
Hh = LIGHT + CAM / np.linalg.norm(CAM); Hh /= np.linalg.norm(Hh)
spec = np.clip((n * Hh).sum(2), 0, 1) ** 40 * shadow
col += (spec * spec_k)[..., None] * np.array([1.0, 0.94, 0.75]) * 0.9
col += emiss
# rim of gold: brighten
col = np.clip(col, 0, 1)

# ------------------------------------------------------------- outlines -----
dep = np.where(cov, depth, -50)
def shift(a, dy, dx):
    return np.roll(np.roll(a, dy, 0), dx, 1)
edge = np.zeros((HS, WS), bool)
for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
    o2 = shift(obj, dy, dx); d2 = shift(dep, dy, dx)
    edge |= ((o2 != obj) & (d2 < dep - 0.02)) | (cov & ~shift(cov, dy, dx))
# crease lines from normals (box edges)
nd = np.zeros((HS, WS), np.float32)
for dy, dx in ((0, 1), (1, 0)):
    nd = np.maximum(nd, 1 - (n * shift(n, dy, dx)).sum(2))
crease = cov & (nd > 0.35) & (mat != M_TREE) & (mat != M_BUSH) & (mat != M_GRASS)
line_col = np.array([46, 50, 96]) / 255
ew = np.asarray(Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)), np.float32) / 255
ew = np.maximum(ew * 0.85, crease * 0.35)
ew[mat == M_GRASS] *= 0.0
col = col * (1 - ew[..., None]) + line_col * ew[..., None]

# ------------------------------------------------------------- output -------
alpha = cov.astype(np.float32)
rgba = np.dstack([col, alpha])
img = Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA')
# premultiply-safe downscale
pm = np.asarray(img, np.float32) / 255
pm[..., :3] *= pm[..., 3:4]
big = Image.fromarray((pm * 255).astype(np.uint8), 'RGBA')
out_dir = sys.argv[1] if len(sys.argv) > 1 else '.'
ys = np.where(np.asarray(big)[..., 3].max(1) > 0)[0]
crop = max(0, ys.min() - 6 * SS)
big = big.crop((0, crop, WS, HS))
HC = (HS - crop) / SS
print('height s60:', HC)
for name, tw in (('60', 120), ('45', 90), ('30', 60), ('15', 30)):
    w = SPAN * tw
    h = int(round(HC * w / W))
    s = big.resize((w, h), Image.LANCZOS)
    a = np.asarray(s, np.float32) / 255
    rgb = a[..., :3] / np.maximum(a[..., 3:4], 1e-4)
    res = np.dstack([np.clip(rgb, 0, 1), a[..., 3:4]])
    r8 = Image.fromarray((res * 255).astype(np.uint8), 'RGBA')
    if name == '60':
        r8 = r8.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    r8.save(f'{out_dir}/church6_{name}.png')
    print('saved', name, r8.size)

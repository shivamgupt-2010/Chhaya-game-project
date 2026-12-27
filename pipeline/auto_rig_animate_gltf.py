#!/usr/bin/env python3
"""CHHAYA — Pure-Python glTF 2.0 Auto-Rigger, Skin-Weighter, Sparse Morph Targets & Animation Baker.

Adds to ANY upright (+Y up, +Z forward) single-mesh humanoid GLB with ZERO GPU/Blender needed:
  - 22-bone Mixamo/Godot/Unity-compatible skeleton (auto-fitted to real A-pose arm/shoulder/leg geometry)
  - Anatomically masked GPU skin weights (JOINTS_0 vec4 u16 + WEIGHTS_0 vec4 f32, max 4/vert, sum=1.0)
  - Exact column-major inverseBindMatrices
  - 10 Sparse Facial Expression & Hindi Lip-Sync Morph Targets (tiny file size via glTF sparse accessors!)
  - 9–10 baked seamless skeletal animations (quaternion rotations + Hips bob translations)
  - Preserves ALL existing textures, PBR maps (ORM + Normal), UV coordinates, and materials 100% intact!
"""
import json
import math
import os
import struct
import numpy as np


# 22-bone humanoid hierarchy: (name, parent_index)
BONES = [
    ("Hips",       -1),  # 0
    ("Spine",       0),  # 1
    ("Spine1",      1),  # 2
    ("Chest",       2),  # 3
    ("Neck",        3),  # 4
    ("Head",        4),  # 5
    ("Jaw",         5),  # 6
    ("Shoulder_L",  3),  # 7
    ("UpperArm_L",  7),  # 8
    ("LowerArm_L",  8),  # 9
    ("Hand_L",      9),  # 10
    ("Shoulder_R",  3),  # 11
    ("UpperArm_R", 11),  # 12
    ("LowerArm_R", 12),  # 13
    ("Hand_R",     13),  # 14
    ("UpperLeg_L",  0),  # 15
    ("LowerLeg_L", 15),  # 16
    ("Foot_L",     16),  # 17
    ("Toe_L",      17),  # 18
    ("UpperLeg_R",  0),  # 19
    ("LowerLeg_R", 19),  # 20
    ("Foot_R",     20),  # 21
]
BONE_IDX = {name: i for i, (name, _) in enumerate(BONES)}
N_BONES = len(BONES)

MORPH_NAMES = [
    "blink_L", "blink_R", "brow_up", "brow_down",
    "smile", "jaw_open", "vis_AA", "vis_O", "vis_U", "vis_MBP",
]


def load_glb(path: str):
    with open(path, "rb") as f:
        magic, ver, length = struct.unpack("<III", f.read(12))
        clen, ctype = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(clen).decode("utf-8"))
        blen, btype = struct.unpack("<II", f.read(8))
        bin_data = bytearray(f.read(blen))
    return gltf, bin_data


def read_accessor(gltf, bin_data, idx):
    acc = gltf["accessors"][idx]
    bv = gltf["bufferViews"][acc["bufferView"]]
    off = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[acc["type"]]
    dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[acc["componentType"]]
    stride = bv.get("byteStride")
    if stride and stride != ncomp * np.dtype(dt).itemsize:
        out = np.empty((acc["count"], ncomp), dtype=dt)
        es = ncomp * np.dtype(dt).itemsize
        for i in range(acc["count"]):
            out[i] = np.frombuffer(bin_data, dtype=dt, count=ncomp, offset=off + i * stride)
        return out
    arr = np.frombuffer(bin_data, dtype=dt, count=acc["count"] * ncomp, offset=off)
    return arr.reshape(acc["count"], ncomp).copy() if ncomp > 1 else arr.copy()


def append_bytes(bin_data: bytearray, raw: bytes) -> tuple[int, int]:
    while len(bin_data) % 4 != 0:
        bin_data.append(0)
    off = len(bin_data)
    bin_data.extend(raw)
    while len(bin_data) % 4 != 0:
        bin_data.append(0)
    return off, len(raw)


def add_buffer_view(gltf, bin_data, raw: bytes, target=None):
    off, ln = append_bytes(bin_data, raw)
    bv = {"buffer": 0, "byteOffset": off, "byteLength": ln}
    if target is not None:
        bv["target"] = target
    gltf["bufferViews"].append(bv)
    return len(gltf["bufferViews"]) - 1


def add_accessor(gltf, bin_data, arr: np.ndarray, comp_type: int, acc_type: str, target=None, include_minmax=False):
    bvi = add_buffer_view(gltf, bin_data, arr.tobytes(), target=target)
    acc = {
        "bufferView": bvi,
        "componentType": comp_type,
        "count": int(arr.shape[0]),
        "type": acc_type,
    }
    if include_minmax:
        a2 = arr.reshape(arr.shape[0], -1)
        acc["min"] = [float(x) for x in a2.min(axis=0)]
        acc["max"] = [float(x) for x in a2.max(axis=0)]
    gltf["accessors"].append(acc)
    return len(gltf["accessors"]) - 1


def fit_skeleton_to_mesh(V: np.ndarray):
    """Fit 22 bone world rest positions directly to real mesh proportions & A-pose arms."""
    vmin, vmax = V.min(0), V.max(0)
    H = float(vmax[1] - vmin[1])
    W = float(vmax[0] - vmin[0])
    cx = float((vmin[0] + vmax[0]) * 0.5)
    y0 = float(vmin[1])
    z_mid = float(np.median(V[:, 2]))

    def at_y(frac):
        return y0 + frac * H

    # Measure REAL left/right hand tip & wrist height from outer X wing vertices (works for any A-pose angle!)
    def find_arm_landmarks(side_sign):
        outer = V[side_sign * (V[:, 0] - cx) > W * 0.24]
        if len(outer) < 20:
            return (cx + side_sign * W * 0.45, at_y(0.46), z_mid), (cx + side_sign * W * 0.30, at_y(0.62), z_mid)
        # Hand tip = furthest outer X points
        x_abs = side_sign * (outer[:, 0] - cx)
        tip_pts = outer[x_abs > np.percentile(x_abs, 92)]
        hand_pos = (float(np.median(tip_pts[:, 0])), float(np.median(tip_pts[:, 1])), float(np.median(tip_pts[:, 2])))
        sh_x = cx + side_sign * W * 0.145
        sh_y = at_y(0.795)
        elbow_pos = (sh_x + (hand_pos[0] - sh_x) * 0.50, sh_y + (hand_pos[1] - sh_y) * 0.52, float((z_mid + hand_pos[2]) * 0.5))
        return hand_pos, elbow_pos

    hand_l, elbow_l = find_arm_landmarks(+1.0)
    hand_r, elbow_r = find_arm_landmarks(-1.0)

    # Measure hip/leg X center from thigh band (0.28..0.44 H)
    def find_leg_x(side_sign):
        band = V[(V[:, 1] > at_y(0.28)) & (V[:, 1] < at_y(0.44)) & (side_sign * (V[:, 0] - cx) > 0.015)]
        return float(np.median(band[:, 0])) if len(band) > 20 else cx + side_sign * W * 0.085

    leg_lx = find_leg_x(+1.0)
    leg_rx = find_leg_x(-1.0)
    sh_lx = cx + W * 0.145
    sh_rx = cx - W * 0.145
    sh_y = at_y(0.795)

    # Head/neck landmarks
    head_v = V[V[:, 1] > at_y(0.84)]
    head_z = float(np.median(head_v[:, 2])) if len(head_v) else z_mid

    world = np.array([
        [cx,         at_y(0.51), z_mid],       # 0 Hips
        [cx,         at_y(0.59), z_mid],       # 1 Spine
        [cx,         at_y(0.68), z_mid],       # 2 Spine1
        [cx,         at_y(0.76), z_mid],       # 3 Chest
        [cx,         at_y(0.835), head_z],     # 4 Neck
        [cx,         at_y(0.895), head_z],     # 5 Head
        [cx,         at_y(0.875), head_z + 0.05 * H],  # 6 Jaw
        [cx + W*0.06, at_y(0.805), z_mid],     # 7 Shoulder_L
        [sh_lx,      sh_y,       z_mid],       # 8 UpperArm_L
        list(elbow_l),                         # 9 LowerArm_L
        list(hand_l),                          # 10 Hand_L
        [cx - W*0.06, at_y(0.805), z_mid],     # 11 Shoulder_R
        [sh_rx,      sh_y,       z_mid],       # 12 UpperArm_R
        list(elbow_r),                         # 13 LowerArm_R
        list(hand_r),                          # 14 Hand_R
        [leg_lx,     at_y(0.49), z_mid],       # 15 UpperLeg_L
        [leg_lx,     at_y(0.27), z_mid],       # 16 LowerLeg_L
        [leg_lx,     at_y(0.05), z_mid],       # 17 Foot_L
        [leg_lx,     at_y(0.02), z_mid + 0.07 * H],  # 18 Toe_L
        [leg_rx,     at_y(0.49), z_mid],       # 19 UpperLeg_R
        [leg_rx,     at_y(0.27), z_mid],       # 20 LowerLeg_R
        [leg_rx,     at_y(0.05), z_mid],       # 21 Foot_R
    ], dtype=np.float32)
    return world


def point_seg_dist_batch(P: np.ndarray, a: np.ndarray, b: np.ndarray) -> np.ndarray:
    ab = b - a
    denom = float(np.dot(ab, ab))
    if denom < 1e-10:
        return np.linalg.norm(P - a, axis=1)
    t = np.clip(((P - a) @ ab) / denom, 0.0, 1.0)
    proj = a + t[:, None] * ab
    return np.linalg.norm(P - proj, axis=1)


def compute_skin_weights(V: np.ndarray, world: np.ndarray):
    """Anatomically masked smooth skin weights (max 4 bones/vert, normalized sum=1.0)."""
    vmin, vmax = V.min(0), V.max(0)
    H = float(vmax[1] - vmin[1])
    W = float(vmax[0] - vmin[0])
    cx = float((vmin[0] + vmax[0]) * 0.5)
    y0 = float(vmin[1])
    yn = (V[:, 1] - y0) / max(H, 1e-5)
    xn = V[:, 0] - cx

    # Bone segments (start -> end) for distance calculation
    segs = [
        (world[0], world[1]),   # 0 Hips
        (world[1], world[2]),   # 1 Spine
        (world[2], world[3]),   # 2 Spine1
        (world[3], world[4]),   # 3 Chest
        (world[4], world[5]),   # 4 Neck
        (world[5], np.array([cx, vmax[1], world[5, 2]], dtype=np.float32)),  # 5 Head
        (world[6], world[6] + np.array([0, -0.025 * H, 0.02 * H], dtype=np.float32)),  # 6 Jaw
        (world[3], world[8]),   # 7 Shoulder_L
        (world[8], world[9]),   # 8 UpperArm_L
        (world[9], world[10]),  # 9 LowerArm_L
        (world[10], world[10] + (world[10] - world[9]) * 0.35),  # 10 Hand_L
        (world[3], world[12]),  # 11 Shoulder_R
        (world[12], world[13]), # 12 UpperArm_R
        (world[13], world[14]), # 13 LowerArm_R
        (world[14], world[14] + (world[14] - world[13]) * 0.35), # 14 Hand_R
        (world[15], world[16]), # 15 UpperLeg_L
        (world[16], world[17]), # 16 LowerLeg_L
        (world[17], world[18]), # 17 Foot_L
        (world[18], world[18] + np.array([0, 0, 0.02 * H], dtype=np.float32)), # 18 Toe_L
        (world[19], world[20]), # 19 UpperLeg_R
        (world[20], world[21]), # 20 LowerLeg_R
        (world[21], world[21] + np.array([0, -0.03 * H, 0.07 * H], dtype=np.float32)), # 21 Foot_R
    ]

    sigma = max(0.068 * H, 0.01)
    n = len(V)
    raw_w = np.zeros((n, N_BONES), dtype=np.float32)
    for bi, (a, b) in enumerate(segs):
        d = point_seg_dist_batch(V, a, b)
        raw_w[:, bi] = np.exp(-(d / sigma) ** 2)

    # HARD ANATOMICAL MASKS (zero spaghetti cross-limb bleeding!)
    is_left = xn >= 0.0
    is_right = xn < 0.0
    # Left/Right leg separation below hips (yn < 0.49)
    raw_w[(yn < 0.49) & is_right, 15:19] = 0.0
    raw_w[(yn < 0.49) & is_left,  19:22] = 0.0
    # No legs affecting torso/arms above hip joint
    raw_w[yn > 0.56, 15:22] = 0.0
    # Left/Right arm separation
    raw_w[is_right, 7:11] = 0.0
    raw_w[is_left, 11:15] = 0.0
    # Torso/hips shouldn't grab outer arms/hands
    arm_wing_l = (xn > W * 0.19) & (yn < 0.78) & (yn > 0.35)
    arm_wing_r = (xn < -W * 0.19) & (yn < 0.78) & (yn > 0.35)
    raw_w[arm_wing_l | arm_wing_r, :7] *= 0.08
    # Legs below knees shouldn't be grabbed by arms/torso
    raw_w[yn < 0.34, :15] = 0.0
    # Head/Jaw stays strictly above neck
    raw_w[yn < 0.79, 5:7] = 0.0
    raw_w[yn > 0.87, :4] = 0.0
    # Reduce Jaw influence to chin front only so whole face doesn't collapse
    head_z = world[5, 2]
    not_jaw = (yn > 0.895) | (yn < 0.84) | (V[:, 2] < head_z + 0.015 * H) | (np.abs(xn) > 0.065 * H)
    raw_w[not_jaw, 6] = 0.0

    # Safety fallback: any near-zero vertex binds cleanly to nearest bone (prevents underflow after power)
    row_sum = raw_w.sum(axis=1)
    bad = row_sum < 1e-5
    if bad.any():
        dists = np.stack([point_seg_dist_batch(V[bad], a, b) for a, b in segs], axis=1)
        nearest = np.argmin(dists, axis=1)
        raw_w[np.where(bad)[0], nearest] = 1.0

    # Keep top 4 influences per vertex, sharpen slightly for crisp joints, normalize strictly to 1.0
    top4 = np.argpartition(-raw_w, 4, axis=1)[:, :4]
    idx_rows = np.arange(n)[:, None]
    w4 = raw_w[idx_rows, top4]
    # Sort descending
    order = np.argsort(-w4, axis=1)
    j4 = top4[idx_rows, order].astype(np.uint16)
    w4 = np.maximum(w4[idx_rows, order], 0.0)
    w4 = w4 / np.maximum(w4.sum(axis=1, keepdims=True), 1e-12)
    w4 = np.power(w4, 1.45)
    s4 = w4.sum(axis=1, keepdims=True)
    bad2 = (s4[:, 0] < 1e-6)
    if bad2.any():
        w4[bad2] = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
        s4 = w4.sum(axis=1, keepdims=True)
    w4 = (w4 / s4).astype(np.float32)
    return j4, w4


def euler_xyz_to_quat(rx_deg, ry_deg, rz_deg):
    rx, ry, rz = math.radians(rx_deg) * 0.5, math.radians(ry_deg) * 0.5, math.radians(rz_deg) * 0.5
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    qx = sx * cy * cz - cx * sy * sz
    qy = cx * sy * cz + sx * cy * sz
    qz = cx * cy * sz - sx * sy * cz
    qw = cx * cy * cz + sx * sy * sz
    return [float(qx), float(qy), float(qz), float(qw)]


def make_animations_for_role(role: str, hips_rest: np.ndarray):
    """Build smooth looping baked skeletal animation clip dictionaries."""
    # Each clip: (name, times[], bone_rot_tracks {bone_idx: [(rx,ry,rz)...]}, hips_offset_list)
    clips = []

    def clip(name, times, rots, hip_offsets=None):
        clips.append((name, times, rots, hip_offsets))

    # 1. Idle_Breathe (3.0s loop)
    t = [0.0, 0.75, 1.5, 2.25, 3.0]
    clip("Idle_Breathe", t, {
        1: [(0, 0, 0), (1.8, 0, 0), (2.8, 0, 0), (1.4, 0, 0), (0, 0, 0)],
        3: [(0, 0, 0), (2.2, 0, 0), (3.4, 0, 0), (1.5, 0, 0), (0, 0, 0)],
        5: [(0, 0, 0), (-1.2, 2.0, 0), (-2.0, 0, 0), (-1.0, -2.0, 0), (0, 0, 0)],
        8: [(0, 0, -2), (0, 0, -5), (0, 0, -6), (0, 0, -4), (0, 0, -2)],
        12: [(0, 0, 2), (0, 0, 5), (0, 0, 6), (0, 0, 4), (0, 0, 2)],
    }, [(0, 0, 0), (0, 0.012, 0), (0, 0.020, 0), (0, 0.009, 0), (0, 0, 0)])

    # 2. Walk (1.2s loop)
    tw = [0.0, 0.3, 0.6, 0.9, 1.2]
    clip("Walk", tw, {
        0: [(0, -4, 0), (2, 0, 0), (0, 4, 0), (2, 0, 0), (0, -4, 0)],
        1: [(4, 5, 0), (4, 0, 0), (4, -5, 0), (4, 0, 0), (4, 5, 0)],
        5: [(-3, -4, 0), (-2, 0, 0), (-3, 4, 0), (-2, 0, 0), (-3, -4, 0)],
        15: [(-26, 0, 0), (-4, 0, 0), (22, 0, 0), (10, 0, 0), (-26, 0, 0)],
        16: [(6, 0, 0), (12, 0, 0), (32, 0, 0), (26, 0, 0), (6, 0, 0)],
        19: [(22, 0, 0), (10, 0, 0), (-26, 0, 0), (-4, 0, 0), (22, 0, 0)],
        20: [(32, 0, 0), (26, 0, 0), (6, 0, 0), (12, 0, 0), (32, 0, 0)],
        8: [(20, 0, -4), (0, 0, -3), (-20, 0, -4), (0, 0, -3), (20, 0, -4)],
        9: [(-18, 0, 0), (-12, 0, 0), (-22, 0, 0), (-14, 0, 0), (-18, 0, 0)],
        12: [(-20, 0, 4), (0, 0, 3), (20, 0, 4), (0, 0, 3), (-20, 0, 4)],
        13: [(-22, 0, 0), (-14, 0, 0), (-18, 0, 0), (-12, 0, 0), (-22, 0, 0)],
    }, [(0, -0.025, 0), (0, 0.025, 0), (0, -0.025, 0), (0, 0.025, 0), (0, -0.025, 0)])

    # 3. Run (0.8s loop)
    tr = [0.0, 0.2, 0.4, 0.6, 0.8]
    clip("Run", tr, {
        1: [(14, 8, 0), (14, 0, 0), (14, -8, 0), (14, 0, 0), (14, 8, 0)],
        5: [(-10, -6, 0), (-10, 0, 0), (-10, 6, 0), (-10, 0, 0), (-10, -6, 0)],
        15: [(-48, 0, 0), (-8, 0, 0), (36, 0, 0), (12, 0, 0), (-48, 0, 0)],
        16: [(18, 0, 0), (24, 0, 0), (62, 0, 0), (54, 0, 0), (18, 0, 0)],
        19: [(36, 0, 0), (12, 0, 0), (-48, 0, 0), (-8, 0, 0), (36, 0, 0)],
        20: [(62, 0, 0), (54, 0, 0), (18, 0, 0), (24, 0, 0), (62, 0, 0)],
        8: [(38, 0, -6), (0, 0, -4), (-38, 0, -6), (0, 0, -4), (38, 0, -6)],
        9: [(-68, 0, 0), (-58, 0, 0), (-72, 0, 0), (-60, 0, 0), (-68, 0, 0)],
        12: [(-38, 0, 6), (0, 0, 4), (38, 0, 6), (0, 0, 4), (-38, 0, 6)],
        13: [(-72, 0, 0), (-60, 0, 0), (-68, 0, 0), (-58, 0, 0), (-72, 0, 0)],
    }, [(0, -0.04, 0), (0, 0.05, 0), (0, -0.04, 0), (0, 0.05, 0), (0, -0.04, 0)])

    # 4. Talk_Gesture (2.8s loop — animated head + jaw + hand gestures)
    tt = [0.0, 0.7, 1.4, 2.1, 2.8]
    clip("Talk_Gesture", tt, {
        1: [(0, -3, 0), (2, 4, 0), (0, -2, 0), (2, 3, 0), (0, -3, 0)],
        5: [(0, -4, 0), (-4, 8, 2), (3, -6, -2), (-2, 5, 0), (0, -4, 0)],
        6: [(0, 0, 0), (12, 0, 0), (3, 0, 0), (10, 0, 0), (0, 0, 0)],
        8: [(-18, 0, -10), (-38, -14, -18), (-22, 6, -8), (-42, -10, -20), (-18, 0, -10)],
        9: [(-32, 0, 0), (-55, 0, 0), (-38, 0, 0), (-48, 0, 0), (-32, 0, 0)],
        12: [(-10, 0, 8), (-24, 12, 12), (-36, 16, 18), (-16, 8, 8), (-10, 0, 8)],
        13: [(-20, 0, 0), (-38, 0, 0), (-50, 0, 0), (-26, 0, 0), (-20, 0, 0)],
    })

    # 5. Look_Around (3.2s loop)
    tl = [0.0, 0.8, 1.6, 2.4, 3.2]
    clip("Look_Around", tl, {
        4: [(0, 0, 0), (0, 14, 0), (0, 0, 0), (0, -14, 0), (0, 0, 0)],
        5: [(0, 0, 0), (-4, 24, 0), (4, 0, 0), (-4, -24, 0), (0, 0, 0)],
        3: [(0, 0, 0), (0, 8, 0), (0, 0, 0), (0, -8, 0), (0, 0, 0)],
    })

    if role == "guardian":
        # 6. Guardian_Awaken (2.8s)
        ta = [0.0, 0.9, 1.7, 2.4, 2.8]
        clip("Guardian_Awaken", ta, {
            1: [(26, 0, 0), (16, 0, 0), (-10, 0, 0), (-4, 0, 0), (0, 0, 0)],
            3: [(22, 0, 0), (10, 0, 0), (-16, 0, 0), (-6, 0, 0), (0, 0, 0)],
            5: [(24, 0, 0), (8, 0, 0), (-18, 0, 0), (-4, 0, 0), (0, 0, 0)],
            6: [(0, 0, 0), (0, 0, 0), (18, 0, 0), (4, 0, 0), (0, 0, 0)],
            8: [(12, 0, 14), (-16, 0, -24), (-52, 0, -48), (-18, 0, -12), (0, 0, 0)],
            12: [(12, 0, -14), (-16, 0, 24), (-52, 0, 48), (-18, 0, 12), (0, 0, 0)],
        }, [(0, -0.18, 0), (0, -0.10, 0), (0, 0.06, 0), (0, 0.02, 0), (0, 0, 0)])

        # 7. Attack_Slam (1.8s)
        ts = [0.0, 0.55, 0.95, 1.35, 1.8]
        clip("Attack_Slam", ts, {
            1: [(0, 0, 0), (-16, 0, 0), (34, 0, 0), (16, 0, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-125, 0, -18), (18, 0, -12), (-10, 0, -8), (0, 0, 0)],
            9: [(0, 0, 0), (-30, 0, 0), (-14, 0, 0), (-10, 0, 0), (0, 0, 0)],
            12: [(0, 0, 0), (-125, 0, 18), (18, 0, 12), (-10, 0, 8), (0, 0, 0)],
            13: [(0, 0, 0), (-30, 0, 0), (-14, 0, 0), (-10, 0, 0), (0, 0, 0)],
        }, [(0, 0, 0), (0, 0.08, 0), (0, -0.14, 0.10), (0, -0.05, 0.04), (0, 0, 0)])

        # 8. Roar_Cast (2.4s)
        tc = [0.0, 0.6, 1.4, 2.0, 2.4]
        clip("Roar_Cast", tc, {
            3: [(0, 0, 0), (-16, 0, 0), (-18, 0, 0), (-6, 0, 0), (0, 0, 0)],
            5: [(0, 0, 0), (-20, 0, 0), (-24, 0, 0), (-8, 0, 0), (0, 0, 0)],
            6: [(0, 0, 0), (20, 0, 0), (22, 0, 0), (6, 0, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-75, -18, -32), (-82, -20, -38), (-28, 0, -12), (0, 0, 0)],
            12: [(0, 0, 0), (-75, 18, 32), (-82, 20, 38), (-28, 0, 12), (0, 0, 0)],
        })

        # 9. Hit_React (1.0s)
        th = [0.0, 0.25, 0.55, 1.0]
        clip("Hit_React", th, {
            1: [(0, 0, 0), (-18, 12, 0), (-10, 6, 0), (0, 0, 0)],
            5: [(0, 0, 0), (-22, -16, 0), (-8, -6, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-18, 0, -28), (-8, 0, -12), (0, 0, 0)],
            12: [(0, 0, 0), (-12, 0, 24), (-6, 0, 10), (0, 0, 0)],
        }, [(0, 0, 0), (0, -0.04, -0.10), (0, -0.02, -0.04), (0, 0, 0)])
    else:
        # 6. Inspect_Artifact (2.6s)
        ti = [0.0, 0.7, 1.6, 2.2, 2.6]
        clip("Inspect_Artifact", ti, {
            1: [(0, 0, 0), (14, 0, 0), (12, 4, 0), (6, 0, 0), (0, 0, 0)],
            5: [(0, 0, 0), (16, 0, 0), (18, 8, 4), (8, 0, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-48, -12, -12), (-54, -10, -10), (-22, 0, -4), (0, 0, 0)],
            9: [(0, 0, 0), (-62, 0, 0), (-68, 0, 0), (-30, 0, 0), (0, 0, 0)],
        })

        # 7. Interact_Reach (1.8s)
        tir = [0.0, 0.6, 1.1, 1.5, 1.8]
        clip("Interact_Reach", tir, {
            1: [(0, 0, 0), (16, -8, 0), (18, -10, 0), (6, 0, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-68, -6, -8), (-78, -4, -6), (-28, 0, -4), (0, 0, 0)],
            9: [(0, 0, 0), (-16, 0, 0), (-10, 0, 0), (-12, 0, 0), (0, 0, 0)],
        })

        # 8. Wave_Greet (2.2s)
        twg = [0.0, 0.5, 0.9, 1.3, 1.7, 2.2]
        clip("Wave_Greet", twg, {
            8: [(0, 0, 0), (-80, 0, -58), (-80, 0, -42), (-80, 0, -60), (-80, 0, -44), (0, 0, 0)],
            9: [(0, 0, 0), (-60, 0, -18), (-60, 0, 18), (-60, 0, -18), (-60, 0, 16), (0, 0, 0)],
            5: [(0, 0, 0), (-4, 8, 2), (-4, 8, 2), (-4, 8, 2), (-2, 4, 0), (0, 0, 0)],
        })

        # 9. React_Shock (1.4s)
        trs = [0.0, 0.3, 0.9, 1.4]
        clip("React_Shock", trs, {
            1: [(0, 0, 0), (-14, 0, 0), (-10, 0, 0), (0, 0, 0)],
            5: [(0, 0, 0), (-10, 0, 0), (-6, 0, 0), (0, 0, 0)],
            6: [(0, 0, 0), (16, 0, 0), (12, 0, 0), (0, 0, 0)],
            8: [(0, 0, 0), (-58, 0, -24), (-44, 0, -18), (0, 0, 0)],
            9: [(0, 0, 0), (-72, 0, 0), (-64, 0, 0), (0, 0, 0)],
            12: [(0, 0, 0), (-58, 0, 24), (-44, 0, 18), (0, 0, 0)],
            13: [(0, 0, 0), (-72, 0, 0), (-64, 0, 0), (0, 0, 0)],
        }, [(0, 0, 0), (0, -0.02, -0.08), (0, -0.01, -0.05), (0, 0, 0)])

    return clips


def add_sparse_morph_targets(gltf, bin_data, V: np.ndarray, world: np.ndarray):
    """Add 10 sparse facial expression & lip-sync viseme morph targets (tiny overhead!)."""
    vmin, vmax = V.min(0), V.max(0)
    H = float(vmax[1] - vmin[1])
    cx = float((vmin[0] + vmax[0]) * 0.5)
    head_v = V[V[:, 1] > vmax[1] - 0.16 * H]
    head_z_max = float(head_v[:, 2].max()) if len(head_v) else float(vmax[2])
    head_z_mid = float(np.median(head_v[:, 2])) if len(head_v) else 0.0

    # Anatomical face feature centers in normalized Y from top (0..1)
    fy = (vmax[1] - V[:, 1]) / H
    fx = (V[:, 0] - cx) / H
    is_front = V[:, 2] > head_z_mid

    def g(cy, cx_off, ry, rx):
        return np.where(is_front, np.exp(-((fy - cy) / ry) ** 2 - ((fx - cx_off) / rx) ** 2), 0.0).astype(np.float32)

    eye_L = g(0.086, +0.022, 0.012, 0.018)
    eye_R = g(0.086, -0.022, 0.012, 0.018)
    brow_L = g(0.070, +0.022, 0.010, 0.024)
    brow_R = g(0.070, -0.022, 0.010, 0.024)
    mouth_c = g(0.118, 0.0, 0.014, 0.026)
    jaw_zone = g(0.128, 0.0, 0.022, 0.036)
    corner_L = g(0.117, +0.020, 0.011, 0.014)
    corner_R = g(0.117, -0.020, 0.011, 0.014)
    lip_up = g(0.111, 0.0, 0.008, 0.022)
    lip_lo = g(0.124, 0.0, 0.009, 0.022)

    def make_delta(dx, dy, dz):
        d = np.stack([dx, dy, dz], axis=-1).astype(np.float32) * H
        return d

    defs = [
        ("blink_L",   make_delta(np.zeros_like(fy), -0.010 * eye_L, np.zeros_like(fy))),
        ("blink_R",   make_delta(np.zeros_like(fy), -0.010 * eye_R, np.zeros_like(fy))),
        ("brow_up",   make_delta(np.zeros_like(fy),  0.012 * (brow_L + brow_R), np.zeros_like(fy))),
        ("brow_down", make_delta(np.zeros_like(fy), -0.010 * (brow_L + brow_R), np.zeros_like(fy))),
        ("smile",     make_delta(0.006 * (corner_L - corner_R), 0.010 * (corner_L + corner_R), -0.003 * (corner_L + corner_R))),
        ("jaw_open",  make_delta(np.zeros_like(fy), -0.022 * jaw_zone, -0.008 * jaw_zone)),
        ("vis_AA",    make_delta(np.zeros_like(fy),  0.006 * lip_up - 0.020 * lip_lo, -0.005 * jaw_zone)),
        ("vis_O",     make_delta(-0.008 * (corner_L - corner_R), 0.005 * lip_up - 0.013 * lip_lo, 0.012 * mouth_c)),
        ("vis_U",     make_delta(-0.011 * (corner_L - corner_R), -0.006 * lip_lo, 0.015 * mouth_c)),
        ("vis_MBP",   make_delta(np.zeros_like(fy), -0.005 * lip_up + 0.005 * lip_lo, -0.004 * mouth_c)),
    ]

    targets = []
    for name, delta in defs:
        mag = np.linalg.norm(delta, axis=1)
        idx = np.where(mag > 1e-4)[0].astype(np.uint32)
        if len(idx) == 0:
            # dummy single zero delta
            idx = np.array([0], dtype=np.uint32)
            vals = np.zeros((1, 3), dtype=np.float32)
        else:
            vals = delta[idx].astype(np.float32)
        bv_idx = add_buffer_view(gltf, bin_data, idx.tobytes())
        bv_val = add_buffer_view(gltf, bin_data, vals.tobytes())
        acc = {
            "componentType": 5126,
            "count": int(len(V)),
            "type": "VEC3",
            "min": [float(x) for x in delta.min(axis=0)],
            "max": [float(x) for x in delta.max(axis=0)],
            "sparse": {
                "count": int(len(idx)),
                "indices": {"bufferView": bv_idx, "componentType": 5125},
                "values": {"bufferView": bv_val},
            },
        }
        gltf["accessors"].append(acc)
        targets.append({"POSITION": len(gltf["accessors"]) - 1})
    return targets


def rig_and_animate_glb(in_path: str, out_path: str, role: str):
    gltf, bin_data = load_glb(in_path)
    prim = gltf["meshes"][0]["primitives"][0]
    V = read_accessor(gltf, bin_data, prim["attributes"]["POSITION"]).astype(np.float32)

    # 1. Fit skeleton & compute smooth anatomically masked weights
    world = fit_skeleton_to_mesh(V)
    j4, w4 = compute_skin_weights(V, world)
    # Verify normalized sum == 1.0 and zero NaNs
    assert np.isfinite(w4).all(), "NaN in weights!"
    assert np.allclose(w4.sum(axis=1), 1.0, atol=1e-3), "Weights not normalized!"

    # 2. Add JOINTS_0 (UNSIGNED_SHORT VEC4) & WEIGHTS_0 (FLOAT VEC4)
    j_acc = add_accessor(gltf, bin_data, j4, 5123, "VEC4", target=34962)
    w_acc = add_accessor(gltf, bin_data, w4, 5126, "VEC4", target=34962)
    prim["attributes"]["JOINTS_0"] = j_acc
    prim["attributes"]["WEIGHTS_0"] = w_acc

    # 3. Add sparse facial morph targets
    targets = add_sparse_morph_targets(gltf, bin_data, V, world)
    prim["targets"] = targets
    gltf["meshes"][0].setdefault("extras", {})["targetNames"] = MORPH_NAMES
    gltf["meshes"][0]["weights"] = [0.0] * len(MORPH_NAMES)

    # 4. Create bone nodes with local rest translations
    base_node_idx = len(gltf["nodes"])
    joint_node_indices = [base_node_idx + i for i in range(N_BONES)]
    children_map = {i: [] for i in range(N_BONES)}
    for i, (bname, parent) in enumerate(BONES):
        if parent >= 0:
            children_map[parent].append(joint_node_indices[i])

    for i, (bname, parent) in enumerate(BONES):
        local_t = world[i] if parent < 0 else (world[i] - world[parent])
        node = {
            "name": bname,
            "translation": [float(local_t[0]), float(local_t[1]), float(local_t[2])],
            "rotation": [0.0, 0.0, 0.0, 1.0],
        }
        if children_map[i]:
            node["children"] = children_map[i]
        gltf["nodes"].append(node)

    # 5. Compute column-major inverseBindMatrices (pure inverse translations of world rest pose!)
    ibms = np.zeros((N_BONES, 16), dtype=np.float32)
    for i in range(N_BONES):
        m = np.eye(4, dtype=np.float32)
        m[0, 3] = -world[i, 0]
        m[1, 3] = -world[i, 1]
        m[2, 3] = -world[i, 2]
        ibms[i] = m.T.reshape(16)  # glTF MAT4 is column-major!
    ibm_acc = add_accessor(gltf, bin_data, ibms, 5126, "MAT4")

    # 6. Create skin & attach to mesh node
    gltf.setdefault("skins", []).append({
        "name": f"{os.path.splitext(os.path.basename(out_path))[0]}_Rig",
        "inverseBindMatrices": ibm_acc,
        "joints": joint_node_indices,
        "skeleton": joint_node_indices[0],
    })
    skin_idx = len(gltf["skins"]) - 1
    mesh_node_idx = next((i for i, n in enumerate(gltf["nodes"]) if n.get("mesh") == 0), 0)
    gltf["nodes"][mesh_node_idx]["skin"] = skin_idx
    # Add root bone (Hips) into scene nodes list cleanly
    gltf["scenes"][0].setdefault("nodes", []).append(joint_node_indices[0])

    # 7. Bake skeletal animations
    clips = make_animations_for_role(role, world[0])
    gltf["animations"] = []
    for cname, times, rots, hip_offsets in clips:
        t_arr = np.array(times, dtype=np.float32)
        t_acc = add_accessor(gltf, bin_data, t_arr, 5126, "SCALAR", include_minmax=True)
        samplers, channels = [], []
        for bi, angles in rots.items():
            q_arr = np.array([euler_xyz_to_quat(*a) for a in angles], dtype=np.float32)
            q_acc = add_accessor(gltf, bin_data, q_arr, 5126, "VEC4")
            s_idx = len(samplers)
            samplers.append({"input": t_acc, "interpolation": "LINEAR", "output": q_acc})
            channels.append({"sampler": s_idx, "target": {"node": joint_node_indices[bi], "path": "rotation"}})
        if hip_offsets is not None:
            tr_arr = np.array([world[0] + np.array(off, dtype=np.float32) for off in hip_offsets], dtype=np.float32)
            tr_acc = add_accessor(gltf, bin_data, tr_arr, 5126, "VEC3")
            s_idx = len(samplers)
            samplers.append({"input": t_acc, "interpolation": "LINEAR", "output": tr_acc})
            channels.append({"sampler": s_idx, "target": {"node": joint_node_indices[0], "path": "translation"}})
        gltf["animations"].append({"name": cname, "samplers": samplers, "channels": channels})

    # 8. Update buffer byteLength & write valid GLB
    gltf["buffers"][0]["byteLength"] = len(bin_data)
    jb = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(jb) % 4 != 0:
        jb += b" "
    total = 12 + 8 + len(jb) + 8 + len(bin_data)
    out_dir = os.path.dirname(out_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(jb), 0x4E4F534A))
        f.write(jb)
        f.write(struct.pack("<II", len(bin_data), 0x004E4942))
        f.write(bin_data)
    print(f"[RIGGED] {os.path.basename(out_path):28s} {total/1048576:5.2f}MB | {N_BONES} bones | {len(targets)} morphs | {len(clips)} anims ({role})", flush=True)


def main():
    import argparse
    ap = argparse.ArgumentParser(description="Auto-rig, skin-weight, morph & animate humanoid GLB")
    ap.add_argument("--input", help="Single input GLB path")
    ap.add_argument("--output", help="Single output GLB path")
    ap.add_argument("--role", default="hero", choices=["hero", "guardian"], help="Animation role set")
    args = ap.parse_args()
    if args.input and args.output:
        rig_and_animate_glb(args.input, args.output, args.role)
        return

    base = "/data/user/0/ai.antigem/files/home/Chhaya-game-project/assets"
    jobs = [
        # Main Heroes & Side Characters
        (f"{base}/characters/heroes/arin.glb",     f"{base}/characters/heroes/arin.glb",     "hero"),
        (f"{base}/characters/heroes/maya.glb",     f"{base}/characters/heroes/maya.glb",     "hero"),
        (f"{base}/characters/heroes/devan.glb",    f"{base}/characters/heroes/devan.glb",    "hero"),
        (f"{base}/characters/heroes/ferryman.glb", f"{base}/characters/heroes/ferryman.glb", "hero"),
        (f"{base}/characters/heroes/krishna.glb",  f"{base}/characters/heroes/krishna.glb",  "hero"),
        # Guardians & Villains (Style B)
        (f"{base}/characters/guardians/agnikund_guardian.glb",  f"{base}/characters/guardians/agnikund_guardian.glb",  "guardian"),
        (f"{base}/characters/guardians/dharagarh_guardian.glb", f"{base}/characters/guardians/dharagarh_guardian.glb", "guardian"),
        # Legacy Enemy Villains (saved cleanly as rigged copies inside assets/characters/enemies/)
        (f"{base}/legacy_game_models/agnikund_guardian_base.glb", f"{base}/characters/enemies/fire_titan_villain.glb", "guardian"),
        (f"{base}/legacy_game_models/dharagarh_statue_base.glb",  f"{base}/characters/enemies/orc_demon_villain.glb",  "guardian"),
    ]
    for src, dst, role in jobs:
        if os.path.exists(src):
            rig_and_animate_glb(src, dst, role)
        else:
            print(f"[SKIP missing] {src}")


if __name__ == "__main__":
    main()

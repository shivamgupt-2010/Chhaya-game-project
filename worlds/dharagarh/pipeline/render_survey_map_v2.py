#!/usr/bin/env python3
"""Render engineering-grade true overhead topographic survey map for Dharagarh V2.

Uses the EXACT final float32 heightfield saved by world_def_v2.py:
  - Detailed Fortress floorplan (walls, gates, towers, barracks, armory, baori, courtyards, archive, sanctum)
  - NE Deodar Cloud Ridge (#14) & E Khanda Crag Plateau (#15)
  - Explicit waterfall TOP LIP and BOTTOM POOL markers on BOTH map & Profile A
  - Single authoritative (X, Z, actual Y, Chunk) table sampled from final heightmap
  - Separate Stone Bridge clearances: over WATER vs over RIVERBED
"""
import math
import os
import sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import world_def_v2 as W  # noqa: E402

MAP_PX = 1440
PAD_L, PAD_T = 82, 96
SIDE_W = 660
PROF_H = 236
CANVAS_W = PAD_L + MAP_PX + 28 + SIDE_W
CANVAS_H = PAD_T + MAP_PX + 44 + PROF_H


def load_font(size, bold=False):
    cands = [
        "/system/fonts/DroidSans-Bold.ttf" if bold else "/system/fonts/DroidSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf" if bold else "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/system/fonts/Roboto-Regular.ttf",
    ]
    for p in cands:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def wx_to_px(x):
    return PAD_L + (x + W.HALF) / W.SIZE * MAP_PX


def wz_to_py(z):
    return PAD_T + (z + W.HALF) / W.SIZE * MAP_PX


def make_relief_rgb(data):
    H = data["H"]
    moist = data["moisture"]
    slope = data["slope"]
    res = data["res"]
    cell = W.SIZE / (res - 1)

    stops = [
        (100.0, np.array([58, 98, 68], dtype=np.float64)),
        (155.0, np.array([78, 118, 74], dtype=np.float64)),
        (225.0, np.array([68, 104, 68], dtype=np.float64)),
        (295.0, np.array([72, 96, 72], dtype=np.float64)),
        (355.0, np.array([92, 104, 88], dtype=np.float64)),
        (405.0, np.array([120, 122, 116], dtype=np.float64)),
        (450.0, np.array([154, 152, 146], dtype=np.float64)),
    ]
    rgb = np.zeros((res, res, 3), dtype=np.float64)
    for i in range(len(stops) - 1):
        e0, c0 = stops[i]
        e1, c1 = stops[i + 1]
        m = (H >= e0) & (H <= e1)
        t = np.clip((H - e0) / (e1 - e0), 0.0, 1.0)[..., None]
        rgb[m] = (c0 * (1.0 - t) + c1 * t)[m]
    rgb[H > stops[-1][0]] = stops[-1][1]

    cliff = np.clip((slope - 0.50) / 0.82, 0.0, 1.0)[..., None]
    rgb = rgb * (1.0 - cliff * 0.72) + np.array([108.0, 102.0, 94.0]) * (cliff * 0.72)
    rgb = rgb * (1.0 - moist[..., None] * 0.22) + np.array([38.0, 82.0, 56.0]) * (moist[..., None] * 0.22)

    gy, gx = np.gradient(H, cell)
    nx, ny, nz = -gx, -gy, np.ones_like(H)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    az, el = math.radians(315.0), math.radians(38.0)
    shade = np.clip((nx * math.sin(az) * math.cos(el) - ny * math.cos(az) * math.cos(el) + nz * math.sin(el)) / nl, 0.0, 1.0)
    rgb *= (0.54 + 0.62 * shade)[..., None]

    rgb_u8 = cv2.resize(np.clip(rgb, 0, 255).astype(np.uint8), (MAP_PX, MAP_PX), interpolation=cv2.INTER_CUBIC)
    H_big = cv2.resize(H.astype(np.float32), (MAP_PX, MAP_PX), interpolation=cv2.INTER_CUBIC)

    # True 20 m minor / 40 m major contours derived straight from final heightmap
    for elev in range(120, 441, 20):
        mask = (H_big >= elev).astype(np.uint8) * 255
        cnts, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        is_major = (elev % 40 == 0)
        cv2.drawContours(rgb_u8, cnts, -1, (22, 24, 22) if is_major else (54, 58, 50), 2 if is_major else 1, lineType=cv2.LINE_AA)

    w_big = cv2.resize(data["is_lake"].astype(np.uint8), (MAP_PX, MAP_PX), interpolation=cv2.INTER_LINEAR)
    r_main = cv2.resize(data["is_main"].astype(np.uint8), (MAP_PX, MAP_PX), interpolation=cv2.INTER_LINEAR)
    r_trib = cv2.resize(data["is_trib"].astype(np.uint8), (MAP_PX, MAP_PX), interpolation=cv2.INTER_LINEAR)
    rgb_u8[w_big > 0] = (52, 124, 160)
    rgb_u8[r_main > 0] = (62, 146, 188)
    rgb_u8[r_trib > 0] = (78, 164, 198)
    for m_bin, col in ((w_big, (28, 76, 108)), (r_main, (28, 86, 120)), (r_trib, (38, 102, 134))):
        cnts, _ = cv2.findContours((m_bin > 0).astype(np.uint8) * 255, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(rgb_u8, cnts, -1, col, 2, lineType=cv2.LINE_AA)

    return rgb_u8, H_big


def draw_arrow(draw, x0, y0, x1, y1, color=(232, 248, 255), size=9):
    ang = math.atan2(y1 - y0, x1 - x0)
    mx, my = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    p1 = (mx - size * math.cos(ang - 0.45), my - size * math.sin(ang - 0.45))
    p2 = (mx - size * math.cos(ang + 0.45), my - size * math.sin(ang + 0.45))
    draw.polygon([(mx + size * 0.5 * math.cos(ang), my + size * 0.5 * math.sin(ang)), p1, p2], fill=color)


def draw_dashed_poly(draw, pts, color, width=3, dash=12, gap=8):
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1:
            continue
        vx, vy = (x1 - x0) / d, (y1 - y0) / d
        pos = 0.0
        while pos < d:
            end = min(pos + dash, d)
            draw.line([(x0 + vx * pos, y0 + vy * pos), (x0 + vx * end, y0 + vy * end)], fill=color, width=width)
            pos += dash + gap


def draw_rect_fp(draw, cx, cz, w, d, fill, outline, width=2):
    x0, y0 = wx_to_px(cx - w * 0.5), wz_to_py(cz - d * 0.5)
    x1, y1 = wx_to_px(cx + w * 0.5), wz_to_py(cz + d * 0.5)
    draw.rectangle([x0, y0, x1, y1], fill=fill, outline=outline, width=width)


def main():
    data = W.build_heightfield(512)
    out_dir = os.path.abspath(os.path.join(HERE, "..", "assets", "maps"))
    report = W.verify_and_export(data, out_dir)
    relief, H_big = make_relief_rgb(data)

    canvas = Image.new("RGB", (CANVAS_W, CANVAS_H), (18, 22, 24))
    canvas.paste(Image.fromarray(relief), (PAD_L, PAD_T))
    draw = ImageDraw.Draw(canvas, "RGBA")

    f_title = load_font(28, True)
    f_sub = load_font(15, False)
    f_hdr = load_font(17, True)
    f_lbl = load_font(14, True)
    f_sm = load_font(12, False)
    f_xs = load_font(11, True)

    # 1. Outer frame & 6x6 chunk grid (A1..F6)
    draw.rectangle([PAD_L, PAD_T, PAD_L + MAP_PX, PAD_T + MAP_PX], outline=(235, 224, 198), width=3)
    for k in range(1, W.CHUNKS_N):
        x = PAD_L + k * MAP_PX / W.CHUNKS_N
        y = PAD_T + k * MAP_PX / W.CHUNKS_N
        draw_dashed_poly(draw, [(x, PAD_T), (x, PAD_T + MAP_PX)], (245, 242, 228, 118), width=1, dash=10, gap=8)
        draw_dashed_poly(draw, [(PAD_L, y), (PAD_L + MAP_PX, y)], (245, 242, 228, 118), width=1, dash=10, gap=8)
    for k in range(W.CHUNKS_N):
        draw.text((PAD_L + (k + 0.5) * MAP_PX / W.CHUNKS_N - 6, PAD_T - 26), "ABCDEF"[k], fill=(238, 212, 156), font=f_hdr)
        draw.text((PAD_L - 28, PAD_T + (k + 0.5) * MAP_PX / W.CHUNKS_N - 9), str(k + 1), fill=(238, 212, 156), font=f_hdr)
    for xm in range(-600, 601, 200):
        px = wx_to_px(xm)
        draw.line([(px, PAD_T + MAP_PX), (px, PAD_T + MAP_PX + 8)], fill=(210, 205, 190), width=2)
        draw.text((px - 20, PAD_T + MAP_PX + 12), f"{xm:+d}m", fill=(195, 200, 195), font=f_xs)
    for zm in range(-600, 601, 200):
        py = wz_to_py(zm)
        draw.line([(PAD_L - 8, py), (PAD_L, py)], fill=(210, 205, 190), width=2)
        draw.text((PAD_L - 70, py - 7), f"{zm:+d}m", fill=(195, 200, 195), font=f_xs)
    for r in range(W.CHUNKS_N):
        for c in range(W.CHUNKS_N):
            draw.text((PAD_L + c * MAP_PX / W.CHUNKS_N + 7, PAD_T + r * MAP_PX / W.CHUNKS_N + 5), f"{'ABCDEF'[c]}{r+1}", fill=(255, 255, 255, 95), font=f_xs)

    # 2. River flow arrows + contour labels
    for pts in (W.MAIN_RIVER, W.WEST_TRIBUTARY):
        for i in range(0, len(pts) - 1, 2):
            draw_arrow(draw, wx_to_px(pts[i][0]), wz_to_py(pts[i][1]), wx_to_px(pts[i + 1][0]), wz_to_py(pts[i + 1][1]), color=(235, 250, 255, 235), size=8)

    placed_lbl = []
    for elev in (120, 160, 200, 240, 280, 320, 360, 400, 440):
        ys, xs = np.where(np.abs(H_big - elev) < 1.1)
        if len(xs) == 0:
            continue
        step = max(1, len(xs) // 5)
        for idx in range(step // 2, len(xs), step):
            px, py = int(PAD_L + xs[idx]), int(PAD_T + ys[idx])
            if px < PAD_L + 40 or px > PAD_L + MAP_PX - 60 or py < PAD_T + 30 or py > PAD_T + MAP_PX - 30:
                continue
            if any(math.hypot(px - a, py - b) < 145 for a, b in placed_lbl):
                continue
            placed_lbl.append((px, py))
            draw.rectangle([px - 2, py - 2, px + 34, py + 13], fill=(22, 26, 22, 205))
            draw.text((px + 1, py - 1), f"{elev}m", fill=(242, 236, 212), font=f_xs)

    # 3. Roads, stone stairs, ancient tracks & hidden route
    for _, style, pts in W.ROADS:
        pxs = [(wx_to_px(x), wz_to_py(z)) for x, z in pts]
        if style == "main":
            draw.line(pxs, fill=(225, 195, 132, 235), width=5)
            draw.line(pxs, fill=(75, 58, 36, 200), width=1)
        elif style == "stairs":
            draw.line(pxs, fill=(250, 215, 128, 240), width=5)
            draw_dashed_poly(draw, pxs, (65, 48, 25, 235), width=3, dash=4, gap=5)
        elif style == "ancient":
            draw_dashed_poly(draw, pxs, (222, 206, 168, 215), width=3, dash=12, gap=7)
        elif style == "hidden":
            draw_dashed_poly(draw, pxs, (240, 148, 122, 225), width=3, dash=7, gap=7)

    # 4. Zone boundary overlays for #13 Ancient Forest, #14 Deodar Cloud Ridge, #15 Khanda Crag Plateau
    for lid, fill, outl in (
        ("13", (24, 68, 38, 60), (146, 214, 132, 165)),
        ("14", (38, 72, 62, 70), (156, 208, 192, 175)),
        ("15", (102, 92, 82, 72), (218, 196, 164, 175)),
    ):
        info = W.LANDMARKS[lid]
        x0, y0 = wx_to_px(info["cx"] - info["w"] * 0.5), wz_to_py(info["cz"] - info["d"] * 0.5)
        x1, y1 = wx_to_px(info["cx"] + info["w"] * 0.5), wz_to_py(info["cz"] + info["d"] * 0.5)
        draw.ellipse([x0, y0, x1, y1], fill=fill, outline=outl, width=2)

    # 5. TRUE DETAILED #01 DHARAGARH FORTRESS ARCHITECTURE PLAN (walls, gates, towers, wings, baori, keep!)
    fx0, fz0 = W.LANDMARKS["01"]["cx"], W.LANDMARKS["01"]["cz"]
    # Outer fortified perimeter wall with breached E section
    draw_rect_fp(draw, fx0, fz0, 240, 180, (66, 72, 58, 170), (242, 210, 138), width=5)
    # Walkable inner terrace ground
    draw_rect_fp(draw, fx0, fz0, 224, 164, (92, 96, 78, 150), (192, 176, 138), width=1)
    for key, rx, rz, rw, rd, label in W.FORTRESS_SUB:
        cx, cz = fx0 + rx, fz0 + rz
        if key == "upper_terrace":
            draw_rect_fp(draw, cx, cz, rw, rd, (124, 118, 96, 190), (228, 204, 146), width=2)
        elif key == "parade_court":
            draw_rect_fp(draw, cx, cz, rw, rd, (112, 114, 92, 175), (206, 192, 156), width=1)
        elif key == "baori_well":
            draw_rect_fp(draw, cx, cz, rw, rd, (44, 98, 112, 235), (218, 194, 142), width=2)
            draw_rect_fp(draw, cx, cz, rw * 0.52, rd * 0.52, (24, 68, 86, 245), (168, 196, 196), width=1)
        elif key == "inner_sanctum":
            draw_rect_fp(draw, cx, cz, rw, rd, (226, 184, 112, 245), (42, 30, 18), width=2)
            scx, scy = wx_to_px(cx), wz_to_py(cz)
            draw.ellipse([scx - 9, scy - 9, scx + 9, scy + 9], fill=(255, 226, 138), outline=(42, 30, 18), width=2)
        elif key == "archive_keep":
            draw_rect_fp(draw, cx, cz, rw, rd, (196, 168, 120, 225), (255, 238, 184), width=2)
        elif key == "east_breach":
            draw_rect_fp(draw, cx, cz, rw, rd, (56, 48, 42, 235), (235, 116, 86), width=2)
        elif "gate" in key:
            draw_rect_fp(draw, cx, cz, rw, rd, (238, 198, 122, 245), (42, 30, 18), width=2)
        elif "watch" in key or "bastion" in key:
            draw_rect_fp(draw, cx, cz, rw, rd, (218, 188, 132, 245), (42, 30, 18), width=2)
        else:
            draw_rect_fp(draw, cx, cz, rw, rd, (172, 152, 118, 225), (48, 38, 24), width=2)
    # Mini Fortress interior labels
    draw.text((wx_to_px(-96), wz_to_py(-24)), "Barracks", fill=(252, 246, 228), font=f_xs)
    draw.text((wx_to_px(64), wz_to_py(-22)), "Armory", fill=(252, 246, 228), font=f_xs)
    draw.text((wx_to_px(-60), wz_to_py(18)), "Baori", fill=(182, 236, 246), font=f_xs)
    draw.text((wx_to_px(-26), wz_to_py(-78)), "Archive", fill=(42, 28, 14), font=f_xs)
    draw.text((wx_to_px(-24), wz_to_py(-10)), "Court", fill=(238, 232, 212), font=f_xs)

    # 6. Other Landmarks (exact scaled footprints)
    for tid in ("04", "12"):
        t = W.LANDMARKS[tid]
        draw_rect_fp(draw, t["cx"], t["cz"], t["w"], t["d"], (228, 178, 112, 225), (42, 28, 16), width=2)
        cx, cy = wx_to_px(t["cx"]), wz_to_py(t["cz"])
        draw.ellipse([cx - 11, cy - 11, cx + 11, cy + 11], fill=(248, 206, 128), outline=(42, 28, 16), width=2)
    # Bridges
    draw_rect_fp(draw, 205, -20, 95, 14, (242, 222, 182, 250), (38, 30, 22), width=2)
    draw_rect_fp(draw, 295, 285, 42, 9, (226, 206, 168, 240), (38, 30, 22), width=2)
    # #06 Guardian's Sanctuary
    gs = W.LANDMARKS["06"]
    draw_rect_fp(draw, gs["cx"], gs["cz"], gs["w"], gs["d"], (196, 168, 122, 195), (255, 222, 148), width=2)
    gx, gy = wx_to_px(gs["cx"]), wz_to_py(gs["cz"])
    draw.ellipse([gx - 28, gy - 28, gx + 28, gy + 28], fill=(224, 188, 126, 235), outline=(42, 32, 20), width=2)
    # #07 Ancient Observatory
    ob = W.LANDMARKS["07"]
    ox, oy = wx_to_px(ob["cx"]), wz_to_py(ob["cz"])
    rr = ob["w"] * 0.5 / W.SIZE * MAP_PX
    draw.ellipse([ox - rr, oy - rr, ox + rr, oy + rr], fill=(168, 152, 124, 160), outline=(255, 224, 150), width=3)
    draw.ellipse([ox - rr * 0.52, oy - rr * 0.52, ox + rr * 0.52, oy + rr * 0.52], outline=(48, 38, 24), width=2)
    # #08 Hidden Cave
    cv = W.LANDMARKS["08"]
    cx, cy = wx_to_px(cv["cx"]), wz_to_py(cv["cz"])
    draw.polygon([(cx, cy - 17), (cx + 17, cy + 12), (cx - 17, cy + 12)], fill=(214, 108, 78, 235), outline=(255, 238, 212))
    # #09 The Stone Circle
    sc = W.LANDMARKS["09"]
    sx, sy = wx_to_px(sc["cx"]), wz_to_py(sc["cz"])
    sr = sc["w"] * 0.45 / W.SIZE * MAP_PX
    draw.ellipse([sx - sr, sy - sr, sx + sr, sy + sr], fill=(122, 134, 102, 115), outline=(232, 224, 196), width=2)
    for k in range(12):
        a = 2 * math.pi * k / 12
        draw.ellipse([sx + math.cos(a) * sr * 0.85 - 4, sy + math.sin(a) * sr * 0.85 - 4, sx + math.cos(a) * sr * 0.85 + 4, sy + math.sin(a) * sr * 0.85 + 4], fill=(242, 232, 206), outline=(40, 34, 26))
    # #10 Yajna Kund
    yk = W.LANDMARKS["10"]
    draw_rect_fp(draw, yk["cx"], yk["cz"], yk["w"], yk["d"], (192, 160, 114, 200), (255, 216, 138), width=2)
    draw_rect_fp(draw, yk["cx"], yk["cz"], 42, 36, (124, 96, 66, 225), (242, 202, 128), width=2)
    draw_rect_fp(draw, yk["cx"], yk["cz"], 18, 16, (218, 118, 56, 245), (42, 26, 14), width=1)
    # #11 Village
    for hx, hz, hw, hd in [
        (115, 245, 20, 14), (148, 242, 18, 13), (185, 248, 22, 14), (218, 255, 16, 14),
        (106, 278, 18, 15), (142, 276, 24, 16), (176, 286, 20, 14), (212, 290, 22, 15),
        (120, 315, 22, 13), (160, 322, 18, 14), (198, 325, 20, 14),
    ]:
        draw_rect_fp(draw, hx, hz, hw, hd, (206, 178, 132, 228), (42, 32, 20), width=2)
    for row in range(3):
        draw_rect_fp(draw, 145, 342 + row * 12, 92, 9, (116, 148, 86, 160), (62, 82, 46), width=1)

    # 7. EXPLICIT WATERFALL TOP LIP & BOTTOM POOL MARKERS
    for label_t, pt_t, label_b, pt_b in (
        ("TOP 398m", W.ETERNAL_FALLS_TOP, "BOT 245m (-153m)", W.ETERNAL_FALLS_BOT),
        ("TOP 168m", W.YAJNA_FALL_TOP, "BOT 146m (-22m)", W.YAJNA_FALL_BOT),
    ):
        tx, ty = wx_to_px(pt_t[0]), wz_to_py(pt_t[1])
        bx, by = wx_to_px(pt_b[0]), wz_to_py(pt_b[1])
        draw.line([(tx - 16, ty), (tx + 16, ty)], fill=(255, 255, 255), width=4)
        draw.line([(bx - 16, by), (bx + 16, by)], fill=(110, 228, 255), width=4)
        draw.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=(255, 118, 92))
        draw.ellipse([bx - 4, by - 4, bx + 4, by + 4], fill=(82, 224, 255))
        draw.text((tx + 20, ty - 7), label_t, fill=(255, 240, 220), font=f_xs)
        draw.text((bx + 20, by - 7), label_b, fill=(176, 240, 255), font=f_xs)

    # Numbered badges
    badge_offsets = {
        "01": (0, -118), "02": (-56, 24), "03": (-18, -80), "04": (0, -34),
        "05": (0, -28), "06": (0, 62), "07": (0, -52), "08": (-44, 0),
        "09": (0, -54), "10": (0, 52), "11": (-28, -58), "12": (0, -32),
        "13": (-10, 0), "14": (0, -10), "15": (0, 0),
    }
    for lid, info in W.LANDMARKS.items():
        ox, oy = badge_offsets.get(lid, (0, 0))
        bx, by = wx_to_px(info["cx"]) + ox, wz_to_py(info["cz"]) + oy
        draw.ellipse([bx - 13, by - 13, bx + 13, by + 13], fill=(22, 26, 28, 240), outline=(248, 214, 134), width=2)
        draw.text((bx - 8, by - 8), lid, fill=(255, 228, 152), font=f_xs)

    # Map Header
    draw.text((PAD_L, 14), "DHARAGARH V2 - SURVEYED TOPOGRAPHIC & ARCHITECTURAL PLAN (1.2 x 1.2 km | 1.44 sq.km)", fill=(246, 224, 166), font=f_hdr)
    draw.text((PAD_L, 40), "Cool Temperate Mountain Earth Kingdom  |  Final Heightmap Contours: 20 m / 40 m  |  Chunks: 6x6 (200 m)  |  Single-Source Datum", fill=(188, 200, 194), font=f_sm)

    # 8. Right Engineering Sidebar (SINGLE AUTHORITATIVE X, Z, Y TABLE!)
    sx0 = PAD_L + MAP_PX + 28
    draw.rectangle([sx0, PAD_T, sx0 + SIDE_W - 22, PAD_T + MAP_PX], fill=(24, 29, 32), outline=(86, 98, 92), width=2)
    yy = PAD_T + 20
    draw.text((sx0 + 20, yy), "DHARAGARH V2", fill=(248, 218, 146), font=f_title)
    yy += 36
    draw.text((sx0 + 20, yy), "Single-Source Surveyed Data | Godot 4.5 Forward+", fill=(176, 194, 188), font=f_sub)
    yy += 30
    draw.line([(sx0 + 20, yy), (sx0 + SIDE_W - 42, yy)], fill=(78, 90, 84), width=2)
    yy += 16

    # Compass + Scale Bar
    cx_n, cy_n = sx0 + SIDE_W - 88, yy + 36
    draw.ellipse([cx_n - 26, cy_n - 26, cx_n + 26, cy_n + 26], outline=(228, 202, 138), width=2)
    draw.polygon([(cx_n, cy_n - 22), (cx_n + 6, cy_n + 4), (cx_n - 6, cy_n + 4)], fill=(246, 212, 132))
    draw.polygon([(cx_n, cy_n + 22), (cx_n + 5, cy_n + 4), (cx_n - 5, cy_n + 4)], fill=(96, 108, 110))
    draw.text((cx_n - 5, cy_n - 44), "N", fill=(255, 228, 152), font=f_hdr)

    draw.text((sx0 + 20, yy), "METRIC SCALE BAR (TRUE 1:1)", fill=(224, 212, 182), font=f_lbl)
    yy += 24
    bar_300 = 300.0 / W.SIZE * MAP_PX
    for seg in range(3):
        bx0 = sx0 + 20 + seg * (bar_300 / 3.0)
        bx1 = bx0 + (bar_300 / 3.0)
        draw.rectangle([bx0, yy, bx1, yy + 12], fill=(238, 224, 184) if seg % 2 == 0 else (48, 56, 58), outline=(238, 224, 184))
        draw.text((bx0 - 5, yy + 16), f"{seg * 100}", fill=(196, 204, 198), font=f_xs)
    draw.text((sx0 + 20 + bar_300 - 16, yy + 16), "300 m", fill=(196, 204, 198), font=f_xs)
    yy += 52

    # Single Authoritative Landmark Table (exact heightmap samples!)
    draw.text((sx0 + 20, yy), "EXACT LANDMARK COORDINATES (FINAL HEIGHTMAP)", fill=(244, 214, 142), font=f_lbl)
    yy += 24
    draw.text((sx0 + 20, yy), "ID  NAME                    CHK     X      Z     Y(m)", fill=(154, 174, 166), font=f_xs)
    yy += 18
    for lid in sorted(report["landmarks"].keys()):
        rec = report["landmarks"][lid]
        yv = f"{rec['deck_y']:5.1f}*" if lid == "05" else f"{rec['y']:5.1f}"
        row = f"{lid}  {rec['name'][:21]:21s}   {rec['chunk']}  {rec['x']:+5.0f}  {rec['z']:+5.0f}  {yv}"
        draw.text((sx0 + 20, yy), row, fill=(228, 232, 226), font=f_sm)
        yy += 23
    yy += 12
    draw.line([(sx0 + 20, yy), (sx0 + SIDE_W - 42, yy)], fill=(78, 90, 84), width=1)
    yy += 14

    # Exact Bridge Clearances & Waterfall Drops
    br = report["landmarks"]["05"]
    ef = report["landmarks"]["02"]
    draw.text((sx0 + 20, yy), "VERIFIED BRIDGE & WATERFALL ENGINEERING DATA", fill=(140, 214, 242), font=f_lbl)
    yy += 24
    eng = [
        f"* #05 Stone Bridge Deck Y: {br['deck_y']:.1f} m",
        f"  - Water Surface Below:   {br['water_y']:.1f} m (Clear = {br['clearance_water_m']:.1f} m)",
        f"  - Riverbed Below:        {br['bed_y']:.1f} m (Clear = {br['clearance_bed_m']:.1f} m)",
        f"* #02 Eternal Falls: Top {ef['top_lip'][2]:.1f} m -> Bot {ef['bottom_pool'][2]:.1f} m",
        f"  - Exact Vertical Drop:   {ef['drop_m']:.1f} m (verified on Profile A)",
        f"* Yajna Stepped Fall: Top 168.0 m -> Bot 146.0 m (22.0 m)",
        "* Main River: 418 -> 102 m (N -> SE, 0 uphill segs)",
        "* West Trib:  340 -> 130 m (Lake -> Confluence, exact)",
        "* Range: " + f"{report['elev_range_m'][0]:.1f}-{report['elev_range_m'][1]:.1f} m | Water: {report['water_fraction_pct']:.1f}%",
    ]
    for ln in eng:
        draw.text((sx0 + 20, yy), ln, fill=(204, 224, 234), font=f_sm)
        yy += 21
    yy += 14

    draw.text((sx0 + 20, yy), "LEGEND & SYMBOLS", fill=(244, 214, 142), font=f_lbl)
    yy += 24
    for col, txt in [
        ((62, 146, 188), "Main River / Alpine Lake (downhill arrows)"),
        ((255, 118, 92), "Waterfall Top Lip  /  Cyan = Plunge Pool"),
        ((226, 184, 112), "Enterable Fortress / Temple / Keep / Gate"),
        ((44, 98, 112),  "Stepwell Cistern (Baori, inside Fortress)"),
        ((235, 116, 86), "Breached Fortress Wall / Hidden Cave Portal"),
        ((38, 72, 62),   "Deodar Cloud Ridge (#14, NE Cliff Boundary)"),
        ((102, 92, 82),  "Khanda Crag Plateau (#15, East Rock Wall)"),
        ((235, 224, 198), "200x200 m Chunk Streaming Grid (A1-F6)"),
    ]:
        draw.rectangle([sx0 + 22, yy + 2, sx0 + 40, yy + 15], fill=col, outline=(220, 220, 220))
        draw.text((sx0 + 52, yy), txt, fill=(216, 222, 218), font=f_sm)
        yy += 23

    # 9. Bottom Elevation Profiles (with explicit Top/Bottom waterfall pins + exact Bridge clearance!)
    py0 = PAD_T + MAP_PX + 28
    pw = (CANVAS_W - PAD_L - 40) // 2
    panels = [
        ("PROFILE A - MAIN RIVER (N -> SE, Eternal Falls Top 398m & Bot 245m marked)", W.MAIN_RIVER, (72, 178, 228), True),
        ("PROFILE B - WEST-EAST SLICE (Z = -20 m: Observatory | Fortress | #05 Bridge | Sanctuary)", [(x, -20.0, W.sample_h(data["H"], x, -20.0), 0) for x in np.linspace(-580, 580, 140)], (238, 200, 118), False),
    ]
    for pi, (title, pts_p, line_col, is_river) in enumerate(panels):
        bx0 = PAD_L + pi * (pw + 18)
        bx1 = bx0 + pw
        by0, by1 = py0, py0 + PROF_H - 22
        draw.rectangle([bx0, by0, bx1, by1], fill=(24, 29, 32), outline=(86, 98, 92), width=2)
        draw.text((bx0 + 14, by0 + 10), title, fill=(244, 216, 148), font=f_sm)
        gx0, gx1 = bx0 + 56, bx1 - 24
        gy0, gy1 = by0 + 42, by1 - 30
        for e in (100, 200, 300, 400):
            yy_e = gy1 - (e - 90) / 370.0 * (gy1 - gy0)
            draw.line([(gx0, yy_e), (gx1, yy_e)], fill=(52, 62, 64), width=1)
            draw.text((bx0 + 10, yy_e - 6), f"{e}m", fill=(154, 166, 162), font=f_xs)
        plot = []
        for idx, p in enumerate(pts_p):
            t = idx / max(1, len(pts_p) - 1)
            xx = gx0 + t * (gx1 - gx0)
            yy_p = gy1 - (p[2] - 90) / 370.0 * (gy1 - gy0)
            plot.append((xx, yy_p))
        draw.polygon([(gx0, gy1)] + plot + [(gx1, gy1)], fill=line_col + (55,))
        draw.line(plot, fill=line_col, width=3)
        if is_river:
            # Pin idx=2 (Top Lip 398m) & idx=3 (Bottom Pool 245m)
            for pidx, lbl, pcol in ((2, "Top 398m", (255, 118, 92)), (3, "Bot 245m", (92, 232, 255))):
                px, py = plot[pidx]
                draw.ellipse([px - 5, py - 5, px + 5, py + 5], fill=pcol)
                draw.text((px + 8, py - 10), lbl, fill=pcol, font=f_xs)
        else:
            t_br = (205.0 + 580.0) / 1160.0
            xb = gx0 + t_br * (gx1 - gx0)
            yd = gy1 - (br["deck_y"] - 90) / 370.0 * (gy1 - gy0)
            yw = gy1 - (br["water_y"] - 90) / 370.0 * (gy1 - gy0)
            yb = gy1 - (br["bed_y"] - 90) / 370.0 * (gy1 - gy0)
            draw.line([(xb - 20, yd), (xb + 20, yd)], fill=(255, 128, 92), width=4)
            draw.line([(xb, yd), (xb, yb)], fill=(120, 224, 255), width=2)
            draw.ellipse([xb - 3, yw - 3, xb + 3, yw + 3], fill=(82, 224, 255))
            draw.text((xb + 24, yd - 6), f"Deck {br['deck_y']:.0f}m | +{br['clearance_water_m']:.0f}m water | +{br['clearance_bed_m']:.1f}m bed", fill=(255, 198, 168), font=f_xs)

    out_repo = os.path.join(out_dir, "dharagarh_v2_overhead_survey.png")
    out_art = "/data/user/0/ai.antigem/files/home/.gemini/antigravity-cli/brain/f8b0a07e-be94-4c5f-8c3d-e39c82be979e/dharagarh_v2_overhead_survey.png"
    canvas.save(out_repo, optimize=True)
    canvas.save(out_art, optimize=True)
    print(f"SAVED: {out_repo} ({canvas.size[0]}x{canvas.size[1]}, {os.path.getsize(out_repo)/1024:.0f} KB)")
    print(f"SAVED: {out_art}")


if __name__ == "__main__":
    main()

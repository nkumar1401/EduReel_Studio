import argparse
import json
import math
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]


def find_font(project, hindi=False, bold=False):
    key = "hindi_font_path" if hindi else "font_path"
    configured = project.get(key)
    candidates = [configured] if configured else []
    if os.name == "nt":
        if hindi:
            candidates += [
                "C:/Windows/Fonts/NirmalaB.ttf" if bold else "C:/Windows/Fonts/Nirmala.ttf",
                "C:/Windows/Fonts/Nirmala.ttf",
                "C:/Windows/Fonts/mangal.ttf",
            ]
        else:
            candidates += [
                "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
                "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
                "C:/Windows/Fonts/arial.ttf",
            ]
    else:
        candidates += [
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf" if hindi else
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    for item in candidates:
        if item and Path(item).exists():
            return item
    return None


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size) if path else ImageFont.load_default()
    except Exception:
        return ImageFont.load_default()


def hex_to_rgb(hex_color):
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def ease_out_cubic(x):
    x = max(0.0, min(1.0, x))
    return 1.0 - pow(1.0 - x, 3)


def wrap_text(draw, text, font, max_width):
    words = str(text).split()
    lines, line = [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0, 0), test, font=font)[2] <= max_width or not line:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def build_space_backdrop(w, h, bg_rgb, accent_rgb):
    """Precompute a rich cosmic radial-gradient backdrop with subtle blueprint grid and nebula clouds."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / w
    ny = yy / h

    # Deep space base gradient
    base = np.zeros((h, w, 3), dtype=np.float32)
    base[..., 0] = bg_rgb[0] + 8 * (1.0 - ny)
    base[..., 1] = bg_rgb[1] + 14 * (1.0 - abs(ny - 0.45))
    base[..., 2] = bg_rgb[2] + 32 * (1.0 - abs(ny - 0.42))

    # Nebula glow 1 (center-top cyan/blue)
    d1 = np.exp(-((nx - 0.5) ** 2 / 0.18 + (ny - 0.44) ** 2 / 0.08))
    # Nebula glow 2 (lower-right indigo/violet)
    d2 = np.exp(-((nx - 0.78) ** 2 / 0.20 + (ny - 0.65) ** 2 / 0.12))

    base[..., 0] += d1 * accent_rgb[0] * 0.18 + d2 * 90 * 0.22
    base[..., 1] += d1 * accent_rgb[1] * 0.22 + d2 * 50 * 0.20
    base[..., 2] += d1 * accent_rgb[2] * 0.28 + d2 * 165 * 0.26

    # Subtle Huge-If-True style blueprint tech grid with radial vignette
    step = max(40, int(w / 18))
    grid_mask = ((xx.astype(np.int32) % step == 0) | (yy.astype(np.int32) % step == 0)).astype(np.float32)
    vignette = np.exp(-((nx - 0.5) ** 2 / 0.35 + (ny - 0.48) ** 2 / 0.25))
    grid_strength = grid_mask * vignette * 0.14
    base[..., 0] += grid_strength * accent_rgb[0]
    base[..., 1] += grid_strength * accent_rgb[1]
    base[..., 2] += grid_strength * accent_rgb[2]

    arr = np.clip(base, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


_EARTH_CACHE = {}


def _get_earth_grid(size_px, light_dir):
    key = (size_px, light_dir)
    if key in _EARTH_CACHE:
        return _EARTH_CACHE[key]
    s = size_px
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    c = (s - 1) / 2.0
    r = s * 0.42
    nx = (xx - c) / r
    ny = (yy - c) / r
    r2 = nx * nx + ny * ny
    inside = r2 <= 1.0
    nz = np.sqrt(np.maximum(0.0, 1.0 - r2))

    tilt = math.radians(23.5)
    ty = ny * math.cos(tilt) - nz * math.sin(tilt)
    tz = ny * math.sin(tilt) + nz * math.cos(tilt)
    lat = np.arcsin(np.clip(ty, -1.0, 1.0))
    base_lon = np.arctan2(nx, tz)
    is_ice = np.abs(lat) > 1.25

    lx, ly, lz = light_dir
    lnorm = math.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / lnorm, ly / lnorm, lz / lnorm
    ndotl = nx * lx + ny * ly + nz * lz
    diffuse = np.clip(ndotl, 0.0, 1.0) ** 0.85

    hx, hy, hz = lx, ly, lz + 1.0
    hnorm = math.sqrt(hx * hx + hy * hy + hz * hz)
    spec_base = (np.clip((nx * hx + ny * hy + nz * hz) / hnorm, 0.0, 1.0) ** 28) * 0.45

    rim = (np.clip(1.0 - nz, 0.0, 1.0) ** 3.2) * np.clip(ndotl + 0.45, 0.12, 1.0)
    dist = np.sqrt(r2)
    halo = np.exp(-((dist - 1.0) ** 2) / 0.008) * (dist >= 0.96)
    alpha = np.where(inside, 255.0, np.clip(halo * 160.0, 0.0, 255.0))

    grid = (lat, base_lon, is_ice, ndotl, diffuse, spec_base, rim, inside, alpha, np.cos(lat * 2.2), np.sin(lat * 3.0 + 0.4), np.cos(lat * 2.0), np.sin(lat * 4.0))
    _EARTH_CACHE[key] = grid
    return grid


def render_3d_earth(size_px, angle, light_dir=(-0.55, -0.35, 0.75), show_night_lights=False):
    """Render a 3D-shaded rotating Earth sphere with oceans, continents, clouds, and atmosphere."""
    s = size_px
    lat, base_lon, is_ice, ndotl, diffuse, spec_base, rim, inside, alpha, clat22, slat30, clat20, slat40 = _get_earth_grid(s, light_dir)

    lon = base_lon + angle
    land_val = (
        np.sin(lon * 2.0 + 0.5) * clat22
        + 0.55 * np.sin(lon * 3.0 - 1.1) * slat30
        + 0.35 * np.cos(lon * 5.0 + lat * 4.0)
    )
    is_land = land_val > 0.28

    clon = lon + angle * 0.25
    cloud_val = np.sin(clon * 3.0 + lat * 2.0) * 0.5 + np.cos(clon * 5.0 - lat * 4.0) * 0.5
    cloud_alpha = np.clip((cloud_val - 0.35) * 1.4, 0.0, 0.72)

    col = np.empty((s, s, 3), dtype=np.float32)
    col[..., 0] = 16
    col[..., 1] = 88
    col[..., 2] = 185
    col[is_land] = (46, 168, 92)
    col[is_ice] = (235, 245, 255)

    col = col * (1.0 - cloud_alpha[..., None]) + 247.0 * cloud_alpha[..., None]

    ambient = 0.08 if show_night_lights else 0.16
    shade = ambient + (1.0 - ambient) * diffuse
    spec = spec_base * (~is_land)
    lit = col * shade[..., None] + spec[..., None] * 255.0

    if show_night_lights:
        night_mask = (ndotl < -0.05) & is_land & (~is_ice)
        city = (np.sin(lon * 24.0) * np.cos(lat * 22.0)) > 0.78
        lit[night_mask & city] = (255, 210, 95)

    lit = lit * (1.0 - rim[..., None] * 0.65) + np.array([75, 195, 255], dtype=np.float32) * (rim[..., None] * 0.85)
    out_rgb = np.where(inside[..., None], np.clip(lit, 0, 255), np.array([65, 185, 255], dtype=np.float32))
    rgba = np.dstack([out_rgb, alpha]).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def draw_supersampled_visual(canvas, visual, cx, cy, scale, accent_rgb, ink_rgb, t, duration):
    """Draw smooth 2x-supersampled vector/3D graphics onto an RGBA overlay and composite it."""
    box = int(580 * scale)
    ss = 2
    sbox = box * ss
    sc = sbox / 2.0
    ov = Image.new("RGBA", (sbox, sbox), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if visual == "earth_spin":
        # Tilted axis behind & in front + glowing equatorial speed ring
        rad = math.radians(23.5)
        ax_len = 235 * scale * ss
        dx, dy = math.sin(rad) * ax_len, -math.cos(rad) * ax_len
        d.line((sc - dx, sc - dy, sc + dx, sc + dy), fill=(56, 189, 248, 170), width=int(5 * scale * ss))

        earth = render_3d_earth(int(430 * scale * ss), t * 1.45)
        ov.alpha_composite(earth, (int(sc - earth.width / 2), int(sc - earth.height / 2)))

        # Tilted elliptical orbit/spin ring
        ring_rx, ring_ry = 245 * scale * ss, 62 * scale * ss
        d.arc((sc - ring_rx, sc - ring_ry + 185 * scale * ss, sc + ring_rx, sc + ring_ry + 185 * scale * ss),
              start=0, end=360, fill=(56, 189, 248, 110), width=int(3 * scale * ss))
        for i in range(6):
            a = t * 2.2 + i * (math.pi / 3)
            ox = sc + math.cos(a) * ring_rx
            oy = sc + math.sin(a) * ring_ry + 185 * scale * ss
            rr = 7 * scale * ss
            d.ellipse((ox - rr, oy - rr, ox + rr, oy + rr), fill=(250, 204, 21, 230))

        # Top spin arrow
        ar = 58 * scale * ss
        tx, ty = sc + dx * 0.85, sc + dy * 0.85
        d.arc((tx - ar, ty - ar * 0.4, tx + ar, ty + ar * 0.4), start=15, end=310, fill=(250, 204, 21, 240), width=int(5 * scale * ss))

    elif visual == "nebula_cloud":
        prog = t / max(duration, 1.0)
        eased = ease_out_cubic(prog)
        # Swirling spiral dust arms
        for i in range(64):
            arm = i % 3
            frac = (i // 3) / 21.0
            a = t * (1.2 + (1.0 - frac) * 1.6) + arm * (2 * math.pi / 3) + frac * 4.2
            dist = (245 - 125 * eased) * (0.25 + 0.75 * frac) * scale * ss
            px = sc + math.cos(a) * dist
            py = sc + math.sin(a) * dist * 0.68
            pr = (3.5 + (1.0 - frac) * 6.5) * scale * ss
            col = (56, 189, 248, 190) if i % 2 == 0 else (251, 191, 36, 180)
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=col)

        # Glowing proto-Earth core
        core_r = (26 + 44 * eased) * scale * ss
        for g_mult, alpha in ((2.1, 45), (1.5, 95), (1.0, 255)):
            gr = core_r * g_mult
            c_fill = (251, 146, 60, alpha) if g_mult > 1.0 else (253, 224, 71, 255)
            d.ellipse((sc - gr, sc - gr, sc + gr, sc + gr), fill=c_fill)

    elif visual == "angular_momentum":
        cycle = (t % 4.0) / 4.0
        expand = 0.5 + 0.5 * math.cos(cycle * math.pi * 2)
        ring_r = (105 + 125 * expand) * scale * ss
        speed = 2.0 + (1.0 - expand) * 5.2

        # Outer & inner guide rings
        d.ellipse((sc - ring_r, sc - ring_r, sc + ring_r, sc + ring_r), outline=(56, 189, 248, 140), width=int(4 * scale * ss))
        d.ellipse((sc - ring_r * 0.92, sc - ring_r * 0.92, sc + ring_r * 0.92, sc + ring_r * 0.92), outline=(255, 255, 255, 40), width=int(2 * scale * ss))

        # Orbiting mass nodes with motion-blur trail
        for i in range(4):
            base_a = t * speed + i * (math.pi / 2)
            for trail in range(6, -1, -1):
                ta = base_a - trail * 0.11
                px = sc + math.cos(ta) * ring_r
                py = sc + math.sin(ta) * ring_r
                pr = (16 - trail * 1.8) * scale * ss
                alpha = int(240 * (1.0 - trail / 7.0))
                d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(250, 204, 21, alpha))

        # Central spinning core
        cr = 34 * scale * ss
        d.ellipse((sc - cr * 1.5, sc - cr * 1.5, sc + cr * 1.5, sc + cr * 1.5), fill=(56, 189, 248, 65))
        d.ellipse((sc - cr, sc - cr, sc + cr, sc + cr), fill=(56, 189, 248, 255), outline=(255, 255, 255, 220), width=int(3 * scale * ss))

    elif visual == "vacuum_space":
        # Expanding zero-friction ripples
        for ring in range(3):
            prog = ((t * 0.45 + ring / 3.0) % 1.0)
            rr = (145 + 115 * prog) * scale * ss
            alpha = int(150 * (1.0 - prog))
            d.ellipse((sc - rr, sc - rr, sc + rr, sc + rr), outline=(56, 189, 248, alpha), width=int(3 * scale * ss))

        earth = render_3d_earth(int(390 * scale * ss), t * 1.35)
        ov.alpha_composite(earth, (int(sc - earth.width / 2), int(sc - earth.height / 2)))

    elif visual == "day_night":
        # Glowing Sun on the left
        sx, sy = sc - 195 * scale * ss, sc
        sun_r = (48 + math.sin(t * 3.0) * 3) * scale * ss
        for gm, al in ((2.3, 35), (1.6, 85), (1.2, 150)):
            gr = sun_r * gm
            d.ellipse((sx - gr, sy - gr, sx + gr, sy + gr), fill=(251, 146, 60, al))
        d.ellipse((sx - sun_r, sy - sun_r, sx + sun_r, sy + sun_r), fill=(253, 224, 71, 255))

        # Animated light rays toward Earth
        for ray in range(5):
            ry = sy + (ray - 2) * 38 * scale * ss
            rx = sx + 78 * scale * ss + ((t * 110) % 48) * scale * ss
            d.line((rx, ry, rx + 42 * scale * ss, ry), fill=(253, 224, 71, 180), width=int(4 * scale * ss))

        # 3D Earth lit from the left with city lights on the dark right side!
        earth = render_3d_earth(int(365 * scale * ss), t * 1.4, light_dir=(-0.95, -0.08, 0.25), show_night_lights=True)
        ov.alpha_composite(earth, (int(sc + 65 * scale * ss - earth.width / 2), int(sc - earth.height / 2)))

    elif visual == "ai_brain":
        # 3-layer animated neural network with pulsing signal packets
        layers = [
            [(sc - 170 * scale * ss, sc + (i - 1) * 105 * scale * ss) for i in range(3)],
            [(sc, sc + (i - 1.5) * 85 * scale * ss) for i in range(4)],
            [(sc + 170 * scale * ss, sc + (i - 1) * 105 * scale * ss) for i in range(3)],
        ]
        for l_idx in range(len(layers) - 1):
            for idx_a, (x1, y1) in enumerate(layers[l_idx]):
                for idx_b, (x2, y2) in enumerate(layers[l_idx + 1]):
                    d.line((x1, y1, x2, y2), fill=(56, 189, 248, 70), width=int(2.5 * scale * ss))
                    # Traveling signal pulse
                    p = (t * 1.3 + (idx_a * 0.27 + idx_b * 0.19 + l_idx * 0.5)) % 1.0
                    px = x1 + (x2 - x1) * p
                    py = y1 + (y2 - y1) * p
                    pr = 4.5 * scale * ss
                    d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(250, 204, 21, 220))
        for layer in layers:
            for nx, ny in layer:
                nr = 16 * scale * ss
                d.ellipse((nx - nr * 1.4, ny - nr * 1.4, nx + nr * 1.4, ny + nr * 1.4), fill=(56, 189, 248, 55))
                d.ellipse((nx - nr, ny - nr, nx + nr, ny + nr), fill=(15, 23, 42, 255), outline=(56, 189, 248, 240), width=int(3.5 * scale * ss))

    elif visual in ("compute_chips", "blocks"):
        # Glowing AI GPU/processor chip with animated circuit traces
        cw = 165 * scale * ss
        for idx in range(4):
            ang = idx * (math.pi / 2)
            for offset in (-45, 0, 45):
                ox = math.cos(ang) * cw * 0.65 - math.sin(ang) * offset * scale * ss
                oy = math.sin(ang) * cw * 0.65 + math.cos(ang) * offset * scale * ss
                ex = ox + math.cos(ang) * 95 * scale * ss
                ey = oy + math.sin(ang) * 95 * scale * ss
                d.line((sc + ox, sc + oy, sc + ex, sc + ey), fill=(56, 189, 248, 120), width=int(3.5 * scale * ss))
                p = (t * 1.6 + idx * 0.25 + abs(offset) * 0.01) % 1.0
                px = sc + ox + (ex - ox) * p
                py = sc + oy + (ey - oy) * p
                pr = 5 * scale * ss
                d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(250, 204, 21, 240))
        # Outer chip package & pulsing inner die
        d.rounded_rectangle((sc - cw * 0.65, sc - cw * 0.65, sc + cw * 0.65, sc + cw * 0.65), radius=int(18 * scale * ss), fill=(15, 23, 42, 245), outline=(56, 189, 248, 235), width=int(4.5 * scale * ss))
        pulse = 0.36 + 0.05 * math.sin(t * 3.5)
        d.rounded_rectangle((sc - cw * pulse, sc - cw * pulse, sc + cw * pulse, sc + cw * pulse), radius=int(10 * scale * ss), fill=(56, 189, 248, 90), outline=(250, 204, 21, 230), width=int(3.5 * scale * ss))

    elif visual in ("data_network", "transport"):
        # Animated hub-and-spoke network with orbiting data packets
        hubs = [(sc, sc)] + [
            (sc + math.cos(i * math.pi / 3 + t * 0.15) * 185 * scale * ss,
             sc + math.sin(i * math.pi / 3 + t * 0.15) * 155 * scale * ss)
            for i in range(6)
        ]
        for i in range(1, len(hubs)):
            hx, hy = hubs[i]
            d.line((sc, sc, hx, hy), fill=(56, 189, 248, 110), width=int(3 * scale * ss))
            p = (t * 1.1 + i * 0.17) % 1.0
            px = sc + (hx - sc) * p
            py = sc + (hy - sc) * p
            pr = 6 * scale * ss
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(250, 204, 21, 245))
            nr = 18 * scale * ss
            d.ellipse((hx - nr, hy - nr, hx + nr, hy + nr), fill=(15, 23, 42, 250), outline=(56, 189, 248, 220), width=int(3.5 * scale * ss))
        cr = 34 * scale * ss
        d.ellipse((sc - cr * 1.4, sc - cr * 1.4, sc + cr * 1.4, sc + cr * 1.4), fill=(56, 189, 248, 70))
        d.ellipse((sc - cr, sc - cr, sc + cr, sc + cr), fill=(56, 189, 248, 255), outline=(255, 255, 255, 220), width=int(3 * scale * ss))

    elif visual in ("growth_chart", "facts"):
        # Animated rising bar & trendline chart
        bars = [0.32, 0.48, 0.62, 0.78, 0.95]
        prog = ease_out_cubic(t / 1.2)
        base_y = sc + 145 * scale * ss
        pts = []
        for i, bh in enumerate(bars):
            bx = sc - 160 * scale * ss + i * 80 * scale * ss
            h_px = bh * 250 * scale * ss * prog
            col = (250, 204, 21, 220) if i == len(bars) - 1 else (56, 189, 248, 190)
            d.rounded_rectangle((bx - 22 * scale * ss, base_y - h_px, bx + 22 * scale * ss, base_y), radius=int(6 * scale * ss), fill=col)
            pts.append((bx, base_y - h_px - 18 * scale * ss))
        d.line(pts, fill=(255, 255, 255, 220), width=int(4 * scale * ss))
        for px, py in pts:
            pr = 7 * scale * ss
            d.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(250, 204, 21, 255))

    elif visual == "question":
        # Rotating HUD rings + glowing question mark
        for r_base, spd in ((145, 1.2), (185, -0.8)):
            rr = r_base * scale * ss
            a0 = int((t * spd * 60) % 360)
            d.arc((sc - rr, sc - rr, sc + rr, sc + rr), start=a0, end=a0 + 230, fill=(56, 189, 248, 180), width=int(4.5 * scale * ss))
        qf = load_font(find_font({}, False, True), int(155 * scale * ss))
        d.text((sc - 40 * scale * ss, sc - 98 * scale * ss), "?", fill=(250, 204, 21, 245), font=qf)

    elif visual == "closing":
        # Expanding success rings + crisp checkmark
        for ring in range(2):
            p = (t * 0.6 + ring * 0.5) % 1.0
            rr = (105 + 95 * p) * scale * ss
            d.ellipse((sc - rr, sc - rr, sc + rr, sc + rr), outline=(56, 189, 248, int(180 * (1.0 - p))), width=int(3.5 * scale * ss))
        r = 105 * scale * ss
        d.ellipse((sc - r, sc - r, sc + r, sc + r), fill=(15, 23, 42, 230), outline=(56, 189, 248, 240), width=int(5 * scale * ss))
        d.line((sc - 45 * scale * ss, sc + 4 * scale * ss, sc - 10 * scale * ss, sc + 40 * scale * ss, sc + 55 * scale * ss, sc - 38 * scale * ss), fill=(250, 204, 21, 255), width=int(10 * scale * ss))

    else:
        # Clean animated concentric radar fallback
        for idx, rr in enumerate((85, 135, 185)):
            a0 = int((t * (45 + idx * 25)) % 360)
            r_px = rr * scale * ss
            d.arc((sc - r_px, sc - r_px, sc + r_px, sc + r_px), start=a0, end=a0 + 210, fill=(*accent_rgb, 180), width=int(4 * scale * ss))

    downsampled = ov.resize((box, box), Image.Resampling.BILINEAR)
    canvas.alpha_composite(downsampled, (int(cx - box / 2), int(cy - box / 2)))


def draw_text_with_shadow(d, xy, text, font, fill, shadow_offset=3):
    x, y = xy
    d.text((x + shadow_offset, y + shadow_offset), text, font=font, fill=(0, 0, 0, 175))
    d.text((x, y), text, font=font, fill=fill)


def draw_hud_overlay(d, w, h, scale, accent_rgb, t, duration, scene, f_badge, f_stat):
    """Draw Cleo-Abram-style HUD targeting brackets, crosshairs, and animated data callouts."""
    cx, cy = w // 2, int(h * 0.48)
    snap = ease_out_cubic(t / 0.45)
    out_snap = ease_out_cubic((duration - t) / 0.25)
    vis = min(snap, out_snap)

    # Corner L-brackets that snap inward around the center visual
    half = (305 - 35 * snap) * scale
    arm = 34 * scale
    al = int(200 * vis)
    col = (*accent_rgb, al)
    lw = max(2, int(3 * scale))
    for sx in (-1, 1):
        for sy in (-1, 1):
            bx = cx + sx * half
            by = cy + sy * half
            d.line((bx, by, bx - sx * arm, by), fill=col, width=lw)
            d.line((bx, by, bx, by - sy * arm), fill=col, width=lw)

    # Subtle crosshair ticks on left/right edges
    tick_col = (148, 163, 184, int(110 * vis))
    d.line((cx - half - 22 * scale, cy, cx - half - 6 * scale, cy), fill=tick_col, width=lw)
    d.line((cx + half + 6 * scale, cy, cx + half + 22 * scale, cy), fill=tick_col, width=lw)

    # Animated data callout pill (e.g. ticking number counter or key metric)
    stat_label = scene.get("stat_label", "")
    stat_value = scene.get("stat_value", "")
    stat_target = scene.get("stat_target")
    stat_suffix = scene.get("stat_suffix", "")
    if stat_target is not None:
        count_prog = ease_out_cubic((t - 0.25) / 1.1)
        val = int(round(float(stat_target) * count_prog))
        stat_value = f"{val:,}{stat_suffix}"

    if stat_label and stat_value:
        c_prog = ease_out_cubic((t - 0.20) / 0.40) * vis
        box_w, box_h = 330 * scale, 84 * scale
        bx1 = cx + 80 * scale
        by1 = cy - 290 * scale + (1.0 - c_prog) * 18 * scale
        # Leader line from Earth/visual to callout box
        d.line(
            (cx + 95 * scale, cy - 125 * scale, bx1 + 24 * scale, by1 + box_h),
            fill=(250, 204, 21, int(190 * c_prog)),
            width=max(2, int(2.5 * scale)),
        )
        d.ellipse(
            (cx + 89 * scale, cy - 131 * scale, cx + 101 * scale, cy - 119 * scale),
            fill=(250, 204, 21, int(230 * c_prog)),
        )
        d.rounded_rectangle(
            (bx1, by1, bx1 + box_w, by1 + box_h),
            radius=int(14 * scale),
            fill=(10, 16, 32, int(220 * c_prog)),
            outline=(250, 204, 21, int(210 * c_prog)),
            width=max(2, int(2.5 * scale)),
        )
        d.text((bx1 + 18 * scale, by1 + 10 * scale), stat_label, font=f_badge, fill=(250, 204, 21, int(240 * c_prog)))
        d.text((bx1 + 18 * scale, by1 + 38 * scale), stat_value, font=f_stat, fill=(248, 250, 252, int(255 * c_prog)))


THEME_PRESETS = {
    "breaking_news": {"bg": "#0B0F19", "ink": "#F8FAFC", "accent": "#00D2D3", "secondary": "#F43F5E"},
    "deep_tech": {"bg": "#050B14", "ink": "#F8FAFC", "accent": "#00D2D3", "secondary": "#FACC15"},
    "india_growth": {"bg": "#081226", "ink": "#F8FAFC", "accent": "#00D2D3", "secondary": "#F59E0B"},
    "thought_piece": {"bg": "#111318", "ink": "#F8FAFC", "accent": "#00D2D3", "secondary": "#5EEAD4"},
}


def resolve_palette(project):
    preset = THEME_PRESETS.get(project.get("theme", ""), {})
    bg = project.get("background") or preset.get("bg", "#070B19")
    ink = project.get("ink") or preset.get("ink", "#F8FAFC")
    # Feroza (#00D2D3) default signature brand accent
    accent = project.get("accent") or preset.get("accent", "#00D2D3")
    secondary = project.get("secondary") or preset.get("secondary", "#FACC15")
    return hex_to_rgb(bg), hex_to_rgb(ink), hex_to_rgb(accent), hex_to_rgb(secondary)


def render_frame(scene, idx, total_scenes, project, language, t, duration, global_progress, backdrop, stars, fonts):
    w, h = backdrop.size
    scale = w / 1080.0
    _, ink_rgb, accent_rgb, sec_rgb = resolve_palette(project)

    # Scene fade-in/out envelope
    fade_in = min(1.0, t / 0.35)
    fade_out = min(1.0, (duration - t) / 0.30)
    scene_alpha = max(0.0, min(fade_in, fade_out))

    frame = backdrop.copy().convert("RGBA")
    d = ImageDraw.Draw(frame)

    # Twinkling parallax stars
    for sx, sy, sr, phase, speed in stars:
        tw = 0.45 + 0.55 * math.sin(t * speed + phase)
        al = int(210 * tw)
        py = (sy + t * 8 * sr) % h
        d.ellipse((sx - sr, py - sr, sx + sr, py + sr), fill=(226, 232, 240, al))

    f_en, f_hi, f_body_en, f_body_hi, f_badge, f_footer, f_stat = fonts
    layout = scene.get("layout", "hero_center")

    # Top scene pill badge (dynamic category + Feroza signature)
    category = str(scene.get("category") or project.get("category") or "TECH & SCIENCE").upper()
    pill_text = f"SCENE {idx + 1:02d} / {total_scenes:02d}  •  {category}"
    pb = d.textbbox((0, 0), pill_text, font=f_badge)
    pw = (pb[2] - pb[0]) + 48 * scale
    d.rounded_rectangle(
        (90 * scale, 88 * scale, 90 * scale + pw, 144 * scale),
        radius=28 * scale,
        fill=(15, 23, 42, int(205 * scene_alpha)),
        outline=(*accent_rgb, int(210 * scene_alpha)),
        width=max(2, int(2.5 * scale)),
    )
    d.text((114 * scale, 100 * scale), pill_text, font=f_badge, fill=(*accent_rgb, int(255 * scene_alpha)))

    head_prog = ease_out_cubic(t / 0.50) * scene_alpha
    head_slide = (1.0 - ease_out_cubic(t / 0.50)) * 32 * scale
    body_prog = ease_out_cubic((t - 0.18) / 0.50) * scene_alpha
    body_slide = (1.0 - ease_out_cubic((t - 0.18) / 0.50)) * 28 * scale

    title_en = scene.get("heading_en", "")
    title_hi = scene.get("heading_hi", "")
    body_en = scene.get("body_en", "")
    body_hi = scene.get("body_hi", "")
    zoom = 0.92 + 0.08 * ease_out_cubic(t / 0.45)

    if layout == "big_stat":
        # Big Impact Stat layout: huge Feroza metric hero + compact visual + sleek bottom strip
        draw_supersampled_visual(frame, scene.get("visual", "growth_chart"), int(w * 0.5), int(h * 0.40), scale * 0.78 * zoom, accent_rgb, ink_rgb, t, duration)
        stat_val = scene.get("stat_value") or (f"{scene.get('stat_target', '')}{scene.get('stat_suffix', '')}" if scene.get("stat_target") is not None else "")
        stat_lbl = scene.get("stat_label", "")
        if stat_val:
            f_big = load_font(find_font(project, False, True), int(104 * scale))
            sb = d.textbbox((0, 0), str(stat_val), font=f_big)
            sx = (w - (sb[2] - sb[0])) / 2
            draw_text_with_shadow(d, (sx, int(235 * scale + head_slide)), str(stat_val), f_big, (*accent_rgb, int(255 * head_prog)), 4)
        if stat_lbl:
            lb = d.textbbox((0, 0), stat_lbl, font=f_badge)
            d.text(((w - (lb[2] - lb[0])) / 2, int(200 * scale + head_slide)), stat_lbl, font=f_badge, fill=(*sec_rgb, int(235 * head_prog)))

        card_top = int(h * 0.60 + body_slide)
        card_bot = int(h - 170 * scale)
        d.rounded_rectangle((64 * scale, card_top, w - 64 * scale, card_bot), radius=int(30 * scale), fill=(10, 16, 32, int(205 * body_prog)), outline=(*accent_rgb, int(130 * body_prog)), width=max(2, int(2.5 * scale)))
        ty = card_top + int(32 * scale)
        if language in ("en", "bilingual") and title_en:
            for line in wrap_text(d, title_en, f_en, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_en, (*ink_rgb, int(255 * body_prog)), 2)
                ty += int(72 * scale)
        if language in ("en", "bilingual") and body_en:
            for line in wrap_text(d, body_en, f_body_en, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_en, (226, 232, 240, int(255 * body_prog)), 2)
                ty += int(52 * scale)
            ty += int(14 * scale)
        if language in ("hi", "bilingual") and body_hi:
            for line in wrap_text(d, body_hi, f_body_hi, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_hi, (*accent_rgb, int(255 * body_prog)), 2)
                ty += int(48 * scale)

    elif layout == "quote_focus":
        # Thought / Editorial layout: large centered Feroza-bordered quote card + subtle top visual
        draw_supersampled_visual(frame, scene.get("visual", "ai_brain"), int(w * 0.5), int(h * 0.28), scale * 0.58 * zoom, accent_rgb, ink_rgb, t, duration)
        card_top = int(h * 0.42 + head_slide)
        card_bot = int(h - 180 * scale)
        d.rounded_rectangle((64 * scale, card_top, w - 64 * scale, card_bot), radius=int(34 * scale), fill=(10, 16, 32, int(215 * scene_alpha)), outline=(*accent_rgb, int(185 * scene_alpha)), width=max(3, int(3.5 * scale)))
        # Feroza accent bar on left edge of quote card
        d.rounded_rectangle((84 * scale, card_top + 36 * scale, 96 * scale, card_bot - 36 * scale), radius=6, fill=(*accent_rgb, int(245 * scene_alpha)))
        ty = card_top + int(42 * scale)
        if language in ("en", "bilingual"):
            for line in wrap_text(d, title_en, f_en, int(w - 220 * scale)):
                draw_text_with_shadow(d, (124 * scale, ty), line, f_en, (*ink_rgb, int(255 * head_prog)), 2)
                ty += int(72 * scale)
            ty += int(12 * scale)
            for line in wrap_text(d, body_en, f_body_en, int(w - 220 * scale)):
                draw_text_with_shadow(d, (124 * scale, ty), line, f_body_en, (226, 232, 240, int(255 * body_prog)), 2)
                ty += int(54 * scale)
            ty += int(18 * scale)
        if language in ("hi", "bilingual"):
            for line in wrap_text(d, body_hi or title_hi, f_body_hi, int(w - 220 * scale)):
                draw_text_with_shadow(d, (124 * scale, ty), line, f_body_hi, (*accent_rgb, int(255 * body_prog)), 2)
                ty += int(50 * scale)

    elif layout == "split_left":
        # News Desk Split layout: bold left-accented headline top, visual middle-right, crisp bottom card
        bar_h = int(135 * scale * ease_out_cubic(t / 0.45))
        d.rounded_rectangle((74 * scale, 185 * scale, 86 * scale, 185 * scale + max(10, bar_h)), radius=6, fill=(*sec_rgb, int(250 * scene_alpha)))
        y = int(185 * scale + head_slide)
        if language in ("en", "bilingual"):
            for line in wrap_text(d, title_en, f_en, int(w - 200 * scale)):
                draw_text_with_shadow(d, (112 * scale, y), line, f_en, (*ink_rgb, int(255 * head_prog)))
                y += int(76 * scale)
        if language in ("hi", "bilingual"):
            y += int(6 * scale)
            for line in wrap_text(d, title_hi, f_hi, int(w - 200 * scale)):
                draw_text_with_shadow(d, (112 * scale, y), line, f_hi, (*accent_rgb, int(255 * head_prog)))
                y += int(68 * scale)

        draw_supersampled_visual(frame, scene.get("visual", "data_network"), int(w * 0.56), int(h * 0.48), scale * 0.92 * zoom, accent_rgb, ink_rgb, t, duration)
        draw_hud_overlay(d, w, h, scale, accent_rgb, t, duration, scene, f_badge, f_stat)

        card_top = int(h * 0.655 + body_slide)
        card_bot = int(h - 170 * scale)
        d.rounded_rectangle((64 * scale, card_top, w - 64 * scale, card_bot), radius=int(30 * scale), fill=(10, 16, 32, int(200 * body_prog)), outline=(*accent_rgb, int(110 * body_prog)), width=max(2, int(2 * scale)))
        ty = card_top + int(34 * scale)
        if language in ("en", "bilingual"):
            for line in wrap_text(d, body_en, f_body_en, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_en, (241, 245, 249, int(255 * body_prog)), 2)
                ty += int(54 * scale)
            ty += int(18 * scale)
        if language in ("hi", "bilingual"):
            for line in wrap_text(d, body_hi, f_body_hi, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_hi, (*accent_rgb, int(255 * body_prog)), 2)
                ty += int(50 * scale)

    else:
        # Classic hero_center layout
        y = int(185 * scale + head_slide)
        if language in ("en", "bilingual"):
            for line in wrap_text(d, title_en, f_en, int(w - 180 * scale)):
                draw_text_with_shadow(d, (90 * scale, y), line, f_en, (*ink_rgb, int(255 * head_prog)))
                y += int(76 * scale)
        if language in ("hi", "bilingual"):
            y += int(6 * scale)
            for line in wrap_text(d, title_hi, f_hi, int(w - 180 * scale)):
                draw_text_with_shadow(d, (90 * scale, y), line, f_hi, (*accent_rgb, int(255 * head_prog)))
                y += int(68 * scale)

        draw_supersampled_visual(frame, scene.get("visual", "earth_spin"), w // 2, int(h * 0.48), scale * zoom, accent_rgb, ink_rgb, t, duration)
        draw_hud_overlay(d, w, h, scale, accent_rgb, t, duration, scene, f_badge, f_stat)

        card_top = int(h * 0.655 + body_slide)
        card_bot = int(h - 170 * scale)
        d.rounded_rectangle((64 * scale, card_top, w - 64 * scale, card_bot), radius=int(30 * scale), fill=(10, 16, 32, int(195 * body_prog)), outline=(*accent_rgb, int(90 * body_prog)), width=max(2, int(2 * scale)))
        ty = card_top + int(34 * scale)
        if language in ("en", "bilingual"):
            for line in wrap_text(d, body_en, f_body_en, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_en, (241, 245, 249, int(255 * body_prog)), 2)
                ty += int(54 * scale)
            ty += int(18 * scale)
        if language in ("hi", "bilingual"):
            for line in wrap_text(d, body_hi, f_body_hi, int(w - 196 * scale)):
                draw_text_with_shadow(d, (98 * scale, ty), line, f_body_hi, (*accent_rgb, int(255 * body_prog)), 2)
                ty += int(50 * scale)

    # Feroza signature footer + glowing progress bar
    d.text((90 * scale, h - 135 * scale), "NIRMAL • LEARN • THINK • EVOLVE", font=f_footer, fill=(*accent_rgb, 210))
    d.rounded_rectangle((90 * scale, h - 88 * scale, w - 90 * scale, h - 76 * scale), radius=6, fill=(30, 41, 59, 220))
    fill_w = max(16 * scale, (w - 180 * scale) * global_progress)
    d.rounded_rectangle((90 * scale, h - 88 * scale, 90 * scale + fill_w, h - 76 * scale), radius=6, fill=(*accent_rgb, 255))

    return frame.convert("RGB")


def get_audio_duration(audio_path):
    """Return audio duration in seconds using ffprobe, or None if unavailable."""
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return None
    try:
        out = subprocess.check_output(
            [
                ffprobe, "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(audio_path),
            ],
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
        return float(out) if out else None
    except Exception:
        return None


def render(data, output, language, sync_audio=False):
    project = data["project"]
    scenes = data["scenes"]
    if language not in ("en", "hi", "bilingual"):
        raise ValueError("language must be en, hi, or bilingual")
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found. Install FFmpeg and add it to PATH.")

    # Pre-resolve scene durations (auto-sync to voiceover length when requested)
    resolved_durations = []
    for scene in scenes:
        duration = float(scene.get("duration", 6))
        audio = scene.get("audio_file", "")
        audio_path = (ROOT / audio) if audio else None
        if sync_audio and audio_path and audio_path.exists():
            aud_dur = get_audio_duration(audio_path)
            if aud_dur is not None:
                duration = max(2.5, round(aud_dur + 0.4, 2))
        resolved_durations.append(duration)

    w = int(project.get("width", 1080))
    h = int(project.get("height", 1920))
    fps = int(project.get("fps", 30))
    scale = w / 1080.0

    bg_rgb, _, accent_rgb, _ = resolve_palette(project)
    backdrop = build_space_backdrop(w, h, bg_rgb, accent_rgb)

    rng = np.random.default_rng(42)
    stars = [
        (float(rng.uniform(20, w - 20)), float(rng.uniform(20, h - 20)),
         float(rng.uniform(1.2, 3.2) * scale), float(rng.uniform(0, 6.28)), float(rng.uniform(1.5, 4.0)))
        for _ in range(55)
    ]

    fonts = (
        load_font(find_font(project, False, True), int(62 * scale)),
        load_font(find_font(project, True, True), int(52 * scale)),
        load_font(find_font(project, False, False), int(40 * scale)),
        load_font(find_font(project, True, False), int(36 * scale)),
        load_font(find_font(project, False, True), int(23 * scale)),
        load_font(find_font(project, False, False), int(24 * scale)),
        load_font(find_font(project, False, True), int(32 * scale)),
    )

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    total_duration = sum(resolved_durations)
    elapsed_total = 0.0

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        clips = []
        for i, scene in enumerate(scenes):
            mp4 = td / f"scene_{i:03}.mp4"
            duration = resolved_durations[i]
            num_frames = max(1, int(round(duration * fps)))

            audio = scene.get("audio_file", "")
            audio_path = (ROOT / audio) if audio else None
            has_audio = bool(audio_path and audio_path.exists())

            cmd = [
                ffmpeg, "-y",
                "-f", "rawvideo", "-pix_fmt", "rgb24",
                "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            ]
            if has_audio:
                cmd += ["-i", str(audio_path)]
            elif project.get("ui_sfx", False):
                cmd += ["-f", "lavfi", "-i", "aevalsrc='0.06*sin(2*PI*(620+700*t)*t)*exp(-22*t)':d=0.18"]
            cmd += [
                "-t", str(duration),
                "-pix_fmt", "yuv420p",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            ]
            if has_audio:
                cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", f"apad,atrim=0:{duration}", "-c:a", "aac", "-b:a", "160k", "-shortest"]
            elif project.get("ui_sfx", False):
                cmd += ["-map", "0:v:0", "-map", "1:a:0", "-af", f"apad,atrim=0:{duration}", "-c:a", "aac", "-b:a", "128k", "-shortest"]
            else:
                cmd += ["-an"]
            cmd += [str(mp4)]

            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            try:
                for f_idx in range(num_frames):
                    t = f_idx / fps
                    global_prog = (elapsed_total + t) / max(total_duration, 0.1)
                    frame = render_frame(scene, i, len(scenes), project, language, t, duration, global_prog, backdrop, stars, fonts)
                    proc.stdin.write(frame.tobytes())
            finally:
                if proc.stdin:
                    proc.stdin.close()
                ret = proc.wait()
                if ret != 0:
                    raise RuntimeError(f"FFmpeg failed on scene {i} with exit code {ret}")

            elapsed_total += duration
            clips.append(mp4)

        concat = td / "concat.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips), encoding="utf-8")
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "copy", str(output)], check=True)

    print(f"Rendered: {output.resolve()}")


def main():
    parser = argparse.ArgumentParser(description="EduReel Studio cinematic renderer")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("render")
    p.add_argument("--input", required=True)
    p.add_argument("--output", required=True)
    p.add_argument("--language", choices=["en", "hi", "bilingual"], default="bilingual")
    p.add_argument("--sync-audio", action="store_true", help="Adjust each scene duration to match its audio_file length")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    render(data, args.output, args.language, sync_audio=args.sync_audio)


if __name__ == "__main__":
    main()

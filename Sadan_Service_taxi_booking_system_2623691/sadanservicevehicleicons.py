"""VEHICLE ICONS FEATURE for Sadanservice Taxi.

Draws clean, anti-aliased vehicle pictures (Small car, Sedan, SUV, Van)
using pure Python + Tkinter's built-in PNG PhotoImage support (no extra
packages required). Icons adapt cleanly to light and dark backgrounds and
are cached for instant redraws and animations.
Easter egg: double-click any icon and the vehicle honks.
"""
import math
import struct
import tkinter as tk
import zlib

from sadanservicetheme import BLACK, WHITE, CRIMSON, FONT

# In-memory cache of rendered tk.PhotoImage objects keyed by
# (toplevel_id, vehicle, width, height, color, bg). Keeping a reference here
# also prevents Tkinter from garbage-collecting images drawn on a canvas.
_IMAGE_CACHE = {}

# Clean side-profile vehicle shapes in a 72 x 36 coordinate box (facing right).
_VEHICLE_SPECS = {
    "Small car": {
        "body": [
            (11.0, 28.0), (9.5, 22.0), (13.0, 12.2), (18.5, 10.6),
            (38.0, 10.6), (48.0, 17.6), (59.5, 19.8), (61.5, 24.5),
            (60.0, 28.0),
        ],
        "body_round": 2.0,
        "windows": [
            [(15.5, 17.2), (18.8, 12.4), (29.0, 12.4), (29.0, 17.2)],
            [(31.6, 12.4), (37.5, 12.4), (44.8, 17.2), (31.6, 17.2)],
        ],
        "win_round": 0.9,
        "wheels": [(20.5, 28.2, 5.4), (50.5, 28.2, 5.4)],
        "headlight": (57.8, 21.2, 60.8, 23.6, 0.8),
        "taillight": (10.2, 20.5, 12.6, 23.4, 0.8),
        "roof_bar": None,
        "taxi_sign": None,
        "shadow_rx": 26.5,
    },
    "Sedan": {
        "body": [
            (5.5, 28.0), (4.5, 24.0), (6.5, 18.8), (15.5, 17.6),
            (25.0, 11.0), (45.8, 11.0), (55.5, 18.0), (66.5, 19.8),
            (67.8, 24.2), (66.5, 28.0),
        ],
        "body_round": 1.8,
        "windows": [
            [(18.2, 17.4), (25.8, 12.8), (33.0, 12.8), (33.0, 17.4)],
            [(35.4, 12.8), (44.8, 12.8), (52.5, 17.4), (35.4, 17.4)],
        ],
        "win_round": 0.8,
        "wheels": [(17.5, 28.2, 5.6), (54.0, 28.2, 5.6)],
        "headlight": (63.8, 21.0, 67.0, 23.2, 0.8),
        "taillight": (5.2, 20.2, 8.0, 22.8, 0.8),
        "roof_bar": None,
        "taxi_sign": (31.5, 7.8, 39.5, 10.2, 0.9),
        "shadow_rx": 31.0,
    },
    "SUV": {
        "body": [
            (7.5, 26.8), (6.5, 20.0), (8.2, 10.8), (13.5, 9.0),
            (46.0, 9.0), (55.0, 16.0), (65.5, 17.8), (67.0, 22.8),
            (65.5, 26.8),
        ],
        "body_round": 1.8,
        "windows": [
            [(11.2, 15.6), (14.2, 10.6), (22.5, 10.6), (22.5, 15.6)],
            [(25.0, 10.6), (34.8, 10.6), (34.8, 15.6), (25.0, 15.6)],
            [(37.2, 10.6), (44.8, 10.6), (51.5, 15.6), (37.2, 15.6)],
        ],
        "win_round": 0.8,
        "wheels": [(18.0, 27.6, 6.2), (53.5, 27.6, 6.2)],
        "headlight": (63.2, 19.2, 66.2, 21.6, 0.8),
        "taillight": (7.0, 18.2, 9.6, 21.6, 0.8),
        "roof_bar": (14.5, 5.5, 44.0, 6.7, 0.5),
        "taxi_sign": None,
        "shadow_rx": 30.0,
    },
    "Van": {
        "body": [
            (6.5, 28.0), (5.5, 23.0), (6.2, 9.0), (9.8, 7.0),
            (55.0, 7.0), (64.5, 17.5), (66.5, 23.5), (65.5, 28.0),
        ],
        "body_round": 1.8,
        "windows": [
            [(10.2, 16.6), (11.4, 9.2), (25.5, 9.2), (25.5, 16.6)],
            [(28.0, 9.2), (43.0, 9.2), (43.0, 16.6), (28.0, 16.6)],
            [(45.5, 9.2), (53.5, 9.2), (60.2, 16.6), (45.5, 16.6)],
        ],
        "win_round": 0.8,
        "wheels": [(17.0, 28.2, 5.6), (54.5, 28.2, 5.6)],
        "headlight": (62.6, 20.2, 65.8, 22.8, 0.8),
        "taillight": (6.0, 19.6, 8.5, 23.6, 0.8),
        "roof_bar": None,
        "taxi_sign": None,
        "shadow_rx": 30.0,
    },
}


def _clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def _sd_circle(px, py, cx, cy, r):
    return math.hypot(px - cx, py - cy) - r


def _sd_round_box(px, py, x0, y0, x1, y1, r):
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    bx = (x1 - x0) * 0.5 - r
    by = (y1 - y0) * 0.5 - r
    dx = abs(px - cx) - bx
    dy = abs(py - cy) - by
    return math.hypot(max(dx, 0.0), max(dy, 0.0)) + min(max(dx, dy), 0.0) - r


def _sd_ellipse(px, py, cx, cy, rx, ry):
    dx = (px - cx) / rx
    dy = (py - cy) / ry
    k0 = math.hypot(dx, dy)
    if k0 == 0.0:
        return -min(rx, ry)
    k1 = math.hypot(dx / rx, dy / ry)
    return k0 * (k0 - 1.0) / k1


def _sd_poly(px, py, pts):
    """Exact signed distance to a closed polygon (negative inside)."""
    n = len(pts)
    d = float("inf")
    s = 1.0
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        ex = xj - xi
        ey = yj - yi
        wx = px - xi
        wy = py - yi
        denom = ex * ex + ey * ey
        t = _clamp((wx * ex + wy * ey) / denom) if denom > 0.0 else 0.0
        bx = wx - ex * t
        by = wy - ey * t
        dist2 = bx * bx + by * by
        if dist2 < d:
            d = dist2
        cond1 = py >= yi
        cond2 = py < yj
        cond3 = ex * wy > ey * wx
        if (cond1 and cond2 and cond3) or (not cond1 and not cond2 and not cond3):
            s = -s
        j = i
    return s * math.sqrt(d)


def _cov(d, aa):
    return _clamp(0.5 - d / aa)


def _over(dst_c, dst_a, src_c, src_a):
    """Porter-Duff 'src over dst' in straight alpha (avoids dark edge halos)."""
    if src_a <= 0.002:
        return dst_c, dst_a
    if dst_a <= 0.002 or src_a >= 0.998:
        return src_c, _clamp(src_a + dst_a * (1.0 - src_a))
    out_a = src_a + dst_a * (1.0 - src_a)
    inv = (1.0 - src_a) * dst_a
    return (
        (src_c[0] * src_a + dst_c[0] * inv) / out_a,
        (src_c[1] * src_a + dst_c[1] * inv) / out_a,
        (src_c[2] * src_a + dst_c[2] * inv) / out_a,
    ), out_a


def _lerp_rgb(c1, c2, t):
    return (
        c1[0] + (c2[0] - c1[0]) * t,
        c1[1] + (c2[1] - c1[1]) * t,
        c1[2] + (c2[2] - c1[2]) * t,
    )


def _to_rgb(canvas, color_name):
    if isinstance(color_name, str) and color_name.startswith("#"):
        h = color_name.lstrip("#")
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            return tuple(float(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    r, g, b = canvas.winfo_rgb(color_name)
    return (r / 257.0, g / 257.0, b / 257.0)


def _is_light(rgb):
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) > 140.0


def _encode_png(width, height, raw_rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw_rows, 6)
    return (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", idat) +
            chunk(b"IEND", b""))


def _render_vehicle_png(vehicle, width, height, req_rgb, bg_rgb):
    spec = _VEHICLE_SPECS.get(vehicle, _VEHICLE_SPECS["Sedan"])
    s = min(width / 74.0, height / 36.0)
    ox = (width - 72.0 * s) * 0.5
    oy = (height - 36.0 * s) * 0.5

    dark_bg = not _is_light(bg_rgb)
    # Detect muted placeholder state (e.g. inactive RideProgress passes #BBBBBB)
    muted = (not dark_bg and _is_light(req_rgb)
             and max(req_rgb) - min(req_rgb) < 12.0)

    if muted:
        body_col = (182.0, 185.0, 190.0)
        body_hi = (196.0, 198.0, 202.0)
        glass_top = (240.0, 242.0, 245.0)
        glass_bot = (228.0, 231.0, 236.0)
        well_col = (165.0, 168.0, 174.0)
        tire_col = (155.0, 158.0, 164.0)
        rim_col = (238.0, 240.0, 244.0)
        hub_col = (165.0, 168.0, 174.0)
        head_col = (220.0, 220.0, 215.0)
        tail_col = (210.0, 195.0, 198.0)
        taxi_col = (185.0, 188.0, 192.0)
        rail_col = (170.0, 173.0, 178.0)
        shadow_col = (225.0, 227.0, 230.0)
    elif dark_bg or _is_light(req_rgb):
        body_col = (244.0, 246.0, 250.0) if not _is_light(req_rgb) else req_rgb
        body_hi = (255.0, 255.0, 255.0)
        glass_top = (42.0, 46.0, 54.0)
        glass_bot = (26.0, 29.0, 35.0)
        well_col = (28.0, 30.0, 36.0)
        tire_col = (22.0, 24.0, 28.0)
        rim_col = (205.0, 210.0, 218.0)
        hub_col = (44.0, 48.0, 56.0)
        head_col = (253.0, 208.0, 72.0)
        tail_col = (220.0, 20.0, 60.0)
        taxi_col = (220.0, 20.0, 60.0)
        rail_col = (195.0, 200.0, 208.0)
        shadow_col = (10.0, 10.0, 12.0)
    else:
        body_col = (26.0, 28.0, 33.0)
        body_hi = (52.0, 56.0, 64.0)
        glass_top = (234.0, 241.0, 248.0)
        glass_bot = (208.0, 220.0, 234.0)
        well_col = (12.0, 13.0, 16.0)
        tire_col = (18.0, 20.0, 24.0)
        rim_col = (225.0, 229.0, 235.0)
        hub_col = (54.0, 58.0, 66.0)
        head_col = (246.0, 180.0, 38.0)
        tail_col = (220.0, 20.0, 60.0)
        taxi_col = (220.0, 20.0, 60.0)
        rail_col = (90.0, 94.0, 102.0)
        shadow_col = (190.0, 194.0, 200.0)

    body_poly = spec["body"]
    body_round = spec["body_round"]
    windows = spec["windows"]
    win_round = spec["win_round"]
    wheels = spec["wheels"]
    headlight = spec["headlight"]
    taillight = spec["taillight"]
    roof_bar = spec["roof_bar"]
    taxi_sign = spec["taxi_sign"]
    shadow_rx = spec["shadow_rx"]

    aa = 0.75 / s
    rows = bytearray()

    for py_i in range(height):
        rows.append(0)
        py = (py_i + 0.5 - oy) / s
        for px_i in range(width):
            px = (px_i + 0.5 - ox) / s
            col = (0.0, 0.0, 0.0)
            alpha = 0.0

            if not dark_bg:
                d_sh = _sd_ellipse(px, py, 36.0, 33.6, shadow_rx, 1.6)
                col, alpha = _over(col, alpha, shadow_col, _cov(d_sh, aa * 1.7) * 0.42)

            if roof_bar is not None:
                d_rr = _sd_round_box(px, py, *roof_bar)
                col, alpha = _over(col, alpha, rail_col, _cov(d_rr, aa))

            if taxi_sign is not None:
                d_tx = _sd_round_box(px, py, *taxi_sign)
                col, alpha = _over(col, alpha, taxi_col, _cov(d_tx, aa))

            d_body = _sd_poly(px, py, body_poly) - body_round
            a_body = _cov(d_body, aa)
            if a_body > 0.002:
                t_hi = _clamp((19.0 - py) / 13.0) * 0.35
                b_col = _lerp_rgb(body_col, body_hi, t_hi) if not muted else body_col
                col, alpha = _over(col, alpha, b_col, a_body)

                if not muted and 24.4 <= py <= 26.2 and 23.0 <= px <= 48.0:
                    d_trim = _sd_round_box(px, py, 24.0, 24.8, 47.0, 25.5, 0.3)
                    col, alpha = _over(col, alpha, body_hi, _cov(d_trim, aa) * a_body * 0.45)

                for win in windows:
                    d_w = _sd_poly(px, py, win) - win_round
                    a_w = _cov(d_w, aa) * a_body
                    if a_w > 0.002:
                        tg = _clamp((py - 9.0) / 8.5)
                        col, alpha = _over(col, alpha, _lerp_rgb(glass_top, glass_bot, tg), a_w)

                d_hl = _sd_round_box(px, py, *headlight)
                col, alpha = _over(col, alpha, head_col, _cov(d_hl, aa) * a_body)

                d_tl = _sd_round_box(px, py, *taillight)
                col, alpha = _over(col, alpha, tail_col, _cov(d_tl, aa) * a_body)

            for wx, wy, wr in wheels:
                d_well = _sd_circle(px, py, wx, wy, wr + 1.35)
                a_well = _cov(d_well, aa) * a_body
                if a_well > 0.002:
                    col, alpha = _over(col, alpha, well_col, a_well * 0.9)

                d_tire = _sd_circle(px, py, wx, wy, wr)
                a_tire = _cov(d_tire, aa)
                if a_tire > 0.002:
                    col, alpha = _over(col, alpha, tire_col, a_tire)
                    if dark_bg and not muted:
                        d_ring = abs(d_tire + 0.5) - 0.35
                        col, alpha = _over(col, alpha, (135.0, 140.0, 150.0),
                                           _cov(d_ring, aa) * a_tire)

                d_rim = _sd_circle(px, py, wx, wy, wr * 0.56)
                col, alpha = _over(col, alpha, rim_col, _cov(d_rim, aa))

                d_hub = _sd_circle(px, py, wx, wy, wr * 0.21)
                col, alpha = _over(col, alpha, hub_col, _cov(d_hub, aa))

            rows.extend((
                int(_clamp(col[0] / 255.0) * 255.0 + 0.5),
                int(_clamp(col[1] / 255.0) * 255.0 + 0.5),
                int(_clamp(col[2] / 255.0) * 255.0 + 0.5),
                int(_clamp(alpha) * 255.0 + 0.5),
            ))

    return _encode_png(width, height, bytes(rows))


def _get_vehicle_image(canvas, vehicle, scale, color, glass):
    w = max(1, int(round(74 * scale)))
    h = max(1, int(round(36 * scale)))
    bg = canvas.cget("bg")
    root_id = str(canvas.winfo_toplevel())
    key = (root_id, vehicle, w, h, color, bg)
    img = _IMAGE_CACHE.get(key)
    if img is None:
        png = _render_vehicle_png(
            vehicle, w, h, _to_rgb(canvas, color), _to_rgb(canvas, bg)
        )
        img = tk.PhotoImage(master=canvas.winfo_toplevel(), data=png)
        _IMAGE_CACHE[key] = img
    return img


def draw_vehicle(canvas, vehicle, x=0, y=0, scale=1.0, color=BLACK,
                 glass=WHITE, tag="vehicle"):
    """Draw a vehicle picture on any canvas.
    Fits a 74 x 36 box starting at (x, y), multiplied by scale."""
    img = _get_vehicle_image(canvas, vehicle, scale, color, glass)
    canvas.create_image(x, y, image=img, anchor="nw", tags=tag)


class VehicleIcon(tk.Canvas):
    def __init__(self, parent, vehicle, scale=1.0, bg=WHITE, color=BLACK,
                 glass=None, click_honk=True):
        super().__init__(parent, width=int(74 * scale), height=int(36 * scale),
                         bg=bg, highlightthickness=0)
        self.vehicle, self.scale = vehicle, scale
        self.color, self.glass = color, glass or bg
        self._honking = False
        self.draw()
        if click_honk:
            self.bind("<Double-Button-1>", lambda e: self.honk())

    def draw(self):
        self.delete("all")
        draw_vehicle(self, self.vehicle, 0, 0, self.scale,
                     self.color, self.glass)

    def set_style(self, bg=None, color=None, glass=None):
        if bg is not None:
            self.configure(bg=bg)
            self.glass = glass or bg
        if color is not None:
            self.color = color
        self.draw()

    def honk(self):
        """Easter egg: the vehicle bounces and says 'pom pom!'."""
        if self._honking:
            return
        self._honking = True
        self.create_text(int(74 * self.scale) - 2, 2, text="pom pom!",
                         anchor="ne", fill=CRIMSON, tags="honk",
                         font=(FONT, 9, "bold"))
        moves = [-3, 3, -3, 3, -2, 2]

        def step(i=0):
            try:
                if i < len(moves):
                    self.move("vehicle", 0, moves[i])
                    self.after(60, lambda: step(i + 1))
                else:
                    self.delete("honk")
                    self.draw()
                    self._honking = False
            except tk.TclError:
                pass

        step()

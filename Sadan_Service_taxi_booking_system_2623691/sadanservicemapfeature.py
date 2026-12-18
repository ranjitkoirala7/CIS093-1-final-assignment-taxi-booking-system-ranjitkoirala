"""MAP FEATURE for Sadanservice Taxi.

Contains everything about the map:
  * LOCATIONS   - pickup / drop-off places with their coordinates
  * distance_km - approximate road distance between two places
  * RouteMap    - the map widget that shows pickup -> drop-off

Two maps in one:
  1. REAL street map (OpenStreetMap) - needs the tkintermapview package:
         python3 -m pip install tkintermapview
     and an internet connection for the map tiles.
  2. OFFLINE map - drawn by the app itself. It is used automatically when the
     real map is not available, so the map area is never empty. It also tells
     you why the real map is off.
"""
import math
import tkinter as tk

from sadanservicetheme import BLACK, CRIMSON, GREY_BG, MUTED, FONT

try:
    import tkintermapview
    _MAP_ERROR = None
except Exception as _exc:          # not installed, or failed to load
    tkintermapview = None
    _MAP_ERROR = f"{type(_exc).__name__}: {_exc}"

KATHMANDU = (27.7000, 85.3300)
ROAD_FACTOR = 1.35         # straight-line distance -> approximate road distance

# Popular pickup / drop-off points in the Kathmandu Valley (latitude, longitude).
# Add a new place here and it appears everywhere in the app.
LOCATIONS = {
    "Thamel": (27.7154, 85.3123),
    "New Road": (27.7028, 85.3123),
    "Maitighar": (27.6946, 85.3207),
    "Lazimpat": (27.7226, 85.3238),
    "Baneshwor": (27.6915, 85.3420),
    "Koteshwor": (27.6787, 85.3490),
    "Kalanki": (27.6932, 85.2810),
    "Balaju": (27.7340, 85.3050),
    "Swayambhunath": (27.7149, 85.2904),
    "Boudhanath": (27.7215, 85.3620),
    "Pashupatinath": (27.7109, 85.3486),
    "Tribhuvan Airport": (27.6966, 85.3591),
    "Budhanilkantha": (27.7783, 85.3626),
    "Patan Durbar Square": (27.6728, 85.3250),
    "Jawalakhel": (27.6704, 85.3140),
    "Bhaktapur Durbar Square": (27.6722, 85.4298),
}


def distance_km(a, b):
    """Approximate road distance in km between two place names."""
    lat1, lon1 = LOCATIONS[a]
    lat2, lon2 = LOCATIONS[b]
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lon2 - lon1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    km = 2 * 6371 * math.asin(math.sqrt(h)) * ROAD_FACTOR
    return max(round(km, 1), 1.0)


class OfflineMap(tk.Canvas):
    """A simple map of the Kathmandu Valley drawn with Tkinter shapes."""

    def __init__(self, parent, width, height, note=""):
        super().__init__(parent, width=width, height=height, bg="#F1EFE9",
                         highlightthickness=0)
        self.pickup = self.dropoff = None
        self.note = note
        lats = [p[0] for p in LOCATIONS.values()]
        lons = [p[1] for p in LOCATIONS.values()]
        self.lat0, self.lat1 = min(lats), max(lats)
        self.lon0, self.lon1 = min(lons), max(lons)
        self.bind("<Configure>", lambda e: self.redraw())

    def set_route(self, pickup, dropoff):
        self.pickup, self.dropoff = pickup, dropoff
        self.redraw()

    def _project(self, lat, lon, w, h, pad=44):
        k = math.cos(math.radians((self.lat0 + self.lat1) / 2))
        scale = min((w - 2 * pad) / ((self.lon1 - self.lon0) * k),
                    (h - 2 * pad) / (self.lat1 - self.lat0))
        x = w / 2 + (lon - (self.lon0 + self.lon1) / 2) * k * scale
        y = h / 2 - (lat - (self.lat0 + self.lat1) / 2) * scale
        return x, y

    def redraw(self):
        self.delete("all")
        w, h = max(self.winfo_width(), 200), max(self.winfo_height(), 160)
        for i in range(1, 8):                        # faint grid
            self.create_line(w * i / 8, 0, w * i / 8, h, fill="#E6E3DA")
            self.create_line(0, h * i / 8, w, h * i / 8, fill="#E6E3DA")
        self.create_text(12, 10, text="Kathmandu Valley", anchor="nw",
                         fill="#8A857A", font=(FONT, 12, "italic"))
        self.create_polygon(w - 22, 12, w - 28, 30, w - 22, 26, w - 16, 30,
                            fill="#8A857A", outline="")
        self.create_text(w - 22, 38, text="N", fill="#8A857A",
                         font=(FONT, 10, "bold"))

        show_all = w >= 480
        pts = {}
        for name, (lat, lon) in LOCATIONS.items():
            x, y = self._project(lat, lon, w, h)
            pts[name] = (x, y)
            if name in (self.pickup, self.dropoff):
                continue
            self.create_oval(x - 3, y - 3, x + 3, fill="#B5B0A5", outline="")
            if show_all:
                self.create_text(x + 7, y, text=name, anchor="w",
                                 fill="#8A857A", font=(FONT, 9))

        if self.pickup in pts and self.dropoff in pts:
            (x1, y1), (x2, y2) = pts[self.pickup], pts[self.dropoff]
            self.create_line(x1, y1, x2, y2, fill=BLACK, width=3, dash=(7, 4))
        for name, color in ((self.pickup, BLACK), (self.dropoff, CRIMSON)):
            if name in pts:
                x, y = pts[name]
                self.create_oval(x - 9, y - 9, x + 9, y + 9, fill=color,
                                 outline="")
                self.create_oval(x - 3, y - 3, x + 3, fill="#FFFFFF",
                                 outline="")
                self.create_text(x + 13, y - 12, text=name, anchor="w",
                                 fill=color, font=(FONT, 12, "bold"))
        if self.note:
            self.create_text(12, h - 8, text=self.note, anchor="sw",
                             fill=MUTED, font=(FONT, 10), width=w - 24)


class RouteMap(tk.Frame):
    def __init__(self, parent, width=420, height=300):
        super().__init__(parent, bg=GREY_BG)
        self.map = None            # the real map, if it could be created
        self.offline = None        # the offline map, otherwise
        error = _MAP_ERROR
        if tkintermapview is not None:
            try:
                self.map = tkintermapview.TkinterMapView(
                    self, width=width, height=height, corner_radius=0)
                self.map.pack(fill="both", expand=True)
                self.reset()
            except Exception as exc:
                self.map = None
                error = f"{type(exc).__name__}: {exc}"
        if self.map is None:
            note = ("Offline map. For the real street map run in the terminal:  "
                    "python3 -m pip install tkintermapview   (reason: "
                    f"{error})")
            self.offline = OfflineMap(self, width, height, note)
            self.offline.pack(fill="both", expand=True)

    def reset(self):
        if self.offline is not None:
            self.offline.set_route(None, None)
            return
        try:
            self.map.delete_all_marker()
            self.map.delete_all_path()
            self.map.set_position(*KATHMANDU)
            self.map.set_zoom(12)
        except Exception:
            pass

    def show_route(self, pickup=None, dropoff=None):
        """Marks pickup (black) and drop-off (red) and joins them with a line."""
        if self.offline is not None:
            self.offline.set_route(pickup, dropoff)
            return
        try:
            self.map.delete_all_marker()
            self.map.delete_all_path()
            points = []
            for name, circle, outside in ((pickup, BLACK, "#444444"),
                                          (dropoff, CRIMSON, "#8B0A25")):
                if name in LOCATIONS:
                    lat, lon = LOCATIONS[name]
                    self.map.set_marker(lat, lon, text=name,
                                        marker_color_circle=circle,
                                        marker_color_outside=outside)
                    points.append((lat, lon))
            if len(points) == 2:
                self.map.set_path(points, color=BLACK, width=4)
                lats = [p[0] for p in points]
                lons = [p[1] for p in points]
                pad = 0.01
                self.map.fit_bounding_box((max(lats) + pad, min(lons) - pad),
                                          (min(lats) - pad, max(lons) + pad))
            elif len(points) == 1:
                self.map.set_position(*points[0])
                self.map.set_zoom(14)
            else:
                self.reset()
        except Exception:
            pass

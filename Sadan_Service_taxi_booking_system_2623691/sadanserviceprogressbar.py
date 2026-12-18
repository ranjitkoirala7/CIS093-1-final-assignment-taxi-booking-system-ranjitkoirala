"""RIDE PROGRESS BAR FEATURE for Sadanservice Taxi.

Shows the customer how far along their ride is: Requested -> Driver found ->
On the way -> Arrived, with the vehicle icon travelling along the bar.

While a driver is on the trip the progress is an ESTIMATE based on the time
since the driver accepted and the trip distance (about 22 km/h in city traffic).
"""
import math
import tkinter as tk
from datetime import datetime

from sadanservicetheme import BLACK, WHITE, GREY_LINE, MUTED, CRIMSON, FONT
from sadanservicevehicleicons import draw_vehicle

STAGES = ["Requested", "Driver found", "On the way", "Arrived"]
SPEED_KMH = 22.0


def estimate_progress(ride, now=None):
    """Returns (fraction 0..1, caption) for a ride row."""
    now = now or datetime.now()
    km = float(ride["distance_km"])
    status = ride["status"]
    if status == "pending":
        return 0.06, "Waiting for a driver to accept..."
    if status == "completed":
        return 1.0, "Arrived. Dhanyabad for riding with Sadanservice Taxi!"
    if status == "accepted":
        started = ride.get("accepted_at") or now
        minutes = max(0.0, (now - started).total_seconds() / 60)
        trip = max(3.0, km / SPEED_KMH * 60 + 3)
        done = min(1.0, minutes / trip)
        left = max(1, math.ceil(trip - minutes))
        fraction = 0.34 + 0.60 * done
        if done >= 1.0:
            return fraction, "Almost there - waiting for the driver to mark arrival"
        return fraction, (f"Driver found - about {done * km:.1f} of {km:.1f} km, "
                          f"{left} min left (estimate)")
    return 0.0, "Ride cancelled"


def pick_tracked_ride(rides, now=None):
    """Newest active ride; otherwise a ride completed in the last 2 hours."""
    now = now or datetime.now()
    active = [r for r in rides if r["status"] in ("pending", "accepted")]
    if active:
        return active[0]
    for r in rides:
        if r["status"] == "completed" and r.get("created_at") and \
                (now - r["created_at"]).total_seconds() < 2 * 3600:
            return r
    return None


class RideProgress(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=WHITE, padx=22, pady=10,
                         highlightthickness=1, highlightbackground=GREY_LINE)
        head = tk.Frame(self, bg=WHITE)
        head.pack(fill="x")
        self.title = tk.Label(head, text="Track your ride", bg=WHITE, fg=BLACK,
                              font=(FONT, 16, "bold"))
        self.title.pack(side="left")
        self.status = tk.Label(head, text="No active ride", bg=WHITE, fg=MUTED,
                               font=(FONT, 12))
        self.status.pack(side="right")
        self.canvas = tk.Canvas(self, height=82, bg=WHITE, highlightthickness=0)
        self.canvas.pack(fill="x")
        self.canvas.bind("<Configure>", lambda e: self.redraw())
        self.shown = self.target = 0.0
        self.vehicle = "Sedan"
        self.active = False
        self._job = None

    def update_ride(self, ride):
        if ride is None:
            self.active, self.target = False, 0.0
            self.title.config(text="Track your ride")
            self.status.config(text="No active ride - book one and watch it travel here")
        else:
            if not self.active:
                self.shown = 0.0
            self.active = True
            self.vehicle = ride["vehicle_type"]
            frac, caption = estimate_progress(ride)
            self.target = frac
            self.title.config(
                text=f"Ride #{ride['id']}: {ride['pickup']}  →  {ride['dropoff']}")
            self.status.config(text=caption)
        self._animate()

    def _animate(self):
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        try:
            diff = self.target - self.shown
            if abs(diff) < 0.004:
                self.shown = self.target
                self.redraw()
                return
            self.shown += diff * 0.12
            self.redraw()
            self._job = self.after(30, self._animate)
        except tk.TclError:
            pass

    def redraw(self):
        c = self.canvas
        c.delete("all")
        w = c.winfo_width()
        if w < 120:
            return
        x0, x1, y = 56, w - 56, 52
        c.create_line(x0, y, x1, y, fill=GREY_LINE, width=6, capstyle="round")
        xc = x0 + (x1 - x0) * self.shown
        if xc > x0:
            c.create_line(x0, y, xc, y, fill=BLACK, width=6, capstyle="round")
        for i, label in enumerate(STAGES):
            pos = i / (len(STAGES) - 1)
            x = x0 + (x1 - x0) * pos
            reached = self.active and self.shown + 1e-6 >= pos
            c.create_oval(x - 7, y - 7, x + 7, y + 7, width=2,
                          fill=CRIMSON if reached else WHITE,
                          outline=BLACK if reached else GREY_LINE)
            c.create_text(x, y + 24, text=label,
                          fill=BLACK if reached else MUTED,
                          font=(FONT, 11, "bold" if reached else "normal"))
        scale = 0.62
        draw_vehicle(c, self.vehicle, xc - 38 * scale, y - 33, scale,
                     BLACK if self.active else "#BBBBBB", WHITE)

    def destroy(self):
        if self._job:
            try:
                self.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        super().destroy()

"""PROFILE FEATURE for Sadanservice Taxi.

ProfileCard shows a customer's or a driver's personal data and their numbers.
Used as the "Profile" tab on the customer and driver screens.
"""
import tkinter as tk

from sadanservicetheme import (BLACK, WHITE, CRIMSON, MUTED, FONT, stat_card, npr)
from sadanservicevehicleicons import VehicleIcon
from sadanserviceeastereggs import next_greeting

STAT_DEFS = {
    "customer": [("total", "Total rides"), ("completed", "Completed"),
                 ("cancelled", "Cancelled"), ("spent", "Total spent")],
    "driver": [("total", "Rides taken"), ("completed", "Completed"),
               ("active", "In progress"), ("earnings", "Earnings")],
}
MONEY = {"spent", "earnings"}


class ProfileCard(tk.Frame):
    def __init__(self, parent, account, kind):
        super().__init__(parent, bg=WHITE)
        self.kind = kind
        top = tk.Frame(self, bg=WHITE)
        top.pack(fill="x")

        # ---- left: avatar, name, role
        left = tk.Frame(top, bg=WHITE)
        left.pack(side="left", padx=(10, 40))
        initials = "".join(p[0] for p in account["full_name"].split()[:2]).upper()
        avatar = tk.Canvas(left, width=112, height=112, bg=WHITE,
                           highlightthickness=0, cursor="hand2")
        avatar.pack()
        avatar.create_oval(4, 4, 108, 108, fill=BLACK, outline=CRIMSON, width=4)
        avatar.create_text(56, 56, text=initials, fill=WHITE,
                           font=(FONT, 38, "bold"))
        tk.Label(left, text=account["full_name"], bg=WHITE, fg=BLACK,
                 font=(FONT, 20, "bold")).pack(pady=(10, 4))
        tk.Label(left, text=kind.upper(), bg=BLACK, fg=WHITE, padx=12, pady=2,
                 font=(FONT, 10, "bold")).pack()
        self.hello = tk.Label(left, text="Click the avatar", bg=WHITE, fg=MUTED,
                              font=(FONT, 11, "italic"))
        self.hello.pack(pady=(10, 0))
        avatar.bind("<Button-1>", lambda e: self.hello.config(
            text="%s  -  %s" % next_greeting()))

        # ---- right: personal details
        right = tk.Frame(top, bg=WHITE)
        right.pack(side="left", fill="x", expand=True)
        created = account.get("created_at")
        rows = [
            ("Username", account["username"]),
            ("Email", account["email"]),
            ("Phone", account["phone"]),
            ("Member since", created.strftime("%d %B %Y") if created else "-"),
        ]
        if kind == "driver":
            rows.append(("Vehicle type", account.get("vehicle_type") or "Any"))
            rows.append(("Plate number", account.get("vehicle") or "-"))
        for i, (key, value) in enumerate(rows):
            tk.Label(right, text=key, bg=WHITE, fg=MUTED,
                     font=(FONT, 12)).grid(row=i, column=0, sticky="w",
                                           pady=5, padx=(0, 28))
            tk.Label(right, text=value, bg=WHITE, fg=BLACK,
                     font=(FONT, 15, "bold")).grid(row=i, column=1, sticky="w")
        if kind == "driver":
            VehicleIcon(right, account.get("vehicle_type") or "Sedan",
                        scale=0.9, bg=WHITE).grid(row=4, column=2, padx=14)

        # ---- numbers
        stats = tk.Frame(self, bg=WHITE)
        stats.pack(fill="x", pady=(24, 0))
        self.labels = {}
        for key, title in STAT_DEFS[kind]:
            box, lbl = stat_card(stats, title)
            box.pack(side="left", padx=(0, 14))
            self.labels[key] = lbl

    def set_stats(self, stats):
        for key, lbl in self.labels.items():
            value = stats.get(key, 0) or 0
            lbl.config(text=npr(value) if key in MONEY else str(int(value)))

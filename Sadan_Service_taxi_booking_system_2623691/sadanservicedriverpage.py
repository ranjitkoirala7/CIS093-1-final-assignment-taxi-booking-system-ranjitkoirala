"""Driver home: see available rides for your vehicle type, accept and finish them."""
import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import Error

import sadanservicedatabase as db
from sadanservicemapfeature import RouteMap
from sadanservicevehicleicons import VehicleIcon
from sadanserviceprofile import ProfileCard
from sadanserviceeastereggs import fact_footer, toast
from sadanservicetheme import (Page, top_bar, card, stat_card, make_tree, fill_tree,
                       npr, fmt_time, HeroBanner, BLACK, WHITE, GREY_BG,
                       GREY_LINE, MUTED, FONT)


class DriverPage(Page):
    def __init__(self, master, app, account):
        super().__init__(master, app)
        self.account = account
        self.rides = {}            # ride id -> ride row (for the map)
        self._shown = None
        top_bar(self, "Driver", account["full_name"], app.show_login)

        fact_footer(self).pack(side="bottom", fill="x", padx=40, pady=(0, 8))
        body = tk.Frame(self, bg=GREY_BG, padx=40, pady=12)
        body.pack(fill="both", expand=True)

        first = account["full_name"].split()[0]
        vtype = account.get("vehicle_type")
        HeroBanner(body, f"Namaste, {first}",
                   "Ready for the road? New requests appear here.",
                   height=92).pack(fill="x", pady=(0, 10))

        info = tk.Frame(body, bg=GREY_BG)
        info.pack(fill="x")
        badge = tk.Frame(info, bg=WHITE, padx=16, pady=6,
                         highlightthickness=1, highlightbackground=GREY_LINE)
        badge.pack(side="left")
        VehicleIcon(badge, vtype or "Sedan", scale=0.9, bg=WHITE).pack(side="left")
        txt = tk.Frame(badge, bg=WHITE)
        txt.pack(side="left", padx=(12, 0))
        tk.Label(txt, text=f"{vtype or 'Any vehicle type'}", bg=WHITE, fg=BLACK,
                 font=(FONT, 15, "bold")).pack(anchor="w")
        tk.Label(txt, text=f"Plate: {account['vehicle'] or '-'}", bg=WHITE,
                 fg=MUTED, font=(FONT, 12)).pack(anchor="w")
        box, self.earn = stat_card(info, "Completed earnings")
        box.pack(side="right")

        row = tk.Frame(body, bg=GREY_BG)
        row.pack(fill="both", expand=True, pady=(12, 0))

        # ----- map (right) -----
        map_card = card(row)
        map_card.pack(side="right", fill="y", padx=(16, 0))
        tk.Label(map_card, text="Route map", bg=WHITE, fg=BLACK,
                 font=(FONT, 16, "bold")).pack(anchor="w", pady=(0, 8))
        self.map = RouteMap(map_card, width=360, height=380)
        self.map.pack(fill="both", expand=True)
        tk.Label(map_card, text="Select a ride to see its route.",
                 bg=WHITE, fg=MUTED, font=(FONT, 11)).pack(anchor="w", pady=(8, 0))

        # ----- tabs (left) -----
        tabs = ttk.Notebook(row)
        tabs.pack(side="left", fill="both", expand=True)

        avail = card(tabs)
        tabs.add(avail, text="Available rides")
        note = (f"Showing {vtype} requests only." if vtype
                else "Showing requests for all vehicle types.")
        tk.Label(avail, text=note, bg=WHITE, fg=MUTED,
                 font=(FONT, 12)).pack(anchor="w", pady=(0, 8))
        frame, self.avail_tree = make_tree(avail, [
            ("id", "ID", 40), ("customer", "Customer", 120),
            ("phone", "Phone", 100), ("pickup", "Pickup", 115),
            ("dropoff", "Drop-off", 115), ("vehicle", "Vehicle", 75),
            ("km", "Distance", 70), ("fare", "Fare", 80),
            ("time", "Requested", 120),
        ], height=10)
        frame.pack(fill="both", expand=True)
        btns = tk.Frame(avail, bg=WHITE)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Accept selected ride", style="Primary.TButton",
                   command=self.accept_selected).pack(side="left")
        ttk.Button(btns, text="Refresh", style="Secondary.TButton",
                   command=self.refresh).pack(side="right")

        mine = card(tabs)
        tabs.add(mine, text="My rides")
        frame, self.my_tree = make_tree(mine, [
            ("id", "ID", 40), ("customer", "Customer", 120),
            ("phone", "Phone", 100), ("pickup", "Pickup", 115),
            ("dropoff", "Drop-off", 115), ("vehicle", "Vehicle", 75),
            ("fare", "Fare", 80), ("status", "Status", 85),
        ], height=10)
        frame.pack(fill="both", expand=True)
        btns = tk.Frame(mine, bg=WHITE)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Mark selected ride completed",
                   style="Primary.TButton",
                   command=self.complete_selected).pack(side="left")
        ttk.Button(btns, text="Refresh", style="Secondary.TButton",
                   command=self.refresh).pack(side="right")

        profile_tab = card(tabs)
        tabs.add(profile_tab, text="Profile")
        self.profile = ProfileCard(profile_tab, account, "driver")
        self.profile.pack(fill="x")

        self.avail_tree.bind("<<TreeviewSelect>>",
                             lambda e: self.show_on_map(self.avail_tree))
        self.my_tree.bind("<<TreeviewSelect>>",
                          lambda e: self.show_on_map(self.my_tree))
        self.auto_refresh(5000)

    def show_on_map(self, tree):
        sel = tree.selection()
        ride = self.rides.get(int(sel[0])) if sel else None
        if ride is None:
            return
        key = (ride["pickup"], ride["dropoff"])
        if key != self._shown:           # don't redraw on every auto-refresh
            self._shown = key
            self.map.show_route(ride["pickup"], ride["dropoff"])

    def accept_selected(self):
        sel = self.avail_tree.selection()
        if not sel:
            messagebox.showinfo("Accept ride", "Select a ride first.")
            return
        try:
            ok = db.accept_ride(int(sel[0]), self.account["id"])
        except Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        if ok:
            messagebox.showinfo("Ride accepted",
                                "The ride is yours. See it under My rides.")
        else:
            messagebox.showwarning(
                "Too late",
                "This ride was already taken or cancelled by the customer.")
        self.refresh()

    def complete_selected(self):
        sel = self.my_tree.selection()
        if not sel:
            messagebox.showinfo("Complete ride", "Select a ride first.")
            return
        try:
            ok = db.complete_ride(int(sel[0]), self.account["id"])
        except Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        if not ok:
            messagebox.showwarning("Cannot complete",
                                   "Only accepted rides can be completed.")
        else:
            toast(self.app, "Dhanyabad! Ride completed. Subha yatra.")
        self.refresh()

    def refresh(self):
        available = db.get_available_rides(
            self.account["id"], self.account.get("vehicle_type")
        )
        mine = db.get_driver_rides(self.account["id"])
        self.rides = {r["id"]: r for r in available + mine}

        fill_tree(self.avail_tree, [(r["id"], (
            r["id"], r["customer_name"], r["customer_phone"], r["pickup"],
            r["dropoff"], r["vehicle_type"], f"{r['distance_km']} km",
            npr(r["fare"]), fmt_time(r["created_at"]),
        ), "pending") for r in available])

        fill_tree(self.my_tree, [(r["id"], (
            r["id"], r["customer_name"], r["customer_phone"], r["pickup"],
            r["dropoff"], r["vehicle_type"], npr(r["fare"]),
            r["status"].title(),
        ), r["status"]) for r in mine])

        self.earn.config(text=npr(db.get_driver_earnings(self.account["id"])))
        self.profile.set_stats(db.get_driver_stats(self.account["id"]))

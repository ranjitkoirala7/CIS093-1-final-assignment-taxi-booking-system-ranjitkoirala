"""Customer home: pick a route and a vehicle, see it on the map, book it,
track it, and see your profile."""
import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import Error

import sadanservicedatabase as db
from sadanservicevehicletypes import (LOCATIONS, VEHICLES, VEHICLE_TYPES,
                              DEFAULT_VEHICLE, distance_km, calculate_fare)
from sadanservicevehicleicons import VehicleIcon
from sadanservicemapfeature import RouteMap
from sadanserviceprogressbar import RideProgress, pick_tracked_ride
from sadanserviceprofile import ProfileCard
from sadanserviceeastereggs import fact_footer
from sadanservicetheme import (Page, top_bar, card, make_tree, fill_tree, npr,
                       fmt_time, HeroBanner, BLACK, WHITE, GREY_BG, GREY_LINE,
                       MUTED, FONT)


class VehicleCards(tk.Frame):
    """Four clickable vehicle cards (2 x 2) with icons. The selected one has a
    black border. Double-click an icon to make it honk."""

    def __init__(self, parent, on_change):
        super().__init__(parent, bg=WHITE)
        self.on_change = on_change
        self.selected = DEFAULT_VEHICLE
        self.cards = {}
        self.columnconfigure(0, weight=1, uniform="v")
        self.columnconfigure(1, weight=1, uniform="v")
        for i, name in enumerate(VEHICLE_TYPES):
            box = tk.Frame(self, bg=GREY_BG, padx=10, pady=6,
                           highlightthickness=2,
                           highlightbackground=GREY_LINE, cursor="hand2")
            box.grid(row=i // 2, column=i % 2, sticky="nsew", padx=4, pady=4)
            top = tk.Frame(box, bg=GREY_BG)
            top.pack(fill="x")
            text = tk.Frame(top, bg=GREY_BG)
            text.pack(side="left")
            title = tk.Label(text, text=name, bg=GREY_BG, fg=BLACK,
                             font=(FONT, 14, "bold"))
            title.pack(anchor="w")
            seats = tk.Label(text, text=f"Up to {VEHICLES[name]['seats']} people",
                             bg=GREY_BG, fg=MUTED, font=(FONT, 11))
            seats.pack(anchor="w")
            price = tk.Label(text, text="-", bg=GREY_BG, fg=BLACK,
                             font=(FONT, 13, "bold"))
            price.pack(anchor="w")
            icon = VehicleIcon(top, name, scale=0.95, bg=GREY_BG)
            icon.pack(side="right", padx=(8, 0))
            for w in (box, top, text, title, seats, price, icon):
                w.bind("<Button-1>", lambda e, n=name: self.select(n))
            self.cards[name] = (box, top, [title, seats, price, text], icon)
        self.select(DEFAULT_VEHICLE, notify=False)

    def select(self, name, notify=True):
        self.selected = name
        for n, (box, top, labels, icon) in self.cards.items():
            on = n == name
            bg = WHITE if on else GREY_BG
            box.config(highlightbackground=BLACK if on else GREY_LINE, bg=bg)
            top.config(bg=bg)
            for lbl in labels:
                lbl.config(bg=bg)
            icon.set_style(bg=bg)
        if notify:
            self.on_change()

    def set_prices(self, prices):
        for n, (box, top, labels, icon) in self.cards.items():
            labels[2].config(text=prices.get(n, "-"))


class CustomerPage(Page):
    def __init__(self, master, app, account):
        super().__init__(master, app)
        self.account = account
        top_bar(self, "Customer", account["full_name"], app.show_login)
        fact_footer(self).pack(side="bottom", fill="x", padx=40, pady=(0, 8))

        body = tk.Frame(self, bg=GREY_BG, padx=40, pady=12)
        body.pack(fill="both", expand=True)
        first = account["full_name"].split()[0]
        HeroBanner(body, f"Namaste, {first}", "Where to today?",
                   height=92).pack(fill="x", pady=(0, 12))

        cols = tk.Frame(body, bg=GREY_BG)
        cols.pack(fill="both", expand=True)

        # ----- booking card (left) -----
        book = card(cols)
        book.pack(side="left", fill="y", padx=(0, 20))
        book.configure(pady=14)
        tk.Label(book, text="Book a ride", bg=WHITE, fg=BLACK,
                 font=(FONT, 20, "bold")).pack(anchor="w")

        places = sorted(LOCATIONS)
        tk.Label(book, text="Pickup", bg=WHITE, fg=BLACK,
                 font=(FONT, 12, "bold")).pack(anchor="w", pady=(6, 3))
        self.pickup = ttk.Combobox(book, state="readonly", values=places,
                                   width=30)
        self.pickup.pack(fill="x")
        tk.Label(book, text="Drop-off", bg=WHITE, fg=BLACK,
                 font=(FONT, 12, "bold")).pack(anchor="w", pady=(6, 3))
        self.dropoff = ttk.Combobox(book, state="readonly", values=places,
                                    width=30)
        self.dropoff.pack(fill="x")
        self.pickup.bind("<<ComboboxSelected>>", self.update_estimate)
        self.dropoff.bind("<<ComboboxSelected>>", self.update_estimate)

        tk.Label(book, text="Choose your ride", bg=WHITE, fg=BLACK,
                 font=(FONT, 12, "bold")).pack(anchor="w", pady=(10, 2))
        self.vehicles = VehicleCards(book, self.update_estimate)
        self.vehicles.pack(fill="x")

        self.estimate = tk.Label(book, text="Select pickup and drop-off",
                                 bg=WHITE, fg=MUTED, font=(FONT, 14),
                                 justify="left")
        self.estimate.pack(anchor="w", pady=(8, 0))

        ttk.Button(book, text="Book ride", style="Primary.TButton",
                   command=self.book_ride).pack(fill="x", pady=(10, 0))

        # ----- progress bar + tabs (right) -----
        right = tk.Frame(cols, bg=GREY_BG)
        right.pack(side="left", fill="both", expand=True)
        self.progress = RideProgress(right)
        self.progress.pack(fill="x", pady=(0, 10))

        self.tabs = ttk.Notebook(right)
        self.tabs.pack(fill="both", expand=True)

        map_card = card(self.tabs)
        self.tabs.add(map_card, text="Route map")
        self.map = RouteMap(map_card, width=560, height=300)
        self.map.pack(fill="both", expand=True)

        tk.Label(map_card,
                 text="Black pin = pickup, red pin = drop-off. The line is a "
                      "straight-line view; the road route may differ.",
                 bg=WHITE, fg=MUTED, font=(FONT, 11)
                 ).pack(anchor="w", pady=(8, 0))

        self.rides_tab = card(self.tabs)
        self.tabs.add(self.rides_tab, text="My rides")
        frame, self.tree = make_tree(self.rides_tab, [
            ("id", "ID", 45), ("pickup", "Pickup", 120),
            ("dropoff", "Drop-off", 120), ("vehicle", "Vehicle", 80),
            ("fare", "Fare", 80), ("status", "Status", 85),
            ("driver", "Driver", 190), ("time", "Booked", 125),
        ], height=8)
        frame.pack(fill="both", expand=True)
        btns = tk.Frame(self.rides_tab, bg=WHITE)
        btns.pack(fill="x", pady=(12, 0))
        ttk.Button(btns, text="Cancel selected ride", style="Danger.TButton",
                   command=self.cancel_selected).pack(side="left")
        ttk.Button(btns, text="Refresh", style="Secondary.TButton",
                   command=self.refresh).pack(side="right")

        profile_tab = card(self.tabs)
        self.tabs.add(profile_tab, text="Profile")
        self.profile = ProfileCard(profile_tab, account, "customer")
        self.profile.pack(fill="x")

        self.update_estimate()
        self.auto_refresh(5000)

    # ----- estimate + map -----
    def update_estimate(self, event=None):
        a, b = self.pickup.get(), self.dropoff.get()
        self.map.show_route(a or None, b or None)
        vehicle = self.vehicles.selected
        if not a or not b:
            self.vehicles.set_prices({})
            self.estimate.config(text="Select pickup and drop-off", fg=MUTED)
            return
        if a == b:
            self.vehicles.set_prices({})
            self.estimate.config(text="Pickup and drop-off are the same",
                                 fg=MUTED)
            return
        km = distance_km(a, b)
        self.vehicles.set_prices(
            {v: npr(calculate_fare(km, v)) for v in VEHICLE_TYPES})
        self.estimate.config(
            text=f"~{km} km   •   {vehicle}: {npr(calculate_fare(km, vehicle))}",
            fg=BLACK)

    def book_ride(self):
        a, b = self.pickup.get(), self.dropoff.get()
        vehicle = self.vehicles.selected
        if not a or not b:
            messagebox.showwarning("Missing information",
                                   "Choose a pickup and a drop-off point.")
            return
        if a == b:
            messagebox.showwarning("Check your trip",
                                   "Pickup and drop-off cannot be the same.")
            return
        km = distance_km(a, b)
        fare = calculate_fare(km, vehicle)
        if not messagebox.askyesno(
                "Confirm booking",
                f"{a}  →  {b}\n{km} km   •   {vehicle}\n"
                f"Fare: {npr(fare)}\n\nBook this ride?"):
            return
        try:
            db.create_ride(self.account["id"], a, b, km, fare, vehicle)
        except Error as exc:
            messagebox.showerror("Database error",
                                 f"Could not book the ride.\n\n{exc}")
            return
        messagebox.showinfo("Ride requested",
                            f"Your {vehicle} request has been sent to drivers.")
        self.refresh()

    def cancel_selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Cancel ride", "Select a ride first.")
            return
        try:
            ok = db.cancel_ride(int(sel[0]), self.account["id"])
        except Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        if not ok:
            messagebox.showwarning(
                "Cannot cancel",
                "Only rides that are still waiting for a driver can be cancelled.")
        self.refresh()

    def refresh(self):
        rides = db.get_customer_rides(self.account["id"])
        rows = []
        for r in rides:
            if r["driver_name"]:
                driver = f"{r['driver_name']} - {r['driver_vehicle'] or ''}"
            else:
                driver = "Waiting for a driver..." if r["status"] == "pending" else "-"
            rows.append((r["id"], (
                r["id"], r["pickup"], r["dropoff"], r["vehicle_type"],
                npr(r["fare"]), r["status"].title(), driver,
                fmt_time(r["created_at"]),
            ), r["status"]))
        fill_tree(self.tree, rows)
        self.progress.update_ride(pick_tracked_ride(rides))
        self.profile.set_stats(db.get_customer_stats(self.account["id"]))

"""Admin home: every booking with customer, vehicle type, driver and fare,
a route map, a fleet summary, and full control to edit anything."""
import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import Error

import sadanservicedatabase as db
from sadanservicemapfeature import RouteMap
from sadanservicevehicletypes import VEHICLE_TYPES, calculate_fare
from sadanservicevehicleicons import VehicleIcon
from sadanserviceeastereggs import fact_footer
from sadanservicetheme import (Page, top_bar, card, stat_card, make_tree, fill_tree,
                       npr, fmt_time, HeroBanner, BLACK, WHITE, GREY_BG,
                       MUTED, FONT)

STATUSES = ["pending", "accepted", "completed", "cancelled"]
NO_DRIVER = "- No driver -"


class EditRideDialog(tk.Toplevel):
    def __init__(self, parent, ride, drivers, on_saved):
        super().__init__(parent)
        self.ride, self.on_saved = ride, on_saved
        self.title(f"Edit ride #{ride['id']}")
        self.configure(bg=WHITE, padx=32, pady=26)
        self.resizable(False, False)
        self.transient(parent)

        tk.Label(self, text=f"Ride #{ride['id']}", bg=WHITE, fg=BLACK,
                 font=(FONT, 22, "bold")).pack(anchor="w")
        tk.Label(self,
                 text=f"{ride['customer_name']}:  {ride['pickup']}  →  {ride['dropoff']}"
                      f"  ({float(ride['distance_km'])} km)",
                 bg=WHITE, fg=MUTED, font=(FONT, 13)
                 ).pack(anchor="w", pady=(2, 14))

        def label(text):
            tk.Label(self, text=text, bg=WHITE, fg=BLACK,
                     font=(FONT, 12, "bold")).pack(anchor="w", pady=(10, 4))

        label("Vehicle type")
        self.vehicle = ttk.Combobox(self, state="readonly", values=VEHICLE_TYPES,
                                    width=34)
        self.vehicle.set(ride["vehicle_type"])
        self.vehicle.pack(fill="x")
        self.vehicle.bind("<<ComboboxSelected>>", self.suggest_fare)

        label("Fare (NPR)  -  changing the vehicle suggests a new fare")
        self.fare = ttk.Entry(self)
        self.fare.insert(0, f"{float(ride['fare']):.0f}")
        self.fare.pack(fill="x")

        label("Status")
        self.status = ttk.Combobox(self, state="readonly", values=STATUSES)
        self.status.set(ride["status"])
        self.status.pack(fill="x")

        label("Driver")
        self.driver_map = {NO_DRIVER: None}
        self.driver_types = {}
        for d in drivers:
            text = (f"{d['full_name']} - {d['vehicle_type'] or 'any type'}"
                    f" - {d['vehicle'] or 'no plate'} (#{d['id']})")
            self.driver_map[text] = d["id"]
            self.driver_types[d["id"]] = d["vehicle_type"]
        self.driver = ttk.Combobox(self, state="readonly",
                                   values=list(self.driver_map))
        current = NO_DRIVER
        for text, did in self.driver_map.items():
            if did == ride["driver_id"]:
                current = text
        self.driver.set(current)
        self.driver.pack(fill="x")

        row = tk.Frame(self, bg=WHITE)
        row.pack(fill="x", pady=(22, 0))
        ttk.Button(row, text="Save changes", style="Primary.TButton",
                   command=self.save).pack(side="left")
        ttk.Button(row, text="Cancel", style="Secondary.TButton",
                   command=self.destroy).pack(side="right")
        self.grab_set()

    def suggest_fare(self, event=None):
        fare = calculate_fare(float(self.ride["distance_km"]), self.vehicle.get())
        self.fare.delete(0, "end")
        self.fare.insert(0, str(fare))

    def save(self):
        try:
            fare = float(self.fare.get().replace(",", ""))
        except ValueError:
            messagebox.showwarning("Invalid fare", "Enter the fare as a number.",
                                   parent=self)
            return
        if fare <= 0:
            messagebox.showwarning("Invalid fare",
                                   "The fare must be more than zero.", parent=self)
            return
        status = self.status.get()
        vehicle = self.vehicle.get()
        driver_id = self.driver_map[self.driver.get()]
        if status == "accepted" and self.ride["status"] != "accepted":
            messagebox.showwarning(
                "Driver acceptance required",
                "The assigned driver must accept the pending ride. "
                "Admin changes cannot set it to Accepted.", parent=self)
            return
        if status == "pending" and driver_id is None:
            messagebox.showwarning(
                "Assignment required",
                "Assign a driver to this pending ride before saving.", parent=self)
            return
        if status == "completed" and driver_id is None:
            messagebox.showwarning(
                "Driver needed",
                "Assign a driver before marking the ride completed.", parent=self)
            return
        dtype = self.driver_types.get(driver_id)
        if driver_id is not None and dtype and dtype != vehicle:
            if not messagebox.askyesno(
                    "Vehicle mismatch",
                    f"This ride is for a {vehicle} but the driver has a {dtype}.\n"
                    "Assign anyway?", parent=self):
                return
        try:
            db.update_ride_admin(self.ride["id"], fare, status, driver_id, vehicle)
        except Error as exc:
            messagebox.showerror("Database error", str(exc), parent=self)
            return
        self.on_saved()
        self.destroy()


class AdminPage(Page):
    def __init__(self, master, app, account):
        super().__init__(master, app)
        self.account = account
        self.rides_by_id = {}
        self._shown = None
        top_bar(self, "Admin", account["full_name"], app.show_login)

        fact_footer(self).pack(side="bottom", fill="x", padx=40, pady=(0, 8))
        body = tk.Frame(self, bg=GREY_BG, padx=40, pady=12)
        body.pack(fill="both", expand=True)
        HeroBanner(body, "Admin dashboard",
                   "Every booking, driver and vehicle on Sadanservice Taxi",
                   height=92).pack(fill="x", pady=(0, 10))

        stats = tk.Frame(body, bg=GREY_BG)
        stats.pack(fill="x", pady=(0, 14))
        self.stat_labels = {}
        for key, title in [("total", "Total rides"), ("pending", "Waiting"),
                           ("accepted", "In progress"),
                           ("completed", "Completed"),
                           ("revenue", "Revenue (completed)")]:
            box, lbl = stat_card(stats, title)
            box.pack(side="left", padx=(0, 14))
            self.stat_labels[key] = lbl

        tabs = ttk.Notebook(body)
        tabs.pack(fill="both", expand=True)

        # ----- all rides (+ map) -----
        rides = card(tabs)
        tabs.add(rides, text="All rides")
        split = tk.Frame(rides, bg=WHITE)
        split.pack(fill="both", expand=True)
        map_box = tk.Frame(split, bg=WHITE)
        map_box.pack(side="right", fill="y", padx=(14, 0))
        tk.Label(map_box, text="Route map (select a ride)", bg=WHITE, fg=BLACK,
                 font=(FONT, 14, "bold")).pack(anchor="w", pady=(0, 6))
        self.map = RouteMap(map_box, width=290, height=330)
        self.map.pack(fill="both", expand=True)

        frame, self.tree = make_tree(split, [
            ("id", "ID", 35), ("customer", "Customer", 110),
            ("pickup", "Pickup", 120), ("dropoff", "Drop-off", 150),
            ("vehicle", "Vehicle", 75), ("fare", "Fare", 75),
            ("driver", "Driver accepted", 165), ("status", "Status", 75),
            ("time", "Booked", 125),
        ], height=10)
        frame.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.edit_selected())
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show_on_map())

        row = tk.Frame(rides, bg=WHITE)
        row.pack(fill="x", pady=(12, 0))
        ttk.Button(row, text="Edit selected ride", style="Primary.TButton",
                   command=self.edit_selected).pack(side="left")
        ttk.Button(row, text="Delete selected ride", style="Danger.TButton",
                   command=self.delete_selected).pack(side="left", padx=10)
        ttk.Button(row, text="Refresh", style="Secondary.TButton",
                   command=self.refresh).pack(side="right")

        # ----- fleet summary -----
        fleet = card(tabs)
        tabs.add(fleet, text="Vehicle types")
        self.legend = {}
        legend = tk.Frame(fleet, bg=WHITE)
        legend.pack(fill="x", pady=(0, 14))
        for vt in VEHICLE_TYPES:
            cell = tk.Frame(legend, bg=GREY_BG, padx=14, pady=8)
            cell.pack(side="left", padx=(0, 12))
            VehicleIcon(cell, vt, scale=0.9, bg=GREY_BG).pack(side="left")
            txt = tk.Frame(cell, bg=GREY_BG)
            txt.pack(side="left", padx=(10, 0))
            tk.Label(txt, text=vt, bg=GREY_BG, fg=BLACK,
                     font=(FONT, 14, "bold")).pack(anchor="w")
            lbl = tk.Label(txt, text="0 drivers  •  0 rides", bg=GREY_BG,
                           fg=MUTED, font=(FONT, 11))
            lbl.pack(anchor="w")
            self.legend[vt] = lbl
        frame, self.fleet_tree = make_tree(fleet, [
            ("type", "Vehicle type", 140), ("drivers", "Drivers", 90),
            ("total", "Rides", 90), ("pending", "Waiting", 90),
            ("accepted", "In progress", 100), ("completed", "Completed", 100),
            ("revenue", "Revenue", 130),
        ], height=8)
        frame.pack(fill="both", expand=True)

        # ----- accounts -----
        accts = card(tabs)
        tabs.add(accts, text="Accounts")
        frame, self.acct_tree = make_tree(accts, [
            ("id", "ID", 45), ("username", "Username", 110),
            ("name", "Full name", 150), ("role", "Role", 75),
            ("phone", "Phone", 100), ("email", "Email", 180),
            ("vtype", "Vehicle type", 90), ("plate", "Plate", 120),
            ("created", "Created", 120),
        ], height=10)
        frame.pack(fill="both", expand=True)

        self.auto_refresh(8000)

    def show_on_map(self):
        sel = self.tree.selection()
        ride = self.rides_by_id.get(int(sel[0])) if sel else None
        if ride is None:
            return
        key = (ride["pickup"], ride["dropoff"])
        if key != self._shown:
            self._shown = key
            self.map.show_route(ride["pickup"], ride["dropoff"])

    def selected_ride(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showinfo("Select a ride", "Select a ride first.")
            return None
        return self.rides_by_id.get(int(sel[0]))

    def edit_selected(self):
        ride = self.selected_ride()
        if ride is None:
            return
        try:
            drivers = db.get_drivers()
        except Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        EditRideDialog(self, ride, drivers, self.refresh)

    def delete_selected(self):
        ride = self.selected_ride()
        if ride is None:
            return
        if not messagebox.askyesno(
                "Delete ride",
                f"Permanently delete ride #{ride['id']}?\nThis cannot be undone."):
            return
        try:
            db.delete_ride(ride["id"])
        except Error as exc:
            messagebox.showerror("Database error", str(exc))
            return
        self.refresh()

    def refresh(self):
        stats = db.get_stats()
        for key in ("total", "pending", "accepted", "completed"):
            self.stat_labels[key].config(text=str(int(stats[key])))
        self.stat_labels["revenue"].config(text=npr(stats["revenue"]))

        rides = db.get_all_rides()
        self.rides_by_id = {r["id"]: r for r in rides}
        rows = []
        for r in rides:
            driver = (f"{r['driver_name']} ({r['driver_phone']})"
                      if r["driver_name"] else "-")
            rows.append((r["id"], (
                r["id"], r["customer_name"], r["pickup"], r["dropoff"],
                r["vehicle_type"], npr(r["fare"]), driver,
                r["status"].title(), fmt_time(r["created_at"]),
            ), r["status"]))
        fill_tree(self.tree, rows)

        ride_stats, driver_stats = db.get_vehicle_stats()
        by_type = {s["vehicle_type"]: s for s in ride_stats}
        drivers_by_type = {s["vehicle_type"]: s["n"] for s in driver_stats}
        fleet_rows = []
        for vt in VEHICLE_TYPES:
            s = by_type.get(vt, {})
            fleet_rows.append((vt, (
                vt, drivers_by_type.get(vt, 0), int(s.get("total", 0)),
                int(s.get("pending", 0)), int(s.get("accepted", 0)),
                int(s.get("completed", 0)), npr(s.get("revenue", 0)),
            ), None))
        fill_tree(self.fleet_tree, fleet_rows)
        for vt in VEHICLE_TYPES:
            self.legend[vt].config(
                text=f"{drivers_by_type.get(vt, 0)} drivers  •  "
                     f"{int(by_type.get(vt, {}).get('total', 0))} rides")

        fill_tree(self.acct_tree, [(a["id"], (
            a["id"], a["username"], a["full_name"], a["role"].title(),
            a["phone"], a["email"], a["vehicle_type"] or "",
            a["vehicle"] or "", fmt_time(a["created_at"]),
        ), None) for a in db.get_all_accounts()])

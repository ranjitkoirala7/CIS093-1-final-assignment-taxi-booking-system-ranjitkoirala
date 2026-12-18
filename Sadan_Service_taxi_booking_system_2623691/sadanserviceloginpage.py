"""Login + registration screen (choose Customer, Driver or Admin)."""
import tkinter as tk
from tkinter import ttk, messagebox
from mysql.connector import Error

from auth import authenticate, register_account
from sadanservicevehicletypes import VEHICLE_TYPES
from sadanservicevehicleicons import VehicleIcon
from sadanserviceeastereggs import next_greeting
from sadanservicetheme import (
    Page, FitBackground, BLACK, WHITE, GREY_LINE,
    MUTED, CRIMSON, FONT,
)


class LoginPage(Page):
    def __init__(self, master, app):
        super().__init__(master, app)
        self.configure(bg=WHITE)
        self._build_brand_panel()
        self.right = tk.Frame(self, bg=WHITE)
        self.right.place(relx=.38, rely=0, relwidth=.62, relheight=1)
        self.show_login_form()

    # ---------- left black panel ----------
    def _build_brand_panel(self):
        left = FitBackground(self, "OIP.webp", tint=BLACK)
        left.place(relx=0, rely=0, relwidth=.38, relheight=1)
        brand = tk.Frame(left, bg=BLACK)
        brand.place(relx=.5, rely=.5, anchor="center")

        tk.Label(brand, text="Sadanservice", bg=BLACK, fg=WHITE,
                 font=(FONT, 58, "bold")).pack(anchor="w")
        tk.Label(brand, text="Taxi", bg=BLACK, fg=WHITE,
                 font=(FONT, 58, "bold")).pack(anchor="w", pady=(0, 4))
        tk.Frame(brand, bg=CRIMSON, height=4, width=90).pack(
            anchor="w", pady=(4, 18))
        self.tagline = tk.Label(brand, text="Taxi sadanservice.", bg=BLACK, fg=WHITE,
                                font=(FONT, 26), cursor="hand2")
        self.tagline.pack(anchor="w")
        self.meaning = tk.Label(brand, text="", bg=BLACK, fg=CRIMSON,
                                font=(FONT, 12, "italic"))
        self.tagline.bind("<Button-1>", self._cycle_greeting)
        self.meaning.pack(anchor="w")
        tk.Label(brand, text="Go anywhere in Nepal.", bg=BLACK, fg=WHITE,
                 font=(FONT, 26)).pack(anchor="w")
        tk.Label(brand, text="Kathmandu  •  Lalitpur  •  Bhaktapur",
                 bg=BLACK, fg="#AAAAAA", font=(FONT, 13)
                 ).pack(anchor="w", pady=(14, 0))
        fleet = tk.Frame(left, bg=BLACK)
        fleet.place(relx=.5, rely=.92, anchor="center")
        for vt in VEHICLE_TYPES:
            col = tk.Frame(fleet, bg=BLACK)
            col.pack(side="left", padx=8)
            VehicleIcon(col, vt, scale=1.15, bg=BLACK, color=WHITE,
                        glass=BLACK).pack()
            tk.Label(col, text=vt, bg=BLACK, fg="#888888",
                     font=(FONT, 10)).pack()

    def _cycle_greeting(self, event=None):
        phrase, meaning = next_greeting()
        self.tagline.config(text=phrase)
        self.meaning.config(text=f"({meaning})")

    def _new_form(self, width):
        for child in self.right.winfo_children():
            child.destroy()
        form = tk.Frame(self.right, bg=WHITE)
        form.place(relx=.5, rely=.5, anchor="center", width=width)
        return form

    def _title(self, form, title, subtitle):
        tk.Label(form, text=title, bg=WHITE, fg=BLACK,
                 font=(FONT, 32, "bold")).pack(anchor="w")
        tk.Label(form, text=subtitle, bg=WHITE, fg=MUTED,
                 font=(FONT, 13)).pack(anchor="w", pady=(4, 16))

    # ---------- login ----------
    def show_login_form(self):
        form = self._new_form(440)
        self._title(form, "Namaste", "Sign in to Sadanservice Taxi")

        def label(text):
            tk.Label(form, text=text, bg=WHITE, fg=BLACK,
                     font=(FONT, 12, "bold")).pack(anchor="w", pady=(10, 5))

        label("Login as")
        role = ttk.Combobox(form, state="readonly",
                            values=["Customer", "Driver", "Admin"])
        role.current(0)
        role.pack(fill="x")

        label("Username")
        username = ttk.Entry(form)
        username.pack(fill="x")

        label("Password")
        password = ttk.Entry(form, show="*")
        password.pack(fill="x")

        def do_login(event=None):
            name = username.get().strip()
            secret = password.get()
            if not name or not secret:
                messagebox.showwarning("Missing information",
                                       "Enter your username and password.")
                return
            try:
                account = authenticate(name, secret, role.get().lower())
            except Error as exc:
                messagebox.showerror("Database error",
                                     f"Could not complete login.\n\n{exc}")
                return
            if account is None:
                messagebox.showerror(
                    "Login failed",
                    "The username, password, or selected role is incorrect.")
                password.delete(0, "end")
                return
            self.app.open_home(account)

        ttk.Button(form, text="Continue", style="Primary.TButton",
                   command=do_login).pack(fill="x", pady=(24, 12))
        tk.Frame(form, bg=GREY_LINE, height=1).pack(fill="x", pady=10)

        row = tk.Frame(form, bg=WHITE)
        row.pack(fill="x")
        ttk.Button(row, text="Create an account", style="Secondary.TButton",
                   command=self.show_register_form).pack(side="left")
        ttk.Button(row, text="Exit", style="Secondary.TButton",
                   command=self.app.destroy).pack(side="right")

        password.bind("<Return>", do_login)
        username.focus_set()

    # ---------- registration ----------
    def show_register_form(self):
        form = self._new_form(600)
        self._title(form, "Join Sadanservice Taxi", "Create a customer or driver account")

        grid = tk.Frame(form, bg=WHITE)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1, uniform="col")
        grid.columnconfigure(1, weight=1, uniform="col")

        def field(text, row, col, secret=False, widget="entry", values=None):
            cell = tk.Frame(grid, bg=WHITE)
            cell.grid(row=row, column=col, sticky="ew", pady=(0, 4),
                      padx=(0, 10) if col == 0 else (10, 0))
            tk.Label(cell, text=text, bg=WHITE, fg=BLACK,
                     font=(FONT, 12, "bold")).pack(anchor="w", pady=(4, 4))
            if widget == "combo":
                w = ttk.Combobox(cell, state="readonly", values=values)
                w.current(0)
            else:
                w = ttk.Entry(cell, show="*" if secret else "")
            w.pack(fill="x")
            return w

        full_name = field("Full name", 0, 0)
        username = field("Username", 0, 1)
        email = field("Email address", 1, 0)
        phone = field("Phone (98XXXXXXXX)", 1, 1)
        password = field("Password (min. 8 characters)", 2, 0, secret=True)
        confirm = field("Confirm password", 2, 1, secret=True)
        role = field("Register as", 3, 0, widget="combo",
                     values=["Customer", "Driver"])
        vehicle = field("Plate number (drivers only)", 3, 1)
        vtype = field("Vehicle type (drivers only)", 4, 0, widget="combo",
                      values=VEHICLE_TYPES)

        def toggle_driver_fields(event=None):
            is_driver = role.get() == "Driver"
            vehicle.configure(state="normal" if is_driver else "disabled")
            vtype.configure(state="readonly" if is_driver else "disabled")

        role.bind("<<ComboboxSelected>>", toggle_driver_fields)
        toggle_driver_fields()

        def submit():
            if password.get() != confirm.get():
                messagebox.showwarning("Password mismatch",
                                       "The passwords do not match.")
                return
            is_driver = role.get() == "Driver"
            try:
                register_account(
                    username.get(), full_name.get(), email.get(),
                    phone.get(), password.get(), role.get().lower(),
                    vehicle.get() if is_driver else None,
                    vtype.get() if is_driver else None)
            except ValueError as exc:
                messagebox.showwarning("Cannot register", str(exc))
                return
            except Error as exc:
                messagebox.showerror("Database error",
                                     f"Could not save the account.\n\n{exc}")
                return
            messagebox.showinfo("Success",
                                "Account created. You can now log in.")
            self.show_login_form()

        ttk.Button(form, text="Create account", style="Primary.TButton",
                   command=submit).pack(fill="x", pady=(16, 10))
        ttk.Button(form, text="Back to login", style="Secondary.TButton",
                   command=self.show_login_form).pack(anchor="w")
        full_name.focus_set()

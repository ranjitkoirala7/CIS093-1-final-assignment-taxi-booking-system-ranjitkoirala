"""Sadanservice Taxi - run this file:  python main.py"""
import tkinter as tk
from tkinter import messagebox
from mysql.connector import Error

from sadanservicedatabase import initialize_database
from auth import ensure_default_admin
from sadanservicetheme import setup_styles, WHITE
from sadanserviceeastereggs import install_global
from sadanserviceloginpage import LoginPage
from sadanservicecustomerpage import CustomerPage
from sadanservicedriverpage import DriverPage
from adminpage import AdminPage


class SadanserviceTaxiApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Sadanservice Taxi - Nepal Taxi Booking")
        self.configure(bg=WHITE)
        self.minsize(1000, 680)
        self._maximize()
        setup_styles(self)
        install_global(self)          # keyboard easter eggs
        self.current = None
        self.show_login()

    def _maximize(self):
        try:
            self.state("zoomed")
        except tk.TclError:
            self.geometry(
                f"{self.winfo_screenwidth()}x{self.winfo_screenheight()}+0+0")

    def show(self, page_class, *args):
        if self.current is not None:
            self.current.destroy()
        self.current = page_class(self, self, *args)
        self.current.pack(fill="both", expand=True)

    def show_login(self):
        self.show(LoginPage)

    def open_home(self, account):
        page = {"admin": AdminPage, "driver": DriverPage,
                "customer": CustomerPage}[account["role"]]
        self.show(page, account)


if __name__ == "__main__":
    try:
        initialize_database()
        ensure_default_admin()
    except Error as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "MySQL connection failed",
            "Check that MySQL Server is running and the password in "
            f"config.py is correct.\n\nDetails: {exc}")
        root.destroy()
        raise SystemExit(1)

    SadanserviceTaxiApp().mainloop()

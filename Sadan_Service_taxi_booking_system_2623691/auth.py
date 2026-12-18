"""Login, registration and password hashing."""
import hashlib
import os
import re

from mysql.connector import Error, errorcode

import sadanservicedatabase as db
from sadanservicevehicletypes import VEHICLES

DEFAULT_ADMIN = ("admin", "admin#123")


def hash_password(password):
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 120_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password, stored):
    try:
        salt_hex, digest_hex = stored.split("$")
    except ValueError:
        return False
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), 120_000
    )
    return digest.hex() == digest_hex


def authenticate(username, password, role):
    account = db.get_account_by_username(username)
    if account is None or account["role"] != role:
        return None
    if not verify_password(password, account["password_hash"]):
        return None
    return account


def register_account(username, full_name, email, phone, password, role,
                     vehicle=None, vehicle_type=None):
    username, full_name = username.strip(), full_name.strip()
    email, phone = email.strip(), phone.strip()
    vehicle = (vehicle or "").strip()

    if role not in ("customer", "driver"):
        raise ValueError("Only customer and driver accounts can be registered.")
    if not all([username, full_name, email, phone, password]):
        raise ValueError("Please fill in all the fields.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("Enter a valid email address.")
    if not re.fullmatch(r"9[78]\d{8}", phone):
        raise ValueError("Enter a valid 10-digit Nepali mobile number (98XXXXXXXX).")
    if role == "driver":
        if vehicle_type not in VEHICLES:
            raise ValueError("Drivers must choose a vehicle type.")
        if not vehicle:
            raise ValueError("Drivers must enter their vehicle plate number.")

    try:
        db.insert_account(
            username, full_name, email, phone, hash_password(password), role,
            vehicle if role == "driver" else None,
            vehicle_type if role == "driver" else None,
        )
    except Error as exc:
        if exc.errno == errorcode.ER_DUP_ENTRY:
            raise ValueError("That username is already taken.")
        raise


def ensure_default_admin():
    admin = db.get_account_by_username(DEFAULT_ADMIN[0])
    if admin is None:
        db.insert_account(
            DEFAULT_ADMIN[0], "Sadanservice Admin",
            "admin@gmail.com", "9800000000",
            hash_password(DEFAULT_ADMIN[1]), "admin",
        )
    else:
        if admin["role"] != "admin":
            db.update_account_role(DEFAULT_ADMIN[0], "admin")
        if not verify_password(DEFAULT_ADMIN[1], admin["password_hash"]):
            db.update_account_password(
                DEFAULT_ADMIN[0], hash_password(DEFAULT_ADMIN[1])
            )

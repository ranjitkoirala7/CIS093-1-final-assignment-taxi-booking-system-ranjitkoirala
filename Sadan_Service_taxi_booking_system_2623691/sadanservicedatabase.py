"""All MySQL access for Sadanservice Taxi lives here."""
import mysql.connector
from sadanserviceconfig import DB_CONFIG, DB_NAME


def get_connection(use_db=True):
    cfg = dict(DB_CONFIG)
    if use_db:
        cfg["database"] = DB_NAME
    return mysql.connector.connect(**cfg)


def run(sql, params=(), fetch=None):
    """fetch='all' -> list of dicts, 'one' -> dict/None, None -> commit + rowcount."""
    conn = get_connection()
    try:
        cur = conn.cursor(dictionary=True)
        cur.execute(sql, params)
        if fetch == "all":
            result = cur.fetchall()
        elif fetch == "one":
            result = cur.fetchone()
        else:
            conn.commit()
            result = cur.rowcount
        cur.close()
        return result
    finally:
        conn.close()


def _ensure_column(table, column, ddl):
    """Adds a column to an existing table (so old databases upgrade safely)."""
    row = run(
        """SELECT COUNT(*) AS n FROM information_schema.COLUMNS
           WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s AND COLUMN_NAME=%s""",
        (DB_NAME, table, column), "one",
    )
    if row["n"] == 0:
        run(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")


def initialize_database():
    conn = get_connection(use_db=False)
    try:
        cur = conn.cursor()
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4"
        )
        conn.commit()
        cur.close()
    finally:
        conn.close()

    run("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(50) NOT NULL UNIQUE,
            full_name VARCHAR(100) NOT NULL,
            email VARCHAR(120) NOT NULL,
            phone VARCHAR(20) NOT NULL,
            password_hash VARCHAR(200) NOT NULL,
            role ENUM('admin','driver','customer') NOT NULL,
            vehicle VARCHAR(100) NULL,
            vehicle_type VARCHAR(20) NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    run("""
        CREATE TABLE IF NOT EXISTS rides (
            id INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT NOT NULL,
            driver_id INT NULL,
            pickup VARCHAR(100) NOT NULL,
            dropoff VARCHAR(100) NOT NULL,
            vehicle_type VARCHAR(20) NOT NULL DEFAULT 'Sedan',
            distance_km DECIMAL(6,1) NOT NULL,
            fare DECIMAL(10,2) NOT NULL,
            status ENUM('pending','accepted','completed','cancelled')
                NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            accepted_at TIMESTAMP NULL,
            FOREIGN KEY (customer_id) REFERENCES accounts(id) ON DELETE CASCADE,
            FOREIGN KEY (driver_id) REFERENCES accounts(id) ON DELETE SET NULL
        )
    """)
    # Upgrade databases created by the previous version of the app.
    _ensure_column("accounts", "vehicle_type", "VARCHAR(20) NULL")
    _ensure_column("rides", "vehicle_type", "VARCHAR(20) NOT NULL DEFAULT 'Sedan'")


# ---------------- accounts ----------------
def get_account_by_username(username):
    return run("SELECT * FROM accounts WHERE username=%s", (username,), "one")


def insert_account(username, full_name, email, phone, password_hash, role,
                   vehicle=None, vehicle_type=None):
    return run(
        """INSERT INTO accounts
           (username, full_name, email, phone, password_hash, role,
            vehicle, vehicle_type)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
        (username, full_name, email, phone, password_hash, role,
         vehicle, vehicle_type),
    )


def count_admins():
    return run("SELECT COUNT(*) AS n FROM accounts WHERE role='admin'", (), "one")["n"]


def get_all_accounts():
    return run("SELECT * FROM accounts ORDER BY id", (), "all")


def get_drivers():
    return run(
        """SELECT id, full_name, vehicle, vehicle_type FROM accounts
           WHERE role='driver' ORDER BY full_name""",
        (), "all",
    )


def update_account_password(username, password_hash):
    return run(
        "UPDATE accounts SET password_hash=%s WHERE username=%s",
        (password_hash, username),
    )


def update_account_role(username, role):
    return run(
        "UPDATE accounts SET role=%s WHERE username=%s",
        (role, username),
    )


# ---------------- rides: customer ----------------
def create_ride(customer_id, pickup, dropoff, distance, fare, vehicle_type):
    return run(
        """INSERT INTO rides
           (customer_id, pickup, dropoff, distance_km, fare, vehicle_type)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        (customer_id, pickup, dropoff, distance, fare, vehicle_type),
    )


def get_customer_rides(customer_id):
    return run(
        """SELECT r.*, d.full_name AS driver_name, d.phone AS driver_phone,
                  d.vehicle AS driver_vehicle
           FROM rides r LEFT JOIN accounts d ON d.id = r.driver_id
           WHERE r.customer_id=%s ORDER BY r.id DESC""",
        (customer_id,), "all",
    )


def cancel_ride(ride_id, customer_id):
    """Customers can only cancel rides that no driver has accepted yet."""
    return run(
        """UPDATE rides SET status='cancelled'
           WHERE id=%s AND customer_id=%s AND status='pending'""",
        (ride_id, customer_id),
    ) > 0


# ---------------- rides: driver ----------------
def get_available_rides(driver_id, vehicle_type=None):
    """Pending rides assigned to this driver, optionally matching vehicle type."""
    return run(
        """SELECT r.*, c.full_name AS customer_name, c.phone AS customer_phone
           FROM rides r JOIN accounts c ON c.id = r.customer_id
           WHERE r.status='pending'
             AND r.driver_id=%s
             AND (%s IS NULL OR r.vehicle_type=%s)
           ORDER BY r.id""",
        (driver_id, vehicle_type, vehicle_type), "all",
    )


def accept_ride(ride_id, driver_id):
    """Accept only if the ride is pending and assigned to this driver."""
    return run(
        """UPDATE rides SET status='accepted', accepted_at=NOW()
           WHERE id=%s AND status='pending' AND driver_id=%s""",
        (ride_id, driver_id),
    ) > 0


def get_driver_rides(driver_id):
    return run(
        """SELECT r.*, c.full_name AS customer_name, c.phone AS customer_phone
           FROM rides r JOIN accounts c ON c.id = r.customer_id
           WHERE r.driver_id=%s ORDER BY r.id DESC""",
        (driver_id,), "all",
    )


def complete_ride(ride_id, driver_id):
    return run(
        """UPDATE rides SET status='completed'
           WHERE id=%s AND driver_id=%s AND status='accepted'""",
        (ride_id, driver_id),
    ) > 0


def get_driver_earnings(driver_id):
    row = run(
        """SELECT COALESCE(SUM(fare),0) AS total FROM rides
           WHERE driver_id=%s AND status='completed'""",
        (driver_id,), "one",
    )
    return row["total"]


# ---------------- rides: admin ----------------
def get_all_rides():
    return run(
        """SELECT r.*, c.full_name AS customer_name, c.phone AS customer_phone,
                  d.full_name AS driver_name, d.phone AS driver_phone
           FROM rides r
           JOIN accounts c ON c.id = r.customer_id
           LEFT JOIN accounts d ON d.id = r.driver_id
           ORDER BY r.id DESC""",
        (), "all",
    )


def update_ride_admin(ride_id, fare, status, driver_id, vehicle_type):
    return run(
        """UPDATE rides SET fare=%s, status=%s, driver_id=%s, vehicle_type=%s,
               accepted_at = CASE WHEN %s IN ('accepted', 'completed')
                                  THEN COALESCE(accepted_at, NOW())
                                  ELSE NULL END
           WHERE id=%s""",
        (fare, status, driver_id, vehicle_type, status, ride_id),
    )


def delete_ride(ride_id):
    return run("DELETE FROM rides WHERE id=%s", (ride_id,))


def get_stats():
    return run(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(status='pending'),0) AS pending,
                  COALESCE(SUM(status='accepted'),0) AS accepted,
                  COALESCE(SUM(status='completed'),0) AS completed,
                  COALESCE(SUM(CASE WHEN status='completed' THEN fare END),0) AS revenue
           FROM rides""",
        (), "one",
    )


def get_vehicle_stats():
    """Returns (rides_by_vehicle_type, drivers_by_vehicle_type)."""
    rides = run(
        """SELECT vehicle_type, COUNT(*) AS total,
                  COALESCE(SUM(status='pending'),0) AS pending,
                  COALESCE(SUM(status='accepted'),0) AS accepted,
                  COALESCE(SUM(status='completed'),0) AS completed,
                  COALESCE(SUM(CASE WHEN status='completed' THEN fare END),0) AS revenue
           FROM rides GROUP BY vehicle_type""",
        (), "all",
    )
    drivers = run(
        """SELECT vehicle_type, COUNT(*) AS n FROM accounts
           WHERE role='driver' GROUP BY vehicle_type""",
        (), "all",
    )
    return rides, drivers


# ---------------- profile statistics ----------------
def get_customer_stats(customer_id):
    return run(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(status='completed'),0) AS completed,
                  COALESCE(SUM(status='cancelled'),0) AS cancelled,
                  COALESCE(SUM(CASE WHEN status='completed' THEN fare END),0) AS spent
           FROM rides WHERE customer_id=%s""",
        (customer_id,), "one",
    )


def get_driver_stats(driver_id):
    return run(
        """SELECT COUNT(*) AS total,
                  COALESCE(SUM(status='completed'),0) AS completed,
                  COALESCE(SUM(status='accepted'),0) AS active,
                  COALESCE(SUM(CASE WHEN status='completed' THEN fare END),0) AS earnings
           FROM rides WHERE driver_id=%s""",
        (driver_id,), "one",
    )

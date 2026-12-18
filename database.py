

import hashlib
import os
from contextlib import contextmanager
import mysql.connector

DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "port": int(os.environ.get("MYSQL_PORT", 3306)),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "admin"),
    "database": os.environ.get("MYSQL_DATABASE", "taxi_booking"),
}

TRIP_DURATION_MINUTES = 60  # configurable overlap window


def _hash(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


@contextmanager
def _conn():
    con = mysql.connector.connect(**DB_CONFIG)
    cur = con.cursor(dictionary=True)
    try:
        yield cur
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        cur.close()
        con.close()


def init_db():
    server_cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    db_name = DB_CONFIG["database"].replace("`", "``")
    con = mysql.connector.connect(**server_cfg)
    cur = con.cursor()
    try:
        cur.execute(
            f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
            "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        con.commit()
    finally:
        cur.close()
        con.close()

    with _conn() as cur:
        cur.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            full_name     VARCHAR(255) NOT NULL,
            address       VARCHAR(255),
            phone         VARCHAR(50),
            email         VARCHAR(191) UNIQUE NOT NULL,
            password_hash VARCHAR(64)  NOT NULL
        ) ENGINE=InnoDB
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS drivers (
            id              INT AUTO_INCREMENT PRIMARY KEY,
            full_name       VARCHAR(255) NOT NULL,
            phone           VARCHAR(50),
            email           VARCHAR(191) UNIQUE NOT NULL,
            password_hash   VARCHAR(64)  NOT NULL,
            vehicle_type    VARCHAR(100) NULL,
            vehicle_number  VARCHAR(50)  NULL,
            approval_status VARCHAR(20)  NOT NULL DEFAULT 'approved',
            is_active       TINYINT(1)   NOT NULL DEFAULT 1
        ) ENGINE=InnoDB
        """)
        cur.execute("SHOW COLUMNS FROM drivers")
        existing_cols = {row["Field"] for row in cur.fetchall()}
        for col, ddl in (
            ("vehicle_type",    "ALTER TABLE drivers ADD COLUMN vehicle_type VARCHAR(100) NULL"),
            ("vehicle_number",  "ALTER TABLE drivers ADD COLUMN vehicle_number VARCHAR(50) NULL"),
            ("approval_status", "ALTER TABLE drivers ADD COLUMN approval_status VARCHAR(20) NOT NULL DEFAULT 'approved'"),
        ):
            if col not in existing_cols:
                cur.execute(ddl)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            id            INT AUTO_INCREMENT PRIMARY KEY,
            username      VARCHAR(191) UNIQUE NOT NULL,
            password_hash VARCHAR(64)  NOT NULL
        ) ENGINE=InnoDB
        """)
        cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            customer_id INT          NOT NULL,
            driver_id   INT          NULL,
            pickup      VARCHAR(255) NOT NULL,
            dropoff     VARCHAR(255) NOT NULL,
            date        VARCHAR(10)  NOT NULL,
            time        VARCHAR(5)   NOT NULL,
            status      VARCHAR(20)  NOT NULL DEFAULT 'pending',
            created_at  TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT fk_booking_customer
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE,
            CONSTRAINT fk_booking_driver
                FOREIGN KEY (driver_id)   REFERENCES drivers(id)   ON DELETE SET NULL
        ) ENGINE=InnoDB
        """)
        cur.execute(
            "INSERT IGNORE INTO admins (username, password_hash) VALUES (%s, %s)",
            ("sabir", _hash("sabir123")),
        )




def create_customer(full_name, address, phone, email, password):
    with _conn() as cur:
        cur.execute(
            "INSERT INTO customers (full_name, address, phone, email, password_hash) "
            "VALUES (%s, %s, %s, %s, %s)",
            (full_name, address, phone, email, _hash(password)),
        )


def get_customer_by_email(email):
    with _conn() as cur:
        cur.execute("SELECT * FROM customers WHERE email = %s", (email,))
        return cur.fetchone()


def get_customer_by_id(cid):
    with _conn() as cur:
        cur.execute("SELECT * FROM customers WHERE id = %s", (cid,))
        return cur.fetchone()


def verify_customer(email, password):
    row = get_customer_by_email(email)
    if row and row["password_hash"] == _hash(password):
        return row
    return None




def get_driver_by_email(email):
    with _conn() as cur:
        cur.execute("SELECT * FROM drivers WHERE email = %s", (email,))
        return cur.fetchone()


def verify_driver(email, password):
    row = get_driver_by_email(email)
    if row and row["password_hash"] == _hash(password):
        return row
    return None


def get_all_drivers():
    with _conn() as cur:
        cur.execute(
            "SELECT * FROM drivers "
            "ORDER BY FIELD(approval_status, 'pending', 'approved', 'rejected'), full_name"
        )
        return cur.fetchall()


def get_active_drivers():
    with _conn() as cur:
        cur.execute(
            "SELECT * FROM drivers "
            "WHERE is_active = 1 AND approval_status = 'approved' "
            "ORDER BY full_name"
        )
        return cur.fetchall()


def create_driver(
    full_name, phone, email, password,
    vehicle_type=None, vehicle_number=None,
    approval_status="approved", is_active=1,
):
    with _conn() as cur:
        cur.execute(
            "INSERT INTO drivers "
            "(full_name, phone, email, password_hash, vehicle_type, vehicle_number, approval_status, is_active) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
            (
                full_name, phone, email, _hash(password),
                vehicle_type, vehicle_number,
                approval_status, 1 if is_active else 0,
            ),
        )


def update_driver_approval(driver_id, approval_status, is_active):
    with _conn() as cur:
        cur.execute(
            "UPDATE drivers SET approval_status = %s, is_active = %s WHERE id = %s",
            (approval_status, 1 if is_active else 0, driver_id),
        )


def update_driver_status(driver_id, is_active):
    with _conn() as cur:
        cur.execute(
            "UPDATE drivers SET is_active = %s WHERE id = %s",
            (1 if is_active else 0, driver_id),
        )


def delete_driver(driver_id):
    with _conn() as cur:
        cur.execute("DELETE FROM drivers WHERE id = %s", (driver_id,))




def verify_admin(username, password):
    with _conn() as cur:
        cur.execute(
            "SELECT * FROM admins WHERE username = %s AND password_hash = %s",
            (username, _hash(password)),
        )
        return cur.fetchone()




def create_booking(customer_id, pickup, dropoff, date, time_str):
    with _conn() as cur:
        cur.execute(
            "INSERT INTO bookings (customer_id, pickup, dropoff, date, time) "
            "VALUES (%s, %s, %s, %s, %s)",
            (customer_id, pickup, dropoff, date, time_str),
        )


def get_bookings_by_customer(customer_id):
    with _conn() as cur:
        cur.execute(
            "SELECT b.*, d.full_name AS driver_name "
            "FROM bookings b LEFT JOIN drivers d ON b.driver_id = d.id "
            "WHERE b.customer_id = %s ORDER BY b.date DESC, b.time DESC",
            (customer_id,),
        )
        return cur.fetchall()


def get_booking_by_id(booking_id):
    with _conn() as cur:
        cur.execute(
            "SELECT b.*, d.full_name AS driver_name, "
            "d.phone AS driver_phone, d.vehicle_type AS driver_vehicle_type, "
            "d.vehicle_number AS driver_vehicle_number, "
            "c.full_name AS customer_name, c.phone AS customer_phone "
            "FROM bookings b "
            "LEFT JOIN drivers d ON b.driver_id = d.id "
            "LEFT JOIN customers c ON b.customer_id = c.id "
            "WHERE b.id = %s",
            (booking_id,),
        )
        return cur.fetchone()


def get_all_bookings():
    with _conn() as cur:
        cur.execute(
            "SELECT b.*, d.full_name AS driver_name, c.full_name AS customer_name "
            "FROM bookings b "
            "LEFT JOIN drivers d ON b.driver_id = d.id "
            "LEFT JOIN customers c ON b.customer_id = c.id "
            "ORDER BY b.date DESC, b.time DESC"
        )
        return cur.fetchall()


def get_bookings_by_driver(driver_id):
    with _conn() as cur:
        cur.execute(
            "SELECT b.*, c.full_name AS customer_name, c.phone AS customer_phone "
            "FROM bookings b JOIN customers c ON b.customer_id = c.id "
            "WHERE b.driver_id = %s ORDER BY b.date DESC, b.time DESC",
            (driver_id,),
        )
        return cur.fetchall()


def get_unassigned_bookings():
    with _conn() as cur:
        cur.execute(
            "SELECT b.*, c.full_name AS customer_name, c.phone AS customer_phone "
            "FROM bookings b JOIN customers c ON b.customer_id = c.id "
            "WHERE b.driver_id IS NULL AND b.status = 'pending' "
            "ORDER BY b.date ASC, b.time ASC"
        )
        return cur.fetchall()


def update_booking(booking_id, pickup, dropoff, date, time_str):
    with _conn() as cur:
        cur.execute(
            "UPDATE bookings SET pickup = %s, dropoff = %s, date = %s, time = %s WHERE id = %s",
            (pickup, dropoff, date, time_str, booking_id),
        )


def cancel_booking(booking_id):
    with _conn() as cur:
        cur.execute(
            "UPDATE bookings SET status = 'cancelled', driver_id = NULL WHERE id = %s",
            (booking_id,),
        )


def assign_driver(booking_id, driver_id):
    with _conn() as cur:
        cur.execute(
            "UPDATE bookings SET driver_id = %s, status = 'confirmed' WHERE id = %s",
            (driver_id, booking_id),
        )


def driver_has_overlap(driver_id, date, time_str, exclude_booking_id=None):
    """Return True if driver already has an active booking within TRIP_DURATION_MINUTES."""
    import datetime
    fmt = "%Y-%m-%d %H:%M"
    new_start = datetime.datetime.strptime(f"{date} {time_str}", fmt)
    new_end = new_start + datetime.timedelta(minutes=TRIP_DURATION_MINUTES)

    with _conn() as cur:
        query = (
            "SELECT date, time FROM bookings "
            "WHERE driver_id = %s AND status NOT IN ('cancelled', 'completed')"
        )
        params = [driver_id]
        if exclude_booking_id is not None:
            query += " AND id != %s"
            params.append(exclude_booking_id)
        cur.execute(query, tuple(params))
        rows = cur.fetchall()

    for row in rows:
        ex_start = datetime.datetime.strptime(f"{row['date']} {row['time']}", fmt)
        ex_end = ex_start + datetime.timedelta(minutes=TRIP_DURATION_MINUTES)
        if new_start < ex_end and new_end > ex_start:
            return True
    return False

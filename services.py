import re
from database import (
    create_customer, verify_customer, get_customer_by_email,
    get_driver_by_email, verify_driver, verify_admin,
    create_booking, get_bookings_by_customer, get_booking_by_id,
    update_booking, cancel_booking, assign_driver,
    driver_has_overlap, get_all_bookings, get_bookings_by_driver,
    get_unassigned_bookings, get_all_drivers, get_active_drivers,
    create_driver, update_driver_status, update_driver_approval, delete_driver,
)

# ── Validation helpers ────────────────────────────────────────────────────────

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\d{10}$")
_DATE_RE  = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIME_RE  = re.compile(r"^\d{2}:\d{2}$")


def _require(*fields):
    for label, val in fields:
        if not str(val).strip():
            raise ValueError(f"{label} is required.")


def _valid_email(email):
    if not _EMAIL_RE.match(email):
        raise ValueError("Invalid email address.")


def _valid_phone(phone):
    if not _PHONE_RE.match(str(phone).strip()):
        raise ValueError("Phone number must be exactly 10 digits.")


def _valid_date(date):
    if not _DATE_RE.match(date):
        raise ValueError("Date must be YYYY-MM-DD.")
    import datetime
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        raise ValueError("Invalid date.")


def _valid_time(t):
    if not _TIME_RE.match(t):
        raise ValueError("Time must be HH:MM.")
    h, m = int(t[:2]), int(t[3:])
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError("Invalid time.")


# ── Customer services ─────────────────────────────────────────────────────────

def register_customer(full_name, address, phone, email, password):
    _require(("Full name", full_name), ("Phone", phone), ("Email", email), ("Password", password))
    _valid_phone(phone)
    _valid_email(email)
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    if get_customer_by_email(email):
        raise ValueError("Email already registered.")
    create_customer(full_name, address, phone, email, password)
    return "Registration successful."


def login_customer(email, password):
    _require(("Email", email), ("Password", password))
    user = verify_customer(email, password)
    if not user:
        raise ValueError("Invalid email or password.")
    return user


def register_driver(
    full_name, phone, email, password, vehicle_type, vehicle_number
):
    _require(
        ("Full name", full_name),
        ("Phone", phone),
        ("Email", email),
        ("Vehicle type", vehicle_type),
        ("Vehicle number", vehicle_number),
        ("Password", password),
    )
    _valid_phone(phone)
    _valid_email(email)
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters.")
    if get_driver_by_email(email):
        raise ValueError("Driver email already registered.")
    create_driver(
        full_name, phone, email, password,
        vehicle_type, vehicle_number,
        approval_status="pending", is_active=0,
    )
    return "Registration submitted. Wait for administrator approval before signing in."


def login_driver(email, password):
    _require(("Email", email), ("Password", password))
    user = verify_driver(email, password)
    if not user:
        raise ValueError("Invalid email or password.")
    status = user.get("approval_status", "approved")
    if status == "pending":
        raise ValueError("Your driver account is pending administrator approval.")
    if status == "rejected":
        raise ValueError("Your driver application was rejected by an administrator.")
    if not user.get("is_active"):
        raise ValueError("Your driver account is currently inactive.")
    return user


def login_admin(username, password):
    _require(("Username", username), ("Password", password))
    user = verify_admin(username, password)
    if not user:
        raise ValueError("Invalid credentials.")
    return user


# ── Booking services ──────────────────────────────────────────────────────────

def book_ride(customer_id, pickup, dropoff, date, time_str):
    _require(
        ("Pickup", pickup), ("Drop-off", dropoff),
        ("Date", date), ("Time", time_str),
    )
    _valid_date(date)
    _valid_time(time_str)
    create_booking(customer_id, pickup, dropoff, date, time_str)
    return "Booking created successfully."


def edit_booking(booking_id, customer_id, pickup, dropoff, date, time_str):
    _require(
        ("Pickup", pickup), ("Drop-off", dropoff),
        ("Date", date), ("Time", time_str),
    )
    _valid_date(date)
    _valid_time(time_str)
    b = get_booking_by_id(booking_id)
    if not b:
        raise ValueError("Booking not found.")
    if b["customer_id"] != customer_id:
        raise PermissionError("Access denied.")
    if b["status"] == "cancelled":
        raise ValueError("Cannot edit a cancelled booking.")
    update_booking(booking_id, pickup, dropoff, date, time_str)
    return "Booking updated."


def cancel_ride(booking_id, customer_id):
    b = get_booking_by_id(booking_id)
    if not b:
        raise ValueError("Booking not found.")
    if b["customer_id"] != customer_id:
        raise PermissionError("Access denied.")
    if b["status"] == "cancelled":
        raise ValueError("Already cancelled.")
    cancel_booking(booking_id)
    return "Booking cancelled."


def customer_bookings(customer_id):
    return get_bookings_by_customer(customer_id)


def driver_trips(driver_id):
    return get_bookings_by_driver(driver_id)


def open_ride_requests():
    return get_unassigned_bookings()


def accept_ride(booking_id, driver_id):
    b = get_booking_by_id(booking_id)
    if not b:
        raise ValueError("Booking not found.")
    if b["status"] == "cancelled":
        raise ValueError("Cannot accept a cancelled booking.")
    if b["driver_id"] is not None:
        raise ValueError("This ride has already been assigned to a driver.")
    if driver_has_overlap(driver_id, b["date"], b["time"], exclude_booking_id=booking_id):
        raise ValueError("You already have an overlapping booking at that time.")
    assign_driver(booking_id, driver_id)
    return "Ride accepted."




def all_bookings():
    return get_all_bookings()


def available_drivers():
    return get_active_drivers()


def all_drivers():
    return get_all_drivers()


def assign_driver_to_booking(booking_id, driver_id):
    b = get_booking_by_id(booking_id)
    if not b:
        raise ValueError("Booking not found.")
    if b["status"] == "cancelled":
        raise ValueError("Cannot assign driver to a cancelled booking.")
    if driver_has_overlap(driver_id, b["date"], b["time"], exclude_booking_id=booking_id):
        raise ValueError("Driver has an overlapping booking at that time.")
    assign_driver(booking_id, driver_id)
    return "Driver assigned successfully."


def add_driver(
    full_name, phone, email, password,
    vehicle_type="", vehicle_number="",
):
    _require(("Full name", full_name), ("Phone", phone), ("Email", email), ("Password", password))
    _valid_phone(phone)
    _valid_email(email)
    if get_driver_by_email(email):
        raise ValueError("Driver email already registered.")
    create_driver(
        full_name, phone, email, password,
        vehicle_type.strip() or None,
        vehicle_number.strip() or None,
        approval_status="approved",
        is_active=1,
    )
    return "Driver added."


def approve_driver(driver_id):
    update_driver_approval(driver_id, "approved", True)
    return "Driver approved."


def reject_driver(driver_id):
    update_driver_approval(driver_id, "rejected", False)
    return "Driver application rejected."


def toggle_driver(driver_id, is_active):
    update_driver_status(driver_id, is_active)
    return "Driver status updated."


def remove_driver(driver_id):
    delete_driver(driver_id)
    return "Driver removed."

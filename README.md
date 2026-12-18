# Taxi Booking System

A desktop taxi booking application built with Python, Tkinter, and MySQL.

---

## Features

- **Customer**: Register an account, sign in, create/edit/cancel bookings, and view booking status and assigned driver details.
- **Driver**: Self-register with vehicle details, wait for administrator approval, sign in, view open ride requests and accept rides directly, and view assigned trips, customer details, pickup/drop-off locations, dates, times, and trip status.
- **Administrator**: Sign in to view all bookings, approve or reject driver applications, inspect driver vehicle details, manage drivers, and assign drivers with automatic time-overlap prevention.

---

## Requirements

- **Python 3.8+** (`tkinter` is included with standard CPython on Windows)
- **MySQL Server** (MySQL 8.0+, MariaDB, or XAMPP)
- **`mysql-connector-python`**:
  ```powershell
  pip install mysql-connector-python
  ```

> If `tkinter` is missing on Windows, reinstall Python from python.org with the **tcl/tk and IDLE** option enabled.

---

## MySQL Configuration

On startup, `init_db()` in `database.py` automatically creates the `taxi_booking` database, all tables (`customers`, `drivers`, `admins`, `bookings`), and the default administrator account.

Default connection settings in `database.py`:

| Setting  | Default        | Environment Variable |
|----------|----------------|----------------------|
| Host     | `localhost`    | `MYSQL_HOST`         |
| Port     | `3306`         | `MYSQL_PORT`         |
| User     | `root`         | `MYSQL_USER`         |
| Password | `admin`        | `MYSQL_PASSWORD`     |
| Database | `taxi_booking` | `MYSQL_DATABASE`     |

Update `DB_CONFIG` in `database.py` or set the environment variables above to match your local MySQL server.

---

## Project Structure

```text
taxi_booking_system/
├── main.py       # Entry point (initializes DB and launches GUI)
├── database.py   # MySQL connection, schema setup, and parameterized queries
├── services.py   # Validation and business logic
├── gui.py        # Minimal Tkinter desktop interface
└── README.md     # Project documentation
```

---

## Running the Application

```powershell
python main.py
```

> Tip: Run with `python -B main.py` if you want to avoid generating `__pycache__` folders.

---

## Default Administrator Credentials

| Field    | Value        |
|----------|--------------|
| Username | `admin`      |
| Password | `Admin@1234` |

> Change the seeded password in `database.py` after initial setup.

---

## User Roles

| Role     | Login Field | Access                                         |
|----------|-------------|------------------------------------------------|
| Customer | Email       | Self-registration, manage own bookings         |
| Driver   | Email       | Self-registration (requires admin approval)    |
| Admin    | Username    | Manage drivers, view all bookings, assign rides|

---

## Overlap Window Configuration

Driver assignment prevents overlapping active bookings within a configurable trip duration window (default **60 minutes**) defined in `database.py`:

```python
TRIP_DURATION_MINUTES = 60
```

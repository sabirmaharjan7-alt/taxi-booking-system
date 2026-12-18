

import tkinter as tk
from tkinter import messagebox, ttk
import services
from database import get_booking_by_id



C = {
    "bg":        "#F8FAFC",
    "surface":   "#FFFFFF",
    "subtle":    "#F1F5F9",
    "border":    "#E2E8F0",
    "input_bd":  "#CBD5E1",
    "text":      "#0F172A",
    "muted":     "#64748B",
    "primary":   "#1E293B",
    "primary_h": "#334155",
    "pending":   "#92400E",
    "confirmed": "#166534",
    "cancelled": "#991B1B",
    "completed": "#1E40AF",
}

FONT_TITLE = ("Segoe UI", 15, "bold")
FONT_H2    = ("Segoe UI", 12, "bold")
FONT_BODY  = ("Segoe UI", 10)
FONT_BOLD  = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)




class AppButton(tk.Button):
    def __init__(self, master, text, command=None, variant="primary", **kw):
        is_primary = variant == "primary"
        bg = C["primary"] if is_primary else C["surface"]
        fg = C["surface"] if is_primary else C["text"]
        hover = C["primary_h"] if is_primary else C["subtle"]
        super().__init__(
            master, text=text, command=command,
            font=FONT_BOLD if is_primary else FONT_BODY,
            bg=bg, fg=fg,
            activebackground=hover, activeforeground=fg,
            disabledforeground=C["muted"],
            relief="flat",
            bd=0 if is_primary else 1,
            highlightthickness=0 if is_primary else 1,
            highlightbackground=C["input_bd"],
            cursor="hand2", padx=14, pady=6, **kw,
        )
        self._bg = bg
        self._hover = hover
        self.bind("<Enter>", lambda _: self["state"] != "disabled" and self.config(bg=self._hover))
        self.bind("<Leave>", lambda _: self.config(bg=self._bg))


class FormField(tk.Frame):
    def __init__(self, master, label, show=None, **kw):
        bg = kw.pop("bg", master.cget("bg"))
        super().__init__(master, bg=bg, **kw)
        self.label_widget = tk.Label(self, text=label, font=FONT_SMALL, bg=bg, fg=C["text"])
        self.label_widget.pack(anchor="w", pady=(0, 3))
        self.var = tk.StringVar()
        self.entry = tk.Entry(
            self, textvariable=self.var, font=FONT_BODY,
            bg=C["surface"], fg=C["text"], insertbackground=C["text"],
            relief="flat", show=show or "",
            highlightthickness=1, highlightbackground=C["input_bd"],
            highlightcolor=C["primary"],
        )
        self.entry.pack(fill="x", ipady=6)

    def get(self):
        return self.var.get().strip()

    def set(self, val):
        self.var.set(val)

    def set_label(self, text):
        self.label_widget.config(text=text)


def top_bar(parent, title, subtitle=None, on_back=None, on_logout=None):
    bar = tk.Frame(parent, bg=C["surface"], pady=10, padx=16)
    bar.pack(fill="x")
    tk.Frame(parent, height=1, bg=C["border"]).pack(fill="x")

    if on_back:
        AppButton(bar, "Back", on_back, variant="secondary").pack(side="left", padx=(0, 12))

    left = tk.Frame(bar, bg=C["surface"])
    left.pack(side="left")
    tk.Label(left, text=title, font=FONT_H2, bg=C["surface"], fg=C["text"]).pack(anchor="w")
    if subtitle:
        tk.Label(left, text=subtitle, font=FONT_SMALL, bg=C["surface"], fg=C["muted"]).pack(anchor="w")

    if on_logout:
        AppButton(bar, "Sign Out", on_logout, variant="secondary").pack(side="right")


def make_table(parent, columns, on_select=None, on_double_click=None):
    """Create a clean bordered Treeview table with vertical scrollbar."""
    wrap = tk.Frame(parent, bg=C["surface"], highlightthickness=1, highlightbackground=C["border"])
    wrap.pack(fill="both", expand=True)

    col_ids = [c[0] for c in columns]
    tree = ttk.Treeview(wrap, columns=col_ids, show="headings", selectmode="browse")

    for cid, heading, width, anchor in columns:
        tree.heading(cid, text=heading, anchor=anchor)
        tree.column(cid, width=width, minwidth=min(width, 60), anchor=anchor, stretch=(width >= 120))

    tree.tag_configure("pending",   foreground=C["pending"])
    tree.tag_configure("confirmed", foreground=C["confirmed"])
    tree.tag_configure("cancelled", foreground=C["cancelled"])
    tree.tag_configure("completed", foreground=C["completed"])

    sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    tree.pack(side="left", fill="both", expand=True)

    if on_select:
        tree.bind("<<TreeviewSelect>>", lambda _: on_select())
    if on_double_click:
        tree.bind("<Double-1>", lambda _: on_double_click())
    return tree


def selected_id(tree):
    sel = tree.selection()
    if not sel:
        return None
    return int(sel[0])




class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Taxi Booking System")
        self.geometry("920x620")
        self.minsize(760, 520)
        self.configure(bg=C["bg"])
        self._configure_styles()
        self._user = None
        self._role = None
        self._frame = None
        self._show(WelcomeScreen)

    def _configure_styles(self):
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            "Treeview",
            background=C["surface"], fieldbackground=C["surface"],
            foreground=C["text"], rowheight=30, font=FONT_BODY, borderwidth=0,
        )
        style.configure(
            "Treeview.Heading",
            background=C["subtle"], foreground=C["muted"],
            font=FONT_SMALL, relief="flat", padding=(8, 6),
        )
        style.map(
            "Treeview",
            background=[("selected", "#E2E8F0")],
            foreground=[("selected", C["text"])],
        )
        style.map("Treeview.Heading", background=[("active", C["border"])])

    def _show(self, ScreenClass, **kw):
        if self._frame:
            self._frame.destroy()
        self._frame = ScreenClass(self, **kw)
        self._frame.pack(fill="both", expand=True)

    def set_user(self, user, role):
        self._user = user
        self._role = role

    def go_welcome(self):
        self._user = self._role = None
        self._show(WelcomeScreen)

    def go_sign_in_choice(self):
        self._show(SignInChoiceScreen)

    def go_register_choice(self):
        self._show(RegisterChoiceScreen)

    def go_login(self, role="customer"):
        self._show(LoginScreen, initial_role=role)

    def go_register(self):
        self._show(RegisterScreen)

    def go_driver_register(self):
        self._show(DriverRegisterScreen)

    def go_customer_dash(self):
        self._show(CustomerDashboard)

    def go_driver_dash(self):
        self._show(DriverDashboard)

    def go_admin_dash(self):
        self._show(AdminDashboard)

    def go_book(self, booking_id=None):
        self._show(BookingScreen, booking_id=booking_id)

    def go_booking_detail(self, booking_id):
        self._show(BookingDetailScreen, booking_id=booking_id)

    def go_admin_drivers(self):
        self._show(AdminDriverScreen)

    def go_assign(self, booking_id):
        self._show(AssignDriverScreen, booking_id=booking_id)




class WelcomeScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master

        card = tk.Frame(
            self, bg=C["surface"], padx=36, pady=32,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=380)

        tk.Label(card, text="Taxi Booking System", font=FONT_TITLE,
                 bg=C["surface"], fg=C["text"]).pack(anchor="w")
        tk.Label(
            card, text="Sign in or create an account to continue.",
            font=FONT_BODY, bg=C["surface"], fg=C["muted"], wraplength=300, justify="left",
        ).pack(anchor="w", pady=(6, 22))

        AppButton(card, "Sign In", self.app.go_sign_in_choice).pack(fill="x", pady=(0, 8))
        AppButton(card, "Create an Account", self.app.go_register_choice,
                  variant="secondary").pack(fill="x")


class SignInChoiceScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Sign In", "Select your account type", on_back=self.app.go_welcome)

        card = tk.Frame(
            self, bg=C["surface"], padx=36, pady=32,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.52, anchor="center", width=380)

        tk.Label(card, text="Sign In As", font=FONT_H2,
                 bg=C["surface"], fg=C["text"]).pack(anchor="w", pady=(0, 16))

        AppButton(card, "Customer", lambda: self.app.go_login("customer")).pack(fill="x", pady=(0, 8))
        AppButton(card, "Driver", lambda: self.app.go_login("driver"),
                  variant="secondary").pack(fill="x", pady=(0, 8))
        AppButton(card, "Admin", lambda: self.app.go_login("admin"),
                  variant="secondary").pack(fill="x")


class RegisterChoiceScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Create an Account", "Select your account type", on_back=self.app.go_welcome)

        card = tk.Frame(
            self, bg=C["surface"], padx=36, pady=32,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.52, anchor="center", width=380)

        tk.Label(card, text="Create Account As", font=FONT_H2,
                 bg=C["surface"], fg=C["text"]).pack(anchor="w", pady=(0, 16))

        AppButton(card, "Customer", self.app.go_register).pack(fill="x", pady=(0, 8))
        AppButton(card, "Driver", self.app.go_driver_register,
                  variant="secondary").pack(fill="x")


class LoginScreen(tk.Frame):
    def __init__(self, master, initial_role="customer"):
        super().__init__(master, bg=C["bg"])
        self.app = master
        self.role = initial_role
        titles = {
            "customer": "Customer Sign In",
            "driver":   "Driver Sign In",
            "admin":    "Admin Sign In",
        }
        top_bar(self, titles[initial_role], on_back=self.app.go_sign_in_choice)

        card = tk.Frame(
            self, bg=C["surface"], padx=32, pady=28,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.52, anchor="center", width=400)

        tk.Label(card, text=titles[initial_role], font=FONT_H2,
                 bg=C["surface"], fg=C["text"]).pack(anchor="w", pady=(0, 14))

        ident_label = "Admin Username" if initial_role == "admin" else "Email"
        self.email_f = FormField(card, ident_label, bg=C["surface"])
        self.email_f.pack(fill="x", pady=(0, 12))
        self.pw_f = FormField(card, "Password", show="•", bg=C["surface"])
        self.pw_f.pack(fill="x", pady=(0, 18))

        self.email_f.entry.bind("<Return>", lambda _: self._login())
        self.pw_f.entry.bind("<Return>", lambda _: self._login())
        self.email_f.entry.focus_set()

        AppButton(card, f"Sign In as {initial_role.capitalize()}", self._login).pack(fill="x", pady=(0, 8))

        if initial_role == "customer":
            AppButton(card, "Create Customer Account", self.app.go_register,
                      variant="secondary").pack(fill="x")
        elif initial_role == "driver":
            AppButton(card, "Register as Driver", self.app.go_driver_register,
                      variant="secondary").pack(fill="x", pady=(0, 6))
            tk.Label(
                card, text="New driver applications require administrator approval.",
                font=FONT_SMALL, bg=C["surface"], fg=C["muted"], wraplength=330, justify="left",
            ).pack(anchor="w")
        else:
            tk.Label(
                card, text="Sign in using your administrator username.",
                font=FONT_SMALL, bg=C["surface"], fg=C["muted"], wraplength=330, justify="left",
            ).pack(anchor="w", pady=(4, 0))

    def _login(self):
        role = self.role
        ident = self.email_f.get()
        pw = self.pw_f.get()
        try:
            if role == "customer":
                self.app.set_user(services.login_customer(ident, pw), "customer")
                self.app.go_customer_dash()
            elif role == "driver":
                self.app.set_user(services.login_driver(ident, pw), "driver")
                self.app.go_driver_dash()
            else:
                self.app.set_user(services.login_admin(ident, pw), "admin")
                self.app.go_admin_dash()
        except ValueError as e:
            messagebox.showerror("Sign In Failed", str(e))


class RegisterScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Create Account", "Customer registration", on_back=self.app.go_register_choice)

        card = tk.Frame(
            self, bg=C["surface"], padx=32, pady=24,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.53, anchor="center", width=420)

        self.fields = {}
        for label in ("Full Name", "Address", "Phone (10 digits)", "Email"):
            w = FormField(card, label, bg=C["surface"])
            w.pack(fill="x", pady=(0, 10))
            w.entry.bind("<Return>", lambda _: self._register())
            self.fields[label] = w

        self.pw = FormField(card, "Password (min. 6 characters)", show="•", bg=C["surface"])
        self.pw.pack(fill="x", pady=(0, 16))
        self.pw.entry.bind("<Return>", lambda _: self._register())
        self.fields["Full Name"].entry.focus_set()

        AppButton(card, "Create Account", self._register).pack(fill="x", pady=(0, 8))
        AppButton(card, "Already have an account? Sign In",
                  lambda: self.app.go_login("customer"), variant="secondary").pack(fill="x")

    def _register(self):
        try:
            msg = services.register_customer(
                self.fields["Full Name"].get(),
                self.fields["Address"].get(),
                self.fields["Phone (10 digits)"].get(),
                self.fields["Email"].get(),
                self.pw.get(),
            )
            messagebox.showinfo("Account Created", msg)
            self.app.go_login()
        except ValueError as e:
            messagebox.showerror("Registration Failed", str(e))


class DriverRegisterScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Driver Registration",
                "Accounts require administrator approval before sign in",
                on_back=self.app.go_register_choice)

        card = tk.Frame(
            self, bg=C["surface"], padx=28, pady=24,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.52, anchor="center", width=560)

        grid = tk.Frame(card, bg=C["surface"])
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        self.d_name  = FormField(grid, "Full Name", bg=C["surface"])
        self.d_phone = FormField(grid, "Phone Number (10 digits)", bg=C["surface"])
        self.d_email = FormField(grid, "Email", bg=C["surface"])
        self.d_pw    = FormField(grid, "Password (min. 6 characters)", show="•", bg=C["surface"])
        self.d_vtype = FormField(grid, "Vehicle Type (e.g. Sedan, SUV, Bike)", bg=C["surface"])
        self.d_vnum  = FormField(grid, "Vehicle Number (e.g. BA 2 JA 1234)", bg=C["surface"])

        self.d_name.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 10))
        self.d_phone.grid(row=0, column=1, sticky="ew", pady=(0, 10))
        self.d_email.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(0, 10))
        self.d_pw.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        self.d_vtype.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=(0, 16))
        self.d_vnum.grid(row=2, column=1, sticky="ew", pady=(0, 16))

        for w in (self.d_name, self.d_phone, self.d_email, self.d_pw,
                  self.d_vtype, self.d_vnum):
            w.entry.bind("<Return>", lambda _: self._submit())
        self.d_name.entry.focus_set()

        AppButton(card, "Submit Driver Application", self._submit).pack(fill="x", pady=(0, 8))
        AppButton(card, "Already approved? Driver Sign In",
                  lambda: self.app.go_login("driver"), variant="secondary").pack(fill="x")

    def _submit(self):
        try:
            msg = services.register_driver(
                self.d_name.get(),
                self.d_phone.get(),
                self.d_email.get(),
                self.d_pw.get(),
                self.d_vtype.get(),
                self.d_vnum.get(),
            )
            messagebox.showinfo("Application Submitted", msg)
            self.app.go_login("driver")
        except Exception as e:
            messagebox.showerror("Registration Failed", str(e))


class CustomerDashboard(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        u = master._user
        top_bar(self, "My Bookings", f"Signed in as {u['full_name']}",
                on_logout=self.app.go_welcome)

        body = tk.Frame(self, bg=C["bg"], padx=20, pady=16)
        body.pack(fill="both", expand=True)

        toolbar = tk.Frame(body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 10))
        AppButton(toolbar, "+ New Booking", lambda: self.app.go_book()).pack(side="left")

        self.btn_cancel = AppButton(toolbar, "Cancel Booking", self._cancel, variant="secondary")
        self.btn_cancel.pack(side="right", padx=(6, 0))
        self.btn_edit = AppButton(toolbar, "Edit", self._edit, variant="secondary")
        self.btn_edit.pack(side="right", padx=(6, 0))
        self.btn_detail = AppButton(toolbar, "Details", self._detail, variant="secondary")
        self.btn_detail.pack(side="right")

        self._rows = {}
        self.tree = make_table(
            body,
            [
                ("id",      "ID",       60,  "center"),
                ("date",    "Date",     100, "w"),
                ("time",    "Time",     70,  "w"),
                ("pickup",  "Pickup",   180, "w"),
                ("dropoff", "Drop-off", 180, "w"),
                ("driver",  "Driver",   140, "w"),
                ("status",  "Status",   95,  "w"),
            ],
            on_select=self._sync_buttons,
            on_double_click=self._detail,
        )
        self._load()

    def _load(self):
        self.tree.delete(*self.tree.get_children())
        bookings = services.customer_bookings(self.app._user["id"])
        self._rows = {b["id"]: b for b in bookings}
        for b in bookings:
            self.tree.insert(
                "", "end", iid=str(b["id"]),
                values=(
                    f"#{b['id']:04d}", b["date"], b["time"],
                    b["pickup"], b["dropoff"],
                    b.get("driver_name") or "Unassigned",
                    b["status"].capitalize(),
                ),
                tags=(b["status"],),
            )
        self._sync_buttons()

    def _sync_buttons(self):
        bid = selected_id(self.tree)
        active = bool(bid and self._rows[bid]["status"] not in ("cancelled", "completed"))
        self.btn_detail.config(state="normal" if bid else "disabled")
        self.btn_edit.config(state="normal" if active else "disabled")
        self.btn_cancel.config(state="normal" if active else "disabled")

    def _detail(self):
        bid = selected_id(self.tree)
        if bid:
            self.app.go_booking_detail(bid)

    def _edit(self):
        bid = selected_id(self.tree)
        if bid:
            self.app.go_book(bid)

    def _cancel(self):
        bid = selected_id(self.tree)
        if not bid:
            return
        if messagebox.askyesno("Cancel Booking", f"Cancel booking #{bid:04d}?"):
            try:
                msg = services.cancel_ride(bid, self.app._user["id"])
                messagebox.showinfo("Cancelled", msg)
                self._load()
            except (ValueError, PermissionError) as e:
                messagebox.showerror("Error", str(e))


class BookingScreen(tk.Frame):
    def __init__(self, master, booking_id=None):
        super().__init__(master, bg=C["bg"])
        self.app = master
        self.bid = booking_id
        top_bar(self, "Edit Booking" if booking_id else "New Booking",
                on_back=self.app.go_customer_dash, on_logout=self.app.go_welcome)

        card = tk.Frame(
            self, bg=C["surface"], padx=32, pady=24,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.place(relx=0.5, rely=0.52, anchor="center", width=420)

        self.pickup  = FormField(card, "Pickup Location", bg=C["surface"])
        self.dropoff = FormField(card, "Drop-off Location", bg=C["surface"])
        self.date    = FormField(card, "Date (YYYY-MM-DD)", bg=C["surface"])
        self.time    = FormField(card, "Time (HH:MM)", bg=C["surface"])

        for w in (self.pickup, self.dropoff, self.date, self.time):
            w.pack(fill="x", pady=(0, 12))
            w.entry.bind("<Return>", lambda _: self._submit())

        if booking_id:
            b = get_booking_by_id(booking_id)
            if b:
                self.pickup.set(b["pickup"])
                self.dropoff.set(b["dropoff"])
                self.date.set(b["date"])
                self.time.set(b["time"])

        self.pickup.entry.focus_set()
        AppButton(card, "Save Changes" if booking_id else "Confirm Booking",
                  self._submit).pack(fill="x", pady=(6, 0))

    def _submit(self):
        args = (self.pickup.get(), self.dropoff.get(), self.date.get(), self.time.get())
        try:
            if self.bid:
                msg = services.edit_booking(self.bid, self.app._user["id"], *args)
            else:
                msg = services.book_ride(self.app._user["id"], *args)
            messagebox.showinfo("Success", msg)
            self.app.go_customer_dash()
        except (ValueError, PermissionError) as e:
            messagebox.showerror("Error", str(e))


class BookingDetailScreen(tk.Frame):
    def __init__(self, master, booking_id):
        super().__init__(master, bg=C["bg"])
        self.app = master
        role = self.app._role
        back = {
            "customer": self.app.go_customer_dash,
            "driver":   self.app.go_driver_dash,
        }.get(role, self.app.go_admin_dash)

        top_bar(self, f"Booking #{booking_id:04d}", on_back=back, on_logout=self.app.go_welcome)

        b = get_booking_by_id(booking_id)
        if not b:
            tk.Label(self, text="Booking not found.", font=FONT_BODY,
                     bg=C["bg"], fg=C["muted"]).pack(pady=40)
            return

        card = tk.Frame(
            self, bg=C["surface"], padx=28, pady=24,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.pack(padx=24, pady=24, fill="x")

        vehicle_parts = [p for p in (b.get("driver_vehicle_type"), b.get("driver_vehicle_number")) if p]
        vehicle_str = " — ".join(vehicle_parts) if vehicle_parts else "—"
        fields = [
            ("Booking ID",   f"#{b['id']:04d}"),
            ("Status",       b["status"].capitalize()),
            ("Customer",     b.get("customer_name") or "—"),
            ("Phone",        b.get("customer_phone") or "—"),
            ("Pickup",       b["pickup"]),
            ("Drop-off",     b["dropoff"]),
            ("Date",         b["date"]),
            ("Time",         b["time"]),
            ("Driver",       b.get("driver_name") or "Unassigned"),
            ("Driver Phone", b.get("driver_phone") or "—"),
            ("Vehicle",      vehicle_str),
            ("Created",      b.get("created_at") or "—"),
        ]
        for idx, (label, val) in enumerate(fields):
            tk.Label(card, text=label, font=FONT_SMALL, bg=C["surface"],
                     fg=C["muted"], width=16, anchor="w").grid(row=idx, column=0, sticky="w", pady=5)
            fg = C.get(b["status"], C["text"]) if label == "Status" else C["text"]
            font = FONT_BOLD if label == "Status" else FONT_BODY
            tk.Label(card, text=str(val), font=font, bg=C["surface"],
                     fg=fg, anchor="w").grid(row=idx, column=1, sticky="w", pady=5)

        if role == "admin" and b["status"] != "cancelled":
            AppButton(
                card, "Assign Driver",
                lambda: self.app.go_assign(b["id"]),
            ).grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(16, 0))
        elif role == "driver" and b["status"] == "pending" and not b.get("driver_id"):
            AppButton(
                card, "Accept Ride",
                lambda bid=b["id"]: self._accept(bid),
            ).grid(row=len(fields), column=0, columnspan=2, sticky="w", pady=(16, 0))

    def _accept(self, booking_id):
        try:
            msg = services.accept_ride(booking_id, self.app._user["id"])
            messagebox.showinfo("Success", msg)
            self.app.go_driver_dash()
        except Exception as e:
            messagebox.showerror("Cannot Accept Ride", str(e))


class DriverDashboard(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        self.user = master._user
        top_bar(self, "Driver Dashboard", f"Driver: {self.user['full_name']}",
                on_logout=self.app.go_welcome)

        body = tk.Frame(self, bg=C["bg"], padx=20, pady=14)
        body.pack(fill="both", expand=True)

        # Open / unassigned ride requests
        open_bar = tk.Frame(body, bg=C["bg"])
        open_bar.pack(fill="x", pady=(0, 6))
        tk.Label(open_bar, text="Available Ride Requests", font=FONT_BOLD,
                 bg=C["bg"], fg=C["text"]).pack(side="left")

        self.btn_accept = AppButton(open_bar, "Accept Ride", self._accept_open, state="disabled")
        self.btn_accept.pack(side="right", padx=(6, 0))
        self.btn_open_detail = AppButton(open_bar, "View Details", lambda: self._detail(self.open_tree),
                                         variant="secondary", state="disabled")
        self.btn_open_detail.pack(side="right", padx=(6, 0))
        AppButton(open_bar, "Refresh", self._load, variant="secondary").pack(side="right")

        cols = [
            ("id",       "ID",       60,  "center"),
            ("date",     "Date",     95,  "w"),
            ("time",     "Time",     65,  "w"),
            ("customer", "Customer", 140, "w"),
            ("phone",    "Phone",    110, "w"),
            ("pickup",   "Pickup",   165, "w"),
            ("dropoff",  "Drop-off", 165, "w"),
            ("status",   "Status",   90,  "w"),
        ]
        self.open_tree = make_table(
            body, cols,
            on_select=self._sync_open,
            on_double_click=lambda: self._detail(self.open_tree),
        )

        # Driver's own accepted/assigned trips
        my_bar = tk.Frame(body, bg=C["bg"])
        my_bar.pack(fill="x", pady=(12, 6))
        tk.Label(my_bar, text="My Assigned Trips", font=FONT_BOLD,
                 bg=C["bg"], fg=C["text"]).pack(side="left")
        self.btn_my_detail = AppButton(my_bar, "View Details", lambda: self._detail(self.my_tree),
                                       variant="secondary", state="disabled")
        self.btn_my_detail.pack(side="right")

        self.my_tree = make_table(
            body, cols,
            on_select=self._sync_my,
            on_double_click=lambda: self._detail(self.my_tree),
        )
        self._load()

    def _fill_tree(self, tree, rows):
        tree.delete(*tree.get_children())
        for t in rows:
            tree.insert(
                "", "end", iid=str(t["id"]),
                values=(
                    f"#{t['id']:04d}", t["date"], t["time"],
                    t["customer_name"], t.get("customer_phone") or "—",
                    t["pickup"], t["dropoff"], t["status"].capitalize(),
                ),
                tags=(t["status"],),
            )

    def _load(self):
        self._fill_tree(self.open_tree, services.open_ride_requests())
        self._fill_tree(self.my_tree, services.driver_trips(self.user["id"]))
        self._sync_open()
        self._sync_my()

    def _sync_open(self):
        state = "normal" if selected_id(self.open_tree) else "disabled"
        self.btn_accept.config(state=state)
        self.btn_open_detail.config(state=state)

    def _sync_my(self):
        self.btn_my_detail.config(
            state="normal" if selected_id(self.my_tree) else "disabled"
        )

    def _accept_open(self):
        bid = selected_id(self.open_tree)
        if not bid:
            return
        try:
            msg = services.accept_ride(bid, self.user["id"])
            messagebox.showinfo("Success", msg)
            self._load()
        except Exception as e:
            messagebox.showerror("Cannot Accept Ride", str(e))
            self._load()

    def _detail(self, tree):
        bid = selected_id(tree)
        if bid:
            self.app.go_booking_detail(bid)


class AdminDashboard(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Admin — Bookings", on_logout=self.app.go_welcome)

        bookings = services.all_bookings()
        drivers = services.available_drivers()
        driver_requests = sum(
            1 for d in services.all_drivers()
            if d.get("approval_status") == "pending"
        )
        pending = [b for b in bookings if b["status"] == "pending"]
        unassigned = [b for b in pending if not b["driver_id"]]

        body = tk.Frame(self, bg=C["bg"], padx=20, pady=14)
        body.pack(fill="both", expand=True)

        summary = (
            f"Total Bookings: {len(bookings)}    ·    "
            f"Pending: {len(pending)}    ·    "
            f"Unassigned: {len(unassigned)}    ·    "
            f"Active Drivers: {len(drivers)}    ·    "
            f"Driver Requests: {driver_requests}"
        )
        tk.Label(body, text=summary, font=FONT_SMALL, bg=C["bg"],
                 fg=C["muted"]).pack(anchor="w", pady=(0, 10))

        toolbar = tk.Frame(body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 10))
        AppButton(toolbar, "Manage Drivers", self.app.go_admin_drivers,
                  variant="secondary").pack(side="left")

        self.btn_assign = AppButton(toolbar, "Assign Driver", self._assign, state="disabled")
        self.btn_assign.pack(side="right", padx=(6, 0))
        self.btn_detail = AppButton(toolbar, "Details", self._detail,
                                    variant="secondary", state="disabled")
        self.btn_detail.pack(side="right")

        self._rows = {b["id"]: b for b in bookings}
        self.tree = make_table(
            body,
            [
                ("id",       "ID",       60,  "center"),
                ("date",     "Date",     95,  "w"),
                ("time",     "Time",     65,  "w"),
                ("customer", "Customer", 130, "w"),
                ("pickup",   "Pickup",   160, "w"),
                ("dropoff",  "Drop-off", 160, "w"),
                ("driver",   "Driver",   130, "w"),
                ("status",   "Status",   90,  "w"),
            ],
            on_select=self._sync_buttons,
            on_double_click=self._detail,
        )
        for b in bookings:
            self.tree.insert(
                "", "end", iid=str(b["id"]),
                values=(
                    f"#{b['id']:04d}", b["date"], b["time"],
                    b.get("customer_name") or "—", b["pickup"], b["dropoff"],
                    b.get("driver_name") or "Unassigned", b["status"].capitalize(),
                ),
                tags=(b["status"],),
            )

    def _sync_buttons(self):
        bid = selected_id(self.tree)
        self.btn_detail.config(state="normal" if bid else "disabled")
        can_assign = bool(bid and self._rows[bid]["status"] != "cancelled")
        self.btn_assign.config(state="normal" if can_assign else "disabled")

    def _detail(self):
        bid = selected_id(self.tree)
        if bid:
            self.app.go_booking_detail(bid)

    def _assign(self):
        bid = selected_id(self.tree)
        if bid:
            self.app.go_assign(bid)


class AdminDriverScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=C["bg"])
        self.app = master
        top_bar(self, "Manage Drivers", on_back=self.app.go_admin_dash,
                on_logout=self.app.go_welcome)

        body = tk.Frame(self, bg=C["bg"], padx=20, pady=14)
        body.pack(fill="both", expand=True)

        form = tk.Frame(
            body, bg=C["surface"], padx=16, pady=14,
            highlightthickness=1, highlightbackground=C["border"],
        )
        form.pack(fill="x", pady=(0, 14))

        tk.Label(form, text="Add Driver", font=FONT_BOLD,
                 bg=C["surface"], fg=C["text"]).pack(anchor="w", pady=(0, 8))

        grid = tk.Frame(form, bg=C["surface"])
        grid.pack(fill="x")
        for col in range(3):
            grid.columnconfigure(col, weight=1)

        self.d_name  = FormField(grid, "Full Name", bg=C["surface"])
        self.d_phone = FormField(grid, "Phone (10 digits)", bg=C["surface"])
        self.d_email = FormField(grid, "Email", bg=C["surface"])
        self.d_pw    = FormField(grid, "Password", show="•", bg=C["surface"])
        self.d_vtype = FormField(grid, "Vehicle Type", bg=C["surface"])
        self.d_vnum  = FormField(grid, "Vehicle Number", bg=C["surface"])

        for w in (self.d_name, self.d_phone, self.d_email, self.d_pw,
                  self.d_vtype, self.d_vnum):
            w.entry.config(width=12)
            w.entry.bind("<Return>", lambda _: self._add_driver())

        self.d_name.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=(0, 8))
        self.d_phone.grid(row=0, column=1, sticky="ew", padx=(0, 8), pady=(0, 8))
        self.d_email.grid(row=0, column=2, sticky="ew", pady=(0, 8))
        self.d_pw.grid(row=1, column=0, sticky="ew", padx=(0, 8))
        self.d_vtype.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        self.d_vnum.grid(row=1, column=2, sticky="ew")
        AppButton(form, "Add Driver", self._add_driver).pack(anchor="w", pady=(10, 0))

        toolbar = tk.Frame(body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 8))
        tk.Label(toolbar, text="Drivers & Applications", font=FONT_BOLD,
                 bg=C["bg"], fg=C["text"]).pack(side="left")

        self.btn_remove = AppButton(toolbar, "Remove", self._remove,
                                    variant="secondary", state="disabled")
        self.btn_remove.pack(side="right", padx=(6, 0))
        self.btn_toggle = AppButton(toolbar, "Toggle Active", self._toggle,
                                    variant="secondary", state="disabled")
        self.btn_toggle.pack(side="right", padx=(6, 0))
        self.btn_reject = AppButton(toolbar, "Reject", self._reject,
                                    variant="secondary", state="disabled")
        self.btn_reject.pack(side="right", padx=(6, 0))
        self.btn_approve = AppButton(toolbar, "Approve", self._approve, state="disabled")
        self.btn_approve.pack(side="right", padx=(6, 0))
        self.btn_details = AppButton(toolbar, "View Details", self._view_details,
                                     variant="secondary", state="disabled")
        self.btn_details.pack(side="right")

        self._rows = {}
        self.tree = make_table(
            body,
            [
                ("id",       "ID",          55,  "center"),
                ("name",     "Name",        165, "w"),
                ("phone",    "Phone",       115, "w"),
                ("vehicle",  "Vehicle",     120, "w"),
                ("vnum",     "Vehicle No.", 125, "w"),
                ("approval", "Approval",    90,  "w"),
                ("status",   "Status",      85,  "w"),
            ],
            on_select=self._sync_buttons,
            on_double_click=self._view_details,
        )
        self._load_drivers()

    def _load_drivers(self):
        self.tree.delete(*self.tree.get_children())
        drivers = services.all_drivers()
        self._rows = {d["id"]: d for d in drivers}
        tag_map = {"approved": "confirmed", "pending": "pending", "rejected": "cancelled"}
        for d in drivers:
            active = bool(d["is_active"])
            approval = d.get("approval_status") or "approved"
            self.tree.insert(
                "", "end", iid=str(d["id"]),
                values=(
                    f"#{d['id']:03d}",
                    d["full_name"],
                    d.get("phone") or "—",
                    d.get("vehicle_type") or "—",
                    d.get("vehicle_number") or "—",
                    approval.capitalize(),
                    "Active" if active else "Inactive",
                ),
                tags=(tag_map.get(approval, "confirmed"),),
            )
        self._sync_buttons()

    def _sync_buttons(self):
        did = selected_id(self.tree)
        d = self._rows.get(did) if did else None
        approval = d.get("approval_status", "approved") if d else None

        self.btn_details.config(state="normal" if d else "disabled")
        self.btn_remove.config(state="normal" if d else "disabled")
        self.btn_approve.config(state="normal" if d and approval != "approved" else "disabled")
        self.btn_reject.config(state="normal" if d and approval == "pending" else "disabled")
        self.btn_toggle.config(state="normal" if d and approval == "approved" else "disabled")
        if d and approval == "approved":
            self.btn_toggle.config(text="Deactivate" if d["is_active"] else "Activate")
        else:
            self.btn_toggle.config(text="Toggle Active")

    def _add_driver(self):
        try:
            msg = services.add_driver(
                self.d_name.get(),
                self.d_phone.get(),
                self.d_email.get(),
                self.d_pw.get(),
                self.d_vtype.get(),
                self.d_vnum.get(),
            )
            messagebox.showinfo("Success", msg)
            for w in (self.d_name, self.d_phone, self.d_email, self.d_pw,
                      self.d_vtype, self.d_vnum):
                w.set("")
            self._load_drivers()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _approve(self, did=None):
        did = did or selected_id(self.tree)
        if did:
            messagebox.showinfo("Approved", services.approve_driver(did))
            self._load_drivers()

    def _reject(self, did=None):
        did = did or selected_id(self.tree)
        if did and messagebox.askyesno("Reject Driver", "Reject this driver application?"):
            messagebox.showinfo("Rejected", services.reject_driver(did))
            self._load_drivers()

    def _view_details(self):
        did = selected_id(self.tree)
        if not did:
            return
        d = self._rows[did]
        win = tk.Toplevel(self)
        win.title(f"Driver #{d['id']:03d} — Details")
        win.configure(bg=C["bg"])
        win.geometry("420x330")
        win.resizable(False, False)
        win.transient(self.winfo_toplevel())
        win.grab_set()

        card = tk.Frame(
            win, bg=C["surface"], padx=22, pady=18,
            highlightthickness=1, highlightbackground=C["border"],
        )
        card.pack(fill="both", expand=True, padx=16, pady=16)

        tk.Label(card, text=d["full_name"], font=FONT_H2,
                 bg=C["surface"], fg=C["text"]).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))

        approval = (d.get("approval_status") or "approved").capitalize()
        fields = [
            ("Driver ID",      f"#{d['id']:03d}"),
            ("Phone",          d.get("phone") or "—"),
            ("Email",          d["email"]),
            ("Vehicle Type",   d.get("vehicle_type") or "—"),
            ("Vehicle Number", d.get("vehicle_number") or "—"),
            ("Approval",       approval),
            ("Account Status", "Active" if d["is_active"] else "Inactive"),
        ]
        for idx, (label, val) in enumerate(fields, start=1):
            tk.Label(card, text=label, font=FONT_SMALL, bg=C["surface"],
                     fg=C["muted"], width=15, anchor="w").grid(row=idx, column=0, sticky="w", pady=3)
            tk.Label(card, text=str(val), font=FONT_BODY, bg=C["surface"],
                     fg=C["text"], anchor="w").grid(row=idx, column=1, sticky="w", pady=3)

        btns = tk.Frame(card, bg=C["surface"])
        btns.grid(row=len(fields) + 1, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        if (d.get("approval_status") or "approved") != "approved":
            AppButton(btns, "Approve", lambda: (win.destroy(), self._approve(did))).pack(side="left", padx=(0, 6))
        if (d.get("approval_status") or "approved") == "pending":
            AppButton(btns, "Reject", lambda: (win.destroy(), self._reject(did)),
                      variant="secondary").pack(side="left", padx=(0, 6))
        AppButton(btns, "Close", win.destroy, variant="secondary").pack(side="right")

    def _toggle(self):
        did = selected_id(self.tree)
        if did:
            services.toggle_driver(did, not self._rows[did]["is_active"])
            self._load_drivers()

    def _remove(self):
        did = selected_id(self.tree)
        if did and messagebox.askyesno("Remove Driver", "Remove this driver permanently?"):
            services.remove_driver(did)
            self._load_drivers()


class AssignDriverScreen(tk.Frame):
    def __init__(self, master, booking_id):
        super().__init__(master, bg=C["bg"])
        self.app = master
        self.bid = booking_id
        top_bar(self, f"Assign Driver — #{booking_id:04d}",
                on_back=self.app.go_admin_dash, on_logout=self.app.go_welcome)

        body = tk.Frame(self, bg=C["bg"], padx=20, pady=14)
        body.pack(fill="both", expand=True)

        b = get_booking_by_id(booking_id)
        if b:
            info = tk.Frame(
                body, bg=C["surface"], padx=16, pady=12,
                highlightthickness=1, highlightbackground=C["border"],
            )
            info.pack(fill="x", pady=(0, 12))
            tk.Label(info, text=f"{b['pickup']}  ->  {b['dropoff']}",
                     font=FONT_BOLD, bg=C["surface"], fg=C["text"]).pack(anchor="w")
            tk.Label(info, text=f"{b['date']} at {b['time']}  ·  Customer: {b.get('customer_name', '—')}",
                     font=FONT_SMALL, bg=C["surface"], fg=C["muted"]).pack(anchor="w", pady=(2, 0))

        toolbar = tk.Frame(body, bg=C["bg"])
        toolbar.pack(fill="x", pady=(0, 8))
        tk.Label(toolbar, text="Available Drivers", font=FONT_BOLD,
                 bg=C["bg"], fg=C["text"]).pack(side="left")
        self.btn_assign = AppButton(toolbar, "Assign Selected Driver", self._assign,
                                    state="disabled")
        self.btn_assign.pack(side="right")

        self.tree = make_table(
            body,
            [
                ("id",      "ID",          60,  "center"),
                ("name",    "Name",        170, "w"),
                ("phone",   "Phone",       115, "w"),
                ("vehicle", "Vehicle",     120, "w"),
                ("vnum",    "Vehicle No.", 120, "w"),
                ("email",   "Email",       200, "w"),
            ],
            on_select=lambda: self.btn_assign.config(
                state="normal" if selected_id(self.tree) else "disabled"
            ),
            on_double_click=self._assign,
        )
        for d in services.available_drivers():
            self.tree.insert(
                "", "end", iid=str(d["id"]),
                values=(
                    f"#{d['id']:03d}", d["full_name"],
                    d.get("phone") or "—",
                    d.get("vehicle_type") or "—",
                    d.get("vehicle_number") or "—",
                    d["email"],
                ),
            )

    def _assign(self):
        did = selected_id(self.tree)
        if not did:
            return
        try:
            msg = services.assign_driver_to_booking(self.bid, did)
            messagebox.showinfo("Success", msg)
            self.app.go_admin_dash()
        except ValueError as e:
            messagebox.showerror("Assignment Failed", str(e))




def run():
    app = App()
    app.mainloop()

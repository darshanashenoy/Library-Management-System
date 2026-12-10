
import hashlib
import hmac
import os
import sqlite3
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, simpledialog, ttk

# ------------------------------------------------------------------ settings
LOAN_DAYS = 14          
FINE_PER_DAY = 2        
CURRENCY = "₹"
DB_PATH = os.environ.get("LIBRARY_DB") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "library.db")

# ------------------------------------------------------------------ themes

THEMES = {
    "Tropical Aqua": {  
        "SIDEBAR": "#004D4D", "SIDEBAR_HOVER": "#006563", "SIDEBAR_ACTIVE": "#007E7A",
        "BG": "#E8FFFB", "CARD": "#ffffff", "BORDER": "#A6F4EA",
        "TEXT": "#004D4D", "MUTED": "#4a7f7c",
        "PRIMARY": "#007E7A", "PRIMARY_DARK": "#004D4D",
        "MOSS": "#00B3A6", "MOSS_DARK": "#007E7A",
        "FOREST": "#006563", "FOREST_DARK": "#004D4D",
        "LIME": "#34DCC7", "LIME_DARK": "#00B3A6",
        "WARN": "#b7791f", "RED": "#dc2626", "RED_DARK": "#b91c1c",
        "GRAD_A": "#004D4D", "GRAD_B": "#00B3A6",
        "TINT_FIELD": "#f3fffd", "TINT_BORDER": "#8fdcd2", "TINT_HEAD": "#d3faf4",
        "TINT_HEAD_ACTIVE": "#A6F4EA", "TINT_ODD": "#f2fffd",
        "SIDE_SUB": "#34DCC7", "SIDE_FOOT": "#00B3A6", "BANNER_SUB": "#A6F4EA",
    },
    "Olive Luxe": {      # #2B3A0A #4D6B17 #7A9F2A #B4D658 #D9EC9A #F5FAE6
        "SIDEBAR": "#2B3A0A", "SIDEBAR_HOVER": "#3c5210", "SIDEBAR_ACTIVE": "#4D6B17",
        "BG": "#F5FAE6", "CARD": "#ffffff", "BORDER": "#D9EC9A",
        "TEXT": "#2B3A0A", "MUTED": "#6f7f4a",
        "PRIMARY": "#4D6B17", "PRIMARY_DARK": "#2B3A0A",
        "MOSS": "#7A9F2A", "MOSS_DARK": "#4D6B17",
        "FOREST": "#3c5210", "FOREST_DARK": "#2B3A0A",
        "LIME": "#B4D658", "LIME_DARK": "#7A9F2A",
        "WARN": "#b7791f", "RED": "#dc2626", "RED_DARK": "#b91c1c",
        "GRAD_A": "#2B3A0A", "GRAD_B": "#7A9F2A",
        "TINT_FIELD": "#fafdf0", "TINT_BORDER": "#d3e6a0", "TINT_HEAD": "#e9f4c2",
        "TINT_HEAD_ACTIVE": "#D9EC9A", "TINT_ODD": "#f7fbea",
        "SIDE_SUB": "#B4D658", "SIDE_FOOT": "#7A9F2A", "BANNER_SUB": "#D9EC9A",
    },
}
CURRENT_THEME = "Tropical Aqua"


def apply_theme(name):
    """Copy the chosen theme's colours into module-level names (PRIMARY, BG, ...)."""
    global CURRENT_THEME
    CURRENT_THEME = name
    globals().update(THEMES[name])


apply_theme(CURRENT_THEME)

FONT = "Segoe UI"

PAGE_TITLES = {
    "dashboard": ("Dashboard", "Your library at a glance"),
    "students": ("Students", "Register, search and manage students"),
    "books": ("Books", "Build your catalogue and track copies"),
    "issue": ("Issue / Return", "Lend books, track due dates and collect fines"),
    "history": ("History", "Every loan, return and fine on record"),
}


# ------------------------------------------------------------------ helpers
def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _lerp(c1, c2, t):
    a, b = _rgb(c1), _rgb(c2)
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _lum(h):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _ink(bg):
    """Readable text colour (white or the sidebar's dark shade) for a background."""
    white = 1.05 / (_lum(bg) + 0.05)
    dark = (_lum(bg) + 0.05) / (_lum(SIDEBAR) + 0.05)
    return "#ffffff" if white >= dark else SIDEBAR


def make_card(parent, **kw):
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightcolor=BORDER,
                    highlightthickness=1, **kw)


def labelled_entry(parent, label, var, show=None, width=30):
    tk.Label(parent, text=label.upper(), bg=CARD, fg=MUTED,
             font=(FONT, 8, "bold")).pack(anchor="w", pady=(14, 4))
    e = ttk.Entry(parent, textvariable=var, style="Modern.TEntry", width=width,
                  font=(FONT, 10), show=show or "")
    e.pack(fill="x")
    return e


def fmt(iso):
    """'2026-12-10' -> '10 Dec 2026'."""
    return date.fromisoformat(iso).strftime("%d %b %Y")


def fine_for(due_iso, on_date):
    """Return (days_late, fine) for a loan due on due_iso and returned on on_date."""
    late = max(0, (on_date - date.fromisoformat(due_iso)).days)
    return late, late * FINE_PER_DAY


def loan_status(due_iso, today=None):
    """Human text + table tag for a loan that is still out."""
    today = today or date.today()
    d = (date.fromisoformat(due_iso) - today).days
    if d < 0:
        n = -d
        return "✖ %d day%s late · %s%d" % (n, "" if n == 1 else "s", CURRENCY, n * FINE_PER_DAY), "out"
    if d == 0:
        return "⚠ Due today", "low"
    return "%s %d day%s left" % ("⚠" if d <= 2 else "✔", d, "" if d == 1 else "s"), \
        ("low" if d <= 2 else "")


def _like(q):
    """Turn a search word into a safe LIKE pattern."""
    q = q.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return "%" + q + "%"


# ------------------------------------------------------------------ database
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY, salt BLOB NOT NULL, pw_hash BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS students (
    roll INTEGER PRIMARY KEY, name TEXT NOT NULL, class TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS books (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, author TEXT NOT NULL,
    copies INTEGER NOT NULL CHECK (copies >= 0));
CREATE TABLE IF NOT EXISTS loans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    roll INTEGER NOT NULL, student_name TEXT NOT NULL,
    book_id TEXT NOT NULL, book_name TEXT NOT NULL,
    issued_on TEXT NOT NULL, due_on TEXT NOT NULL,
    returned_on TEXT, fine INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS activity (
    id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL,
    icon TEXT NOT NULL, text TEXT NOT NULL, colour TEXT NOT NULL);
"""


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200000)


class Database:
    """All reading and writing of library data happens here."""

    def __init__(self, path):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    # ---- librarians (login)
    def has_users(self):
        return self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0

    def create_user(self, username, password):
        salt = os.urandom(16)
        try:
            with self.conn:
                self.conn.execute("INSERT INTO users VALUES (?, ?, ?)",
                                  (username, salt, _hash(password, salt)))
        except sqlite3.IntegrityError:
            raise ValueError("That username is already taken.")

    def verify_user(self, username, password):
        row = self.conn.execute("SELECT salt, pw_hash FROM users WHERE username = ?",
                                (username,)).fetchone()
        if row is None:
            _hash(password, b"0" * 16)          # keep timing similar for unknown users
            return False
        return hmac.compare_digest(row["pw_hash"], _hash(password, row["salt"]))

    def change_password(self, username, new_password):
        salt = os.urandom(16)
        with self.conn:
            self.conn.execute("UPDATE users SET salt = ?, pw_hash = ? WHERE username = ?",
                              (salt, _hash(new_password, salt), username))

    # ---- students
    def add_student(self, roll, name, std):
        try:
            with self.conn:
                self.conn.execute("INSERT INTO students VALUES (?, ?, ?)", (roll, name, std))
        except sqlite3.IntegrityError:
            raise ValueError("Roll number %d already exists." % roll)

    def students(self, query=""):
        p = _like(query)
        return self.conn.execute(
            "SELECT * FROM students WHERE lower(name) LIKE ? ESCAPE '\\' "
            "OR CAST(roll AS TEXT) LIKE ? ESCAPE '\\' ORDER BY roll", (p, p)).fetchall()

    def student(self, roll):
        return self.conn.execute("SELECT * FROM students WHERE roll = ?", (roll,)).fetchone()

    def delete_student(self, roll):
        if self.active_loans(roll=roll):
            raise ValueError("This student still has books. Return them first.")
        with self.conn:
            self.conn.execute("DELETE FROM students WHERE roll = ?", (roll,))

    # ---- books
    def add_book(self, bid, name, author, copies):
        try:
            with self.conn:
                self.conn.execute("INSERT INTO books VALUES (?, ?, ?, ?)",
                                  (bid, name, author, copies))
        except sqlite3.IntegrityError:
            raise ValueError("Book ID already exists!")

    def books(self, query=""):
        p = _like(query)
        return self.conn.execute(
            "SELECT * FROM books WHERE lower(id) LIKE ? ESCAPE '\\' "
            "OR lower(name) LIKE ? ESCAPE '\\' OR lower(author) LIKE ? ESCAPE '\\' "
            "ORDER BY id", (p, p, p)).fetchall()

    def book(self, bid):
        return self.conn.execute("SELECT * FROM books WHERE id = ?", (bid,)).fetchone()

    def delete_book(self, bid):
        if self.active_loans(book_id=bid):
            raise ValueError("This book is currently issued to a student.")
        with self.conn:
            self.conn.execute("DELETE FROM books WHERE id = ?", (bid,))

    # ---- loans
    def active_loans(self, roll=None, book_id=None):
        sql, args = "SELECT * FROM loans WHERE returned_on IS NULL", []
        if roll is not None:
            sql += " AND roll = ?"
            args.append(roll)
        if book_id is not None:
            sql += " AND book_id = ?"
            args.append(book_id)
        return self.conn.execute(sql + " ORDER BY due_on, id", args).fetchall()

    def books_by_roll(self):
        out = {}
        for loan in self.active_loans():
            out.setdefault(loan["roll"], []).append(loan["book_id"])
        return out

    def loan(self, loan_id):
        return self.conn.execute("SELECT * FROM loans WHERE id = ?", (loan_id,)).fetchone()

    def issue(self, roll, book_id, days=LOAN_DAYS, issued_on=None):
        st, bk = self.student(roll), self.book(book_id)
        if st is None or bk is None:
            raise ValueError("Student or book not found.")
        if self.active_loans(roll=roll, book_id=book_id):
            raise ValueError("%s already has this book." % st["name"])
        if bk["copies"] < 1:
            raise ValueError("No copies of this book are available.")
        issued = issued_on or date.today()
        due = issued + timedelta(days=days)
        with self.conn:
            self.conn.execute("UPDATE books SET copies = copies - 1 WHERE id = ?", (book_id,))
            cur = self.conn.execute(
                "INSERT INTO loans (roll, student_name, book_id, book_name, issued_on, due_on) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (roll, st["name"], book_id, bk["name"], issued.isoformat(), due.isoformat()))
        return self.loan(cur.lastrowid)

    def return_book(self, roll, book_id, returned_on=None):
        rows = self.active_loans(roll=roll, book_id=book_id)
        if not rows:
            raise ValueError("This student does not have that book.")
        loan = rows[0]
        on = returned_on or date.today()
        late, fine = fine_for(loan["due_on"], on)
        with self.conn:
            self.conn.execute("UPDATE books SET copies = copies + 1 WHERE id = ?", (book_id,))
            self.conn.execute("UPDATE loans SET returned_on = ?, fine = ? WHERE id = ?",
                              (on.isoformat(), fine, loan["id"]))
        return loan, late, fine

    def history(self, query=""):
        p = _like(query)
        return self.conn.execute(
            "SELECT * FROM loans WHERE lower(student_name) LIKE ? ESCAPE '\\' "
            "OR lower(book_name) LIKE ? ESCAPE '\\' OR lower(book_id) LIKE ? ESCAPE '\\' "
            "OR CAST(roll AS TEXT) LIKE ? ESCAPE '\\' ORDER BY id DESC", (p, p, p, p)).fetchall()

    def fines_total(self):
        return self.conn.execute("SELECT COALESCE(SUM(fine), 0) FROM loans").fetchone()[0]

    def stats(self):
        q = self.conn.execute
        return {
            "students": q("SELECT COUNT(*) FROM students").fetchone()[0],
            "titles": q("SELECT COUNT(*) FROM books").fetchone()[0],
            "copies": q("SELECT COALESCE(SUM(copies), 0) FROM books").fetchone()[0],
            "issued": q("SELECT COUNT(*) FROM loans WHERE returned_on IS NULL").fetchone()[0],
            "overdue": q("SELECT COUNT(*) FROM loans WHERE returned_on IS NULL AND due_on < ?",
                         (date.today().isoformat(),)).fetchone()[0],
        }

    # ---- activity feed
    def log(self, icon, text, colour):
        with self.conn:
            self.conn.execute("INSERT INTO activity (at, icon, text, colour) VALUES (?, ?, ?, ?)",
                              (datetime.now().isoformat(timespec="seconds"), icon, text, colour))
            self.conn.execute("DELETE FROM activity WHERE id NOT IN "
                              "(SELECT id FROM activity ORDER BY id DESC LIMIT 200)")

    def recent_activity(self, limit=8):
        return self.conn.execute("SELECT * FROM activity ORDER BY id DESC LIMIT ?",
                                 (limit,)).fetchall()

    # ---- demo data
    def has_data(self):
        s = self.stats()
        return bool(s["students"] or s["titles"])

    def load_sample(self):
        with self.conn:
            self.conn.executemany("INSERT OR IGNORE INTO students VALUES (?, ?, ?)", [
                (1, "Aarav", "10-A"), (2, "Meera", "10-B"),
                (3, "Rahul", "11-A"), (4, "Sneha", "11-B")])
            self.conn.executemany("INSERT OR IGNORE INTO books VALUES (?, ?, ?, ?)", [
                ("B101", "Wings of Fire", "A.P.J. Abdul Kalam", 3),
                ("B102", "The Alchemist", "Paulo Coelho", 1),
                ("B103", "Malgudi Days", "R.K. Narayan", 4),
                ("B104", "Godan", "Munshi Premchand", 2)])
        if self.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 0:
            today = date.today()
            self.issue(1, "B101", 14)                               # on time
            self.issue(2, "B102", 14, today - timedelta(days=20))   # overdue
            self.issue(3, "B103", 14, today - timedelta(days=25))   # returned late
            self.return_book(3, "B103")


# ------------------------------------------------------------------ widgets
class HoverButton(tk.Label):
    """Flat colourful button that changes colour on hover."""

    def __init__(self, parent, text, command, bg=None, hover=None, fg=None,
                 font=(FONT, 10, "bold"), padx=16, pady=10, anchor="center"):
        bg = bg or PRIMARY
        hover = hover or PRIMARY_DARK
        fg = fg or _ink(bg)
        super().__init__(parent, text=text, bg=bg, fg=fg, font=font, padx=padx, pady=pady,
                         cursor="hand2", anchor=anchor)
        self._bg, self._hover, self._cmd = bg, hover, command
        self.bind("<Enter>", lambda _e: self.config(bg=self._hover))
        self.bind("<Leave>", lambda _e: self.config(bg=self._bg))
        self.bind("<Button-1>", lambda _e: self._cmd())


class NavButton(HoverButton):
    def __init__(self, parent, text, command):
        super().__init__(parent, text, command, bg=SIDEBAR, hover=SIDEBAR_HOVER,
                         font=(FONT, 11, "bold"), padx=26, pady=13, anchor="w")

    def set_active(self, active):
        self._bg = SIDEBAR_ACTIVE if active else SIDEBAR
        self._hover = SIDEBAR_ACTIVE if active else SIDEBAR_HOVER
        self.config(bg=self._bg)


class GradientBanner(tk.Canvas):
    """Page header with a horizontal gradient."""

    def __init__(self, parent):
        super().__init__(parent, height=100, highlightthickness=0, bd=0)
        self.title, self.subtitle = "", ""
        self.bind("<Configure>", self._draw)

    def set(self, title, subtitle):
        self.title, self.subtitle = title, subtitle
        self._draw()

    def _draw(self, _event=None):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        step = 3
        for x in range(0, w, step):
            self.create_rectangle(x, 0, x + step, h, outline="",
                                  fill=_lerp(GRAD_A, GRAD_B, x / max(w, 1)))
        self.create_text(30, 38, text=self.title, anchor="w", fill="white",
                         font=(FONT, 22, "bold"))
        self.create_text(30, 70, text=self.subtitle, anchor="w", fill=BANNER_SUB,
                         font=(FONT, 10))
        self.create_text(w - 30, 54, text=datetime.now().strftime("%A, %d %B %Y"),
                         anchor="e", fill="white", font=(FONT, 10, "bold"))


class LoginScreen(tk.Frame):
    """Sign-in form. On a brand-new database it asks you to create the first librarian."""

    MAX_TRIES = 5
    LOCK_SECONDS = 15

    def __init__(self, parent, db, on_success):
        super().__init__(parent, bg=BG)
        self.db, self.on_success = db, on_success
        self.first_run = not db.has_users()
        self.failures, self.locked = 0, False
        self.username, self.password, self.confirm = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.error, self.show_pw = tk.StringVar(), tk.BooleanVar(value=False)

        banner = GradientBanner(self)
        banner.pack(fill="x")
        banner.set("Central Library",
                   "Create your librarian account to get started" if self.first_run
                   else "Librarian sign in")

        card = make_card(self, padx=46, pady=34)
        card.place(relx=0.5, rely=0.58, anchor="center")
        tk.Label(card, text="📚", bg=CARD, font=(FONT, 34)).pack()
        tk.Label(card, text="Create librarian account" if self.first_run else "Welcome back",
                 bg=CARD, fg=TEXT, font=(FONT, 16, "bold")).pack(pady=(4, 0))
        tk.Label(card, text="This account protects your library data." if self.first_run
                 else "Sign in to manage the library", bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack()

        self.user_entry = labelled_entry(card, "Username", self.username)
        entries = [self.user_entry, labelled_entry(card, "Password", self.password, show="•")]
        self.pw_entries = [entries[1]]
        if self.first_run:
            confirm = labelled_entry(card, "Confirm password", self.confirm, show="•")
            entries.append(confirm)
            self.pw_entries.append(confirm)
        for e in entries:
            e.bind("<Return>", lambda _e: self.submit())

        ttk.Checkbutton(card, text="Show password", variable=self.show_pw,
                        style="Card.TCheckbutton", command=self._toggle_pw).pack(anchor="w", pady=(10, 0))
        tk.Label(card, textvariable=self.error, bg=CARD, fg=RED, font=(FONT, 9, "bold"),
                 wraplength=320, justify="left").pack(anchor="w", pady=(8, 0))
        HoverButton(card, "Create account" if self.first_run else "🔓   Sign in",
                    self.submit).pack(fill="x", pady=(12, 0))
        tk.Label(self, text="Your data is stored locally in library.db", bg=BG, fg=MUTED,
                 font=(FONT, 9)).pack(side="bottom", pady=14)
        self.user_entry.focus_set()

    def _toggle_pw(self):
        for e in self.pw_entries:
            e.config(show="" if self.show_pw.get() else "•")

    def submit(self):
        if self.locked:
            return
        user, pw = self.username.get().strip().lower(), self.password.get()
        if self.first_run:
            if len(user) < 3:
                return self.error.set("Username must be at least 3 characters.")
            if len(pw) < 6:
                return self.error.set("Password must be at least 6 characters.")
            if pw != self.confirm.get():
                return self.error.set("Passwords do not match.")
            try:
                self.db.create_user(user, pw)
            except ValueError as e:
                return self.error.set(str(e))
            return self.on_success(user)
        if self.db.verify_user(user, pw):
            return self.on_success(user)
        self.failures += 1
        if self.failures >= self.MAX_TRIES:
            self.locked = True
            self.error.set("Too many attempts. Try again in %d seconds." % self.LOCK_SECONDS)
            self.after(self.LOCK_SECONDS * 1000, self._unlock)
        else:
            self.error.set("Wrong username or password. (%d attempts left)"
                           % (self.MAX_TRIES - self.failures))

    def _unlock(self):
        self.locked, self.failures = False, 0
        self.error.set("")


# ------------------------------------------------------------------ app
class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Central Library - Library Management System")
        self.geometry("1260x780")
        self.minsize(1100, 700)
        self.configure(bg=BG)

        self.db = Database(DB_PATH)
        self.user = None
        self.stat = {}
        self._toast = None
        self._toast_job = None
        self.current_page = "dashboard"

        self.student_search = tk.StringVar()
        self.book_search = tk.StringVar()
        self.history_search = tk.StringVar()
        self.students_count = tk.StringVar()
        self.books_count = tk.StringVar()
        self.fines_text = tk.StringVar()
        self.hint = tk.StringVar()
        self.theme_var = tk.StringVar(value=CURRENT_THEME)

        self.empty_menu = tk.Menu(self)
        self._build_menu()
        self._setup_style()
        self.student_search.trace_add("write", lambda *_: self.refresh_students())
        self.book_search.trace_add("write", lambda *_: self.refresh_books())
        self.history_search.trace_add("write", lambda *_: self.refresh_history())
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.show_login()

    # -------------------------------------------------------------- session
    def _on_close(self):
        self.db.close()
        self.destroy()

    def _clear(self):
        for w in self.winfo_children():
            if w not in (self.menubar, self.empty_menu):
                w.destroy()
        self._toast = None

    def show_login(self):
        self.user = None
        self.config(menu=self.empty_menu)
        self._clear()
        self.configure(bg=BG)
        LoginScreen(self, self.db, self._login_ok).pack(fill="both", expand=True)

    def _login_ok(self, username):
        self.user = username
        self.config(menu=self.menubar)
        self._clear()
        self._build_layout()
        self.show("dashboard")
        self.db.log("🔓", "%s signed in" % username, PRIMARY)
        self.refresh_all()
        self.toast("Welcome, %s!" % username, "success")

    def sign_out(self):
        self.show_login()

    def change_password(self):
        old = simpledialog.askstring("Change password", "Current password:", show="•", parent=self)
        if old is None:
            return
        if not self.db.verify_user(self.user, old):
            return self.toast("Current password is wrong.", "error")
        new = simpledialog.askstring("Change password", "New password (at least 6 characters):",
                                     show="•", parent=self)
        if new is None:
            return
        if len(new) < 6:
            return self.toast("Password must be at least 6 characters.", "warn")
        again = simpledialog.askstring("Change password", "Type the new password again:",
                                       show="•", parent=self)
        if again != new:
            return self.toast("Passwords do not match.", "error")
        self.db.change_password(self.user, new)
        self.done("Password changed", "🔑", PRIMARY)
        self.refresh_dashboard()

    # -------------------------------------------------------------- menu / themes
    def _build_menu(self):
        self.menubar = tk.Menu(self)
        file_menu = tk.Menu(self.menubar, tearoff=0)
        file_menu.add_command(label="Load sample data", command=self.load_sample)
        file_menu.add_command(label="Change password...", command=self.change_password)
        file_menu.add_command(label="Sign out", command=self.sign_out)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_close)
        self.menubar.add_cascade(label="File", menu=file_menu)
        theme_menu = tk.Menu(self.menubar, tearoff=0)
        for name in THEMES:
            theme_menu.add_radiobutton(label=name, variable=self.theme_var, value=name,
                                       command=lambda: self.set_theme(self.theme_var.get()))
        self.menubar.add_cascade(label="Theme", menu=theme_menu)

    def set_theme(self, name):
        """Switch colours live: rebuild the UI, keeping the current page."""
        if name == CURRENT_THEME:
            return
        apply_theme(name)
        self._clear()
        self.configure(bg=BG)
        self._setup_style()
        self._build_layout()
        self.show(self.current_page)
        self.refresh_all()
        self.toast("Theme changed to %s" % name, "info")

    # -------------------------------------------------------------- style
    def _setup_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10))

        field_bg, field_border = TINT_FIELD, TINT_BORDER
        for name in ("Modern.TEntry", "Modern.TSpinbox"):
            s.configure(name, fieldbackground=field_bg, foreground=TEXT,
                        bordercolor=field_border, lightcolor=field_border,
                        darkcolor=field_border, padding=8, insertcolor=TEXT,
                        arrowcolor=PRIMARY, background=TINT_HEAD)
            s.map(name, bordercolor=[("focus", PRIMARY)],
                  lightcolor=[("focus", PRIMARY)], darkcolor=[("focus", PRIMARY)])

        s.configure("Modern.TCombobox", fieldbackground=field_bg, background=TINT_HEAD,
                    foreground=TEXT, bordercolor=field_border, lightcolor=field_border,
                    darkcolor=field_border, arrowcolor=PRIMARY, padding=8)
        s.map("Modern.TCombobox", fieldbackground=[("readonly", field_bg)],
              bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)],
              darkcolor=[("focus", PRIMARY)])
        s.configure("Card.TCheckbutton", background=CARD, foreground=MUTED, font=(FONT, 9))
        s.map("Card.TCheckbutton", background=[("active", CARD)])
        self.option_add("*TCombobox*Listbox.font", (FONT, 10))
        self.option_add("*TCombobox*Listbox.selectBackground", PRIMARY)

        s.configure("Treeview", rowheight=34, background=CARD, fieldbackground=CARD,
                    foreground=TEXT, borderwidth=0, font=(FONT, 10))
        s.configure("Treeview.Heading", background=TINT_HEAD, foreground=PRIMARY_DARK,
                    font=(FONT, 10, "bold"), relief="flat", padding=(8, 9), borderwidth=0)
        s.map("Treeview.Heading", background=[("active", TINT_HEAD_ACTIVE)])
        s.map("Treeview", background=[("selected", PRIMARY)],
              foreground=[("selected", "white")])
        s.configure("Vertical.TScrollbar", background=TINT_BORDER, troughcolor=CARD,
                    bordercolor=CARD, arrowcolor=PRIMARY, lightcolor=CARD, darkcolor=CARD)

        # Work around a Tk 8.6.9 bug where tag colours are ignored.
        def fixed_map(option):
            return [e for e in s.map("Treeview", query_opt=option)
                    if e[:2] != ("!disabled", "!selected")]
        s.map("Treeview", foreground=fixed_map("foreground"), background=fixed_map("background"))

    # -------------------------------------------------------------- layout
    def _build_layout(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        side = tk.Frame(self, bg=SIDEBAR, width=235)
        side.grid(row=0, column=0, sticky="ns")
        side.pack_propagate(False)
        tk.Label(side, text="📚", bg=SIDEBAR, fg="white", font=(FONT, 34)).pack(pady=(30, 0))
        tk.Label(side, text="Central Library", bg=SIDEBAR, fg="white",
                 font=(FONT, 15, "bold")).pack()
        tk.Label(side, text="Management System", bg=SIDEBAR, fg=SIDE_SUB,
                 font=(FONT, 9)).pack(pady=(0, 28))

        self.nav = {}
        for key, label in [("dashboard", "🏠    Dashboard"), ("students", "🎓    Students"),
                           ("books", "📘    Books"), ("issue", "🔄    Issue / Return"),
                           ("history", "🧾    History")]:
            b = NavButton(side, label, lambda k=key: self.show(k))
            b.pack(fill="x", pady=2)
            self.nav[key] = b

        tk.Label(side, text="Built with Python & Tkinter", bg=SIDEBAR, fg=SIDE_FOOT,
                 font=(FONT, 8)).pack(side="bottom", pady=(8, 16))
        HoverButton(side, "🚪   Sign out", self.sign_out, SIDEBAR_HOVER, SIDEBAR_ACTIVE,
                    anchor="w", padx=22, pady=10).pack(side="bottom", fill="x", padx=16)
        tk.Label(side, text="Signed in as  %s" % (self.user or ""), bg=SIDEBAR, fg=SIDE_SUB,
                 font=(FONT, 9, "bold")).pack(side="bottom", pady=(0, 10))

        main = tk.Frame(self, bg=BG)
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1)
        self.banner = GradientBanner(main)
        self.banner.grid(row=0, column=0, sticky="ew")

        container = tk.Frame(main, bg=BG)
        container.grid(row=1, column=0, sticky="nsew", padx=26, pady=22)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(0, weight=1)
        self.pages = {}
        for key in PAGE_TITLES:
            f = tk.Frame(container, bg=BG)
            f.grid(row=0, column=0, sticky="nsew")
            self.pages[key] = f

        self._build_dashboard(self.pages["dashboard"])
        self._build_students(self.pages["students"])
        self._build_books(self.pages["books"])
        self._build_issue(self.pages["issue"])
        self._build_history(self.pages["history"])

    def show(self, key):
        self.current_page = key
        self.pages[key].tkraise()
        for k, b in self.nav.items():
            b.set_active(k == key)
        self.banner.set(*PAGE_TITLES[key])

    # -------------------------------------------------------------- widgets
    def _title(self, parent, text, sub=None):
        tk.Label(parent, text=text, bg=CARD, fg=TEXT, font=(FONT, 14, "bold")).pack(anchor="w")
        if sub:
            tk.Label(parent, text=sub, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(anchor="w")

    def _field(self, parent, label, var):
        return labelled_entry(parent, label, var)

    def _search_box(self, parent, var):
        sbox = tk.Frame(parent, bg=CARD)
        tk.Label(sbox, text="🔍", bg=CARD, font=(FONT, 11)).pack(side="left", padx=(0, 6))
        ttk.Entry(sbox, textvariable=var, style="Modern.TEntry", width=24).pack(side="left")
        return sbox

    def _make_tree(self, parent, columns):
        wrap = tk.Frame(parent, bg=CARD)
        tree = ttk.Treeview(wrap, columns=[c[0] for c in columns], show="headings",
                            selectmode="browse")
        for cid, heading, width in columns:
            tree.heading(cid, text=heading, anchor="w")
            tree.column(cid, width=width, anchor="w")
        sb = ttk.Scrollbar(wrap, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        tree.tag_configure("odd", background=TINT_ODD)
        tree.tag_configure("active", foreground=PRIMARY_DARK)
        tree.tag_configure("low", foreground=WARN)
        tree.tag_configure("out", foreground=RED_DARK)
        tree.empty = tk.Label(tree, text="", bg=CARD, fg=MUTED, font=(FONT, 11))
        return wrap, tree

    @staticmethod
    def _set_empty(tree, text):
        if text:
            tree.empty.config(text=text)
            tree.empty.place(relx=0.5, rely=0.4, anchor="center")
        else:
            tree.empty.place_forget()

    # -------------------------------------------------------------- notifications
    def toast(self, message, kind="success"):
        colour, icon = {"success": (FOREST, "✔"), "error": (RED, "✖"),
                        "warn": (WARN, "⚠"), "info": (PRIMARY, "ℹ")}[kind]
        if self._toast is not None:
            self._toast.destroy()
        if self._toast_job is not None:
            self.after_cancel(self._toast_job)
        self._toast = tk.Label(self, text="%s   %s" % (icon, message), bg=colour,
                               fg=_ink(colour), font=(FONT, 10, "bold"), padx=20, pady=12)
        self._toast.place(relx=1.0, rely=1.0, x=-28, y=-28, anchor="se")
        self._toast.lift()
        self._toast_job = self.after(3600, self._hide_toast)

    def _hide_toast(self):
        if self._toast is not None:
            self._toast.destroy()
            self._toast = None

    def done(self, message, icon, colour, kind="success"):
        self.toast(message, kind)
        self.db.log(icon, message, colour)

    # -------------------------------------------------------------- dashboard
    def _build_dashboard(self, page):
        for i in range(5):
            page.columnconfigure(i, weight=1, uniform="stat")
        page.rowconfigure(1, weight=1)
        tiles = [("students", "🎓", "Students", SIDEBAR),
                 ("titles", "📘", "Book titles", PRIMARY),
                 ("copies", "✅", "Copies available", MOSS),
                 ("issued", "📤", "Books issued", LIME),
                 ("overdue", "⏰", "Overdue", RED)]
        self.stat = {}
        for i, (key, icon, caption, colour) in enumerate(tiles):
            ink = _ink(colour)
            sub = _lerp(colour, ink, 0.85 if ink == "#ffffff" else 0.7)
            tile = tk.Frame(page, bg=colour, padx=20, pady=18)
            tile.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 7, 0 if i == 4 else 7))
            tk.Label(tile, text=icon, bg=colour, fg=ink, font=(FONT, 20)).pack(anchor="w")
            self.stat[key] = tk.StringVar(value="0")
            tk.Label(tile, textvariable=self.stat[key], bg=colour, fg=ink,
                     font=(FONT, 32, "bold")).pack(anchor="w")
            tk.Label(tile, text=caption, bg=colour, fg=sub, font=(FONT, 10)).pack(anchor="w")

        low = tk.Frame(page, bg=BG)
        low.grid(row=1, column=0, columnspan=5, sticky="nsew", pady=(22, 0))
        low.columnconfigure(0, weight=3)
        low.columnconfigure(1, weight=2)
        low.rowconfigure(0, weight=1)

        feed = make_card(low, padx=24, pady=20)
        feed.grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        self._title(feed, "Recent activity", "Saved permanently, even after you close the app")
        self.feed_body = tk.Frame(feed, bg=CARD)
        self.feed_body.pack(fill="both", expand=True, pady=(14, 0))

        actions = make_card(low, padx=24, pady=20)
        actions.grid(row=0, column=1, sticky="nsew", padx=(11, 0))
        self._title(actions, "Quick actions", "Jump straight to a task")
        HoverButton(actions, "➕   Add a student", self._go_add_student, PRIMARY,
                    PRIMARY_DARK, anchor="w").pack(fill="x", pady=(16, 6))
        HoverButton(actions, "➕   Add a book", self._go_add_book, MOSS,
                    MOSS_DARK, anchor="w").pack(fill="x", pady=6)
        HoverButton(actions, "📤   Issue a book", lambda: self.show("issue"), FOREST,
                    FOREST_DARK, anchor="w").pack(fill="x", pady=6)
        HoverButton(actions, "✨   Load sample data", self.load_sample, LIME,
                    LIME_DARK, anchor="w").pack(fill="x", pady=6)

    def _go_add_student(self):
        self.show("students")
        self.e_s_name.focus_set()

    def _go_add_book(self):
        self.show("books")
        self.e_b_id.focus_set()

    def refresh_dashboard(self):
        for key, value in self.db.stats().items():
            self.stat[key].set(value)

        for w in self.feed_body.winfo_children():
            w.destroy()
        rows = self.db.recent_activity(8)
        if not rows:
            tk.Label(self.feed_body, text="Nothing yet. Add a student or a book,\n"
                     "or load the sample data to see it in action.",
                     bg=CARD, fg=MUTED, font=(FONT, 10), justify="left").pack(anchor="w", pady=20)
            return
        for r in rows:
            at = datetime.fromisoformat(r["at"])
            when = at.strftime("%I:%M %p") if at.date() == date.today() else at.strftime("%d %b")
            row = tk.Frame(self.feed_body, bg=CARD)
            row.pack(fill="x", pady=5)
            tk.Label(row, text="●", bg=CARD, fg=r["colour"], font=(FONT, 10)).pack(side="left")
            tk.Label(row, text=" %s  %s" % (r["icon"], r["text"]), bg=CARD, fg=TEXT,
                     font=(FONT, 10)).pack(side="left")
            tk.Label(row, text=when, bg=CARD, fg=MUTED, font=(FONT, 9)).pack(side="right")

    # -------------------------------------------------------------- students page
    def _build_students(self, page):
        page.columnconfigure(1, weight=1)
        page.rowconfigure(0, weight=1)

        form = make_card(page, padx=24, pady=22)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 22))
        self._title(form, "Add a student", "Fill in the details below")
        self.s_name, self.s_roll, self.s_class = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.e_s_name = self._field(form, "Name", self.s_name)
        e2 = self._field(form, "Roll number", self.s_roll)
        e3 = self._field(form, "Class (Std-Division)", self.s_class)
        for e in (self.e_s_name, e2, e3):
            e.bind("<Return>", lambda _e: self.add_student())
        HoverButton(form, "➕   Add Student", self.add_student).pack(fill="x", pady=(24, 0))

        right = make_card(page, padx=24, pady=22)
        right.grid(row=0, column=1, sticky="nsew")
        top = tk.Frame(right, bg=CARD)
        top.pack(fill="x")
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left")
        self._title(left, "All students")
        tk.Label(left, textvariable=self.students_count, bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w")
        HoverButton(top, "🗑  Delete", self.delete_student, RED, RED_DARK,
                    padx=14, pady=8).pack(side="right")
        self._search_box(top, self.student_search).pack(side="right", padx=14)

        wrap, self.students_tree = self._make_tree(right, [
            ("roll", "Roll No", 80), ("name", "Name", 180),
            ("class", "Class", 90), ("books", "Books Issued", 240)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))

    def add_student(self):
        name, roll_text, std = (self.s_name.get().strip(), self.s_roll.get().strip(),
                                self.s_class.get().strip())
        if not name or not roll_text or not std:
            return self.toast("Please fill in all the fields.", "warn")
        if not roll_text.isdigit():
            return self.toast("Roll number must be a number.", "error")
        try:
            self.db.add_student(int(roll_text), name, std)
        except ValueError as e:
            return self.toast(str(e), "error")
        for v in (self.s_name, self.s_roll, self.s_class):
            v.set("")
        self.done("Student %s added" % name, "🎓", PRIMARY)
        self.refresh_all()
        self.e_s_name.focus_set()

    def delete_student(self):
        sel = self.students_tree.selection()
        if not sel:
            return self.toast("Click a student in the table first.", "warn")
        roll = int(sel[0])
        st = self.db.student(roll)
        if self.db.active_loans(roll=roll):
            return self.toast("%s still has books. Return them first." % st["name"], "error")
        if messagebox.askyesno("Confirm delete", "Delete %s (Roll %d)?" % (st["name"], roll)):
            self.db.delete_student(roll)
            self.done("Student %s deleted" % st["name"], "🗑", RED)
            self.refresh_all()

    def refresh_students(self):
        tree = self.students_tree
        tree.delete(*tree.get_children())
        q = self.student_search.get().strip()
        rows = self.db.students(q)
        by_roll = self.db.books_by_roll()
        for i, st in enumerate(rows):
            books = by_roll.get(st["roll"], [])
            tags = ("odd",) if i % 2 else ()
            if books:
                tags += ("active",)
            tree.insert("", "end", iid=str(st["roll"]), tags=tags,
                        values=(st["roll"], st["name"], st["class"], ", ".join(books) or "-"))
        total = self.db.stats()["students"]
        self.students_count.set("%d of %d shown" % (len(rows), total) if q
                                else "%d registered" % total)
        if total == 0:
            self._set_empty(tree, "No students yet. Add one using the form.")
        elif not rows:
            self._set_empty(tree, "No students match your search.")
        else:
            self._set_empty(tree, "")

    # -------------------------------------------------------------- books page
    def _build_books(self, page):
        page.columnconfigure(1, weight=1)
        page.rowconfigure(0, weight=1)

        form = make_card(page, padx=24, pady=22)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 22))
        self._title(form, "Add a book", "Each ID must be unique")
        self.b_id, self.b_name = tk.StringVar(), tk.StringVar()
        self.b_author, self.b_copies = tk.StringVar(), tk.StringVar(value="1")
        self.e_b_id = self._field(form, "Book ID", self.b_id)
        others = [self._field(form, "Book name", self.b_name),
                  self._field(form, "Author", self.b_author),
                  self._field(form, "Number of copies", self.b_copies)]
        for e in [self.e_b_id] + others:
            e.bind("<Return>", lambda _e: self.add_book())
        HoverButton(form, "➕   Add Book", self.add_book, MOSS, MOSS_DARK).pack(fill="x", pady=(24, 0))

        right = make_card(page, padx=24, pady=22)
        right.grid(row=0, column=1, sticky="nsew")
        top = tk.Frame(right, bg=CARD)
        top.pack(fill="x")
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left")
        self._title(left, "Catalogue")
        tk.Label(left, textvariable=self.books_count, bg=CARD, fg=MUTED,
                 font=(FONT, 9)).pack(anchor="w")
        HoverButton(top, "🗑  Delete", self.delete_book, RED, RED_DARK,
                    padx=14, pady=8).pack(side="right")
        self._search_box(top, self.book_search).pack(side="right", padx=14)

        wrap, self.books_tree = self._make_tree(right, [
            ("id", "Book ID", 80), ("name", "Book Name", 200), ("author", "Author", 160),
            ("copies", "Copies", 65), ("status", "Status", 110)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))

    def add_book(self):
        bid, name, author, copies_text = (self.b_id.get().strip(), self.b_name.get().strip(),
                                          self.b_author.get().strip(), self.b_copies.get().strip())
        if not bid or not name or not author or not copies_text:
            return self.toast("Please fill in all the fields.", "warn")
        if not copies_text.isdigit() or int(copies_text) < 1:
            return self.toast("Copies must be a whole number of 1 or more.", "error")
        try:
            self.db.add_book(bid, name, author, int(copies_text))
        except ValueError as e:
            return self.toast(str(e), "error")
        for v in (self.b_id, self.b_name, self.b_author):
            v.set("")
        self.b_copies.set("1")
        self.done("Book '%s' added" % name, "📘", MOSS)
        self.refresh_all()
        self.e_b_id.focus_set()

    def delete_book(self):
        sel = self.books_tree.selection()
        if not sel:
            return self.toast("Click a book in the table first.", "warn")
        book = self.db.book(sel[0])
        if self.db.active_loans(book_id=book["id"]):
            return self.toast("This book is currently issued to a student.", "error")
        if messagebox.askyesno("Confirm delete", "Delete '%s'?" % book["name"]):
            self.db.delete_book(book["id"])
            self.done("Book '%s' deleted" % book["name"], "🗑", RED)
            self.refresh_all()

    def refresh_books(self):
        tree = self.books_tree
        tree.delete(*tree.get_children())
        q = self.book_search.get().strip()
        rows = self.db.books(q)
        for i, b in enumerate(rows):
            if b["copies"] == 0:
                status, tag = "✖ Out of stock", "out"
            elif b["copies"] == 1:
                status, tag = "⚠ Last copy", "low"
            else:
                status, tag = "✔ Available", ""
            tags = (("odd",) if i % 2 else ()) + ((tag,) if tag else ())
            tree.insert("", "end", iid=b["id"], tags=tags,
                        values=(b["id"], b["name"], b["author"], b["copies"], status))
        total = self.db.stats()["titles"]
        self.books_count.set("%d of %d shown" % (len(rows), total) if q else "%d titles" % total)
        if total == 0:
            self._set_empty(tree, "No books yet. Add one using the form.")
        elif not rows:
            self._set_empty(tree, "No books match your search.")
        else:
            self._set_empty(tree, "")

    # -------------------------------------------------------------- issue / return page
    def _build_issue(self, page):
        page.columnconfigure(1, weight=1)
        page.rowconfigure(0, weight=1)

        form = make_card(page, padx=24, pady=22)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 22))
        self._title(form, "Issue or return", "Pick a student and a book")
        self.i_student, self.i_book = tk.StringVar(), tk.StringVar()
        self.i_days = tk.StringVar(value=str(LOAN_DAYS))
        self.i_days.trace_add("write", lambda *_: self.update_hint())

        tk.Label(form, text="STUDENT", bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(14, 4))
        self.student_combo = ttk.Combobox(form, textvariable=self.i_student, state="readonly",
                                          style="Modern.TCombobox", width=32, font=(FONT, 10))
        self.student_combo.pack(fill="x")
        tk.Label(form, text="BOOK", bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(14, 4))
        self.book_combo = ttk.Combobox(form, textvariable=self.i_book, state="readonly",
                                       style="Modern.TCombobox", width=32, font=(FONT, 10))
        self.book_combo.pack(fill="x")
        tk.Label(form, text="LOAN PERIOD (DAYS)", bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(14, 4))
        ttk.Spinbox(form, from_=1, to=60, textvariable=self.i_days, width=8,
                    style="Modern.TSpinbox", font=(FONT, 10)).pack(anchor="w")
        self.student_combo.bind("<<ComboboxSelected>>", self.update_hint)
        self.book_combo.bind("<<ComboboxSelected>>", self.update_hint)

        tk.Label(form, textvariable=self.hint, bg=TINT_HEAD, fg=PRIMARY_DARK, justify="left",
                 anchor="w", font=(FONT, 9, "bold"), padx=12, pady=10).pack(fill="x", pady=(16, 0))
        HoverButton(form, "📤   Issue Book", self.issue_book, FOREST, FOREST_DARK).pack(fill="x", pady=(18, 8))
        HoverButton(form, "📥   Return Book", self.return_book, LIME, LIME_DARK).pack(fill="x")
        tk.Label(form, text="Late returns cost %s%d per day.\nTip: click a row on the right\nto fill in a return quickly."
                 % (CURRENCY, FINE_PER_DAY), bg=CARD, fg=MUTED, font=(FONT, 9),
                 justify="left").pack(anchor="w", pady=(14, 0))

        right = make_card(page, padx=24, pady=22)
        right.grid(row=0, column=1, sticky="nsew")
        self._title(right, "Currently issued", "Sorted by due date, most urgent first")
        wrap, self.issues_tree = self._make_tree(right, [
            ("student", "Student", 125), ("book", "Book", 150),
            ("due", "Due", 105), ("status", "Status", 165)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))
        self.issues_tree.bind("<<TreeviewSelect>>", self._pick_issue)

    def _selected_roll_and_book(self):
        s, b = self.i_student.get(), self.i_book.get()
        if not s or not b:
            self.toast("Please choose a student and a book.", "warn")
            return None, None
        return int(s.split(" - ")[0]), b.split(" - ")[0]

    def issue_book(self):
        roll, bid = self._selected_roll_and_book()
        if roll is None:
            return
        try:
            days = int(self.i_days.get())
        except ValueError:
            return self.toast("Loan period must be a whole number of days.", "error")
        if not 1 <= days <= 60:
            return self.toast("Loan period must be between 1 and 60 days.", "error")
        try:
            loan = self.db.issue(roll, bid, days)
        except ValueError as e:
            return self.toast(str(e), "error")
        self.done("'%s' issued to %s, due %s" % (loan["book_name"], loan["student_name"],
                                                 fmt(loan["due_on"])), "📤", FOREST)
        self.refresh_all()

    def return_book(self):
        roll, bid = self._selected_roll_and_book()
        if roll is None:
            return
        try:
            loan, late, fine = self.db.return_book(roll, bid)
        except ValueError as e:
            return self.toast(str(e), "error")
        if fine:
            self.done("'%s' returned by %s, fine %s%d" % (loan["book_name"], loan["student_name"],
                                                         CURRENCY, fine), "📥", WARN, "warn")
            self.refresh_all()
            messagebox.showinfo(
                "Fine to collect",
                "%s returned '%s' %d day%s late.\n\nFine to collect: %s%d\n(%s%d per day)"
                % (loan["student_name"], loan["book_name"], late, "" if late == 1 else "s",
                   CURRENCY, fine, CURRENCY, FINE_PER_DAY))
        else:
            self.done("'%s' returned by %s on time" % (loan["book_name"], loan["student_name"]),
                      "📥", LIME_DARK)
            self.refresh_all()

    def _pick_issue(self, _event):
        sel = self.issues_tree.selection()
        if not sel:
            return
        loan = self.db.loan(int(sel[0]))
        if loan:
            self.i_student.set("%d - %s" % (loan["roll"], loan["student_name"]))
            self.i_book.set("%s - %s" % (loan["book_id"], loan["book_name"]))
            self.update_hint()

    def update_hint(self, _event=None):
        lines = []
        s, b = self.i_student.get(), self.i_book.get()
        if s:
            st = self.db.student(int(s.split(" - ")[0]))
            if st:
                n = len(self.db.active_loans(roll=st["roll"]))
                lines.append("🎓  %s has %d book%s issued" % (st["name"], n, "" if n == 1 else "s"))
        if b:
            bk = self.db.book(b.split(" - ")[0])
            if bk:
                lines.append("📘  %d cop%s available" % (bk["copies"], "y" if bk["copies"] == 1 else "ies"))
        if s and b:
            try:
                due = date.today() + timedelta(days=int(self.i_days.get()))
                lines.append("📅  Would be due on %s" % fmt(due.isoformat()))
            except ValueError:
                pass
        self.hint.set("\n".join(lines) if lines else "Select a student and a book to see details")

    def refresh_issues(self):
        tree = self.issues_tree
        tree.delete(*tree.get_children())
        loans = self.db.active_loans()
        for i, ln in enumerate(loans):
            text, tag = loan_status(ln["due_on"])
            tags = (("odd",) if i % 2 else ()) + ((tag,) if tag else ())
            tree.insert("", "end", iid=str(ln["id"]), tags=tags,
                        values=("%s (%d)" % (ln["student_name"], ln["roll"]),
                                "%s [%s]" % (ln["book_name"], ln["book_id"]),
                                fmt(ln["due_on"]), text))
        self._set_empty(tree, "" if loans else "No books are issued right now.")

    def refresh_combos(self):
        self.student_combo["values"] = ["%d - %s" % (s["roll"], s["name"]) for s in self.db.students()]
        self.book_combo["values"] = ["%s - %s" % (b["id"], b["name"]) for b in self.db.books()]
        if self.i_student.get() not in self.student_combo["values"]:
            self.i_student.set("")
        if self.i_book.get() not in self.book_combo["values"]:
            self.i_book.set("")
        self.update_hint()

    # -------------------------------------------------------------- history page
    def _build_history(self, page):
        page.columnconfigure(0, weight=1)
        page.rowconfigure(0, weight=1)
        card = make_card(page, padx=24, pady=22)
        card.grid(row=0, column=0, sticky="nsew")
        top = tk.Frame(card, bg=CARD)
        top.pack(fill="x")
        left = tk.Frame(top, bg=CARD)
        left.pack(side="left")
        self._title(left, "All loans", "Search by student, roll number or book")
        tk.Label(top, textvariable=self.fines_text, bg=TINT_HEAD, fg=PRIMARY_DARK,
                 font=(FONT, 10, "bold"), padx=14, pady=8).pack(side="right")
        self._search_box(top, self.history_search).pack(side="right", padx=14)

        wrap, self.history_tree = self._make_tree(card, [
            ("student", "Student", 150), ("book", "Book", 180), ("issued", "Issued", 95),
            ("due", "Due", 95), ("returned", "Returned", 95), ("fine", "Fine", 90),
            ("status", "Status", 130)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))

    def refresh_history(self):
        tree = self.history_tree
        tree.delete(*tree.get_children())
        rows = self.db.history(self.history_search.get().strip())
        today = date.today()
        for i, ln in enumerate(rows):
            if ln["returned_on"]:
                late = ln["fine"] > 0
                status, tag = ("⚠ Returned late", "low") if late else ("✔ Returned", "")
                fine, returned = ("%s%d" % (CURRENCY, ln["fine"]) if late else "-"), fmt(ln["returned_on"])
            else:
                owed = fine_for(ln["due_on"], today)[1]
                if owed:
                    status, tag, fine = "✖ Overdue", "out", "%s%d due" % (CURRENCY, owed)
                else:
                    status, tag, fine = "📤 On loan", "active", "-"
                returned = "-"
            tags = (("odd",) if i % 2 else ()) + ((tag,) if tag else ())
            tree.insert("", "end", iid=str(ln["id"]), tags=tags,
                        values=("%s (%d)" % (ln["student_name"], ln["roll"]), ln["book_name"],
                                fmt(ln["issued_on"]), fmt(ln["due_on"]), returned, fine, status))
        self.fines_text.set("Fines collected: %s%d" % (CURRENCY, self.db.fines_total()))
        total = self.db.conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0]
        if total == 0:
            self._set_empty(tree, "No loans yet. Issue a book to start the history.")
        elif not rows:
            self._set_empty(tree, "No loans match your search.")
        else:
            self._set_empty(tree, "")

    # -------------------------------------------------------------- shared
    def refresh_all(self):
        self.refresh_students()
        self.refresh_books()
        self.refresh_issues()
        self.refresh_history()
        self.refresh_combos()
        self.refresh_dashboard()

    def load_sample(self):
        if self.user is None:
            return
        if self.db.has_data() and not messagebox.askyesno(
                "Load sample data", "This adds sample entries to your current data. Continue?"):
            return
        self.db.load_sample()
        self.done("Sample data loaded", "✨", LIME_DARK)
        self.refresh_all()


if __name__ == "__main__":
    LibraryApp().mainloop()

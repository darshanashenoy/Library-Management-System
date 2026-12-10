
   """
Library Management System - GUI version (Tkinter)
A colourful, interactive desktop app. No external libraries needed.
Data model is the same as the console version:
    students -> {"name", "roll", "class", "books": [book_id, ...]}
    books    -> {"id", "name", "author", "copies"}
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

# ------------------------------------------------------------------ palette
# ------------------------------------------------------------------ themes
# Every colour used by the app lives in these dictionaries, so adding a new
# theme is just adding another entry here.
THEMES = {
    "Tropical Aqua": {   # #004D4D #007E7A #00B3A6 #34DCC7 #A6F4EA #E8FFFB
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
    "issue": ("Issue / Return", "Lend books and take them back"),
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
    return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1, **kw)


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


# ------------------------------------------------------------------ app
class LibraryApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Central Library - Library Management System")
        self.geometry("1140x720")
        self.minsize(1000, 640)
        self.configure(bg=BG)

        self.students = []
        self.books = []
        self.activity = []          # (time, icon, text, colour)
        self.stat = {}
        self._toast = None
        self._toast_job = None

        self.student_search = tk.StringVar()
        self.book_search = tk.StringVar()
        self.students_count = tk.StringVar()
        self.books_count = tk.StringVar()
        self.hint = tk.StringVar()

        self.current_page = "dashboard"
        self.theme_var = tk.StringVar(value=CURRENT_THEME)
        self._build_menu()
        self._setup_style()
        self._build_layout()
        self.show("dashboard")

        self.student_search.trace_add("write", lambda *_: self.refresh_students())
        self.book_search.trace_add("write", lambda *_: self.refresh_books())
        self.refresh_all()

    # -------------------------------------------------------------- menu / themes
    def _build_menu(self):
        self.menubar = tk.Menu(self)
        file_menu = tk.Menu(self.menubar, tearoff=0)
        file_menu.add_command(label="Load sample data", command=self.load_sample)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.destroy)
        self.menubar.add_cascade(label="File", menu=file_menu)
        theme_menu = tk.Menu(self.menubar, tearoff=0)
        for name in THEMES:
            theme_menu.add_radiobutton(label=name, variable=self.theme_var, value=name,
                                       command=lambda: self.set_theme(self.theme_var.get()))
        self.menubar.add_cascade(label="Theme", menu=theme_menu)
        self.config(menu=self.menubar)

    def set_theme(self, name):
        """Switch colours live: rebuild the UI, keeping all data and the current page."""
        if name == CURRENT_THEME:
            return
        apply_theme(name)
        for w in self.winfo_children():
            if w is not self.menubar:
                w.destroy()
        self._toast = None
        self.configure(bg=BG)
        self._setup_style()
        self._build_layout()
        self.show(self.current_page)
        self.refresh_all()
        self.toast(f"Theme changed to {name}", "info")

    # -------------------------------------------------------------- style
    def _setup_style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=(FONT, 10))

        field_bg, field_border = TINT_FIELD, TINT_BORDER
        s.configure("Modern.TEntry", fieldbackground=field_bg, foreground=TEXT,
                    bordercolor=field_border, lightcolor=field_border,
                    darkcolor=field_border, padding=8, insertcolor=TEXT)
        s.map("Modern.TEntry", bordercolor=[("focus", PRIMARY)],
              lightcolor=[("focus", PRIMARY)], darkcolor=[("focus", PRIMARY)])

        s.configure("Modern.TCombobox", fieldbackground=field_bg, background=TINT_HEAD,
                    foreground=TEXT, bordercolor=field_border, lightcolor=field_border,
                    darkcolor=field_border, arrowcolor=PRIMARY, padding=8)
        s.map("Modern.TCombobox", fieldbackground=[("readonly", field_bg)],
              bordercolor=[("focus", PRIMARY)], lightcolor=[("focus", PRIMARY)],
              darkcolor=[("focus", PRIMARY)])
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
                           ("books", "📘    Books"), ("issue", "🔄    Issue / Return")]:
            b = NavButton(side, label, lambda k=key: self.show(k))
            b.pack(fill="x", pady=2)
            self.nav[key] = b
        tk.Label(side, text="Built with Python & Tkinter", bg=SIDEBAR, fg=SIDE_FOOT,
                 font=(FONT, 8)).pack(side="bottom", pady=18)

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
        tk.Label(parent, text=label.upper(), bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(14, 4))
        e = ttk.Entry(parent, textvariable=var, style="Modern.TEntry", width=30,
                      font=(FONT, 10))
        e.pack(fill="x")
        return e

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
        self._toast = tk.Label(self, text=f"{icon}   {message}", bg=colour, fg="white",
                               font=(FONT, 10, "bold"), padx=20, pady=12)
        self._toast.place(relx=1.0, rely=1.0, x=-28, y=-28, anchor="se")
        self._toast.lift()
        self._toast_job = self.after(3200, self._hide_toast)

    def _hide_toast(self):
        if self._toast is not None:
            self._toast.destroy()
            self._toast = None

    def done(self, message, icon, colour):
        self.toast(message, "success")
        self.activity.insert(0, (datetime.now().strftime("%I:%M %p"), icon, message, colour))
        del self.activity[50:]

    # -------------------------------------------------------------- dashboard
    def _build_dashboard(self, page):
        for i in range(4):
            page.columnconfigure(i, weight=1, uniform="stat")
        page.rowconfigure(1, weight=1)
        tiles = [("students", "🎓", "Students registered", SIDEBAR),
                 ("titles", "📘", "Book titles", PRIMARY),
                 ("copies", "✅", "Copies available", MOSS),
                 ("issued", "📤", "Books issued", LIME)]
        for i, (key, icon, caption, colour) in enumerate(tiles):
            ink = _ink(colour)
            sub = _lerp(colour, ink, 0.85 if ink == "#ffffff" else 0.7)
            tile = tk.Frame(page, bg=colour, padx=22, pady=18)
            tile.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0 if i == 3 else 8))
            tk.Label(tile, text=icon, bg=colour, fg=ink, font=(FONT, 20)).pack(anchor="w")
            self.stat[key] = tk.StringVar(value="0")
            tk.Label(tile, textvariable=self.stat[key], bg=colour, fg=ink,
                     font=(FONT, 32, "bold")).pack(anchor="w")
            tk.Label(tile, text=caption, bg=colour, fg=sub,
                     font=(FONT, 10)).pack(anchor="w")

        low = tk.Frame(page, bg=BG)
        low.grid(row=1, column=0, columnspan=4, sticky="nsew", pady=(22, 0))
        low.columnconfigure(0, weight=3)
        low.columnconfigure(1, weight=2)
        low.rowconfigure(0, weight=1)

        feed = make_card(low, padx=24, pady=20)
        feed.grid(row=0, column=0, sticky="nsew", padx=(0, 11))
        self._title(feed, "Recent activity", "Everything you do shows up here")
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
        self.stat["students"].set(len(self.students))
        self.stat["titles"].set(len(self.books))
        self.stat["copies"].set(sum(b["copies"] for b in self.books))
        self.stat["issued"].set(sum(len(s["books"]) for s in self.students))

        for w in self.feed_body.winfo_children():
            w.destroy()
        if not self.activity:
            tk.Label(self.feed_body, text="Nothing yet. Add a student or a book,\n"
                     "or load the sample data to see it in action.",
                     bg=CARD, fg=MUTED, font=(FONT, 10), justify="left").pack(anchor="w", pady=20)
            return
        for when, icon, text, colour in self.activity[:8]:
            row = tk.Frame(self.feed_body, bg=CARD)
            row.pack(fill="x", pady=5)
            tk.Label(row, text="●", bg=CARD, fg=colour, font=(FONT, 10)).pack(side="left")
            tk.Label(row, text=f" {icon}  {text}", bg=CARD, fg=TEXT,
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
        sbox = tk.Frame(top, bg=CARD)
        sbox.pack(side="right", padx=14)
        tk.Label(sbox, text="🔍", bg=CARD, font=(FONT, 11)).pack(side="left", padx=(0, 6))
        ttk.Entry(sbox, textvariable=self.student_search, style="Modern.TEntry",
                  width=24).pack(side="left")

        wrap, self.students_tree = self._make_tree(right, [
            ("roll", "Roll No", 80), ("name", "Name", 200),
            ("class", "Class", 100), ("books", "Books Issued", 260)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))

    def add_student(self):
        name, roll_text, std = (self.s_name.get().strip(), self.s_roll.get().strip(),
                                self.s_class.get().strip())
        if not name or not roll_text or not std:
            return self.toast("Please fill in all the fields.", "warn")
        if not roll_text.isdigit():
            return self.toast("Roll number must be a number.", "error")
        roll = int(roll_text)
        if self._find_student(roll):
            return self.toast(f"Roll number {roll} already exists.", "error")
        self.students.append({"name": name, "roll": roll, "class": std, "books": []})
        for v in (self.s_name, self.s_roll, self.s_class):
            v.set("")
        self.done(f"Student {name} added", "🎓", PRIMARY)
        self.refresh_all()
        self.e_s_name.focus_set()

    def delete_student(self):
        sel = self.students_tree.selection()
        if not sel:
            return self.toast("Click a student in the table first.", "warn")
        student = self._find_student(int(sel[0]))
        if student["books"]:
            return self.toast(f"{student['name']} still has books. Return them first.", "error")
        if messagebox.askyesno("Confirm delete", f"Delete {student['name']} (Roll {student['roll']})?"):
            self.students.remove(student)
            self.done(f"Student {student['name']} deleted", "🗑", RED)
            self.refresh_all()

    def refresh_students(self):
        tree = self.students_tree
        tree.delete(*tree.get_children())
        q = self.student_search.get().strip().lower()
        shown = 0
        for st in self.students:
            if q and q not in st["name"].lower() and q not in str(st["roll"]):
                continue
            tags = ("odd",) if shown % 2 else ()
            if st["books"]:
                tags += ("active",)
            tree.insert("", "end", iid=str(st["roll"]), tags=tags,
                        values=(st["roll"], st["name"], st["class"],
                                ", ".join(st["books"]) or "-"))
            shown += 1
        total = len(self.students)
        self.students_count.set(f"{shown} of {total} shown" if q else f"{total} registered")
        if total == 0:
            self._set_empty(tree, "No students yet. Add one using the form.")
        elif shown == 0:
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
        sbox = tk.Frame(top, bg=CARD)
        sbox.pack(side="right", padx=14)
        tk.Label(sbox, text="🔍", bg=CARD, font=(FONT, 11)).pack(side="left", padx=(0, 6))
        ttk.Entry(sbox, textvariable=self.book_search, style="Modern.TEntry",
                  width=24).pack(side="left")

        wrap, self.books_tree = self._make_tree(right, [
            ("id", "Book ID", 80), ("name", "Book Name", 210), ("author", "Author", 170),
            ("copies", "Copies", 70), ("status", "Status", 110)])
        wrap.pack(fill="both", expand=True, pady=(16, 0))

    def add_book(self):
        bid, name, author, copies_text = (self.b_id.get().strip(), self.b_name.get().strip(),
                                          self.b_author.get().strip(), self.b_copies.get().strip())
        if not bid or not name or not author or not copies_text:
            return self.toast("Please fill in all the fields.", "warn")
        if not copies_text.isdigit() or int(copies_text) < 1:
            return self.toast("Copies must be a whole number of 1 or more.", "error")
        if self._find_book(bid):
            return self.toast("Book ID already exists!", "error")
        self.books.append({"id": bid, "name": name, "author": author, "copies": int(copies_text)})
        for v in (self.b_id, self.b_name, self.b_author):
            v.set("")
        self.b_copies.set("1")
        self.done(f"Book '{name}' added", "📘", MOSS)
        self.refresh_all()
        self.e_b_id.focus_set()

    def delete_book(self):
        sel = self.books_tree.selection()
        if not sel:
            return self.toast("Click a book in the table first.", "warn")
        book = self._find_book(sel[0])
        if any(book["id"] in st["books"] for st in self.students):
            return self.toast("This book is currently issued to a student.", "error")
        if messagebox.askyesno("Confirm delete", f"Delete '{book['name']}'?"):
            self.books.remove(book)
            self.done(f"Book '{book['name']}' deleted", "🗑", RED)
            self.refresh_all()

    def refresh_books(self):
        tree = self.books_tree
        tree.delete(*tree.get_children())
        q = self.book_search.get().strip().lower()
        shown = 0
        for b in self.books:
            if q and q not in b["id"].lower() and q not in b["name"].lower() \
                    and q not in b["author"].lower():
                continue
            if b["copies"] == 0:
                status, tag = "✖ Out of stock", "out"
            elif b["copies"] == 1:
                status, tag = "⚠ Last copy", "low"
            else:
                status, tag = "✔ Available", ""
            tags = (("odd",) if shown % 2 else ()) + ((tag,) if tag else ())
            tree.insert("", "end", iid=b["id"], tags=tags,
                        values=(b["id"], b["name"], b["author"], b["copies"], status))
            shown += 1
        total = len(self.books)
        self.books_count.set(f"{shown} of {total} shown" if q else f"{total} titles")
        if total == 0:
            self._set_empty(tree, "No books yet. Add one using the form.")
        elif shown == 0:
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
        self.student_combo.bind("<<ComboboxSelected>>", self.update_hint)
        self.book_combo.bind("<<ComboboxSelected>>", self.update_hint)

        tk.Label(form, textvariable=self.hint, bg=TINT_HEAD, fg=PRIMARY_DARK, justify="left",
                 anchor="w", font=(FONT, 9, "bold"), padx=12, pady=10).pack(fill="x", pady=(16, 0))
        HoverButton(form, "📤   Issue Book", self.issue_book, FOREST, FOREST_DARK).pack(fill="x", pady=(20, 8))
        HoverButton(form, "📥   Return Book", self.return_book, LIME, LIME_DARK).pack(fill="x")
        tk.Label(form, text="Tip: click a row on the right\nto fill in a return quickly.",
                 bg=CARD, fg=MUTED, font=(FONT, 9), justify="left").pack(anchor="w", pady=(16, 0))

        right = make_card(page, padx=24, pady=22)
        right.grid(row=0, column=1, sticky="nsew")
        self._title(right, "Currently issued", "Books that are out with students")
        wrap, self.issues_tree = self._make_tree(right, [
            ("roll", "Roll No", 80), ("student", "Student", 170),
            ("bid", "Book ID", 90), ("title", "Book", 240)])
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
        student, book = self._find_student(roll), self._find_book(bid)
        if bid in student["books"]:
            return self.toast(f"{student['name']} already has this book.", "error")
        if book["copies"] < 1:
            return self.toast("No copies of this book are available.", "error")
        book["copies"] -= 1
        student["books"].append(bid)
        self.done(f"'{book['name']}' issued to {student['name']}", "📤", FOREST)
        self.refresh_all()

    def return_book(self):
        roll, bid = self._selected_roll_and_book()
        if roll is None:
            return
        student, book = self._find_student(roll), self._find_book(bid)
        if bid not in student["books"]:
            return self.toast(f"{student['name']} does not have this book.", "error")
        student["books"].remove(bid)
        book["copies"] += 1
        self.done(f"'{book['name']}' returned by {student['name']}", "📥", LIME)
        self.refresh_all()

    def _pick_issue(self, _event):
        sel = self.issues_tree.selection()
        if not sel:
            return
        values = self.issues_tree.item(sel[0], "values")
        student, book = self._find_student(int(values[0])), self._find_book(str(values[2]))
        if student and book:
            self.i_student.set(f"{student['roll']} - {student['name']}")
            self.i_book.set(f"{book['id']} - {book['name']}")
            self.update_hint()

    def update_hint(self, _event=None):
        lines = []
        s, b = self.i_student.get(), self.i_book.get()
        if s:
            st = self._find_student(int(s.split(" - ")[0]))
            if st:
                n = len(st["books"])
                lines.append(f"🎓  {st['name']} has {n} book{'s' if n != 1 else ''} issued")
        if b:
            bk = self._find_book(b.split(" - ")[0])
            if bk:
                lines.append(f"📘  {bk['copies']} cop{'y' if bk['copies'] == 1 else 'ies'} available")
        self.hint.set("\n".join(lines) if lines else "Select a student and a book to see details")

    def refresh_issues(self):
        tree = self.issues_tree
        tree.delete(*tree.get_children())
        n = 0
        for st in self.students:
            for bid in st["books"]:
                book = self._find_book(bid)
                tags = ("odd",) if n % 2 else ()
                tree.insert("", "end", iid=f"{st['roll']}|{bid}", tags=tags,
                            values=(st["roll"], st["name"], bid, book["name"] if book else "?"))
                n += 1
        self._set_empty(tree, "" if n else "No books are issued right now.")

    def refresh_combos(self):
        self.student_combo["values"] = [f"{s['roll']} - {s['name']}" for s in self.students]
        self.book_combo["values"] = [f"{b['id']} - {b['name']}" for b in self.books]
        if self.i_student.get() not in self.student_combo["values"]:
            self.i_student.set("")
        if self.i_book.get() not in self.book_combo["values"]:
            self.i_book.set("")
        self.update_hint()

    # -------------------------------------------------------------- shared
    def _find_student(self, roll):
        return next((s for s in self.students if s["roll"] == roll), None)

    def _find_book(self, bid):
        return next((b for b in self.books if b["id"] == bid), None)

    def refresh_all(self):
        self.refresh_students()
        self.refresh_books()
        self.refresh_issues()
        self.refresh_combos()
        self.refresh_dashboard()

    def load_sample(self):
        if (self.students or self.books) and not messagebox.askyesno(
                "Load sample data", "This adds sample entries to your current data. Continue?"):
            return
        for name, roll, std in [("Aarav", 1, "10-A"), ("Meera", 2, "10-B"),
                                ("Rahul", 3, "11-A"), ("Sneha", 4, "11-B")]:
            if not self._find_student(roll):
                self.students.append({"name": name, "roll": roll, "class": std, "books": []})
        for bid, name, author, copies in [("B101", "Wings of Fire", "A.P.J. Abdul Kalam", 3),
                                          ("B102", "The Alchemist", "Paulo Coelho", 1),
                                          ("B103", "Malgudi Days", "R.K. Narayan", 4),
                                          ("B104", "Godan", "Munshi Premchand", 2)]:
            if not self._find_book(bid):
                self.books.append({"id": bid, "name": name, "author": author, "copies": copies})
        for roll, bid in [(1, "B101"), (2, "B102")]:
            st, bk = self._find_student(roll), self._find_book(bid)
            if st and bk and bid not in st["books"] and bk["copies"] > 0:
                bk["copies"] -= 1
                st["books"].append(bid)
        self.done("Sample data loaded", "✨", LIME)
        self.refresh_all()


if __name__ == "__main__":
    LibraryApp().mainloop()

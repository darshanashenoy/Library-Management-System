<div align="center">

# 📚 Library Management System

**A colourful desktop app (and a classic terminal version) to manage students, books, loans, due dates and fines.**

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Tkinter](https://img.shields.io/badge/GUI-Tkinter-00B3A6?style=for-the-badge)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![Version](https://img.shields.io/badge/Version-3.0-007E7A?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Completed-success?style=for-the-badge)

[Features](#-features) • [Themes](#-themes) • [Getting Started](#-getting-started) • [Configuration](#%EF%B8%8F-configuration) • [Roadmap](#%EF%B8%8F-roadmap)

</div>

---

## 📖 About

A **Library Management System** built in pure Python. It started as a menu-driven terminal program to practise **functions, data handling, and problem-solving**, and has grown into a full desktop application with a **graphical interface, a permanent database, due dates with automatic fines, and a secure librarian login**.

No external libraries. No setup headaches. Just Python.

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🔐 Secure Access
- 👤 Librarian login, created on first run
- 🔒 Passwords are salted and hashed, never stored as plain text
- 🚫 Temporary lockout after 5 wrong attempts
- 🔑 Change password and sign out any time

</td>
<td width="50%" valign="top">

### 💾 Permanent Storage
- 🗄️ All data saved in a local SQLite database
- ♻️ Nothing is lost when you close the app
- 📜 Recent activity is saved too

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎓 Students and 📘 Books
- ➕ Add, view, search and delete students
- ➕ Add, view, search and delete books
- 🚦 Stock status: available, last copy, out of stock
- 🛡️ Protection against deleting anything that is currently issued

</td>
<td width="50%" valign="top">

### 🔄 Loans, Due Dates and Fines
- 📤 Issue books with a custom loan period
- 📅 See days left or days late at a glance
- 💰 Automatic fine calculation on late returns
- 🧾 Full history of every loan, return and fine

</td>
</tr>
<tr>
<td colspan="2" valign="top">

### 🖥️ Graphical Interface
- 🏠 Dashboard with live stat tiles (including overdue books) and recent activity
- 🔍 Live search while you type
- 🎨 Two switchable colour themes
- 🔔 Pop-up notifications for every action
- ✅ Input validation with clear error messages

</td>
</tr>
</table>

---

## 🎨 Themes

Switch themes any time from **Theme** in the menu bar. Your data stays exactly as it was.

| Theme | Palette |
|-------|---------|
| 🌊 **Tropical Aqua** (default) | `#004D4D` `#007E7A` `#00B3A6` `#34DCC7` `#A6F4EA` `#E8FFFB` |
| 🫒 **Olive Luxe** | `#2B3A0A` `#4D6B17` `#7A9F2A` `#B4D658` `#D9EC9A` `#F5FAE6` |

---

## 🛠️ Tech Stack

| Technology | Purpose |
|------------|---------|
| ![Python](https://img.shields.io/badge/-Python-3776AB?logo=python&logoColor=white) | Core language and application logic |
| ![Tkinter](https://img.shields.io/badge/-Tkinter-00B3A6) | Graphical user interface |
| ![SQLite](https://img.shields.io/badge/-SQLite-003B57?logo=sqlite&logoColor=white) | Permanent data storage |

---

## 📂 Project Structure

```
📦 library-management-system
 ┣ 📜 library_management_system.py   # Terminal version (simple, in-memory)
 ┣ 📜 library_management_gui.py      # GUI version (database, login, fines)
 ┗ 🗄️ library.db                     # Created automatically on first run
```

---

## 🚀 Getting Started

### Prerequisites
- Python 3.8 or higher ([download here](https://www.python.org/downloads/))
- Tkinter (comes with Python on Windows and macOS)

> 🐧 **Linux users:** if you get a `No module named tkinter` error, install it with
> `sudo apt install python3-tk`

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/your-username/your-repo.git

# 2. Move into the project folder
cd your-repo

# 3. Run the GUI version
python library_management_gui.py

# ...or the terminal version
python library_management_system.py
```

### First run

1. The app asks you to **create a librarian account** (username and password of at least 6 characters).
2. From then on, you **sign in** with that account.
3. Click **✨ Load sample data** on the dashboard to try the app with example students, books, an overdue loan and a late return.

---

## ⚙️ Configuration

Open `library_management_gui.py` and edit these values at the top of the file:

| Setting | Default | Meaning |
|---------|---------|---------|
| `LOAN_DAYS` | `14` | Default loan period in days |
| `FINE_PER_DAY` | `2` | Fine charged for each day a book is late |
| `CURRENCY` | `₹` | Currency symbol shown in fines |

---

## 🖥️ Terminal Version Preview

```
==================================================
      Welcome to Central Library
        Library Management System
==================================================
Menu:
    1. Add Student
    2. Add Book
    3. Issue Book
    4. Return Book
    5. Display Students
    6. Display Books
    7. Search Student
    8. Search Book
    9. Delete Student
    10. Exit
```

> The terminal version is the simple first version. It keeps data in memory only, so the GUI version is the recommended one.

---

## 🎯 What I Learned

- Structuring a program with **reusable functions**
- Managing data with Python's built-in data structures
- Building **menu-driven** interfaces with loops and conditionals
- Designing a **GUI with Tkinter** using event-driven programming
- Storing and querying data with **SQLite**
- Calculating **dates, due dates and fines** with Python's `datetime`
- Securing logins with **salted password hashing**
- Validating user input and handling errors gracefully
- Building a **theme system** with colour palettes

---

## 🗺️ Roadmap

- [x] Build a GUI with Tkinter
- [x] Add input validation and error handling
- [x] Add multiple colour themes
- [x] Save data permanently using SQLite
- [x] Add due dates and fine calculation
- [x] Add user login for librarian access

---

## 📌 Project Status

✅ **Version 3.0 completed** as a personal learning project.

---

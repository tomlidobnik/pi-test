#!/usr/bin/env python3
"""
EventFest POS System - Tkinter version for Raspberry Pi
Replicated from EventFest d.o.o. POS interface
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import json

# ─── CONFIG ────────────────────────────────────────────────────────────────────
FONT_MAIN = ("Arial", 11, "bold")
FONT_SMALL = ("Arial", 9)
FONT_LARGE = ("Arial", 14, "bold")
FONT_PRICE = ("Arial", 10)
FONT_TITLE = ("Arial", 12, "bold")
FONT_HEADER = ("Arial", 10)

BG_MAIN = "#d4d0c8"  # Windows XP grey
BG_TABLE = "#ffffcc"  # Light yellow table area
BG_HEADER = "#003399"  # Blue title bar
FG_HEADER = "white"
BTN_ACTIVE = "#316ac5"

# Categories and their colors
CATEGORIES = [
    ("BAR", "#ffff00"),  # Yellow
    ("BOAT", "#ff69b4"),  # Hot pink
    ("PIJAČA", "#00ced1"),  # Teal
    ("PIJAČA 1L.", "#ff6347"),  # Tomato red
    ("VSTOPNINA", "#90ee90"),  # Light green
]

# Products per category  {category: [(name, price, color), ...]}
PRODUCTS = {
    "BAR": [
        ("Jegermaister 0,03l.", 4.00, "#ffb6c1"),
        ("Borovničke 0,03l.", 3.50, "#deb887"),
        ("Jager-cola", 4.50, "#f5f5dc"),
        ("Vodka 0,03l.", 3.50, "#d2b48c"),
        ("Juice-vodka", 4.00, "#ffe4b5"),
        ("Shanky 0,03l.", 4.00, "#ffff00"),
        ("Gin-tonic", 4.00, "#90ee90"),
        ("Energy-vodka", 4.50, "#00ced1"),
        ("Jack-cola", 4.50, "#ff4444"),
        ("Jack daniels 0,03l.", 4.00, "#ff6347"),
        ("Gin 0,03l.", 3.50, "#afeeee"),
    ],
    "BOAT": [
        ("Pivo 0,5l.", 3.50, "#f0e68c"),
        ("Radler 0,5l.", 3.50, "#98fb98"),
        ("Vino rdeče", 4.00, "#dc143c"),
        ("Vino belo", 4.00, "#fffacd"),
        ("Penina", 5.00, "#ffd700"),
        ("Sok", 2.50, "#ff8c00"),
        ("Voda 0,5l.", 2.00, "#87ceeb"),
    ],
    "PIJAČA": [
        ("Pivo 0,3l.", 2.50, "#f0e68c"),
        ("Pivo 0,5l.", 3.50, "#ffd700"),
        ("Bezalkoholno", 2.50, "#90ee90"),
        ("Cola 0,25l.", 2.00, "#8b0000"),
        ("Fanta", 2.00, "#ff8c00"),
        ("Sprite", 2.00, "#90ee90"),
        ("Voda", 2.00, "#87ceeb"),
        ("Kava", 2.00, "#8b4513"),
        ("Čaj", 2.00, "#ffe4b5"),
        ("Topla čokolada", 2.50, "#5c4033"),
    ],
    "PIJAČA 1L.": [
        ("Pivo 1l.", 6.00, "#f0e68c"),
        ("Sok 1l.", 4.00, "#ff8c00"),
        ("Voda 1l.", 3.50, "#87ceeb"),
        ("Vino 0,75l.", 8.00, "#dc143c"),
    ],
    "VSTOPNINA": [
        ("Vstopnina Splošna", 10.00, "#90ee90"),
        ("Vstopnina VIP", 20.00, "#ffd700"),
        ("Vstopnina Popust", 7.00, "#98fb98"),
    ],
}


# ─── ORDER MODEL ───────────────────────────────────────────────────────────────
class Order:
    def __init__(self):
        self.items = []  # [{name, price, qty, total}]
        self.table = "0000"
        self.waiter = "05"

    def add(self, name, price):
        for item in self.items:
            if item["name"] == name:
                item["qty"] += 1
                item["total"] = round(item["qty"] * item["price"], 2)
                return
        self.items.append({"name": name, "price": price, "qty": 1, "total": price})

    def remove_selected(self, idx):
        if 0 <= idx < len(self.items):
            if self.items[idx]["qty"] > 1:
                self.items[idx]["qty"] -= 1
                self.items[idx]["total"] = round(
                    self.items[idx]["qty"] * self.items[idx]["price"], 2
                )
            else:
                self.items.pop(idx)

    def total(self):
        return round(sum(i["total"] for i in self.items), 2)

    def clear(self):
        self.items = []


# ─── MAIN APP ──────────────────────────────────────────────────────────────────
class EventFestPOS(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("EventFest d.o.o.")
        self.configure(bg=BG_MAIN)
        # Fullscreen-ish for Raspberry Pi touchscreen (800x480 or 1024x600)
        # Change to self.attributes("-fullscreen", True) for real kiosk mode
        # self.geometry("1280x720")
        # self.resizable(True, True)

        self.order = Order()
        self.current_cat = tk.StringVar(value=CATEGORIES[0][0])
        self.selected_row = tk.IntVar(value=-1)

        self._build_ui()
        self._switch_category(CATEGORIES[0][0])
        self.attributes("-fullscreen", True)

    # ── TOP BAR ────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_topbar()
        self._build_body()
        self._build_statusbar()

    def _build_topbar(self):
        bar = tk.Frame(self, bg=BG_HEADER, height=30)
        bar.pack(fill="x")
        bar.pack_propagate(False)
        now = datetime.now().strftime("%d.%m.%Y")
        tk.Label(
            bar,
            text=f"EventFest d.o.o.  ::  {now}",
            bg=BG_HEADER,
            fg=FG_HEADER,
            font=FONT_TITLE,
        ).pack(side="left", padx=8)

    # ── BODY (left panel + right panel) ─────────────────────────────────────────
    def _build_body(self):
        body = tk.Frame(self, bg=BG_MAIN)
        body.pack(fill="both", expand=True)

        self._build_left(body)
        self._build_right(body)

    # ── LEFT PANEL ─────────────────────────────────────────────────────────────
    def _build_left(self, parent):
        left = tk.Frame(parent, bg=BG_MAIN, width=560)
        left.pack(side="left", fill="both", expand=False, padx=4, pady=4)
        left.pack_propagate(False)

        # Sub-header info
        info = tk.Frame(left, bg=BG_MAIN)
        info.pack(fill="x")
        tk.Label(
            info,
            text=f"Blagajna :: Strežba {self.order.waiter} :: "
            f"datum :: {datetime.now().strftime('%d.%m.%Y')} "
            f"za  Omizje ::{self.order.table}",
            bg=BG_MAIN,
            font=FONT_SMALL,
        ).pack(side="left", padx=4)

        # Toolbar row
        self._build_toolbar(left)

        # Category bar
        self._build_catbar(left)

        # Product grid (scrollable)
        self.prod_frame = tk.Frame(left, bg="#808080", bd=2, relief="sunken")
        self.prod_frame.pack(fill="both", expand=True, pady=4)

        # Bottom product strip (quick access)
        self._build_quickstrip(left)

    def _build_toolbar(self, parent):
        tb = tk.Frame(parent, bg=BG_MAIN)
        tb.pack(fill="x", pady=2)

        def btn(text, cmd=None, **kw):
            b = tk.Button(
                tb,
                text=text,
                font=FONT_SMALL,
                relief="raised",
                bd=2,
                bg=BG_MAIN,
                command=cmd or (lambda: None),
                **kw,
            )
            b.pack(side="left", padx=1)
            return b

        btn("Naročilo Kuhinja-Pult", width=18)
        btn("Dobavnica [sledi račun]", width=18)
        btn("Prenesi iz dobavnice", width=16)

        # Fraction display
        frac = tk.Frame(parent, bg=BG_MAIN)
        frac.pack(fill="x")
        tk.Label(frac, text="1/2", bg=BG_MAIN, font=FONT_LARGE).pack(
            side="left", padx=8
        )
        tk.Label(frac, text="1/4  Lastna Raba", bg=BG_MAIN, font=FONT_SMALL).pack(
            side="left"
        )

    def _build_catbar(self, parent):
        bar = tk.Frame(parent, bg=BG_MAIN)
        bar.pack(fill="x", pady=2)
        self.cat_buttons = {}
        for name, color in CATEGORIES:
            b = tk.Button(
                bar,
                text=name,
                bg=color,
                font=FONT_MAIN,
                relief="raised",
                bd=3,
                padx=8,
                pady=12,
                command=lambda n=name: self._switch_category(n),
            )
            b.pack(side="left", padx=2)
            self.cat_buttons[name] = b
        # Blank extra slot
        tk.Button(
            bar, text="", bg="white", relief="raised", bd=3, padx=8, pady=12
        ).pack(side="left", padx=2)

    def _build_quickstrip(self, parent):
        """Bottom strip with first N products of current category."""
        self.strip_frame = tk.Frame(parent, bg=BG_MAIN, height=80)
        self.strip_frame.pack(fill="x", pady=2)
        self.strip_frame.pack_propagate(False)

    def _switch_category(self, cat_name):
        self.current_cat.set(cat_name)
        # Highlight selected category
        for name, (btn) in self.cat_buttons.items():
            btn.config(relief="sunken" if name == cat_name else "raised")

        # Rebuild product grid
        for w in self.prod_frame.winfo_children():
            w.destroy()

        prods = PRODUCTS.get(cat_name, [])
        cols = 5
        for i, (name, price, color) in enumerate(prods):
            r, c = divmod(i, cols)
            label = f"{name}\n[{price:.2f}]"
            b = tk.Button(
                self.prod_frame,
                text=label,
                bg=color,
                font=FONT_SMALL,
                relief="raised",
                bd=2,
                wraplength=95,
                justify="center",
                command=lambda n=name, p=price: self._add_item(n, p),
            )
            b.grid(row=r, column=c, padx=3, pady=3, sticky="nsew", ipadx=4, ipady=8)

        for c in range(cols):
            self.prod_frame.columnconfigure(c, weight=1)

        # Rebuild quick strip (first 11 products)
        for w in self.strip_frame.winfo_children():
            w.destroy()
        strip_prods = prods[:11]
        for name, price, color in strip_prods:
            label = f"{name}\n[{price:.2f}]"
            b = tk.Button(
                self.strip_frame,
                text=label,
                bg=color,
                font=("Arial", 8),
                relief="raised",
                bd=2,
                wraplength=85,
                justify="center",
                command=lambda n=name, p=price: self._add_item(n, p),
            )
            b.pack(side="left", padx=2, pady=2, fill="y")

    # ── RIGHT PANEL ────────────────────────────────────────────────────────────
    def _build_right(self, parent):
        right = tk.Frame(parent, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True, padx=4, pady=4)

        # Top action buttons
        self._build_action_buttons(right)

        # Order table
        self._build_order_table(right)

        # Bottom action buttons
        self._build_bottom_actions(right)

    def _build_action_buttons(self, parent):
        row = tk.Frame(parent, bg=BG_MAIN)
        row.pack(fill="x", pady=4)

        # Total display
        self.total_var = tk.StringVar(value="0,00")
        tk.Label(
            row,
            textvariable=self.total_var,
            font=("Arial", 22, "bold"),
            bg=BG_MAIN,
            width=10,
            anchor="e",
        ).pack(side="left", padx=8)

        # Omizja button
        btn_omizja = tk.Button(
            row,
            text="Omizja",
            bg=BG_MAIN,
            font=FONT_MAIN,
            relief="raised",
            bd=3,
            padx=10,
            pady=10,
            command=self._change_table,
        )
        btn_omizja.pack(side="left", padx=6)

        # Račun button (highlighted)
        btn_racun = tk.Button(
            row,
            text="Račun",
            bg="#004080",
            fg="white",
            font=("Arial", 13, "bold"),
            relief="raised",
            bd=3,
            padx=16,
            pady=10,
            command=self._print_bill,
        )
        btn_racun.pack(side="left", padx=6)

        # Back arrow
        tk.Button(
            row,
            text="←",
            font=("Arial", 16, "bold"),
            bg=BG_MAIN,
            relief="raised",
            bd=3,
            padx=10,
            pady=8,
            command=self._remove_selected,
        ).pack(side="left", padx=4)

    def _build_order_table(self, parent):
        cols = (
            "Koda",
            "Naziv artikla",
            "Količina",
            "Cena",
            "##",
            "Znesek",
            "Popust",
            "DDV",
        )
        frame = tk.Frame(parent, bg=BG_MAIN)
        frame.pack(fill="both", expand=True)

        # Header
        hdr = tk.Frame(frame, bg=BG_MAIN)
        hdr.pack(fill="x")
        widths = [50, 220, 70, 70, 40, 80, 70, 60]
        for col, w in zip(cols, widths):
            tk.Label(
                hdr,
                text=col,
                font=FONT_HEADER,
                bg=BG_MAIN,
                width=w // 8,
                anchor="w",
                bd=1,
                relief="groove",
            ).pack(side="left", ipadx=2)

        # Treeview
        style = ttk.Style()
        style.configure(
            "POS.Treeview",
            background=BG_TABLE,
            fieldbackground=BG_TABLE,
            rowheight=24,
            font=FONT_SMALL,
        )
        style.configure("POS.Treeview.Heading", font=FONT_HEADER)

        self.tree = ttk.Treeview(
            frame,
            columns=cols,
            show="headings",
            style="POS.Treeview",
            selectmode="browse",
        )
        for col, w in zip(cols, widths):
            self.tree.heading(col, text=col)
            self.tree.column(
                col,
                width=w,
                anchor="w" if col == "Naziv artikla" else "center",
                minwidth=30,
            )

        vsb = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="left", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self._on_row_select)

    def _build_bottom_actions(self, parent):
        row = tk.Frame(parent, bg=BG_MAIN)
        row.pack(fill="x", pady=6)

        actions = [
            ("Vpis Količine", self._qty_dialog),
            ("From Art", lambda: None),
            ("↑", lambda: None),
            ("↓", lambda: None),
        ]
        for text, cmd in actions:
            tk.Button(
                row,
                text=text,
                font=FONT_MAIN,
                bg=BG_MAIN,
                relief="raised",
                bd=2,
                padx=12,
                pady=6,
                command=cmd,
            ).pack(side="left", padx=4)

        # Clear button
        tk.Button(
            row,
            text="🗑 Briši vse",
            font=FONT_MAIN,
            bg="#cc0000",
            fg="white",
            relief="raised",
            bd=2,
            padx=12,
            pady=6,
            command=self._clear_order,
        ).pack(side="right", padx=4)

    # ── STATUS BAR ─────────────────────────────────────────────────────────────
    def _build_statusbar(self):
        sb = tk.Frame(self, bg="#808080", height=22)
        sb.pack(fill="x", side="bottom")
        sb.pack_propagate(False)
        self.status_var = tk.StringVar(value="Pripravljeno")
        tk.Label(
            sb,
            textvariable=self.status_var,
            bg="#808080",
            fg="white",
            font=FONT_SMALL,
            anchor="w",
        ).pack(side="left", padx=6)
        now_str = datetime.now().strftime("%H:%M")
        tk.Label(
            sb, text=f"SL  {now_str}", bg="#808080", fg="white", font=FONT_SMALL
        ).pack(side="right", padx=6)

    # ── ACTIONS ────────────────────────────────────────────────────────────────
    def _add_item(self, name, price):
        self.order.add(name, price)
        self._refresh_table()
        self.status_var.set(f"Dodano: {name} – {price:.2f} €")

    def _refresh_table(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for idx, item in enumerate(self.order.items):
            koda = f"{idx+1:04d}"
            self.tree.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    koda,
                    item["name"],
                    item["qty"],
                    f"{item['price']:.2f}",
                    "",
                    f"{item['total']:.2f}",
                    "",
                    "22%",
                ),
            )
        self.total_var.set(f"{self.order.total():.2f}".replace(".", ","))

    def _on_row_select(self, _event):
        sel = self.tree.selection()
        if sel:
            self.selected_row.set(int(sel[0]))

    def _remove_selected(self):
        idx = self.selected_row.get()
        if idx >= 0:
            self.order.remove_selected(idx)
            self.selected_row.set(-1)
            self._refresh_table()

    def _clear_order(self):
        if messagebox.askyesno("Briši", "Res želite pobrisati celotno naročilo?"):
            self.order.clear()
            self._refresh_table()
            self.status_var.set("Naročilo pobrisano.")

    def _print_bill(self):
        if not self.order.items:
            messagebox.showinfo("Račun", "Ni artiklov za račun.")
            return
        lines = [
            f"{'=' * 38}",
            f"  EventFest d.o.o.",
            f"  Omizje: {self.order.table}   Strežba: {self.order.waiter}",
            f"  {datetime.now().strftime('%d.%m.%Y  %H:%M')}",
            f"{'=' * 38}",
        ]
        for item in self.order.items:
            lines.append(
                f"  {item['name']:<22} {item['qty']:>2}x {item['price']:>5.2f}  ="
                f"  {item['total']:>6.2f} €"
            )
        lines += [
            f"{'-' * 38}",
            f"  SKUPAJ:              {self.order.total():>10.2f} €",
            f"{'=' * 38}",
        ]
        bill_text = "\n".join(lines)
        win = tk.Toplevel(self)
        win.title("Račun")
        win.geometry("420x400")
        win.configure(bg="white")
        txt = tk.Text(win, font=("Courier", 11), bg="white", bd=0)
        txt.insert("1.0", bill_text)
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        tk.Button(
            win,
            text="Zapri",
            command=win.destroy,
            bg=BG_MAIN,
            font=FONT_MAIN,
            padx=20,
            pady=6,
        ).pack(pady=6)
        self.order.clear()
        self._refresh_table()
        self.status_var.set("Račun izdan.")

    def _change_table(self):
        win = tk.Toplevel(self)
        win.title("Omizje")
        win.geometry("300x180")
        win.configure(bg=BG_MAIN)
        tk.Label(win, text="Vnesite številko omizja:", bg=BG_MAIN, font=FONT_MAIN).pack(
            pady=16
        )
        entry = tk.Entry(win, font=FONT_LARGE, width=10, justify="center")
        entry.insert(0, self.order.table)
        entry.pack(pady=4)

        def confirm():
            self.order.table = entry.get().zfill(4)
            self.status_var.set(f"Omizje: {self.order.table}")
            win.destroy()

        tk.Button(
            win,
            text="Potrdi",
            command=confirm,
            bg=BG_MAIN,
            font=FONT_MAIN,
            padx=20,
            pady=6,
        ).pack(pady=12)

    def _qty_dialog(self):
        sel = self.selected_row.get()
        if sel < 0 or sel >= len(self.order.items):
            messagebox.showinfo("Vpis Količine", "Najprej izberite artikel.")
            return
        item = self.order.items[sel]
        win = tk.Toplevel(self)
        win.title("Vpis Količine")
        win.geometry("280x160")
        win.configure(bg=BG_MAIN)
        tk.Label(
            win,
            text=f"Količina za: {item['name']}",
            bg=BG_MAIN,
            font=FONT_MAIN,
            wraplength=260,
        ).pack(pady=10)
        entry = tk.Entry(win, font=FONT_LARGE, width=8, justify="center")
        entry.insert(0, str(item["qty"]))
        entry.pack(pady=4)

        def confirm():
            try:
                qty = int(entry.get())
                if qty <= 0:
                    self.order.items.pop(sel)
                else:
                    item["qty"] = qty
                    item["total"] = round(qty * item["price"], 2)
                self._refresh_table()
                win.destroy()
            except ValueError:
                messagebox.showerror("Napaka", "Vnesite veljavno število.")

        tk.Button(
            win,
            text="Potrdi",
            command=confirm,
            bg=BG_MAIN,
            font=FONT_MAIN,
            padx=20,
            pady=6,
        ).pack(pady=8)


# ─── ENTRY POINT ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = EventFestPOS()
    app.mainloop()

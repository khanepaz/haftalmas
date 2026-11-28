# -*- coding: utf-8 -*-
"""Canvas-drawn pivot table: colour scales, inline bars, delta vs total, sorting, selection.

The table never decides the numbers itself - the page hands it columns and rows, so the table
and the charts always show exactly the same values.
"""
from __future__ import print_function, unicode_literals

import tkinter as tk
from tkinter import ttk

from .charts import (BG, PANEL, PANEL2, ACCENT, TEXT, MUTED, GRID, BAD, GOOD, WARN, FONT, FONT_SMALL,
                     FONT_BOLD, ramp, edge_for)


def _rgb(h):
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def blend(c1, c2, a):
    """a = 0 -> c1, a = 1 -> c2."""
    r1, g1, b1 = _rgb(c1)
    r2, g2, b2 = _rgb(c2)
    return "#%02x%02x%02x" % (int(r1 + (r2 - r1) * a), int(g1 + (g2 - g1) * a), int(b1 + (b2 - b1) * a))


class PivotTable(tk.Frame):
    """Column dict keys: key, title, kind ('label'|'num'), dec, better (None|'low'|'high'),
    heat (bool), accent (bool), badge (text), color (header chip colour), fmt (optional callable).
    Row dict keys: key (unique label), color (optional swatch), values ({column key: number or None})."""

    ROW_H = 26
    HEAD_H = 34

    def __init__(self, parent, visible_rows=7, on_select=None, on_hover=None, on_sort=None):
        tk.Frame.__init__(self, parent, bg=BG)
        self.on_select, self.on_hover, self.on_sort = on_select, on_hover, on_sort
        self.columns, self.rows, self.total = [], [], None
        self._order = []
        self.sort_key, self.sort_desc = None, False
        self.selected, self.hover = None, None
        self._xs = [0]
        self._stats = {}
        self.head = tk.Canvas(self, height=self.HEAD_H, bg=PANEL2, highlightthickness=0)
        self.body = tk.Canvas(self, height=visible_rows * self.ROW_H, bg=PANEL, highlightthickness=0)
        self.foot = tk.Canvas(self, height=self.ROW_H + 2, bg=PANEL2, highlightthickness=0)
        self.hbar = ttk.Scrollbar(self, orient="horizontal", command=self._xview)
        self.vbar = ttk.Scrollbar(self, orient="vertical", command=self.body.yview)
        self.body.configure(xscrollcommand=self._on_x, yscrollcommand=self.vbar.set)
        self.head.grid(row=0, column=0, sticky="ew")
        self.body.grid(row=1, column=0, sticky="nsew")
        self.vbar.grid(row=1, column=1, sticky="ns")
        self.foot.grid(row=2, column=0, sticky="ew")
        self.hbar.grid(row=3, column=0, sticky="ew")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self.head.bind("<Button-1>", self._on_head_click)
        self.body.bind("<Motion>", self._on_motion)
        self.body.bind("<Leave>", self._on_leave)
        self.body.bind("<Button-1>", self._on_click)
        for cv in (self.head, self.body, self.foot):
            cv.bind("<MouseWheel>", self._wheel)
            cv.bind("<Button-4>", lambda e: self.body.yview_scroll(-2, "units"))
            cv.bind("<Button-5>", lambda e: self.body.yview_scroll(2, "units"))
            cv.bind("<Shift-MouseWheel>", lambda e: self._xview("scroll", int(-e.delta / 60), "units"))
        self.bind("<Configure>", lambda e: self.render())

    # -------------------------------------------------------------- data
    def set_data(self, columns, rows, total=None):
        self.columns, self.rows, self.total = columns, rows, total
        self.body.configure(height=max(3, min(len(rows), 8)) * self.ROW_H)     # fit the number of rows
        for c in self.columns:
            if c.get("fmt") is None and c.get("kind") != "label":
                dec = c.get("dec", 1)
                c["fmt"] = (lambda d: (lambda v: u"-" if v is None else u"%.*f" % (d, v)))(dec)
        self._stats = {}
        for c in self.columns:
            if c.get("kind") == "num":
                vals = [r["values"].get(c["key"]) for r in rows if r["values"].get(c["key"]) is not None]
                self._stats[c["key"]] = (min(vals), max(vals)) if vals else (0.0, 0.0)
            c["width"] = self._auto_width(c)
        if self.sort_key not in [c["key"] for c in columns]:
            self.sort_key = None
        if self.selected not in [r["key"] for r in rows]:
            self.selected = None
        self._apply_sort()
        self.render()

    def _auto_width(self, c):
        if c.get("kind") == "label":
            longest = max([len(r["key"]) for r in self.rows] + [len(c["title"]), 3])
            return min(max(longest * 7 + 46, 150), 260)
        texts = [c["fmt"](r["values"].get(c["key"])) for r in self.rows]
        longest = max([len(t) for t in texts] + [len(c["title"]) + (3 if c.get("badge") else 0)])
        w = longest * 7 + 30
        if c.get("accent"):
            w += 54          # room for the delta-vs-total mark
        return max(w, 74)

    def _apply_sort(self):
        idx = list(range(len(self.rows)))
        if self.sort_key:
            key = self.sort_key
            col = [c for c in self.columns if c["key"] == key][0]
            if col.get("kind") == "label":
                idx.sort(key=lambda i: self.rows[i]["key"].lower(), reverse=self.sort_desc)
            else:
                have = [i for i in idx if self.rows[i]["values"].get(key) is not None]
                none = [i for i in idx if self.rows[i]["values"].get(key) is None]
                have.sort(key=lambda i: self.rows[i]["values"][key], reverse=self.sort_desc)
                idx = have + none
        self._order = idx

    def order_labels(self):
        return [self.rows[i]["key"] for i in self._order]

    def tsv(self):
        lines = [u"\t".join(c["title"] for c in self.columns)]
        for i in self._order:
            r = self.rows[i]
            lines.append(u"\t".join([r["key"]] + [c["fmt"](r["values"].get(c["key"])) for c in self.columns[1:]]))
        if self.total is not None:
            lines.append(u"\t".join([u"All"] + [c["fmt"](self.total.get(c["key"])) for c in self.columns[1:]]))
        return u"\n".join(lines)

    # -------------------------------------------------------------- selection (programmatic + user)
    def set_hover(self, label):
        if label != self.hover:
            self.hover = label
            self.render()

    def select(self, label, notify=True):
        self.selected = None if label == self.selected else label
        self.render()
        if notify and self.on_select:
            self.on_select(self.selected)

    # -------------------------------------------------------------- scrolling
    def _xview(self, *args):
        for cv in (self.head, self.body, self.foot):
            cv.xview(*args)

    def _on_x(self, first, last):
        self.hbar.set(first, last)
        self.head.xview_moveto(first)
        self.foot.xview_moveto(first)

    def _wheel(self, e):
        self.body.yview_scroll(int(-e.delta / 60) or (-1 if e.delta > 0 else 1), "units")

    # -------------------------------------------------------------- events
    def _col_at(self, canvas_x):
        for i in range(len(self._xs) - 1):
            if self._xs[i] <= canvas_x < self._xs[i + 1]:
                return i
        return None

    def _row_at(self, widget_y):
        i = int(self.body.canvasy(widget_y) // self.ROW_H)
        return i if 0 <= i < len(self._order) else None

    def _on_head_click(self, e):
        ci = self._col_at(self.head.canvasx(e.x))
        if ci is None:
            return
        col = self.columns[ci]
        want_desc = col.get("kind") != "label"
        if self.sort_key != col["key"]:
            self.sort_key, self.sort_desc = col["key"], want_desc
        elif self.sort_desc == want_desc:
            self.sort_desc = not want_desc
        else:
            self.sort_key = None
        self._apply_sort()
        self.render()
        if self.on_sort:
            self.on_sort()

    def _on_motion(self, e):
        ri = self._row_at(e.y)
        label = self.rows[self._order[ri]]["key"] if ri is not None else None
        if label != self.hover:
            self.hover = label
            self.render()
            if self.on_hover:
                self.on_hover(label)

    def _on_leave(self, e):
        if self.hover is not None:
            self.hover = None
            self.render()
            if self.on_hover:
                self.on_hover(None)

    def _on_click(self, e):
        ri = self._row_at(e.y)
        if ri is not None:
            self.select(self.rows[self._order[ri]]["key"])

    # -------------------------------------------------------------- drawing
    def render(self):
        cols = self.columns
        for cv in (self.head, self.body, self.foot):
            cv.delete("all")
        if not cols:
            return
        avail = max(self.winfo_width() - 24, 300)
        widths = [c["width"] for c in cols]
        if sum(widths) < avail:
            widths[0] += avail - sum(widths)
        xs = [0]
        for w in widths:
            xs.append(xs[-1] + w)
        self._xs = xs
        tw = xs[-1]
        n = len(self._order)
        self.head.configure(scrollregion=(0, 0, tw, self.HEAD_H))
        self.body.configure(scrollregion=(0, 0, tw, max(n * self.ROW_H, 1)))
        self.foot.configure(scrollregion=(0, 0, tw, self.ROW_H + 2))
        self._draw_head(xs)
        if n == 0:
            self.body.create_text(avail / 2.0, 40, text=u"No data", fill=MUTED, font=FONT)
        for pos, i in enumerate(self._order):
            self._draw_row(self.body, xs, pos * self.ROW_H, self.rows[i], pos)
        if self.total is not None:
            self._draw_row(self.foot, xs, 1, {"key": u"All", "values": self.total, "color": None}, 0, total=True)

    def _draw_head(self, xs):
        for ci, c in enumerate(self.columns):
            x0, x1 = xs[ci], xs[ci + 1]
            if c.get("accent"):
                self.head.create_rectangle(x0, 0, x1, self.HEAD_H, fill=blend(PANEL2, ACCENT, 0.22), outline="")
            tx = x0 + 10
            if c.get("badge"):
                bw = 9 * len(c["badge"]) + 7
                self.head.create_rectangle(tx, 9, tx + bw, 25, fill=ACCENT, outline="")
                self.head.create_text(tx + bw / 2.0, 17, text=c["badge"], fill="#04222a", font=FONT_BOLD)
                tx += bw + 6
            if c.get("color"):
                self.head.create_rectangle(tx, 11, tx + 10, 21, fill=c["color"], outline=edge_for(c["color"]))
                tx += 15
            arrow = u""
            if self.sort_key == c["key"]:
                arrow = u"  \u25bc" if self.sort_desc else u"  \u25b2"
            if c.get("kind") == "label":
                self.head.create_text(tx, 17, text=c["title"] + arrow, anchor="w", fill=ACCENT, font=FONT_BOLD)
            else:
                self.head.create_text(x1 - 10, 17, text=c["title"] + arrow, anchor="e",
                                      fill=ACCENT if not c.get("accent") else TEXT, font=FONT_BOLD)
            self.head.create_line(x1, 4, x1, self.HEAD_H - 4, fill=GRID)

    def _draw_row(self, cv, xs, y, row, pos, total=False):
        key = row["key"]
        if total:
            bg = PANEL2
        elif key == self.selected:
            bg = blend(PANEL, ACCENT, 0.24)
        elif key == self.hover:
            bg = blend(PANEL, TEXT, 0.10)
        else:
            bg = PANEL if pos % 2 == 0 else blend(PANEL, TEXT, 0.03)
        cv.create_rectangle(0, y, xs[-1], y + self.ROW_H, fill=bg, outline="")
        if key == self.selected and not total:
            cv.create_rectangle(0, y, 3, y + self.ROW_H, fill=ACCENT, outline="")
        cy = y + self.ROW_H / 2.0
        font = FONT_BOLD if total else FONT
        for ci, c in enumerate(self.columns):
            x0, x1 = xs[ci], xs[ci + 1]
            if c.get("kind") == "label":
                tx = x0 + 12
                if row.get("color"):
                    cv.create_rectangle(tx, cy - 6, tx + 12, cy + 6, fill=row["color"], outline=edge_for(row["color"]))
                    tx += 19
                cv.create_text(tx, cy, text=key[:30], anchor="w", fill=TEXT, font=font)
                continue
            v = row["values"].get(c["key"])
            lo, hi = self._stats.get(c["key"], (0.0, 0.0))
            if v is not None and c.get("heat") and not total and hi > lo:
                t = (v - lo) / (hi - lo)
                tint = blend(bg, ramp(t), 0.34) if c.get("better") == "low" else blend(bg, ACCENT, 0.05 + 0.30 * t)
                cv.create_rectangle(x0 + 1, y + 1, x1 - 1, y + self.ROW_H - 1, fill=tint, outline="")
            if v is not None and c.get("accent") and not total and hi > 0:
                bw = max(2.0, (v / hi) * (x1 - x0 - 18)) if v > 0 else 0
                if bw:
                    cv.create_rectangle(x0 + 8, y + self.ROW_H - 6, x0 + 8 + bw, y + self.ROW_H - 3,
                                        fill=ACCENT, outline="")
            text = c["fmt"](v)
            vx = x1 - 10 - (50 if c.get("accent") else 0)
            cv.create_text(vx, cy - (1 if c.get("accent") and not total else 0), text=text, anchor="e",
                           fill=MUTED if v is None else TEXT, font=font)
            if c.get("accent") and v is not None and self.total is not None and not total:
                tot = self.total.get(c["key"])
                if tot:
                    d = (v - tot) / abs(tot) * 100.0
                    if abs(d) >= 1:
                        up = d > 0
                        good = (not up) if c.get("better") == "low" else (up if c.get("better") == "high" else None)
                        col = MUTED if good is None else (GOOD if good else BAD)
                        cv.create_text(x1 - 8, cy, text=u"%s%d%%" % (u"\u25b2" if up else u"\u25bc", abs(int(round(d)))),
                                       anchor="e", fill=col, font=FONT_SMALL)

# -*- coding: utf-8 -*-
"""Compare / Pivot page: one pivot table + two charts that always show the same numbers.

* The table columns are built from what the user picked in "Left chart" / "Right chart"
  (marked L and R), followed by the standard columns.
* The charts read their values from the table rows - there is no second calculation.
* Sorting the table re-orders the charts; hovering or clicking a row (or a chart column) highlights
  the same group everywhere.
"""
from __future__ import print_function, unicode_literals

import tkinter as tk
from tkinter import ttk

from . import analytics
from . import color_analytics as ca
from .charts import ChartCanvas, BG, PANEL, GRID, MUTED, TEXT, ACCENT, FONT, FONT_SMALL, SERIES
from .color_pages import (CMP_METRICS, GROUP_OPTIONS as COLOR_GROUPS, colors_for, quality_mix, DELTA, PALETTE)
from .dashboard import (Page, combo_group, fmt, opt_labels, opt_key, opt_label, COMPARE_METRICS,
                        GROUP_OPTIONS as STEEL_GROUPS)
from .pivot_table import PivotTable

MIX = ("qg_mix", "qg_pct")

# key -> (column title, decimals, better direction, colour scale)
META = {
    "coils": (u"Coils", 0, None, False), "tons": (u"Tons", 1, None, True), "share": (u"Share %", 1, None, False),
    "downgrade": (u"Downgrade %", 1, "low", True), "defect": (u"Defect %", 1, "low", True),
    "ys": (u"Avg YS", 1, None, True), "uts": (u"Avg UTS", 1, None, True), "el": (u"Avg EL", 1, None, True),
    "thickness": (u"Avg Thick", 3, None, True), "hr_thickness": (u"Avg HR Thick", 2, None, True),
    "reduction": (u"Avg Reduction", 1, None, True), "ys_sd": (u"Std YS", 1, None, False),
    "delta_e": (DELTA + u" avg", 2, "low", True), "gloss": (u"Gloss avg", 1, None, True),
    "top_thickness": (u"Top \u00b5m avg", 1, None, True), "mek": (u"MEK avg", 0, None, True),
    "bend": (u"T-bend avg", 1, None, True), "bend_adhesive": (u"T-bend adh. avg", 1, None, True),
}


class PivotComparePage(Page):
    GROUPS = STEEL_GROUPS
    METRICS = COMPARE_METRICS
    QKEY = "qgrade"
    PROFILE = "steel"
    DEFAULT_GROUP, DEFAULT_LEFT, DEFAULT_RIGHT = u"Quality grade", "ys", "uts"
    NUM_ORDER = ["ys", "uts", "el", "thickness", "hr_thickness", "reduction", "ys_sd"]
    QUICK = [(u"YS by Mark", "hr_mark", "ys"), (u"UTS by Mark", "hr_mark", "uts"),
             (u"Reduction by Mark", "hr_mark", "reduction"), (u"YS by Quality", "qgrade", "ys"),
             (u"Tons by Quality", "qgrade", "tons"), (u"Downgrade by Mark", "hr_mark", "downgrade"),
             (u"Grade mix by Mark", "hr_mark", "qg_pct")]

    def __init__(self, parent, app):
        Page.__init__(self, parent, app)
        self._gmap, self._vals, self._total, self._sel = {}, {}, {}, None
        self._ctx = None
        top = tk.Frame(self, bg=BG)
        top.pack(fill="x")
        tk.Label(top, text=u"Mode", bg=BG, fg=MUTED, font=FONT).pack(side="left", padx=(0, 6))
        self.mode = tk.StringVar(value="group")
        ttk.Radiobutton(top, text=u"Group", variable=self.mode, value="group", command=self.refresh).pack(side="left", padx=4)
        ttk.Radiobutton(top, text=u"Lines", variable=self.mode, value="lines", command=self.refresh).pack(side="left", padx=(4, 16))
        g, self.cb_group = combo_group(top, u"Group By", opt_labels(self.GROUPS), 13, self.DEFAULT_GROUP)
        g.pack(side="left", padx=(0, 14))
        g, self.cb_left = combo_group(top, u"Left chart", opt_labels(self.METRICS), 18,
                                      opt_label(self.METRICS, self.DEFAULT_LEFT))
        g.pack(side="left", padx=(0, 14))
        g, self.cb_right = combo_group(top, u"Right chart", opt_labels(self.METRICS), 18,
                                       opt_label(self.METRICS, self.DEFAULT_RIGHT))
        g.pack(side="left", padx=(0, 14))
        ttk.Checkbutton(top, text=u"Zero baseline", variable=app.zero_base, command=self.draw_charts).pack(side="left")
        for cb in (self.cb_group, self.cb_left, self.cb_right):
            cb.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        quick = tk.Frame(self, bg=BG)
        quick.pack(fill="x", pady=8)
        tk.Label(quick, text=u"Quick", bg=BG, fg=MUTED, font=FONT).pack(side="left", padx=(0, 6))
        for text, grp, met in self.QUICK:
            ttk.Button(quick, text=text, command=lambda g=grp, f=met: self.quick(g, f)).pack(side="left", padx=3)
        ttk.Button(quick, text=u"Copy table", command=self.copy_table).pack(side="right")
        self.table = PivotTable(self, visible_rows=6, on_select=self._table_select, on_hover=self._table_hover,
                                on_sort=self.draw_charts)
        self.table.pack(fill="x")
        self.insight = tk.Label(self, text=u"", bg=PANEL, fg=TEXT, font=FONT, anchor="w", justify="left",
                                padx=12, pady=5, highlightbackground=GRID, highlightthickness=1)
        self.insight.pack(fill="x", pady=(8, 0))
        charts = tk.Frame(self, bg=BG)
        charts.pack(fill="both", expand=True, pady=(8, 0))
        charts.columnconfigure(0, weight=1, uniform="c")
        charts.columnconfigure(1, weight=1, uniform="c")
        charts.rowconfigure(0, weight=1)
        self.c1, self.c2 = ChartCanvas(charts), ChartCanvas(charts)
        self.c1.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        self.c2.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        for ch in (self.c1, self.c2):
            ch.on_hover, ch.on_pick = self._chart_hover, self._chart_pick

    # ------------------------------------------------------------ inputs
    def quick(self, grp, met):
        self.mode.set("group")
        self.cb_group.set(opt_label(self.GROUPS, grp))
        self.cb_left.set(opt_label(self.METRICS, met))
        self.refresh()

    def groups(self):
        if self.mode.get() == "lines":
            out = []
            for name in self.app.visible_names(self.PROFILE):
                try:
                    ds = self.app.dm.load_dataset(name)
                except Exception:
                    continue
                out.append((name, analytics.filter_records(ds.records, **self.app.applied)))
            return out, None
        key = opt_key(self.GROUPS, self.cb_group.get())
        return analytics.group_by(self.app.filtered, key), key

    def measure(self, recs):
        tons = self.app.measure.get().lower().startswith("t") and any(r.get("weight_t") for r in recs)
        return "tons" if tons else "coils"

    # ------------------------------------------------------------ columns
    def _calc(self, key, m, all_amount, has_q):
        if key == "coils":
            return lambda recs: float(len(recs))
        if key == "tons":
            return lambda recs: (ca.total(recs, "tons") or None)
        if key == "share":
            return lambda recs: (ca.total(recs, m) * 100.0 / all_amount) if all_amount else None
        if key in ("downgrade", "defect"):
            return lambda recs: ca.metric_value(recs, key, m) if (has_q and recs) else None
        if key == "ys_sd":
            return lambda recs: analytics.std(analytics.values(recs, "ys")) if analytics.values(recs, "ys") else None
        return lambda recs: analytics.mean(analytics.values(recs, key))

    def _col(self, key, m, all_amount, has_q, badge=None):
        title, dec, better, heat = META[key]
        return {"key": key, "title": title, "kind": "num", "dec": dec, "better": better, "heat": heat,
                "accent": badge is not None, "badge": badge, "calc": self._calc(key, m, all_amount, has_q)}

    def _mix_cols(self, side, mk, grades, m):
        pct = (mk == "qg_pct")
        cols = colors_for(self.app, self.QKEY, grades)
        out = []
        for i, (gr, color) in enumerate(zip(grades, cols)):
            def calc(recs, gr=gr):
                amt = ca.total([r for r in recs if analytics.group_label(r.get(self.QKEY)) == gr], m)
                if pct:
                    tot = ca.total(recs, m)
                    return amt * 100.0 / tot if tot else None
                return amt
            out.append({"key": "mix_%s_%s" % (side, gr), "title": gr + (u" %" if pct else (u" t" if m == "tons" else u" n")),
                        "kind": "num", "dec": 1 if (pct or m == "tons") else 0, "better": None, "heat": pct,
                        "accent": True, "badge": side if i == 0 else None, "color": color, "calc": calc})
        return out

    def build_columns(self, lk, rk, recs_all, m, all_amount, has_w, has_q, label_title):
        cols = [{"key": "grp", "title": label_title, "kind": "label"}]
        seen = set()
        grades = [g[0] for g in analytics.group_by(recs_all, self.QKEY)]
        for side, mk in ((u"L", lk), (u"R", rk)):
            if mk in MIX:
                cols.extend(self._mix_cols(side, mk, grades, m))
            elif mk in META:
                if mk in seen:                                  # same metric on both sides
                    for c in cols:
                        if c["key"] == mk:
                            c["badge"] = u"LR"
                    continue
                seen.add(mk)
                cols.append(self._col(mk, m, all_amount, has_q, badge=side))
        core = ["coils"] + (["tons", "share"] if has_w else []) + (["downgrade", "defect"] if has_q else [])
        for key in core + self.NUM_ORDER:
            if key in seen:
                continue
            if key in self.NUM_ORDER and not any(analytics.values(recs_all, key if key != "ys_sd" else "ys")):
                continue
            seen.add(key)
            cols.append(self._col(key, m, all_amount, has_q))
        return cols

    # ------------------------------------------------------------ refresh
    def refresh(self):
        app = self.app
        groups, key = self.groups()
        self._key = key
        ctx = (app.line_name, key, self.mode.get())
        if ctx != self._ctx:                       # another line / grouping: start with a clean table
            self._ctx = ctx
            self.table.sort_key, self.table.selected = None, None
        self._gmap = dict((l, r) for l, r in groups)
        recs_all = [r for _, rs in groups for r in rs]
        m = self.measure(recs_all)
        self._m = m
        all_amount = ca.total(recs_all, m)
        has_w = any(r.get("weight_t") for r in recs_all)
        has_q = any(r.get(self.QKEY) or r.get("cause1") for r in recs_all)
        lk, rk = opt_key(self.METRICS, self.cb_left.get()), opt_key(self.METRICS, self.cb_right.get())
        title = u"Line" if key is None else self.cb_group.get()
        cols = self.build_columns(lk, rk, recs_all, m, all_amount, has_w, has_q, title)
        swatch = colors_for(app, key, [g[0] for g in groups]) if key else \
            [PALETTE[i % len(PALETTE)] for i in range(len(groups))]
        rows, self._vals = [], {}
        for (label, recs), color in zip(groups, swatch):
            vals = dict((c["key"], c["calc"](recs)) for c in cols if c.get("calc"))
            self._vals[label] = vals
            rows.append({"key": label, "color": color, "values": vals})
        self._total = dict((c["key"], c["calc"](recs_all)) for c in cols if c.get("calc")) if groups else {}
        self._swatch = dict(zip([g[0] for g in groups], swatch))
        self.table.set_data(cols, rows, self._total if groups else None)
        self._sel = self.table.selected
        self._lk, self._rk = lk, rk
        self.draw_charts()

    def draw_charts(self):
        app = self.app
        order = self.table.order_labels()[:20]
        groups = [(l, self._gmap[l]) for l in order if l in self._gmap]
        labels = [g[0] for g in groups]
        by = u"Line" if self._key is None else self.cb_group.get()
        zero = app.zero_base.get()
        colors = [self._swatch.get(l) for l in labels]
        for chart, cb, mk in ((self.c1, self.cb_left, self._lk), (self.c2, self.cb_right, self._rk)):
            ttl = u"%s by %s" % (cb.get(), by)
            if mk in MIX:
                quality_mix(app, chart, groups, self.QKEY, mk == "qg_pct", self._m == "tons", ttl)
            else:
                dec = META[mk][1] if mk in META else 1
                chart.show("bar", labels=labels, values=[self._vals[l].get(mk) for l in labels],
                           counts=[int(self._vals[l].get("coils") or 0) for l in labels], colors=colors,
                           decimals=dec, title=ttl, ylabel=cb.get(), zero_base=zero)
        self._highlight(self._sel)
        self.insight.configure(text=self._insight(labels))

    # ------------------------------------------------------------ insights
    def _insight(self, labels):
        lines = []
        for badge, mk, cb in ((u"L", self._lk, self.cb_left), (u"R", self._rk, self.cb_right)):
            if mk in META:
                pairs = [(l, self._vals[l].get(mk)) for l in self._vals if self._vals[l].get(mk) is not None]
                if len(pairs) >= 2:
                    hi, lo = max(pairs, key=lambda p: p[1]), min(pairs, key=lambda p: p[1])
                    dec = META[mk][1]
                    tot = self._total.get(mk)
                    spread = u", spread %.0f%% of the overall value" % ((hi[1] - lo[1]) / abs(tot) * 100.0) if tot else u""
                    lines.append(u"%s   %s: highest %s (%s), lowest %s (%s)%s" % (
                        badge, META[mk][0], hi[0], fmt(hi[1], dec), lo[0], fmt(lo[1], dec), spread))
            elif mk in MIX:
                pairs = []
                allr = [r for rs in self._gmap.values() for r in rs]
                grades = [g[0] for g in analytics.group_by(allr, self.QKEY)]
                if grades:
                    best = grades[0]
                    for l, rs in self._gmap.items():
                        tot = ca.total(rs, self._m)
                        if tot:
                            pairs.append((l, ca.total([r for r in rs if analytics.group_label(r.get(self.QKEY)) == best],
                                                      self._m) * 100.0 / tot))
                    if len(pairs) >= 2:
                        hi, lo = max(pairs, key=lambda p: p[1]), min(pairs, key=lambda p: p[1])
                        lines.append(u"%s   Grade %s share: highest in %s (%.1f%%), lowest in %s (%.1f%%)" % (
                            badge, best, hi[0], hi[1], lo[0], lo[1]))
        uniq = []
        for ln in lines:
            if ln[1:] not in [u[1:] for u in uniq]:
                uniq.append(ln)
        lines = uniq
        return u"\n".join(lines) if lines else u"Pick any two metrics - the table, the charts and this summary use the same numbers."

    # ------------------------------------------------------------ synchronisation
    def _index(self, label):
        order = self.table.order_labels()[:20]
        return order.index(label) if label in order else None

    def _highlight(self, label):
        idx = self._index(label) if label else None
        for ch in (self.c1, self.c2):
            ch.highlight(idx)

    def _table_select(self, label):
        self._sel = label
        self._highlight(label)

    def _table_hover(self, label):
        self._highlight(label if label else self._sel)

    def _chart_hover(self, idx):
        order = self.table.order_labels()[:20]
        label = order[idx] if idx is not None and idx < len(order) else None
        self.table.set_hover(label)
        self._highlight(label if label else self._sel)

    def _chart_pick(self, idx):
        order = self.table.order_labels()[:20]
        if idx < len(order):
            self.table.select(order[idx])

    def copy_table(self):
        try:
            root = self.winfo_toplevel()
            root.clipboard_clear()
            root.clipboard_append(self.table.tsv())
            self.app.toast(u"Table copied - paste it into Excel")
        except tk.TclError:
            pass


class PivotSteelComparePage(PivotComparePage):
    pass


class PivotColorComparePage(PivotComparePage):
    GROUPS = COLOR_GROUPS
    METRICS = CMP_METRICS
    QKEY = "grade"
    PROFILE = "color"
    DEFAULT_GROUP, DEFAULT_LEFT, DEFAULT_RIGHT = u"RAL", "tons", "downgrade"
    NUM_ORDER = ["delta_e", "gloss", "top_thickness", "mek", "bend", "bend_adhesive", "thickness"]
    QUICK = [(u"Tons by RAL", "ral", "tons"), (u"Downgrade by RAL", "ral", "downgrade"),
             (u"Downgrade by Supplier", "supplier", "downgrade"),
             (DELTA + u" by Supplier", "supplier", "delta_e"), (u"Gloss by Supplier", "supplier", "gloss"),
             (u"Grade mix by RAL", "ral", "qg_pct")]

"""Secure Data Lab - GUI (tkinter only, no external packages).  Run:  python app.py
Soft pink "coquette" look - light + dark mode, glowing option chips, step-by-step simulation, pipeline builder."""
import tkinter as tk, tkinter.font as tkfont, re, json, os, random, secrets, threading, queue, math
from tkinter import ttk, filedialog, messagebox
import crypto_core as cc

BG, PANEL, PANEL2, BORDER = "#ffeef5", "#fffafc", "#fff0f6", "#f7bdd4"
TEXT, DIM, ACC, ACC_D, AMB, RED, GREEN = "#6b2d4d", "#b07a98", "#e8508f", "#f58bb8", "#9b5de5", "#e11d48", "#0f9d6e"
BOW, CHERRY, LEAF = "#f9a8c9", "#e0284f", "#6fbf8b"
FONT, MONO = ("Segoe UI", 10), ("Consolas", 10)
SCRIPT = "Georgia"          # replaced by a handwriting font at start-up if the system has one

def set_fonts(root):
    global SCRIPT
    have = set(tkfont.families(root))
    for f in ("Segoe Script", "Lucida Handwriting", "Brush Script MT", "Bradley Hand", "Snell Roundhand", "Comic Sans MS", "Georgia"):
        if f in have: SCRIPT = f; break


# ---------------------------------------------------------------- light / dark theme
# Every colour used below is a light-mode colour. In dark mode they are translated through MAP at the
# moment Tk receives them (widgets, canvas items, text tags) - so one UI code base serves both modes.
DARK = False
MAP = {"#ffeef5": "#1d1222", "#fffafc": "#2a1b31", "#fff0f6": "#35223d", "#f7bdd4": "#5a3a6b", "#6b2d4d": "#ffe3ef", "#b07a98": "#c99bb8",
       "#e8508f": "#ff7fb2", "#f58bb8": "#c9588a", "#9b5de5": "#d9b4ff", "#e11d48": "#ff6b8b", "#0f9d6e": "#5fe0a8", "#ffe3ef": "#3b2546",
       "#ffcfe3": "#4c2e5c", "#f2c4d7": "#4d3159", "#fbe6ee": "#2f2037", "#d9b6c7": "#725482", "#f5dbe6": "#2a1c31", "#f6cfe0": "#150c19",
       "#ffd9e8": "#3a2447", "#ffc7dc": "#4d2f5c", "#a45c82": "#d4a9c6", "#c8346f": "#ff8cbf", "#ffd6e6": "#241629", "#f9c4da": "#5b3470",
       "#f2b0ca": "#8c3d63", "#ffd3e3": "#46294f", "#ffc2d9": "#5a3068", "#ffc0cc": "#5c3050", "#ffe1ee": "#3d2748", "#ffc4cf": "#5b2f4a",
       "#ffdbe9": "#44284f", "#cdeccf": "#3d5a47", "#fff5c2": "#5a5340", "#ffe9b0": "#5a4d3a"}
def tr(c): return MAP.get(c, c) if DARK else c
def set_dark(v):
    global DARK; DARK = v
_orig_opts = getattr(tk.Misc, "_options", None)
if _orig_opts:
    def _opts(self, cnf, kw=None):
        res = _orig_opts(self, cnf, kw)
        return tuple(MAP.get(v, v) if isinstance(v, str) else v for v in res) if DARK else res
    tk.Misc._options = _opts

def _rgb(c): return tuple(int(c[i:i+2], 16) for i in (1, 3, 5))
def lerp(a, b, t): return "#%02x%02x%02x" % tuple(int(x + (y - x) * t) for x, y in zip(_rgb(tr(a)), _rgb(tr(b))))
def rr(c, x1, y1, x2, y2, r, **kw):
    r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
    pts = [x1+r,y1, x2-r,y1, x2,y1, x2,y1+r, x2,y2-r, x2,y2, x2-r,y2, x1+r,y2, x1,y2, x1,y2-r, x1,y1+r, x1,y1]
    return c.create_polygon(pts, smooth=True, **kw)

# ---------------------------------------------------------------- icons (drawn with canvas shapes)
def heart_pts(cx, cy, s):
    k, out = s / 17.0, []
    for d in range(0, 360, 12):
        t = math.radians(d)
        out += [cx + 16 * math.sin(t) ** 3 * k, cy - (13 * math.cos(t) - 5 * math.cos(2*t) - 2 * math.cos(3*t) - math.cos(4*t)) * k + s * .1]
    return out

def ico(c, name, x, y, s=9, fg="#ffffff", fg2=None, tag="ico"):
    """Draw icon `name` centred at (x, y); s = half size. fg = main colour, fg2 = detail colour."""
    g = fg2 or lerp(fg, "#000000", .25); w = max(2, s * .2)
    L = lambda *p, **k: c.create_line(*p, fill=k.pop("fill", fg), width=k.pop("width", w), capstyle="round", joinstyle="round", tags=tag, **k)
    P = lambda *p, **k: c.create_polygon(*p, tags=tag, **k)
    O = lambda x1, y1, x2, y2, **k: c.create_oval(x1, y1, x2, y2, tags=tag, **k)
    if name == "heart":
        P(heart_pts(x, y, s * .95), fill=fg, outline=fg)
    elif name == "bow":
        for d in (-1, 1):
            P(x + d*s*.1, y + s*.15, x + d*s*.7, y + s*1.0, x + d*s*.35, y + s*.85, x, y + s*.35, fill=fg, outline=g)
        for d in (-1, 1):
            P(x, y, x + d*s*.4, y - s*.55, x + d*s*.95, y - s*.65, x + d*s*1.05, y, x + d*s*.95, y + s*.65, x + d*s*.4, y + s*.55, smooth=True, fill=fg, outline=g)
        O(x - s*.26, y - s*.28, x + s*.26, y + s*.28, fill=g, outline=g)
    elif name == "cherry":
        tx, ty = x + s*.15, y - s*.95
        for bx, by in ((x - s*.5, y + s*.5), (x + s*.55, y + s*.6)):
            L(bx, by - s*.4, tx, ty, fill=g, width=max(1.5, s*.13)); O(bx - s*.45, by - s*.45, bx + s*.45, by + s*.45, fill=fg, outline=fg)
        P(tx, ty, tx + s*.7, ty + s*.05, tx + s*.35, ty + s*.4, smooth=True, fill=g, outline=g)
        O(x - s*.68, y + s*.2, x - s*.52, y + s*.36, fill="#ffffff", outline="")
    elif name == "strawberry":
        P(x - s*.8, y - s*.4, x, y - s*.6, x + s*.8, y - s*.4, x + s*.55, y + s*.5, x, y + s*1.0, x - s*.55, y + s*.5, smooth=True, fill=fg, outline=fg)
        r = max(1, s * .07)
        for dx, dy in ((-.35, -.05), (.3, -.1), (0, .3), (-.2, .6), (.25, .55)): O(x + dx*s - r, y + dy*s - r, x + dx*s + r, y + dy*s + r, fill=g, outline="")
        P(x - s*.6, y - s*.5, x - s*.25, y - s*.95, x, y - s*.6, x + s*.25, y - s*.95, x + s*.6, y - s*.5, x, y - s*.3, fill=LEAF, outline=LEAF)
    elif name == "sparkle":
        P(x, y - s, x + s*.28, y - s*.28, x + s, y, x + s*.28, y + s*.28, x, y + s, x - s*.28, y + s*.28, x - s, y, x - s*.28, y - s*.28, fill=fg, outline=fg)
    elif name == "key":
        O(x - s*.95, y - s*.45, x - s*.05, y + s*.45, outline=fg, width=w, fill="")
        L(x - s*.05, y, x + s*.95, y); L(x + s*.5, y, x + s*.5, y + s*.55); L(x + s*.95, y, x + s*.95, y + s*.4)
    elif name == "lock":
        c.create_arc(x - s*.5, y - s*.95, x + s*.5, y + s*.15, start=0, extent=180, style="arc", outline=fg, width=w, tags=tag)
        L(x - s*.5, y - s*.4, x - s*.5, y - s*.1); L(x + s*.5, y - s*.4, x + s*.5, y - s*.1)
        c.create_rectangle(x - s*.75, y - s*.1, x + s*.75, y + s*.9, fill=fg, outline=fg, tags=tag); O(x - s*.12, y + s*.25, x + s*.12, y + s*.49, fill=g, outline=g)
    elif name == "unlock":
        c.create_arc(x - s*.15, y - s*1.15, x + s*.85, y - s*.05, start=0, extent=180, style="arc", outline=fg, width=w, tags=tag)
        L(x + s*.85, y - s*.6, x + s*.85, y - s*.1); L(x - s*.15, y - s*.6, x - s*.15, y - s*.4)
        c.create_rectangle(x - s*.75, y - s*.1, x + s*.75, y + s*.9, fill=fg, outline=fg, tags=tag); O(x - s*.12, y + s*.25, x + s*.12, y + s*.49, fill=g, outline=g)
    elif name == "hash":
        L(x - s*.35, y - s*.9, x - s*.55, y + s*.9); L(x + s*.55, y - s*.9, x + s*.35, y + s*.9)
        L(x - s*.9, y - s*.3, x + s*.9, y - s*.3); L(x - s*.9, y + s*.35, x + s*.9, y + s*.35)
    elif name == "pen":
        L(x - s*.5, y + s*.5, x + s*.75, y - s*.75, width=max(3, s*.5))
        P(x - s*.95, y + s*.95, x - s*.75, y + s*.35, x - s*.35, y + s*.75, fill=fg, outline=fg)
    elif name == "shield":
        P(x, y - s, x + s*.85, y - s*.6, x + s*.8, y + s*.2, x, y + s, x - s*.8, y + s*.2, x - s*.85, y - s*.6, fill=fg, outline=fg)
        L(x - s*.4, y, x - s*.1, y + s*.35, x + s*.45, y - s*.35, fill=g)
    elif name == "file":
        P(x - s*.7, y - s*.95, x + s*.2, y - s*.95, x + s*.75, y - s*.4, x + s*.75, y + s*.95, x - s*.7, y + s*.95, fill=fg, outline=fg)
        L(x + s*.2, y - s*.95, x + s*.2, y - s*.4, x + s*.75, y - s*.4, fill=g, width=1.5)
        L(x - s*.4, y + s*.1, x + s*.45, y + s*.1, fill=g, width=1.5); L(x - s*.4, y + s*.5, x + s*.45, y + s*.5, fill=g, width=1.5)
    elif name == "folder":
        P(x - s*.95, y - s*.6, x - s*.3, y - s*.6, x - s*.05, y - s*.3, x + s*.95, y - s*.3, x + s*.95, y + s*.75, x - s*.95, y + s*.75, fill=fg, outline=fg)
        L(x - s*.95, y, x + s*.95, y, fill=g, width=1.5)
    elif name in ("save", "load"):
        d = 1 if name == "save" else -1
        L(x, y - d*s*.9, x, y + d*s*.3); L(x - s*.5, y + d*(-.2)*s, x, y + d*s*.4, x + s*.5, y + d*(-.2)*s)
        L(x - s*.8, y + s*.45, x - s*.8, y + s*.9, x + s*.8, y + s*.9, x + s*.8, y + s*.45)
    elif name == "flower":
        po = lerp(fg, "#f48fb1", .45)
        for i in range(5):
            a = i * 2 * math.pi / 5 - math.pi / 2; px, py = x + math.cos(a) * s * .55, y + math.sin(a) * s * .55
            O(px - s*.42, py - s*.42, px + s*.42, py + s*.42, fill=fg, outline=po)
        O(x - s*.3, y - s*.3, x + s*.3, y + s*.3, fill=g, outline=g)

# ---------------------------------------------------------------- extra icons (swap, fingerprint, chain, letters, sun, moon, player controls ...)
_ico_base = ico
def ico(c, name, x, y, s=9, fg="#ffffff", fg2=None, tag="ico"):
    w = max(2, s * .2)
    L = lambda *p, **k: c.create_line(*p, fill=k.pop("fill", fg), width=k.pop("width", w), capstyle="round", joinstyle="round", tags=tag, **k)
    P = lambda *p, **k: c.create_polygon(*p, tags=tag, **k)
    O = lambda x1, y1, x2, y2, **k: c.create_oval(x1, y1, x2, y2, tags=tag, **k)
    if name == "swap":
        L(x - s*.9, y - s*.35, x + s*.5, y - s*.35); P(x + s*.95, y - s*.35, x + s*.35, y - s*.85, x + s*.35, y + s*.15, fill=fg, outline=fg)
        L(x + s*.9, y + s*.4, x - s*.5, y + s*.4); P(x - s*.95, y + s*.4, x - s*.35, y - s*.1, x - s*.35, y + s*.9, fill=fg, outline=fg)
    elif name == "finger":
        for r in (.35, .65, .95): c.create_arc(x - s*r, y - s*r, x + s*r, y + s*r, start=0, extent=180, style="arc", outline=fg, width=w, tags=tag)
        L(x, y - s*.1, x, y + s*.9); L(x - s*.35, y, x - s*.35, y + s*.6); L(x + s*.35, y, x + s*.35, y + s*.5)
    elif name == "chain":
        O(x - s*1.0, y - s*.45, x + s*.15, y + s*.45, outline=fg, width=w, fill=""); O(x - s*.15, y - s*.45, x + s*1.0, y + s*.45, outline=fg, width=w, fill="")
    elif name == "letters": c.create_text(x, y, text="Aa", fill=fg, font=("Georgia", int(max(8, s * 1.2)), "bold"), tags=tag)
    elif name == "sun":
        O(x - s*.42, y - s*.42, x + s*.42, y + s*.42, fill=fg, outline=fg)
        for k in range(8): a = k * math.pi / 4; L(x + math.cos(a) * s*.7, y + math.sin(a) * s*.7, x + math.cos(a) * s, y + math.sin(a) * s)
    elif name == "moon":
        O(x - s*.8, y - s*.8, x + s*.8, y + s*.8, fill=fg, outline=fg); O(x - s*.15, y - s*1.0, x + s*1.25, y + s*.45, fill=fg2 or ACC, outline=fg2 or ACC)
    elif name == "play": P(x - s*.5, y - s*.75, x + s*.8, y, x - s*.5, y + s*.75, fill=fg, outline=fg)
    elif name == "pause":
        c.create_rectangle(x - s*.6, y - s*.7, x - s*.15, y + s*.7, fill=fg, outline=fg, tags=tag); c.create_rectangle(x + s*.15, y - s*.7, x + s*.6, y + s*.7, fill=fg, outline=fg, tags=tag)
    elif name == "next": P(x - s*.7, y - s*.7, x + s*.4, y, x - s*.7, y + s*.7, fill=fg, outline=fg); L(x + s*.75, y - s*.7, x + s*.75, y + s*.7)
    elif name == "prev": P(x + s*.7, y - s*.7, x - s*.4, y, x + s*.7, y + s*.7, fill=fg, outline=fg); L(x - s*.75, y - s*.7, x - s*.75, y + s*.7)
    elif name == "plus": L(x - s*.7, y, x + s*.7, y); L(x, y - s*.7, x, y + s*.7)
    elif name == "x": L(x - s*.6, y - s*.6, x + s*.6, y + s*.6); L(x + s*.6, y - s*.6, x - s*.6, y + s*.6)
    elif name == "up": L(x - s*.7, y + s*.35, x, y - s*.45, x + s*.7, y + s*.35)
    elif name == "down": L(x - s*.7, y - s*.35, x, y + s*.45, x + s*.7, y - s*.35)
    elif name == "refresh":
        c.create_arc(x - s*.75, y - s*.75, x + s*.75, y + s*.75, start=40, extent=280, style="arc", outline=fg, width=w, tags=tag); P(x + s*.2, y - s*1.0, x + s*.95, y - s*.7, x + s*.5, y - s*.05, fill=fg, outline=fg)
    else: _ico_base(c, name, x, y, s, fg, fg2, tag)

# ---------------------------------------------------------------- widgets
_BF = None
def text_w(t):
    global _BF
    if _BF is None: _BF = tkfont.Font(family="Segoe UI", size=10, weight="bold")
    return _BF.measure(t)

class AnimButton(tk.Canvas):
    """Pill button with icon: lifts + icon bounces on hover, presses down on click, bursts sparkles on release."""
    KINDS = {"primary": (ACC_D, ACC, "#ffffff"), "ghost": ("#ffe3ef", "#ffcfe3", TEXT)}
    def __init__(s, p, text, cmd, w=None, h=40, kind="primary", bg=PANEL, anchor="c", icon=None):
        w = w or int(text_w(text) + (26 if icon else 0) + 40)
        super().__init__(p, width=w, height=h + 5, bg=bg, highlightthickness=0, cursor="hand2")
        s.text, s.cmd, s.w, s.h, s.kind, s.anchor, s.icon = text, cmd, w, h, kind, anchor, icon
        s.t = s.tg = s.ph = 0.0; s.down = False; s.on = True; s.active = False; s.parts = []; s.looping = False
        s.bind("<Enter>", lambda e: s.go(1)); s.bind("<Leave>", lambda e: (setattr(s, "down", False), s.go(0)))
        s.bind("<ButtonPress-1>", lambda e: (setattr(s, "down", s.on), s.run())); s.bind("<ButtonRelease-1>", s.release); s.draw()
    def release(s, e):
        if s.down and s.on:
            s.down = False; s.burst(); s.run(); s.cmd()
    def burst(s):
        cols = ("#ffffff", "#ffe08a") if s.kind == "primary" else (ACC, "#f7a6c5")
        for _ in range(12):
            a = random.uniform(0, 6.28); v = random.uniform(1.2, 3.4)
            s.parts.append([s.w / 2 + random.uniform(-s.w / 3, s.w / 3), s.h / 2, math.cos(a) * v, math.sin(a) * v - 1.2, 1.0, random.choice(("heart", "sparkle")), random.choice(cols)])
    def go(s, v): s.tg = v if s.on else 0.0; s.run()
    def run(s):
        if not s.looping: s.looping = True; s.tick()
    def tick(s):
        d = s.tg - s.t; s.t = s.tg if abs(d) < .04 else s.t + d * .35; s.ph += .3
        for p in s.parts: p[0] += p[2]; p[1] += p[3]; p[3] += .13; p[4] -= .07
        s.parts = [p for p in s.parts if p[4] > 0]; s.draw()
        if s.t != s.tg or s.tg or s.parts or s.down: s.after(25, s.tick)
        else: s.looping = False
    def set_enabled(s, v): s.on = v; s.config(cursor="hand2" if v else "arrow"); s.go(0)
    def set_active(s, v): s.active = v; s.draw()
    def draw(s):
        s.delete("all"); b, hv, fg = s.KINDS[s.kind]; col = lerp(b, hv, s.t); h, w = s.h, s.w; lift = -2.5 * s.t + (2 if s.down else 0)
        sh = lerp(col, "#d9739f", .35) if s.kind == "primary" else "#f2c4d7"
        if not s.on: col, fg, sh = "#fbe6ee", "#d9b6c7", "#f5dbe6"
        rr(s, 2, 4, w - 2, h + 3, h / 2, fill=sh, outline="")
        rr(s, 2, 1 + lift, w - 2, h - 1 + lift, h / 2, fill=col, outline=col if (s.kind == "primary" and s.on) else BORDER)
        if s.kind == "primary" and s.on: s.create_line(h / 2 + 4, 6 + lift, w - h / 2 - 4, 6 + lift, fill=lerp(col, "#ffffff", .4), width=2, capstyle="round")
        iw = 24 if s.icon else 0; x0 = 20 if s.anchor == "w" else (w - iw - text_w(s.text)) / 2
        if s.icon: ico(s, s.icon, x0 + 9, h / 2 + lift + math.sin(s.ph * 2) * 1.8 * s.t, 8.5 + 1.2 * s.t, fg if (s.kind == "primary" or not s.on) else ACC, col)
        s.create_text(x0 + iw, h / 2 + lift, text=s.text, fill=fg, font=("Segoe UI", 10, "bold"), anchor="w")
        for p in s.parts: ico(s, p[5], p[0], p[1], 2.5 + 3.5 * p[4], p[6], None, "pt")

class Card(tk.Frame):
    """Rounded, softly shadowed panel. Use it exactly like a Frame (children go inside; pack/grid it as usual)."""
    def __init__(s, p, fill=PANEL, pad=9, r=18, bg=BG):
        s._o = tk.Frame(p, bg=bg); s._c = tk.Canvas(s._o, bg=bg, highlightthickness=0); s._c.place(x=0, y=0, relwidth=1, relheight=1)
        super().__init__(s._o, bg=fill); tk.Frame.pack(s, fill="both", expand=True, padx=pad, pady=pad)
        s._fill, s._r = fill, r; s._c.bind("<Configure>", s._draw)
    def _draw(s, e):
        s._c.delete("all"); rr(s._c, 2, 4, e.width - 2, e.height - 1, s._r, fill="#f6cfe0", outline="")
        rr(s._c, 1, 1, e.width - 1, e.height - 4, s._r, fill=s._fill, outline=BORDER)
    def pack(s, **kw): s._o.pack(**kw)
    def grid(s, **kw): s._o.grid(**kw)
    def place(s, **kw): s._o.place(**kw)
    def pack_forget(s): s._o.pack_forget()

class TopBar(tk.Canvas):
    """Header: bow logo, floating pastel decorations, icon tabs with a sliding pill and a light / dark switch."""
    DEC = [("heart", "#ffd3e3", None), ("bow", "#ffc2d9", "#ffd9e8"), ("cherry", "#ffc0cc", "#cdeccf"), ("sparkle", "#ffe1ee", None), ("strawberry", "#ffc4cf", "#fff5c2"), ("flower", "#ffdbe9", "#ffe9b0")]
    def __init__(s, p, tabs, cb, tcb):
        super().__init__(p, height=72, bg=PANEL, highlightthickness=0); s.cb, s.tcb, s.tabs = cb, tcb, tabs; s.cur = s.hover = None; s.x = s.w = s.tx = s.tw = 0.0; s.pos = {}; s.ph = 0.0; s.dc = []
        s.kn = s.kt = 1.0 if DARK else 0.0; s.busy = False; s.tf = tkfont.Font(family="Segoe UI", size=11, weight="bold")
        for i, (k, t, ic) in enumerate(tabs): x0 = 360 + i * 158; s.pos[k] = (x0, x0 + 148)
        for i in range(22):
            nm, a, b = s.DEC[i % len(s.DEC)]; x, y = random.randint(0, 1500), random.randint(0, 72)
            ico(s, nm, x, y, random.uniform(6, 11), a, b, f"d{i}"); s.dc.append([f"d{i}", random.uniform(.12, .38), random.uniform(0, 6.28), y, x])
        s.bind("<Motion>", lambda e: s.sethover(s.at(e))); s.bind("<Leave>", lambda e: s.sethover(None)); s.bind("<Button-1>", s.click); s.tick()
    def at(s, e):
        W = max(s.winfo_width(), 900)
        if W - 104 <= e.x <= W - 24 and 16 <= e.y <= 56: return "tog"
        return next((k for k, (a, b) in s.pos.items() if a <= e.x <= b and 8 < e.y < 62), None)
    def sethover(s, k): s.hover = k; s.config(cursor="hand2" if k else "arrow")
    def click(s, e):
        k = s.at(e)
        if k == "tog":
            if not s.busy: s.busy = True; s.kt = 0.0 if s.kt else 1.0; s.after(330, s.tcb)
        elif k: s.cb(k)
    def select(s, k):
        first = s.cur is None; s.cur = k; s.tx, s.tw = s.pos[k][0], s.pos[k][1] - s.pos[k][0]
        if first: s.x, s.w = s.tx, s.tw
    def tick(s):
        s.ph += .12; W = max(s.winfo_width(), 900)
        for d in s.dc:
            sw = math.sin(s.ph + d[2]) * .3; d[3] -= d[1]; d[4] += sw; s.move(d[0], sw, -d[1])
            if d[3] < -14: nx = random.randint(0, W); s.move(d[0], nx - d[4], 100); d[3] += 100; d[4] = nx
        s.x += (s.tx - s.x) * .22; s.w += (s.tw - s.w) * .22; s.kn += (s.kt - s.kn) * .3; s.delete("ui")
        s.create_line(0, 71, 4000, 71, fill=BORDER, tags="ui")
        ico(s, "bow", 36, 34 + math.sin(s.ph * 1.5) * 2, 15, BOW, ACC, "ui")
        s.create_text(64, 30, text="Secure Data Lab", fill=ACC, font=(SCRIPT, 20), anchor="w", tags="ui")
        s.create_text(66, 54, text="encryption, but make it cute ♡", fill=DIM, font=("Segoe UI", 8, "italic"), anchor="w", tags="ui")
        if s.hover in s.pos and s.hover != s.cur: a, b = s.pos[s.hover]; rr(s, a, 14, b, 56, 21, fill="#ffe3ef", outline="", tags="ui")
        if s.cur: rr(s, s.x, 17, s.x + s.w, 59, 21, fill="#f2b0ca", outline="", tags="ui"); rr(s, s.x, 13, s.x + s.w, 55, 21, fill=ACC, outline="", tags="ui")
        for k, t, ic in s.tabs:
            a, b = s.pos[k]; act, hov = k == s.cur, k == s.hover; near = act and abs(s.x - a) < 30
            col = "#ffffff" if near else (ACC if (hov or act) else DIM); cut = ACC if near else ("#ffe3ef" if hov else PANEL)
            st = (a + b) / 2 - (24 + s.tf.measure(t)) / 2
            ico(s, ic, st + 10, 34 + (math.sin(s.ph * 2) * 1.8 if (hov or act) else 0), 9.5 + (1 if hov else 0), col, cut, "ui")
            s.create_text(st + 24, 34, text=t, fill=col, font=("Segoe UI", 11, "bold"), anchor="w", tags="ui")
        rr(s, W - 104, 20, W - 26, 54, 17, fill=lerp("#ffd9e8", "#5b3470", s.kn), outline=BORDER, width=2, tags="ui")
        kx = W - 87 + 44 * s.kn; rr(s, kx - 14, 23, kx + 14, 51, 14, fill=ACC, outline="#ffffff", width=2, tags="ui")
        ico(s, "moon" if s.kn > .5 else "sun", kx, 37, 7.5, "#ffffff", ACC, "ui")
        if s.hover == "tog": ico(s, "sparkle", W - 112, 22 + math.sin(s.ph * 3) * 2, 4, ACC, None, "ui")
        s.after(40, s.tick)

class Banner(tk.Canvas):
    """Page header: round icon badge, script title and a cluster of gently floating pink icons."""
    SET = [("bow", "#ff8fb8", "#ffffff"), ("cherry", CHERRY, LEAF), ("heart", "#ff6f9f", None), ("strawberry", "#ff5c7a", "#fff3b0"), ("sparkle", "#ffffff", None), ("flower", "#ffffff", "#ffc94d"), ("heart", "#ffffff", None), ("bow", "#ffffff", "#ff8fb8")]
    def __init__(s, p, title, sub, icon, h=86):
        super().__init__(p, height=h, bg=BG, highlightthickness=0); s.t, s.sub, s.icon, s.h, s.ph = title, sub, icon, h, 0.0
        s.bind("<Configure>", s.layout); s.after(60, s.tick)
    def layout(s, e=None):
        W = s.winfo_width(); s.delete("bg"); rnd = random.Random(7)
        rr(s, 2, 5, W - 2, s.h - 1, 24, fill="#f6cfe0", outline="", tags="bg"); rr(s, 1, 1, W - 1, s.h - 5, 24, fill="#ffd9e8", outline=BORDER, tags="bg")
        for _ in range(26):
            x, y, r = rnd.randint(30, max(31, W - 30)), rnd.randint(12, s.h - 18), rnd.choice((2, 3, 4)); s.create_oval(x - r, y - r, x + r, y + r, fill="#ffc7dc", width=0, tags="bg")
        s.tag_lower("bg")
    def tick(s):
        if s.winfo_ismapped():
            s.ph += .09; W = max(s.winfo_width(), 700); cy = (s.h - 4) / 2; s.delete("ui")
            s.create_oval(22, cy - 29, 80, cy + 29, fill=PANEL, outline=BORDER, width=2, tags="ui")
            ico(s, s.icon, 51, cy + math.sin(s.ph * 2) * 2, 14 + math.sin(s.ph * 2) * .8, ACC, PANEL, "ui")
            s.create_text(100, cy - 12, text=s.t, fill="#c8346f", font=(SCRIPT, 22), anchor="w", tags="ui")
            s.create_text(102, cy + 18, text=s.sub, fill="#a45c82", font=("Segoe UI", 9), anchor="w", tags="ui")
            for i, (nm, a, b) in enumerate(s.SET):
                ico(s, nm, W - 44 - i * 46 + math.sin(s.ph + i) * 5, cy + (-13 if i % 2 else 13) + math.cos(s.ph * 1.3 + i * 1.7) * 6, 10 + i % 3, a, b, "ui")
        s.after(45, s.tick)

class Footer(tk.Canvas):
    """Scrolling strip of bows / cherries / strawberries with a little script tagline."""
    NAMES = [("bow", BOW, "#e8508f"), ("cherry", CHERRY, LEAF), ("heart", "#ff8fb5", None), ("strawberry", "#ff5c7a", "#fff3b0"), ("sparkle", "#ffffff", None), ("flower", "#ffffff", "#ffd166")]
    def __init__(s, p, h=40):
        super().__init__(p, height=h, bg="#ffd6e6", highlightthickness=0); s.n, s.gap = 34, 74; s.xs = []
        for i in range(s.n):
            nm, a, b = s.NAMES[i % len(s.NAMES)]; x = 30 + i * s.gap; ico(s, nm, x, h / 2 + random.choice((-5, 0, 5)), 9, a, b, f"f{i}"); s.xs.append(x)
        s.bind("<Configure>", s.layout); s.tick()
    def layout(s, e):
        s.delete("lbl"); W = e.width; s.create_line(0, 0, W, 0, fill=BORDER, tags="lbl")
        rr(s, W / 2 - 210, 5, W / 2 + 210, int(s["height"]) - 5, 16, fill=PANEL, outline=BORDER, tags="lbl")
        s.create_text(W / 2, int(s["height"]) / 2, text="i'm just a girl  ♡  with a very secure lab", fill=ACC, font=(SCRIPT, 13), tags="lbl")
    def tick(s):
        for i in range(s.n):
            s.move(f"f{i}", -.7, 0); s.xs[i] -= .7
            if s.xs[i] < -30: s.move(f"f{i}", s.n * s.gap, 0); s.xs[i] += s.n * s.gap
        s.after(40, s.tick)

class Progress(tk.Canvas):
    def __init__(s, p): super().__init__(p, height=16, bg=PANEL, highlightthickness=0); s.target = s.val = 0.0; s.run = False
    def start(s): s.target = s.val = 0.0; s.run = True; s.loop()
    def finish(s): s.target = 1.0
    def loop(s):
        s.val += (s.target - s.val) * 0.25; s.delete("all"); W = max(s.winfo_width(), 40)
        rr(s, 0, 3, W, 13, 5, fill="#ffe3ef", outline=""); w = max(10, W * s.val)
        rr(s, 0, 3, w, 13, 5, fill=ACC_D, outline=""); s.create_polygon(heart_pts(max(8, w - 3), 8, 7), fill=ACC, outline="#ffffff") if s.run else None
        if s.target >= 1 and s.val > .995: s.run = False; s.after(500, lambda: s.delete("all")); return
        s.after(30, s.loop)

class Console(Card):
    def __init__(s, p, h=14):
        super().__init__(p, fill=PANEL2, pad=8); s.tok = 0
        s.t = tk.Text(s, bg=PANEL2, fg=TEXT, font=MONO, relief="flat", wrap="word", padx=10, pady=8, height=h, state="disabled", selectbackground="#f9c4da", insertbackground=ACC, highlightthickness=0)
        sb = ttk.Scrollbar(s, command=s.t.yview); s.t.configure(yscrollcommand=sb.set)
        s.t.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        for tag, kw in dict(head=dict(foreground=AMB, font=("Consolas", 10, "bold"), spacing1=8), ok=dict(foreground=GREEN, font=("Consolas", 10, "bold")),
                            err=dict(foreground=RED, font=("Consolas", 10, "bold")), dim=dict(foreground=DIM), curbg=dict(background="#ffe3ef")).items(): s.t.tag_configure(tag, **kw)
    def clear(s): s.tok += 1; s.t.config(state="normal"); s.t.delete("1.0", "end"); s.t.config(state="disabled")
    def show_upto(s, groups, i):
        s.t.config(state="normal"); s.t.delete("1.0", "end")
        for j in range(i + 1):
            start = s.t.index("end-1c")
            for tag, tx in groups[j][0]: s.t.insert("end", tx + "\n", tag)
            if j == i: s.t.tag_add("curbg", start, "end-1c")
        s.t.config(state="disabled"); s.t.see("end")
    def add(s, text, tag=None):
        s.t.config(state="normal"); s.t.insert("end", text + "\n", tag); s.t.config(state="disabled"); s.t.see("end")
    def play(s, groups, delay=80):
        """groups: list of (items[(tag,text)], callback|None) - revealed one after another."""
        s.clear(); tok = s.tok
        def go(i):
            if tok != s.tok or i >= len(groups): return
            items, cb = groups[i]
            for tag, tx in items: s.add(tx, tag)
            if cb: cb()
            s.after(delay, lambda: go(i + 1))
        go(0)

class Chip(tk.Canvas):
    """Option tile with icon. Its edges glow (pulse) while selected, flash + sparkle when clicked."""
    def __init__(s, p, label, icon, w, cb, h=46):
        super().__init__(p, width=w, height=h, bg=p.cget("bg"), highlightthickness=0, cursor="hand2")
        s.label, s.icon, s.w, s.h, s.cb = label, icon, w, h, cb; s.sel = s.over = s.loop = False; s.hov = s.glow = s.flash = s.ph = 0.0; s.parts = []
        s.bind("<Enter>", lambda e: s.hover(True)); s.bind("<Leave>", lambda e: s.hover(False)); s.bind("<ButtonPress-1>", s.press); s.draw()
    def hover(s, v): s.over = v; s.kick()
    def press(s, e):
        s.flash = 1.0
        for _ in range(8):
            a = random.uniform(0, 6.28); v = random.uniform(1.0, 2.8); s.parts.append([e.x, e.y, math.cos(a) * v, math.sin(a) * v - 1, 1.0, random.choice(("heart", "sparkle")), random.choice((ACC, "#f7a6c5"))])
        s.kick(); s.cb()
    def select(s, v): s.sel = v; s.kick()
    def kick(s):
        if not s.loop: s.loop = True; s.tick()
    def tick(s):
        s.ph += .2; tg = 1.0 if s.sel else 0.0; ov = 1.0 if s.over else 0.0
        s.glow += (tg - s.glow) * .22; s.hov += (ov - s.hov) * .3; s.flash *= .86
        for p in s.parts: p[0] += p[2]; p[1] += p[3]; p[3] += .1; p[4] -= .06
        s.parts = [p for p in s.parts if p[4] > 0]; s.draw()
        if s.sel or s.over or s.flash > .02 or s.parts or abs(s.glow - tg) > .01 or abs(s.hov - ov) > .01: s.after(30, s.tick)
        else: s.loop = False
    def draw(s):
        s.delete("all"); w, h = s.w, s.h; bgc = s.cget("bg"); g = s.glow; pulse = (math.sin(s.ph) * .5 + .5) if s.sel else 0.0
        st = min(1.0, g * (.55 + .45 * pulse) + s.flash); lift = -1.5 * s.hov; r = (h - 14) / 2; act = max(g, s.hov * .6)
        if st > .02:
            for d, a in ((5, .18), (3.2, .34), (1.5, .62)): rr(s, 7 - d, 7 - d + lift, w - 7 + d, h - 7 + d + lift, r + d, fill="", outline=lerp(bgc, ACC, a * st), width=2)
        body = lerp(PANEL2, "#ffe3ef", g)
        rr(s, 7, 7 + lift, w - 7, h - 7 + lift, r, fill=body, outline=lerp(BORDER, ACC, act), width=2)
        col = lerp(DIM, ACC, act); ico(s, s.icon, 25, h / 2 + lift + (math.sin(s.ph * 2) * 1.5 if s.sel else 0), 8, col, body)
        s.create_text(40, h / 2 + lift, text=s.label, fill=lerp(DIM, TEXT, g) if g > .5 else col, font=("Segoe UI", 10, "bold"), anchor="w")
        for p in s.parts: ico(s, p[5], p[0], p[1], 2.5 + 3 * p[4], p[6], None, "pt")

class ChipGroup(tk.Frame):
    """Row / grid of Chips bound to a StringVar (single choice) or an IntVar (toggle=True)."""
    def __init__(s, p, options, var, cb=None, per_row=99, toggle=False):
        super().__init__(p, bg=p.cget("bg")); s.var, s.cb, s.toggle, s.chips = var, cb, toggle, {}
        for i, (val, lab, ic) in enumerate(options):
            ch = Chip(s, lab, ic, int(text_w(lab) + 70), lambda v=val: s.click(v)); ch.grid(row=i // per_row, column=i % per_row, padx=1, pady=0); s.chips[val] = ch
        s.refresh()
    def click(s, v):
        if s.toggle: s.var.set(0 if s.var.get() else 1)
        else: s.var.set(v)
        s.refresh()
        if s.cb: s.cb(v)
    def refresh(s):
        cur = s.var.get()
        for v, ch in s.chips.items(): ch.select(bool(cur) if s.toggle else str(cur) == v)
    def select(s, v): s.var.set(v); s.refresh()

class SimConsole(tk.Frame):
    """Step-by-step simulation: numbered step bubbles, prev / play-pause / next / speed, current step highlighted."""
    def __init__(s, p, h=7):
        super().__init__(p, bg=BG); s.groups = []; s.i = -1; s.playing = False; s.delay = 800; s.job = None; s.spd = 1.0; s.ph = 0.0
        bar = tk.Frame(s, bg=BG); bar.pack(fill="x", pady=(0, 2)); ctl = tk.Frame(bar, bg=BG); ctl.pack(side="right")
        s.bprev = AnimButton(ctl, "", s.prev, 46, 30, "ghost", BG, icon="prev"); s.bplay = AnimButton(ctl, "", s.toggle, 46, 30, "primary", BG, icon="pause")
        s.bnext = AnimButton(ctl, "", s.next_, 46, 30, "ghost", BG, icon="next"); s.bspd = AnimButton(ctl, "1x", s.speed, 56, 30, "ghost", BG)
        for b in (s.bprev, s.bplay, s.bnext, s.bspd): b.pack(side="left", padx=3)
        s.cv = tk.Canvas(bar, height=36, bg=BG, highlightthickness=0); s.cv.pack(side="left", fill="x", expand=True); s.cv.bind("<Button-1>", s.chipclick)
        s.con = Console(s, h); s.con.pack(fill="both", expand=True); s.pulse()
    def step_w(s): return min(38, (max(s.cv.winfo_width(), 200) - 34) / max(len(s.groups), 1))
    def pulse(s): s.ph += .35; s.draw(); s.after(60, s.pulse)
    def draw(s):
        cv = s.cv; cv.delete("all"); n = len(s.groups)
        if not n: return
        st = s.step_w(); r = 11; y = 18
        for k in range(n):
            x = 18 + k * st
            if k: cv.create_line(x - st + r, y, x - r, y, fill=ACC if k <= s.i else BORDER, width=2)
            if k < s.i: cv.create_oval(x - r, y - r, x + r, y + r, fill=ACC, outline=ACC); col = "#ffffff"
            elif k == s.i:
                ring = r + 3 + 2 * math.sin(s.ph); cv.create_oval(x - ring, y - ring, x + ring, y + ring, outline=lerp(BG, ACC, .55), width=2)
                cv.create_oval(x - r, y - r, x + r, y + r, fill=ACC, outline="#ffffff", width=2); col = "#ffffff"
            else: cv.create_oval(x - r, y - r, x + r, y + r, fill=PANEL, outline=BORDER, width=2); col = DIM
            cv.create_text(x, y, text=str(k + 1), fill=col, font=("Segoe UI", 8, "bold"))
    def chipclick(s, e):
        if not s.groups: return
        k = int((e.x - 18 + s.step_w() / 2) // s.step_w())
        if 0 <= k < len(s.groups): s.pause(); s.goto(k)
    def cancel(s):
        if s.job: s.after_cancel(s.job); s.job = None
    def setplay(s, v): s.playing = v; s.bplay.icon = "pause" if v else "play"; s.bplay.draw()
    def pause(s): s.cancel(); s.setplay(False)
    def play(s, groups, delay=800):
        s.cancel(); s.groups = groups; s.i = -1; s.delay = delay; s.con.clear(); s.setplay(True); s.advance()
    def advance(s):
        if not s.playing: return
        if s.i < len(s.groups) - 1:
            s.goto(s.i + 1); s.job = s.after(int(s.delay / s.spd), s.advance)
        else: s.setplay(False)
    def goto(s, i):
        n = len(s.groups)
        if not n: return
        s.i = max(0, min(i, n - 1)); s.con.show_upto(s.groups, s.i); cb = s.groups[s.i][1]
        if cb: cb()
    def toggle(s):
        if s.playing: s.pause(); return
        if not s.groups: return
        if s.i >= len(s.groups) - 1: s.i = -1
        s.setplay(True); s.advance()
    def prev(s): s.pause(); s.goto(s.i - 1)
    def next_(s): s.pause(); s.goto(s.i + 1)
    def speed(s):
        s.spd = {1.0: 2.0, 2.0: .5, .5: 1.0}[s.spd]; s.bspd.text = {1.0: "1x", 2.0: "2x", .5: ".5x"}[s.spd]; s.bspd.draw()
    def clear(s): s.pause(); s.groups = []; s.i = -1; s.con.clear()

class Flow(tk.Canvas):
    def __init__(s, p): super().__init__(p, height=92, bg=PANEL, highlightthickness=0); s.labels = []; s.cur = -1; s.bind("<Configure>", lambda e: s.redraw())
    def set(s, labels): s.labels, s.cur = labels, -1; s.redraw()
    def geom(s, i):
        n = len(s.labels); W = max(s.winfo_width(), 600); gap = 34; bw = min(170, (W - 24 - gap * (n - 1)) / n); x = 12 + i * (bw + gap); return x, bw
    def redraw(s):
        s.delete("all")
        for i, lb in enumerate(s.labels):
            x, bw = s.geom(i); act = i == s.cur; done = i < s.cur
            rr(s, x, 16, x + bw, 76, 22, fill=ACC if act else (ACC_D if done else PANEL2), outline=ACC if (act or done) else BORDER, width=2)
            s.create_text(x + bw / 2, 46, text=lb, width=bw - 22, justify="center", font=("Segoe UI", 9, "bold"), fill="#ffffff" if (act or done) else DIM)
            if i: s.create_line(x - 28, 46, x - 6, 46, fill=ACC if i <= s.cur else BORDER, width=2, arrow="last")
    def go(s, i, k=0):
        if k == 0 and i > 0 and s.labels:
            x0, bw = s.geom(i - 1); x1, _ = s.geom(i); s.frames = 10
            def mv(f):
                s.delete("pkt")
                if f > s.frames: s.cur = i; s.redraw(); return
                x = x0 + bw + (x1 - x0 - bw) * f / s.frames; s.create_polygon(heart_pts(x, 46, 8), fill=ACC, outline="#ffffff", tags="pkt"); s.after(22, lambda: mv(f + 1))
            mv(0)
        else: s.cur = i; s.redraw()

def style_ttk(root):
    st = ttk.Style(root); st.theme_use("clam"); t = tr
    st.configure("TCombobox", fieldbackground=t(PANEL2), background=t("#ffe3ef"), foreground=t(TEXT), arrowcolor=t(ACC), bordercolor=t(BORDER), lightcolor=t(PANEL2), darkcolor=t(PANEL2), padding=5, font=FONT)
    st.map("TCombobox", fieldbackground=[("readonly", t(PANEL2))], foreground=[("readonly", t(TEXT))], bordercolor=[("focus", t(ACC))])
    st.configure("Vertical.TScrollbar", background=t("#f9c4da"), troughcolor=t(PANEL2), bordercolor=t(PANEL2), arrowcolor=t(ACC), lightcolor=t("#f9c4da"), darkcolor=t("#f9c4da"))
    root.option_add("*TCombobox*Listbox.background", t(PANEL2)); root.option_add("*TCombobox*Listbox.foreground", t(TEXT))
    root.option_add("*TCombobox*Listbox.selectBackground", t(ACC_D)); root.option_add("*TCombobox*Listbox.font", FONT)

def entry(p, var=None, w=30):
    return tk.Entry(p, textvariable=var, width=w, bg=PANEL2, fg=TEXT, insertbackground=ACC, relief="flat", font=MONO, highlightthickness=2, highlightbackground=BORDER, highlightcolor=ACC)
def textbox(p, h=4):
    t = tk.Text(p, height=h, bg=PANEL2, fg=TEXT, insertbackground=ACC, relief="flat", font=MONO, wrap="word", padx=8, pady=6, highlightthickness=2, highlightbackground=BORDER, highlightcolor=ACC, selectbackground="#f9c4da"); return t
def label(p, text, fg=DIM, font=FONT, bg=PANEL): return tk.Label(p, text=text, fg=fg, bg=bg, font=font)
def combo(p, vals, var, w=24, cb=None):
    c = ttk.Combobox(p, values=vals, textvariable=var, state="readonly", width=w, font=FONT)
    if cb: c.bind("<<ComboboxSelected>>", lambda e: cb())
    return c
def card(p, **kw): return Card(p, **kw)
def steps(lst): return [(("head", f"► {t}"), ("dim", b)) for t, b in lst]

# ---------------------------------------------------------------- page 1: single algorithms
AICON = dict(gen="key", enc="lock", dec="unlock", hash="hash", sign="pen", verify="shield")
AVAIL = {"S-DES": "gen enc dec", "DES": "gen enc dec", "RSA": "gen enc dec", "Diffie-Hellman": "gen enc", "MD5": "hash", "SHA-1": "hash", "DSS": "gen sign verify", "Vigenère": "gen enc dec"}
ALGOS = [("S-DES", "S-DES", "lock"), ("DES", "DES", "shield"), ("RSA", "RSA", "key"), ("Diffie-Hellman", "DH", "swap"), ("MD5", "MD5", "hash"), ("SHA-1", "SHA-1", "finger"),
         ("DSS", "DSS", "pen"), ("Vigenère", "Vigenère", "letters"), ("Pipeline", "Pipeline", "chain")]

class AlgoPage(tk.Frame):
    def __init__(s, p, app):
        super().__init__(p, bg=BG); s.app = app; s.last = "S-DES"
        Banner(s, "Algorithms", "S-DES · DES · RSA · Diffie-Hellman · MD5 · SHA-1 · DSS · Vigenère", "key", 70).pack(fill="x", padx=18, pady=(12, 0)); c = card(s); c.pack(fill="x", padx=18, pady=(8, 6))
        s.algo = tk.StringVar(value="S-DES"); s.key = tk.StringVar(); s.bits = tk.StringVar(value="32"); s.num = tk.IntVar(); s.sig = tk.StringVar()
        s.grp = ChipGroup(c, ALGOS, s.algo, s.pick); s.grp.pack(anchor="w", padx=8, pady=(10, 2))
        top = tk.Frame(c, bg=PANEL); top.pack(fill="x", padx=14, pady=(4, 2))
        s.kf = tk.Frame(top, bg=PANEL); label(s.kf, "Key").pack(anchor="w"); entry(s.kf, s.key, 34).pack(ipady=4)
        s.bf = tk.Frame(top, bg=PANEL); label(s.bf, "Bits").pack(anchor="w"); entry(s.bf, s.bits, 6).pack(ipady=4)
        s.nf = ChipGroup(top, [("1", "Numeric message", "hash")], s.num, None, toggle=True)
        for i, w in enumerate((s.kf, s.bf, s.nf)): w.grid(row=0, column=i, padx=(0, 14), sticky="s")
        label(c, "Input").pack(anchor="w", padx=14, pady=(6, 2)); s.inp = textbox(c, 3); s.inp.pack(fill="x", padx=14); s.inp.insert("1.0", "Hello Lab")
        s.sf = tk.Frame(c, bg=PANEL); label(s.sf, "Signature (r,s)").pack(anchor="w", pady=(6, 2)); entry(s.sf, s.sig, 90).pack(fill="x", ipady=4)
        bt = tk.Frame(c, bg=PANEL); bt.pack(fill="x", padx=14, pady=10); s.btn = {}
        for k, t in dict(gen="Generate Keys", enc="Encrypt", dec="Decrypt", hash="Hash", sign="Sign", verify="Verify").items():
            b = AnimButton(bt, t, lambda k=k: s.act(k), None, 38, "primary" if k in ("enc", "hash", "sign") else "ghost", icon=AICON[k]); b.pack(side="left", padx=(0, 10)); s.btn[k] = b
        s.con = SimConsole(s, 6); s.con.pack(fill="both", expand=True, padx=18, pady=(0, 10)); s.refresh()
    def pick(s, v):
        if v == "Pipeline": s.grp.select(s.last); s.app.show("p"); return
        s.last = v; s.refresh()
    def refresh(s):
        a = s.algo.get(); ok = AVAIL[a].split()
        for k, b in s.btn.items(): b.set_enabled(k in ok)
        for w, show in ((s.kf, a in ("S-DES", "DES", "Vigenère")), (s.bf, a in ("RSA", "Diffie-Hellman", "DSS")), (s.nf, a == "RSA")):
            w.grid() if show else w.grid_remove()
        s.sf.pack(fill="x", padx=14, before=s.sf.master.winfo_children()[-1]) if a == "DSS" else s.sf.pack_forget()
    def bitsv(s): return max(8, min(128, int(s.bits.get() or 32)))
    def state(s): return dict(algo=s.algo.get(), key=s.key.get(), bits=s.bits.get(), num=s.num.get(), sig=s.sig.get(), inp=s.inp.get("1.0", "end-1c"))
    def restore(s, d):
        s.algo.set(d["algo"]); s.key.set(d["key"]); s.bits.set(d["bits"]); s.num.set(d["num"]); s.sig.set(d["sig"]); s.last = d["algo"]
        s.inp.delete("1.0", "end"); s.inp.insert("1.0", d["inp"]); s.grp.refresh(); s.nf.refresh(); s.refresh()
    def act(s, action):
        try: items = s.run(s.algo.get(), action, s.inp.get("1.0", "end-1c"))
        except Exception as e: items = [(("err", f"Error: {e}"),)]
        s.con.play([([x for x in g], None) for g in items], 800)
    def run(s, algo, a, txt):
        kr = s.app.kr; key = s.key.get().strip(); out = []
        if algo == "S-DES":
            if a == "gen":
                key = "".join(random.choice("01") for _ in range(10)); s.key.set(key); return steps(cc.sdes_key_trace(key)) + [(("ok", f"Key = {key}"),)]
            dec = a == "dec"; k1, k2 = cc.sdes_keys(key); tr = []
            if re.fullmatch("[01]{8}", txt.strip()): res = cc.sdes_block(txt.strip(), k1, k2, dec, tr)
            else:
                data = bytes.fromhex(txt.replace(" ", "")) if dec else txt.encode(); r = cc.sdes_bytes(data, key, dec, tr); res = r.decode(errors="replace") if dec else r.hex()
            return steps(cc.sdes_key_trace(key)) + [(("head", "► Message " + ("decryption" if dec else "encryption") + " (first byte shown)"), ("dim", "\n".join(tr)))] + [(("ok", f"Result: {res}"),)]
        if algo == "DES":
            if a == "gen":
                key = secrets.token_hex(8); s.key.set(key); return steps(cc.des_trace(key, b"\0" * 8)[:3]) + [(("ok", f"Key = {key}"),)]
            if not key: raise ValueError("Enter a key or press Generate Keys")
            if a == "enc":
                d = txt.encode(); n = 8 - len(d) % 8; first = (d + bytes([n]) * n)[:8]; ct = cc.des_encrypt(d, key)
                return steps(cc.des_trace(key, first)) + [(("ok", f"Ciphertext: {ct.hex()}"),)]
            pt = cc.des_decrypt(bytes.fromhex(txt.replace(" ", "")), key)
            return [(("head", "► Decryption"), ("dim", "Same 16 Feistel rounds, sub-keys used in reverse order (K16 ... K1)"))] + [(("ok", f"Plaintext: {pt.decode(errors='replace')}"),)]
        if algo == "RSA":
            if a == "gen": r = s.app.kr.rsa = cc.rsa_generate(s.bitsv())
            else: r = kr.ensure("rsa", s.bitsv())
            info = [("Step-1: choose 2 prime numbers", f"P = {r['p']}\nQ = {r['q']}"), ("Step-2: n = P * Q", f"n = {r['n']}"), ("Step-3: Euler phi = (P-1)*(Q-1)", f"phi(n) = {r['phi']}"),
                    ("Step-4: choose e  (1 < e < phi, coprime with phi)", f"e = {r['e']}      Public key  = (n, e)"), ("Private key  d  ( e*d = 1 mod phi )", f"d = {r['d']}")]
            if a == "gen": return steps(info) + [(("ok", "RSA key pair generated"),)]
            if s.num.get():
                if a == "enc":
                    m = int(txt)
                    if m >= r["n"]: raise ValueError("numeric message must be smaller than n")
                    return steps(info[3:4]) + [(("head", "► c = m^e mod n"), ("dim", f"m = {m}")), (("ok", f"c = {pow(m, r['e'], r['n'])}"),)]
                c = int(txt); return [(("head", "► m = c^d mod n"), ("dim", f"c = {c}")), (("ok", f"m = {pow(c, r['d'], r['n'])}"),)]
            if a == "enc": bl = cc.rsa_enc_bytes(txt.encode(), r["n"], r["e"]); return steps(info[3:4]) + [(("head", "► Encryption  c = m^e mod n  (per block)"), ("dim", f"{len(bl)} block(s)")), (("ok", "Ciphertext: " + ", ".join(map(str, bl))),)]
            nums = [int(x) for x in re.split(r"[,\s]+", txt.strip()) if x]; return [(("head", "► Decryption  m = c^d mod n  (per block)"),), (("ok", "Plaintext: " + cc.rsa_dec_bytes(nums, r["n"], r["d"]).decode(errors="replace")),)]
        if algo == "Diffie-Hellman":
            d = s.app.kr.dh = cc.dh_generate(s.bitsv()) if a == "gen" else kr.ensure("dh", s.bitsv()); p, g = d["p"], d["g"]; sec = pow(d["B"], d["a"], p)
            return steps([("Step 1: User1 and User2 get public numbers", f"P = {p}\nG = {g}   (primitive root of P)"), ("Step 2: private keys", f"a (User1) = {d['a']}\nb (User2) = {d['b']}"),
                          ("Step 3: public values  X = G^a mod P ,  Y = G^b mod P", f"X = {d['A']}\nY = {d['B']}"), ("Step 4/5: exchange public numbers over the open channel", "User1 receives Y,  User2 receives X"),
                          ("Step 6: symmetric keys  Ka = Y^a mod P ,  Kb = X^b mod P", f"Ka = {pow(d['B'], d['a'], p)}\nKb = {pow(d['A'], d['b'], p)}")]) + \
                   [(("ok", f"Step 7: shared secret = {sec}   (equal: {sec == pow(d['A'], d['b'], p)})"), ("dim", f"DES key derived = SHA-1(secret)[:8] = {cc.dh_key_from_secret(sec).hex()}"))]
        if algo in ("MD5", "SHA-1"):
            inf = {}; dg = cc.HASHES[algo](txt.encode(), inf); return steps(inf["steps"]) + [(("ok", f"{algo} = {dg.hex()}"),)]
        if algo == "Vigenère":
            if a == "gen":
                key = "".join(random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(6)); s.key.set(key)
                return [(("head", "► Key generation"), ("dim", "a short word - it is repeated along the whole message")), (("ok", f"Key = {key}"),)]
            if not key: raise ValueError("Enter a key or press Generate Keys")
            dec = a == "dec"; data = bytes.fromhex(txt.replace(" ", "")) if dec else txt.encode(); tr_ = cc.vigenere_trace(data, key, dec); res = cc.vigenere(data, key, dec)
            return [(("head", "► Step 1: repeat the key along the message (values are byte codes)"), ("dim", tr_[0])),
                    (("head", "► Step 2: " + ("shift back   p = (c - k) mod 256" if dec else "shift every byte   c = (p + k) mod 256") + "   (first bytes)"), ("dim", "\n".join(tr_[1:]))),
                    (("ok", ("Plaintext: " + res.decode(errors="replace")) if dec else ("Ciphertext: " + res.hex())),)]
        if algo == "DSS":
            d = s.app.kr.dss = cc.dss_generate(s.bitsv()) if a == "gen" else kr.ensure("dss", s.bitsv())
            pub = ("Global public key + keys", f"p = {d['p']}\nq = {d['q']}\ng = {d['g']}\nPrivate x = {d['x']}\nPublic  y = g^x mod p = {d['y']}")
            if a == "gen": return steps([pub]) + [(("ok", "DSS keys generated"),)]
            if a == "sign":
                inf = {}; r, sg = cc.dss_sign(txt.encode(), d, inf); s.sig.set(f"{hex(r)},{hex(sg)}")
                return steps([("Sender side: inputs = hash code, random k, private key x, global public key", f"SHA-1(M) mod q = H = {inf['h']}\nk = {inf['k']}"), ("r = (g^k mod p) mod q ;  s = k^-1 (H + x r) mod q", f"r = {r}\ns = {sg}")]) + [(("ok", "Signature (r,s) written to the Signature box"),)]
            r, sg = [int(x, 16) for x in s.sig.get().split(",")]; inf = {}; ok = cc.dss_verify(txt.encode(), (r, sg), d, inf)
            return steps([("Receiver side: hash code of received message + (r,s) + sender public key", f"H = {inf.get('h')}"), ("w = s^-1 ; u1 = H w ; u2 = r w ; v = (g^u1 * y^u2 mod p) mod q", f"w = {inf.get('w')}\nu1 = {inf.get('u1')}\nu2 = {inf.get('u2')}\nv = {inf.get('v')}\nr = {r}")]) + \
                   [(("ok" if ok else "err", "VALID signature  (v == r)" if ok else "INVALID signature  (v != r)"),)]


# ---------------------------------------------------------------- page 2: pipeline (algorithm chaining)
PSTEPS = [("DES Encrypt", "DES", "shield"), ("S-DES Encrypt", "S-DES", "lock"), ("Vigenère Encrypt", "Vigenère", "letters"), ("RSA Encrypt", "RSA", "key"),
          ("DH → DES key", "DH → key", "swap"), ("MD5 Hash", "MD5", "hash"), ("SHA-1 Hash", "SHA-1", "finger"), ("DSS Sign", "DSS sign", "pen")]
PRESETS = [("p1", "Encrypt → Hash", "lock", ["DES Encrypt", "SHA-1 Hash"]), ("p2", "Hash → Sign", "pen", ["SHA-1 Hash", "DSS Sign"]),
           ("p3", "DH → DES key → Encrypt", "swap", ["DH → DES key", "DES Encrypt"]), ("p4", "Layered cipher + MD5", "chain", ["Vigenère Encrypt", "DES Encrypt", "MD5 Hash"])]

class PipelinePage(tk.Frame):
    def __init__(s, p, app):
        super().__init__(p, bg=BG); s.app = app; s.chain = []
        Banner(s, "Pipeline Builder", "chain algorithms - every step feeds the next one and every stage is logged", "chain", 70).pack(fill="x", padx=18, pady=(12, 0))
        c = card(s); c.pack(fill="x", padx=18, pady=(8, 6)); s.pre = tk.StringVar()
        label(c, "Presets").pack(anchor="w", padx=14, pady=(8, 0)); s.pgrp = ChipGroup(c, [(k, t, i) for k, t, i, _ in PRESETS], s.pre, s.preset); s.pgrp.pack(anchor="w", padx=8)
        label(c, "Add a step").pack(anchor="w", padx=14, pady=(4, 2)); g = tk.Frame(c, bg=PANEL); g.pack(anchor="w", padx=12)
        for n, short, ic in PSTEPS: AnimButton(g, short, lambda n=n: s.add(n), None, 30, "ghost", PANEL, icon=ic).pack(side="left", padx=2)
        mid = tk.Frame(c, bg=PANEL); mid.pack(fill="x", padx=14, pady=(8, 2))
        L = tk.Frame(mid, bg=PANEL); L.pack(side="left", anchor="n"); label(L, "Chain  (runs top → bottom)").pack(anchor="w")
        lr = tk.Frame(L, bg=PANEL); lr.pack(anchor="w")
        s.lb = tk.Listbox(lr, height=4, width=30, bg=PANEL2, fg=TEXT, selectbackground=ACC_D, selectforeground="#ffffff", font=MONO, relief="flat", highlightthickness=2, highlightbackground=BORDER, highlightcolor=ACC, activestyle="none", exportselection=False)
        s.lb.pack(side="left"); bt = tk.Frame(lr, bg=PANEL); bt.pack(side="left", padx=8)
        for i, (ic, f) in enumerate((("up", s.up), ("down", s.down), ("x", s.rem), ("refresh", s.clear))): AnimButton(bt, "", f, 44, 28, "ghost", PANEL, icon=ic).grid(row=i // 2, column=i % 2, padx=2, pady=1)
        R = tk.Frame(mid, bg=PANEL); R.pack(side="left", anchor="n", padx=(26, 0))
        s.k_des = tk.StringVar(value="SecretK1"); s.k_sdes = tk.StringVar(value="1010000010"); s.k_vig = tk.StringVar(value="LAB")
        for i, (t, v) in enumerate((("DES key", s.k_des), ("S-DES key", s.k_sdes), ("Vigenère key", s.k_vig))):
            label(R, t).grid(row=0, column=i, sticky="w", padx=(0, 10)); entry(R, v, 16).grid(row=1, column=i, padx=(0, 10), ipady=3)
        label(R, "Input").grid(row=2, column=0, sticky="w", pady=(6, 0)); s.inp = textbox(R, 2); s.inp.grid(row=3, column=0, columnspan=3, sticky="ew", padx=(0, 10)); s.inp.insert("1.0", "Hello Lab")
        label(R, "Bundle").grid(row=4, column=0, sticky="w", pady=(4, 0)); s.bun = textbox(R, 2); s.bun.grid(row=5, column=0, columnspan=3, sticky="ew", padx=(0, 10))
        b2 = tk.Frame(c, bg=PANEL); b2.pack(fill="x", padx=14, pady=10)
        AnimButton(b2, "Run Pipeline", s.run, None, 38, "primary", icon="chain").pack(side="left", padx=(0, 10)); AnimButton(b2, "Reverse (Decrypt / Verify)", s.reverse, None, 38, "ghost", icon="unlock").pack(side="left")
        s.con = SimConsole(s, 5); s.con.pack(fill="both", expand=True, padx=18, pady=(0, 10)); s.preset("p1")
    def fill(s):
        s.lb.delete(0, "end")
        for i, n in enumerate(s.chain): s.lb.insert("end", f"{i + 1}.  {n}")
    def preset(s, k):
        s.pre.set(k); s.pgrp.refresh(); s.chain = list(next(x[3] for x in PRESETS if x[0] == k)); s.fill()
    def add(s, n): s.chain.append(n); s.pre.set(""); s.pgrp.refresh(); s.fill(); s.lb.see("end")
    def sel(s): x = s.lb.curselection(); return x[0] if x else None
    def up(s):
        i = s.sel()
        if i: s.chain[i - 1], s.chain[i] = s.chain[i], s.chain[i - 1]; s.fill(); s.lb.selection_set(i - 1)
    def down(s):
        i = s.sel()
        if i is not None and i < len(s.chain) - 1: s.chain[i + 1], s.chain[i] = s.chain[i], s.chain[i + 1]; s.fill(); s.lb.selection_set(i + 1)
    def rem(s):
        i = s.sel()
        if i is not None: s.chain.pop(i); s.fill()
    def clear(s): s.chain = []; s.pre.set(""); s.pgrp.refresh(); s.fill()
    def ctx(s): return dict(des_key=s.k_des.get(), sdes_key=s.k_sdes.get().strip(), vig_key=s.k_vig.get())
    def hl(s, j):
        s.lb.selection_clear(0, "end")
        if 0 <= j < s.lb.size(): s.lb.selection_set(j); s.lb.see(j)
    def show(s, stages, final, n, rev):
        g = [([("head", f"[{i}] {t}"), ("dim", b)], (lambda j=(n - i if rev else i - 1): s.hl(j))) for i, t, b in stages]; g.append(([final], None)); s.con.play(g, 1000)
    def run(s):
        try:
            if not s.chain: raise ValueError("Add at least one step (or choose a preset)")
            b, st = cc.pipeline_run(list(s.chain), s.inp.get("1.0", "end-1c").encode(), s.ctx(), s.app.kr)
            s.bun.delete("1.0", "end"); s.bun.insert("1.0", json.dumps(b)); s.show(st, ("ok", "Pipeline finished - bundle created"), len(s.chain), False)
        except Exception as e: s.con.play([([("err", f"Error: {e}")], None)])
    def reverse(s):
        try:
            b = json.loads(s.bun.get("1.0", "end-1c") or "{}"); data, st, ok = cc.pipeline_reverse(b, s.ctx(), s.app.kr)
            fin = ("ok", "Recovered: " + data.decode(errors="replace") + "   (all checks passed)") if ok else ("err", "A hash / signature check FAILED - the data was changed")
            s.show(st, fin, len(b["steps"]), True)
        except json.JSONDecodeError: s.con.play([([("err", "No valid bundle yet - run the pipeline first")], None)])
        except Exception as e: s.con.play([([("err", f"Error: {e}")], None)])
    def state(s): return dict(chain=list(s.chain), pre=s.pre.get(), d=s.k_des.get(), sd=s.k_sdes.get(), v=s.k_vig.get(), inp=s.inp.get("1.0", "end-1c"), bun=s.bun.get("1.0", "end-1c"))
    def restore(s, d):
        s.chain = d["chain"]; s.fill(); s.k_des.set(d["d"]); s.k_sdes.set(d["sd"]); s.k_vig.set(d["v"]); s.inp.delete("1.0", "end"); s.inp.insert("1.0", d["inp"]); s.bun.insert("1.0", d["bun"])

# ---------------------------------------------------------------- page 3: hybrids
H = {1: dict(desc="DES is fast but both sides need the same key; RSA solves the key problem. The data is encrypted with a random DES key, and that DES key is encrypted with the receiver's RSA public key.",
             enc=["Plaintext", "Random DES key K", "DES encrypt data", "RSA encrypt K (n, e)", "Bundle {C , E(K)}"], dec=["Bundle {C , E(K)}", "RSA decrypt K (d)", "DES decrypt data", "Plaintext"], b1="Encrypt (RSA + DES)", b2="Decrypt"),
     2: dict(desc="Diffie-Hellman lets two people compute the same secret number without ever sending it. That number is turned into an 8-byte DES key (SHA-1), and DES encrypts the message with it.",
             enc=["Plaintext", "DH shared secret S", "DES key K from S", "DES encrypt data", "Bundle {A , C}"], dec=["Bundle {A , C}", "DH secret S = A^b", "DES key K from S", "DES decrypt data", "Plaintext"], b1="Encrypt (DH + DES)", b2="Decrypt")}

class HybridPage(tk.Frame):
    def __init__(s, p, app):
        super().__init__(p, bg=BG); s.app = app; s.h = 1; s.sel = tk.StringVar(value="1")
        Banner(s, "Hybrid Lab", "two algorithms working together as one secure scheme", "bow", 70).pack(fill="x", padx=18, pady=(12, 0))
        c = card(s); c.pack(fill="x", padx=18, pady=(8, 6)); s.hg = ChipGroup(c, [("1", "RSA + DES", "key"), ("2", "DH + DES", "swap")], s.sel, lambda v: s.pick(int(v))); s.hg.pack(anchor="w", padx=8, pady=(10, 0))
        s.desc = tk.Label(c, fg=TEXT, bg=PANEL, font=FONT, wraplength=1000, justify="left"); s.desc.pack(anchor="w", padx=14, pady=(6, 2))
        s.flow = Flow(c); s.flow.pack(fill="x", padx=10)
        row = tk.Frame(c, bg=PANEL); row.pack(fill="x", padx=14, pady=(2, 0)); row.columnconfigure((0, 1), weight=1, uniform="a")
        label(row, "Input").grid(row=0, column=0, sticky="w"); label(row, "Bundle").grid(row=0, column=1, sticky="w", padx=(10, 0))
        s.inp = textbox(row, 3); s.inp.grid(row=1, column=0, sticky="ew"); s.inp.insert("1.0", "Hello Lab")
        s.bun = textbox(row, 3); s.bun.grid(row=1, column=1, sticky="ew", padx=(10, 0))
        bt = tk.Frame(c, bg=PANEL); bt.pack(fill="x", padx=14, pady=10)
        s.b1 = AnimButton(bt, "", s.do_enc, 220, 38, icon="lock"); s.b2 = AnimButton(bt, "", s.do_dec, 150, 38, kind="ghost", icon="unlock"); s.b1.pack(side="left", padx=(0, 10)); s.b2.pack(side="left", padx=(0, 10))
        AnimButton(bt, "New Keys", s.newkeys, None, 38, kind="ghost", icon="sparkle").pack(side="left"); s.bits = tk.StringVar(value="64"); label(bt, "  bits:").pack(side="left"); entry(bt, s.bits, 5).pack(side="left", ipady=3)
        s.con = SimConsole(s, 5); s.con.pack(fill="both", expand=True, padx=18, pady=(0, 10)); s.pick(1)
    def pick(s, i):
        s.h = i; d = H[i]; s.desc.config(text=d["desc"]); s.b1.text, s.b2.text = d["b1"], d["b2"]; s.b1.draw(); s.b2.draw(); s.flow.set(d["enc"]); s.con.clear(); s.bun.delete("1.0", "end")
    def newkeys(s):
        b = max(10, min(128, int(s.bits.get() or 64))); k = s.app.kr; k.rsa = cc.rsa_generate(b); k.dh = cc.dh_generate(b); k.dss = cc.dss_generate(b)
        s.con.play([([("ok", "New RSA + DH + DSS keys generated"), ("dim", f"RSA n = {k.rsa['n']}   e = {k.rsa['e']}\nDH  p = {k.dh['p']}   g = {k.dh['g']}")], None)], 10)
    def show(s, stages, final, nodes):
        s.flow.set(nodes); g = [([("head", f"[{i}] {t}"), ("dim", b)], (lambda i=i: s.flow.go(i))) for i, t, b in stages]; g.append(([final], None)); s.con.play(g, 1100)
    def do_enc(s):
        try:
            data = s.inp.get("1.0", "end-1c").encode(); b, st = (cc.hybrid1_encrypt if s.h == 1 else cc.hybrid2_encrypt)(data, s.app.kr)
            s.bun.delete("1.0", "end"); s.bun.insert("1.0", json.dumps(b, indent=1)); s.show(st, ("ok", "Bundle created"), H[s.h]["enc"])
        except Exception as e: s.con.play([([("err", f"Error: {e}")], None)])
    def do_dec(s):
        try:
            b = json.loads(s.bun.get("1.0", "end-1c") or "{}"); d, st = (cc.hybrid1_decrypt if s.h == 1 else cc.hybrid2_decrypt)(b, s.app.kr)
            s.show(st, ("ok", "Recovered plaintext: " + d.decode(errors="replace")), H[s.h]["dec"])
        except json.JSONDecodeError: s.con.play([([("err", "No valid bundle yet - run Encrypt first")], None)])
        except Exception as e: s.con.play([([("err", f"Error: {e}")], None)])
    def state(s): return dict(h=s.h, inp=s.inp.get("1.0", "end-1c"), bun=s.bun.get("1.0", "end-1c"))
    def restore(s, d):
        s.sel.set(str(d["h"])); s.hg.refresh(); s.pick(d["h"]); s.inp.delete("1.0", "end"); s.inp.insert("1.0", d["inp"]); s.bun.insert("1.0", d["bun"])

# ---------------------------------------------------------------- page 4: files
class FilePage(tk.Frame):
    def __init__(s, p, app):
        super().__init__(p, bg=BG); s.app = app; s.path = ""
        Banner(s, "File Vault", "encrypt, sign and hash your files - keep them cute and safe", "folder", 70).pack(fill="x", padx=18, pady=(12, 0)); c = card(s); c.pack(fill="x", padx=18, pady=(8, 8))
        s.mode = tk.StringVar(value=cc.FILE_MODES[1]); s.integ = tk.StringVar(value="None"); s.key = tk.StringVar()
        r = tk.Frame(c, bg=PANEL); r.pack(fill="x", padx=14, pady=(10, 0)); label(r, "Method").grid(row=0, column=0, sticky="w"); label(r, "Integrity check").grid(row=0, column=1, sticky="w", padx=(18, 0))
        s.mg = ChipGroup(r, [(cc.FILE_MODES[0], "DES", "shield"), (cc.FILE_MODES[1], "RSA + DES", "key"), (cc.FILE_MODES[2], "DH + DES", "swap")], s.mode, lambda v: s.upd()); s.mg.grid(row=1, column=0, sticky="w")
        s.ig = ChipGroup(r, [("None", "None", "x"), ("SHA-1", "SHA-1", "finger"), ("MD5", "MD5", "hash"), ("DSS", "DSS signature", "pen")], s.integ); s.ig.grid(row=1, column=1, sticky="w", padx=(18, 0))
        s.kf = tk.Frame(r, bg=PANEL); label(s.kf, "DES key").pack(anchor="w"); entry(s.kf, s.key, 22).pack(ipady=4); s.kf.grid(row=1, column=2, sticky="s", padx=(18, 0))
        r2 = tk.Frame(c, bg=PANEL); r2.pack(fill="x", padx=14, pady=(8, 0)); AnimButton(r2, "Choose File", s.choose, None, 38, kind="ghost", icon="file").pack(side="left")
        s.fl = label(r2, "  No file selected", DIM); s.fl.pack(side="left")
        r3 = tk.Frame(c, bg=PANEL); r3.pack(fill="x", padx=14, pady=10)
        for t, f, k, ic in (("Encrypt / Sign", s.enc, "primary", "lock"), ("Decrypt / Verify", s.dec, "primary", "unlock"), ("Hash File", s.hashf, "ghost", "hash"), ("Save Keys", s.savek, "ghost", "save"), ("Load Keys", s.loadk, "ghost", "load"), ("New Keys", s.newk, "ghost", "sparkle")):
            AnimButton(r3, t, f, None, 38, k, icon=ic).pack(side="left", padx=(0, 10))
        s.pg = Progress(c); s.pg.pack(fill="x", padx=14, pady=(0, 12))
        s.con = Console(s, 9); s.con.pack(fill="both", expand=True, padx=18, pady=(0, 10)); s.upd()
    def upd(s): s.kf.grid() if s.mode.get() == cc.FILE_MODES[0] else s.kf.grid_remove()
    def state(s): return dict(mode=s.mode.get(), integ=s.integ.get(), key=s.key.get(), path=s.path)
    def restore(s, d):
        s.mode.set(d["mode"]); s.integ.set(d["integ"]); s.key.set(d["key"]); s.mg.refresh(); s.ig.refresh(); s.upd()
        if d["path"]: s.path = d["path"]; s.fl.config(text=f"  {os.path.basename(s.path)}   ({os.path.getsize(s.path)} bytes)", fg=ACC)
    def log(s, tag, t): s.con.add(t, tag)
    def choose(s):
        p = filedialog.askopenfilename(title="Choose a file")
        if p: s.path = p; s.fl.config(text=f"  {os.path.basename(p)}   ({os.path.getsize(p)} bytes)", fg=ACC)
    def need(s):
        if not s.path: messagebox.showinfo("Secure Data Lab", "Choose a file first."); return False
        return True
    def bg(s, fn, done):
        s.pg.start(); q = queue.Queue()
        def w():
            try: q.put(("ok", fn(lambda f: setattr(s.pg, "target", f))))
            except Exception as e: q.put(("err", e))
        threading.Thread(target=w, daemon=True).start()
        def poll():
            try: st, r = q.get_nowait()
            except queue.Empty: s.after(60, poll); return
            s.pg.finish()
            if st == "err": s.log("err", f"✖ {r}"); messagebox.showerror("Secure Data Lab", str(r))
            else: done(r)
        poll()
    def report(s, stages):
        for i, t, b in stages: s.log("head", f"► {t}"); s.log("dim", b) if b else None
    def enc(s):
        if not s.need(): return
        s.con.clear(); name = os.path.basename(s.path); data = open(s.path, "rb").read(); s.log("head", f"► Encrypting {name}  ({s.mode.get()}, integrity: {s.integ.get()})")
        def done(r):
            pkg, st = r; s.report(st); out = filedialog.asksaveasfilename(initialfile=name + ".sdl", defaultextension=".sdl", title="Save encrypted package")
            if out: open(out, "wb").write(pkg); s.log("ok", f"✔ Saved: {out}")
        s.bg(lambda pr: cc.file_encrypt(s.mode.get(), data, name, s.app.kr, s.key.get(), s.integ.get(), pr), done)
    def dec(s):
        if not s.need(): return
        s.con.clear(); pkg = open(s.path, "rb").read(); s.log("head", "► Reading package ...")
        def done(r):
            fn, data, st, ok = r; s.report(st)
            s.log("ok", "✔ Success - saving with the original file name")
            out = filedialog.asksaveasfilename(initialfile=fn, title="Save recovered file")
            if out: open(out, "wb").write(data); s.log("ok", f"✔ Saved: {out}")
        s.bg(lambda pr: cc.file_decrypt(pkg, s.app.kr, s.key.get(), pr), done)
    def hashf(s):
        if not s.need(): return
        s.con.clear(); data = open(s.path, "rb").read()
        s.bg(lambda pr: {k: f(data).hex() for k, f in cc.HASHES.items()}, lambda r: [s.log("ok", f"{k:6}: {v}") for k, v in r.items()])
    def newk(s):
        s.app.kr.rsa = cc.rsa_generate(64); s.app.kr.dss = cc.dss_generate(64); s.app.kr.dh = cc.dh_generate(64); s.con.clear(); s.log("ok", "✔ New RSA / DSS / DH keys generated")
    def savek(s):
        s.app.kr.ensure("rsa"); s.app.kr.ensure("dss"); s.app.kr.ensure("dh"); out = filedialog.asksaveasfilename(initialfile="keys.json", defaultextension=".json", title="Save key file")
        if out: open(out, "w").write(s.app.kr.to_json()); s.log("ok", f"✔ Keys saved to {out}")
    def loadk(s):
        p = filedialog.askopenfilename(title="Load key file", filetypes=[("Key file", "*.json")])
        if p:
            try: s.app.kr = cc.KeyRing.from_json(open(p).read()); s.log("ok", f"✔ Keys loaded from {p}")
            except Exception: s.log("err", "✖ Not a valid key file")

# ---------------------------------------------------------------- bow that follows the mouse (Windows)
class BowCursor:
    """A small bow floats next to the pointer, leaves hearts / sparkles behind and bursts when you click.
    Uses a click-through, colour-keyed overlay window; silently disabled where that is not supported."""
    KEY, S = "#010203", 240
    def __init__(s, root):
        s.root, s.ok, s.parts, s.x, s.y, s.lx, s.ly, s.shown, s.ph = root, False, [], None, None, 0, 0, False, 0.0
        try:
            if root.tk.call("tk", "windowingsystem") != "win32": return
            t = s.top = tk.Toplevel(root); t.withdraw(); t.overrideredirect(True); t.attributes("-topmost", True); t.attributes("-transparentcolor", s.KEY)
            try: t.attributes("-disabled", True)
            except Exception: pass
            s.cv = tk.Canvas(t, width=s.S, height=s.S, bg=s.KEY, highlightthickness=0); s.cv.pack(); t.geometry(f"{s.S}x{s.S}+0+0")
            root.bind_all("<ButtonPress-1>", s.click, add="+"); s.ok = True; s.tick()
        except Exception: s.ok = False
    def click(s, e):
        for _ in range(9):
            a = random.uniform(0, 6.28); v = random.uniform(1.5, 3.8); s.parts.append([e.x_root + 16, e.y_root + 16, math.cos(a) * v, math.sin(a) * v - 1, 1.0, random.choice(("heart", "sparkle")), random.choice((ACC, "#ffb3d1", "#ffffff"))])
    def tick(s):
        r = s.root
        try:
            px, py = r.winfo_pointerxy()
            inside = r.focus_displayof() is not None and r.state() != "iconic" and r.winfo_rootx() <= px < r.winfo_rootx() + r.winfo_width() and r.winfo_rooty() <= py < r.winfo_rooty() + r.winfo_height()
        except Exception: inside = False
        if inside:
            if s.x is None: s.x, s.y = px, py
            s.x += (px - s.x) * .4; s.y += (py - s.y) * .4; s.ph += .12
            if abs(px - s.lx) + abs(py - s.ly) > 5:
                s.lx, s.ly = px, py; s.parts.append([s.x + 16 + random.uniform(-4, 4), s.y + 16 + random.uniform(-4, 4), random.uniform(-.4, .4), random.uniform(.1, .7), 1.0, random.choice(("heart", "sparkle")), random.choice((ACC, "#ffb3d1"))])
            bx, by = s.x + 16, s.y + 16; ox, oy = int(bx - s.S / 2), int(by - s.S / 2); s.top.geometry(f"+{ox}+{oy}")
            if not s.shown: s.top.deiconify(); s.top.attributes("-topmost", True); s.shown = True
            cv = s.cv; cv.delete("all")
            for p in s.parts: p[0] += p[2]; p[1] += p[3]; p[3] += .04; p[4] -= .035
            s.parts = [p for p in s.parts if p[4] > 0]
            for p in s.parts: ico(cv, p[5], p[0] - ox, p[1] - oy, 2 + 4 * p[4], p[6], None, "pt")
            ico(cv, "bow", s.S / 2, s.S / 2 + math.sin(s.ph) * 1.5, 11, BOW, ACC, "bw")
        elif s.shown: s.top.withdraw(); s.shown = False; s.parts = []
        s.root.after(16, s.tick)

# ---------------------------------------------------------------- app
class App(tk.Tk):
    def __init__(s):
        super().__init__(); set_fonts(s); s.tk.eval("proc bgerror {args} {}"); s.title("Secure Data Lab  ♡"); s.geometry(f"1240x{min(860, max(640, s.winfo_screenheight() - 90))}+40+10"); s.minsize(1120, 640)
        s.kr = cc.KeyRing(); s.cur_key = "a"; s.pages = {}; s.cur = None; s.bow = None; s.build({}); s.bow = BowCursor(s)
    def build(s, states):
        s.configure(bg=BG); style_ttk(s)
        s.bar = TopBar(s, [("a", "Algorithms", "key"), ("p", "Pipeline", "chain"), ("h", "Hybrid Lab", "bow"), ("f", "File Vault", "folder")], s.show, s.toggle_theme); s.bar.pack(fill="x"); tk.Frame(s, bg=BORDER, height=1).pack(fill="x")
        Footer(s).pack(side="bottom", fill="x"); s.host = tk.Frame(s, bg=BG); s.host.pack(fill="both", expand=True); s.pages, s.cur = {}, None
        for k, cls in (("a", AlgoPage), ("p", PipelinePage), ("h", HybridPage), ("f", FilePage)):
            s.pages[k] = cls(s.host, s)
            if k in states: s.pages[k].restore(states[k])
        s.show(s.cur_key)
    def toggle_theme(s):
        st = {k: p.state() for k, p in s.pages.items()}; keep = s.bow.top if (s.bow and s.bow.ok) else None
        for w in s.winfo_children():
            if w is not keep: w.destroy()
        set_dark(not DARK); s.build(st)
    def show(s, k):
        s.cur_key = k; s.bar.select(k)
        if s.cur is s.pages[k]: return
        if s.cur: s.cur.place_forget()
        s.cur = s.pages[k]; s.slide(s.cur, 36)
    def slide(s, pg, off):
        pg.place(x=off, y=0, relwidth=1, relheight=1)
        if off > 0: s.after(14, lambda: s.slide(pg, int(off * 0.62)))

if __name__ == "__main__": App().mainloop()

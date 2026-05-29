# OmniCast — Wi-Fi Screen Mirroring & Virtual Display
# Developed by Omataz Media — www.omatazmedia.com.ng
# Lead Developer: Johnson Toluwani
# Version: 1.2.0

APP_VERSION  = "1.2.0"
APP_NAME     = "OmniCast"
PUBLISHER    = "Omataz Media"
WEBSITE      = "https://www.omatazmedia.com.ng"
COFFEE_URL   = "https://selar.com/showlove/omatazmedia"
WHATSAPP     = "+234 902 4599 289"
EMAIL        = "hello@omatazmedia.com.ng"

import os, sys, time, socket, struct, json, asyncio
import threading, http.server, socketserver, webbrowser, subprocess
import ctypes, ctypes.wintypes
import tkinter as tk
from tkinter import font as tkfont
import customtkinter as ctk
import mss
from PIL import Image, ImageDraw, ImageTk
import io, websockets

# zeroconf for mDNS broadcasting (optional — graceful fallback if missing)
try:
    from zeroconf import Zeroconf, ServiceInfo
    import socket as _socket
    ZEROCONF_AVAILABLE = True
except ImportError:
    ZEROCONF_AVAILABLE = False

# ── Resource path ─────────────────────────────────────────────────────────────
def get_resource_path(relative_path):
    try:    base = sys._MEIPASS
    except: base = os.path.abspath(".")
    return os.path.join(base, relative_path)

# ── HTTP server ───────────────────────────────────────────────────────────────
class ClientHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=get_resource_path("web"), **kwargs)
    def log_message(self, *a): pass

class ThreadingHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    allow_reuse_address = True

# ── Network helpers ───────────────────────────────────────────────────────────
def find_free_ports(start=8000):
    p = start
    while True:
        s1 = socket.socket(); s2 = socket.socket()
        try:
            s1.bind(("", p)); s2.bind(("", p+1))
            s1.close(); s2.close(); return p, p+1
        except: s1.close(); s2.close(); p += 2

def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:    s.connect(('10.255.255.255', 1)); return s.getsockname()[0]
    except: return '127.0.0.1'
    finally: s.close()

# ── Cursor capture (Win32) ────────────────────────────────────────────────────
class CURSORINFO(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("flags", ctypes.c_uint),
                ("hCursor", ctypes.c_void_p),
                ("ptScreenPos", ctypes.wintypes.POINT)]

def get_cursor_pos():
    ci = CURSORINFO(); ci.cbSize = ctypes.sizeof(CURSORINFO)
    if ctypes.windll.user32.GetCursorInfo(ctypes.byref(ci)) and ci.flags & 1:
        return (ci.ptScreenPos.x, ci.ptScreenPos.y)
    return None

def draw_cursor(img, monitor, sf):
    pos = get_cursor_pos()
    if not pos: return img
    cx = int((pos[0] - monitor["left"]) * sf)
    cy = int((pos[1] - monitor["top"])  * sf)
    w, h = img.size
    if not (0 <= cx < w and 0 <= cy < h): return img
    d = ImageDraw.Draw(img)
    sz = max(12, int(18 * sf))
    outer = [(cx,cy),(cx,cy+sz),(cx+int(sz*.35),cy+int(sz*.65)),
             (cx+int(sz*.5),cy+sz),(cx+int(sz*.65),cy+int(sz*.9)),
             (cx+int(sz*.5),cy+int(sz*.65)),(cx+sz*.7,cy+int(sz*.65))]
    inner = [(cx+1,cy+2),(cx+1,cy+sz-2),(cx+int(sz*.35),cy+int(sz*.65)-1),
             (cx+int(sz*.5)-1,cy+sz-2),(cx+int(sz*.62),cy+int(sz*.88)),
             (cx+int(sz*.5)-1,cy+int(sz*.63)),(cx+sz*.68,cy+int(sz*.63))]
    d.polygon(outer, fill="black"); d.polygon(inner, fill="white")
    return img

# ── Virtual Display helpers ───────────────────────────────────────────────────
VIRT_DRIVER_WINGET_ID = "VirtualDrivers.Virtual-Display-Driver"
VIRT_DRIVER_PAGE     = "https://github.com/VirtualDrivers/Virtual-Display-Driver/releases"
VIRT_DRIVER_DOWNLOAD = "https://drive.google.com/drive/folders/1dW7mRAakgf-vKSSAo_SYtrMJqz1ctCZf?usp=drive_link"
VIRT_DRIVER_CREDIT   = "Virtual Display Driver by MikeTheTech & Jocke — github.com/VirtualDisplay"

def check_virtual_display():
    """Return True if the virtual display driver appears installed."""
    try:
        result = subprocess.run(
            ["pnputil", "/enum-devices", "/class", "Display"],
            capture_output=True, text=True, timeout=8)
        out = result.stdout.lower()
        return "virtualdisplay" in out or "iddsample" in out or "virtual display" in out
    except:
        return False

def install_virtual_display(status_cb):
    """
    Opens the OmniCast-hosted Google Drive folder so the user can download
    the Virtual Display Driver installer directly.
    Falls back gracefully if the browser can't open.
    Credit: Virtual Display Driver by MikeTheTech & Jocke
            github.com/VirtualDisplay/Virtual-Display-Driver
    """
    try:
        status_cb("Opening download page in your browser...")
        webbrowser.open(VIRT_DRIVER_DOWNLOAD)
        status_cb(
            "✓ Download page opened in your browser.\n\n"
            "Steps:\n"
            "  1. Download the installer (.exe) from the folder\n"
            "  2. Run it — accept the UAC prompt\n"
            "  3. Restart your PC if prompted\n"
            "  4. Come back and select the virtual monitor\n\n"
            f"Credit: {VIRT_DRIVER_CREDIT}"
        )
    except Exception as e:
        status_cb(f"ERROR: Could not open browser — {e}\n"
                  f"Visit manually: {VIRT_DRIVER_DOWNLOAD}")

# ── Glassmorphism colour palette ──────────────────────────────────────────────
BG          = "#0a0a14"          # deep dark navy
GLASS       = "#1e1e32"          # glass panel fill (dark blue-grey)
GLASS_HOVER = "#2a2a42"          # glass hover state (slightly lighter)
BORDER      = "#2e2e48"          # glass border (subtle)
PURPLE      = "#7c3aed"          # primary accent
PURPLE_LT   = "#a78bfa"          # light purple
PURPLE_DK   = "#5b21b6"          # dark purple (hover)
GREEN       = "#10b981"
RED         = "#ef4444"
TEXT        = "#f1f5f9"
TEXT_DIM    = "#94a3b8"
TEXT_MUTED  = "#475569"

# ── Splash Screen ─────────────────────────────────────────────────────────────
class SplashScreen(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.overrideredirect(True)
        w, h = 480, 300
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")
        self.configure(bg=BG)
        self.attributes("-alpha", 0.0)
        self._build()
        self._fade_in()

    def _build(self):
        # Outer glow border via canvas
        c = tk.Canvas(self, bg=BG, highlightthickness=0, width=480, height=300)
        c.place(x=0, y=0)
        # Rounded glass rect
        self._round_rect(c, 10, 10, 470, 290, 20, fill="#1a1a2e", outline=BORDER, width=1)
        # Purple glow blob behind logo
        c.create_oval(160, 40, 320, 160, fill="#3b1f6e", outline="")

        tk.Label(self, text="📺", font=("Segoe UI Emoji", 48),
                 bg="#1a1a2e", fg=TEXT).place(relx=.5, y=70, anchor="n")
        tk.Label(self, text=APP_NAME, font=("Segoe UI", 28, "bold"),
                 bg="#1a1a2e", fg=PURPLE_LT).place(relx=.5, y=130, anchor="n")
        tk.Label(self, text=f"by {PUBLISHER}", font=("Segoe UI", 12),
                 bg="#1a1a2e", fg=TEXT_DIM).place(relx=.5, y=168, anchor="n")
        tk.Label(self, text=f"v{APP_VERSION}", font=("Segoe UI", 10),
                 bg="#1a1a2e", fg=TEXT_MUTED).place(relx=.5, y=192, anchor="n")

        # Progress bar track
        c.create_rectangle(80, 240, 400, 252, fill="#1e1e3a", outline=BORDER)
        self._bar = c.create_rectangle(80, 240, 80, 252, fill=PURPLE, outline="")
        self._canvas = c
        self._progress = 0

    def _round_rect(self, c, x1, y1, x2, y2, r, **kw):
        pts = [x1+r,y1, x2-r,y1, x2,y1, x2,y1+r, x2,y2-r, x2,y2,
               x2-r,y2, x1+r,y2, x1,y2, x1,y2-r, x1,y1+r, x1,y1]
        c.create_polygon(pts, smooth=True, **kw)

    def _fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 1.0:
            self.attributes("-alpha", min(alpha + 0.08, 1.0))
            self.after(20, self._fade_in)
        else:
            self._animate_bar()

    def _animate_bar(self):
        if self._progress < 320:
            self._progress += 8
            self._canvas.coords(self._bar, 80, 240, 80 + self._progress, 252)
            self.after(12, self._animate_bar)
        else:
            self.after(300, self._fade_out)

    def _fade_out(self):
        alpha = self.attributes("-alpha")
        if alpha > 0.0:
            self.attributes("-alpha", max(alpha - 0.08, 0.0))
            self.after(20, self._fade_out)
        else:
            self.destroy()

# ── Reusable glass widget helpers ─────────────────────────────────────────────
def glass_frame(parent, **kw):
    kw.setdefault("fg_color", GLASS)
    kw.setdefault("corner_radius", 14)
    kw.setdefault("border_width", 1)
    kw.setdefault("border_color", BORDER)
    return ctk.CTkFrame(parent, **kw)

def glass_label(parent, text, size=12, weight="normal", color=TEXT, **kw):
    return ctk.CTkLabel(parent, text=text,
                        font=ctk.CTkFont(family="Segoe UI", size=size, weight=weight),
                        text_color=color, **kw)

def glass_btn(parent, text, cmd, fg=PURPLE, hover=PURPLE_DK, h=40, **kw):
    return ctk.CTkButton(parent, text=text, command=cmd,
                         fg_color=fg, hover_color=hover, height=h,
                         corner_radius=10,
                         font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
                         **kw)

# ── About Dialog ──────────────────────────────────────────────────────────────
class AboutDialog(ctk.CTkToplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("About OmniCast")
        self.geometry("500x600")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.grab_set()
        self._build()

    def _build(self):
        # Glass card
        card = glass_frame(self, fg_color="#1a1a2e", corner_radius=18,
                           border_width=1, border_color=BORDER)
        card.pack(fill="both", expand=True, padx=18, pady=18)

        # Tab row
        tab_row = ctk.CTkFrame(card, fg_color="transparent")
        tab_row.pack(fill="x", padx=20, pady=(16, 0))

        self._tab_frames = {}
        self._tab_btns   = {}

        for i, tab in enumerate(["About", "Changelog", "Feedback"]):
            btn = ctk.CTkButton(
                tab_row, text=tab, width=110, height=32,
                fg_color=PURPLE if i == 0 else GLASS,
                hover_color=PURPLE_DK if i == 0 else GLASS_HOVER,
                corner_radius=8,
                font=ctk.CTkFont(family="Segoe UI", size=12),
                command=lambda t=tab: self._switch_tab(t))
            btn.pack(side="left", padx=(0, 6))
            self._tab_btns[tab] = btn

        ctk.CTkFrame(card, height=1, fg_color=BORDER).pack(
            fill="x", padx=20, pady=(10, 0))

        # ── About tab ────────────────────────────────────────────────────────
        about_frame = ctk.CTkFrame(card, fg_color="transparent")
        about_frame.pack(fill="both", expand=True, padx=20, pady=10)
        self._tab_frames["About"] = about_frame

        glass_label(about_frame, "📺", size=40).pack(pady=(8, 4))
        glass_label(about_frame, APP_NAME, size=26, weight="bold",
                    color=PURPLE_LT).pack()
        glass_label(about_frame, f"v{APP_VERSION}  •  {PUBLISHER}",
                    size=11, color=TEXT_DIM).pack(pady=(2, 12))

        ctk.CTkFrame(about_frame, height=1, fg_color=BORDER).pack(
            fill="x", pady=(0, 10))

        glass_label(about_frame, "Lead Developer", size=11,
                    color=TEXT_MUTED).pack()
        glass_label(about_frame, "Johnson Toluwani", size=15,
                    weight="bold", color=TEXT).pack(pady=(2, 6))

        bio = (
            "Johnson Toluwani is an intuitive tech enthusiast and\n"
            "lead developer at Omataz Media. Driven by a passion\n"
            "for building tools that make everyday life simpler,\n"
            "he combines creativity with deep technical skill to\n"
            "deliver products that truly serve their users.\n"
            "OmniCast is one of many innovations born from that\n"
            "vision — technology in service of people."
        )
        glass_label(about_frame, bio, size=11, color=TEXT_DIM,
                    justify="center").pack(padx=10, pady=(0, 10))

        ctk.CTkFrame(about_frame, height=1, fg_color=BORDER).pack(
            fill="x", pady=(0, 10))

        info_frame = ctk.CTkFrame(about_frame, fg_color="transparent")
        info_frame.pack(pady=(0, 10))
        for icon, val, url in [
            ("🌐", WEBSITE.replace("https://", ""), WEBSITE),
            ("✉",  EMAIL,    f"mailto:{EMAIL}"),
            ("💬", WHATSAPP, None)
        ]:
            row = ctk.CTkFrame(info_frame, fg_color="transparent")
            row.pack(anchor="w", pady=2)
            glass_label(row, icon, size=12).pack(side="left", padx=(0, 6))
            lbl = glass_label(row, val, size=11, color=TEXT_DIM)
            lbl.pack(side="left")
            if url:
                lbl.bind("<Button-1>", lambda e, u=url: webbrowser.open(u))
                lbl.configure(cursor="hand2")

        btn_row = ctk.CTkFrame(about_frame, fg_color="transparent")
        btn_row.pack(pady=(4, 8))
        glass_btn(btn_row, "☕  Buy us a Coffee",
                  lambda: webbrowser.open(COFFEE_URL),
                  fg=PURPLE, width=180).pack(side="left", padx=(0, 10))
        glass_btn(btn_row, "Close", self.destroy,
                  fg=GLASS, hover=GLASS_HOVER, width=100).pack(side="left")

        # ── Changelog tab ─────────────────────────────────────────────────────
        cl_frame = ctk.CTkFrame(card, fg_color="transparent")
        self._tab_frames["Changelog"] = cl_frame

        cl_scroll = ctk.CTkScrollableFrame(cl_frame, fg_color="transparent",
                                           scrollbar_button_color=GLASS)
        cl_scroll.pack(fill="both", expand=True, padx=4, pady=8)

        changelog_text = self._load_changelog()
        glass_label(cl_scroll, changelog_text, size=11, color=TEXT_DIM,
                    justify="left", wraplength=400).pack(anchor="w", padx=8)

        # ── Feedback tab ──────────────────────────────────────────────────────
        fb_frame = ctk.CTkFrame(card, fg_color="transparent")
        self._tab_frames["Feedback"] = fb_frame

        glass_label(fb_frame, "Send us your feedback", size=14,
                    weight="bold").pack(pady=(16, 4))
        glass_label(fb_frame,
                    "We read every message. Your feedback helps improve OmniCast.",
                    size=11, color=TEXT_DIM).pack(pady=(0, 12))

        self._fb_box = ctk.CTkTextbox(
            fb_frame, height=140,
            font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color=GLASS, border_color=BORDER, border_width=1,
            text_color=TEXT)
        self._fb_box.pack(fill="x", padx=20, pady=(0, 12))
        self._fb_box.insert("1.0", "Type your message here...")
        self._fb_box.bind("<FocusIn>", self._fb_clear_placeholder)

        fb_btn_row = ctk.CTkFrame(fb_frame, fg_color="transparent")
        fb_btn_row.pack(pady=(0, 12))

        glass_btn(fb_btn_row, "✉  Send via Email",
                  self._send_email, fg=PURPLE, width=160).pack(
            side="left", padx=(0, 10))
        glass_btn(fb_btn_row, "💬  Send via WhatsApp",
                  self._send_whatsapp, fg="#25d366",
                  hover="#1da851", width=180).pack(side="left")

        glass_label(fb_frame,
                    f"Email: {EMAIL}  •  WhatsApp: {WHATSAPP}",
                    size=10, color=TEXT_MUTED).pack()

    def _fb_clear_placeholder(self, event):
        if self._fb_box.get("1.0", "end-1c") == "Type your message here...":
            self._fb_box.delete("1.0", "end")

    def _get_feedback_text(self):
        txt = self._fb_box.get("1.0", "end-1c").strip()
        if not txt or txt == "Type your message here...":
            return None
        return txt

    def _send_email(self):
        msg = self._get_feedback_text()
        if not msg:
            return
        import urllib.parse
        subject = urllib.parse.quote(f"OmniCast v{APP_VERSION} Feedback")
        body    = urllib.parse.quote(msg)
        webbrowser.open(f"mailto:{EMAIL}?subject={subject}&body={body}")

    def _send_whatsapp(self):
        msg = self._get_feedback_text()
        if not msg:
            return
        import urllib.parse
        number = WHATSAPP.replace("+", "").replace(" ", "")
        text   = urllib.parse.quote(f"[OmniCast v{APP_VERSION} Feedback]\n\n{msg}")
        webbrowser.open(f"https://wa.me/{number}?text={text}")

    def _load_changelog(self):
        """Load changelog from file or return embedded fallback."""
        cl_path = get_resource_path("CHANGELOG.md")
        try:
            with open(cl_path, "r", encoding="utf-8") as f:
                return f.read()
        except:
            return (
                f"OmniCast v{APP_VERSION}\n\n"
                "v1.2.0 — Virtual Display download link updated,\n"
                "         driver attribution added, coffee link fixed.\n\n"
                "v1.1.0 — Full glassmorphism UI redesign, splash screen,\n"
                "         settings panel, virtual display support,\n"
                "         mouse cursor overlay, theme switching.\n\n"
                "v1.0.0 — Initial release. Wi-Fi screen mirroring,\n"
                "         WebSocket streaming, web receiver."
            )

    def _switch_tab(self, tab_name):
        for name, frame in self._tab_frames.items():
            if name == tab_name:
                frame.pack(fill="both", expand=True, padx=20, pady=10)
                self._tab_btns[name].configure(
                    fg_color=PURPLE, hover_color=PURPLE_DK)
            else:
                frame.pack_forget()
                self._tab_btns[name].configure(
                    fg_color=GLASS, hover_color=GLASS_HOVER)

# ── Main Application ──────────────────────────────────────────────────────────
class ScreenCastApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} by {PUBLISHER}")
        self.geometry("860x620")
        self.resizable(False, False)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=BG)

        # Network
        self.http_port, self.ws_port = find_free_ports(8000)
        self.local_ip   = get_local_ip()
        self.cast_url   = f"http://{self.local_ip}:{self.http_port}"

        # State
        self.is_streaming   = False
        self.connected      = set()
        self.show_cursor    = True
        self.mode           = "mirror"   # "mirror" | "extend"

        # Capture settings
        self.monitor_idx  = 1
        self.fps_limit    = 30
        self.scale_factor = 0.75
        self.quality      = 75
        self.scale_mode   = "Bilinear"

        # Servers
        self.http_server = None
        self.ws_loop     = None
        self.ws_thread   = None
        self.cap_thread  = None
        self.frame_queue = asyncio.Queue()

        # UI panels (built lazily)
        self._main_panel    = None
        self._settings_panel = None
        self._active_panel  = None

        self._build_shell()
        self.start_http_server()
        self.start_ws_server()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Show splash then main panel
        self.withdraw()
        self.after(100, self._show_splash)

    def _show_splash(self):
        splash = SplashScreen(self)
        self.after(2200, lambda: (self.deiconify(), self._show_main()))

    # ── Shell (title bar + content area) ─────────────────────────────────────
    def _build_shell(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Custom title bar
        tb = ctk.CTkFrame(self, fg_color="#0d0d1a", height=48,
                          corner_radius=0, border_width=0)
        tb.grid(row=0, column=0, sticky="ew")
        tb.grid_columnconfigure(1, weight=1)
        tb.grid_propagate(False)

        # Logo + name
        logo_row = ctk.CTkFrame(tb, fg_color="transparent")
        logo_row.grid(row=0, column=0, padx=16, pady=8, sticky="w")
        glass_label(logo_row, "📺", size=18).pack(side="left", padx=(0,6))
        glass_label(logo_row, APP_NAME, size=15, weight="bold",
                    color=PURPLE_LT).pack(side="left")
        glass_label(logo_row, f"  by {PUBLISHER}", size=11,
                    color=TEXT_MUTED).pack(side="left")

        # Version badge
        glass_label(tb, f"v{APP_VERSION}", size=10,
                    color=TEXT_MUTED).grid(row=0, column=1, sticky="e", padx=(0,8))

        # Theme toggle button
        self._theme_dark = True
        self._theme_btn = ctk.CTkButton(
            tb, text="☀", width=36, height=36,
            fg_color=GLASS, hover_color=GLASS_HOVER,
            corner_radius=8, font=ctk.CTkFont(size=16),
            command=self._toggle_theme)
        self._theme_btn.grid(row=0, column=2, padx=(0,4), pady=6)

        # Settings gear button
        self._gear_btn = ctk.CTkButton(
            tb, text="⚙", width=36, height=36,
            fg_color=GLASS, hover_color=GLASS_HOVER,
            corner_radius=8, font=ctk.CTkFont(size=16),
            command=self._toggle_settings)
        self._gear_btn.grid(row=0, column=3, padx=(0,8), pady=6)

        # Content area
        self._content = ctk.CTkFrame(self, fg_color=BG, corner_radius=0)
        self._content.grid(row=1, column=0, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

    # ── Panel switching (flicker-free) ───────────────────────────────────────
    def _show_main(self):
        self._in_settings = False
        self._gear_btn.configure(text="⚙")
        if hasattr(self, '_settings_frame'):
            self._settings_frame.grid_remove()
        if hasattr(self, '_main_frame'):
            self._main_frame.grid()
        else:
            self._build_main_panel()

    def _show_settings(self):
        self._in_settings = True
        self._gear_btn.configure(text="✕")
        if hasattr(self, '_main_frame'):
            self._main_frame.grid_remove()
        if hasattr(self, '_settings_frame'):
            self._settings_frame.grid()
        else:
            self._build_settings_panel()

    def _toggle_settings(self):
        if hasattr(self, '_in_settings') and self._in_settings:
            self._show_main()
        else:
            self._show_settings()

    def _toggle_theme(self):
        self._theme_dark = not self._theme_dark
        if self._theme_dark:
            ctk.set_appearance_mode("dark")
            self._theme_btn.configure(text="☀")
        else:
            ctk.set_appearance_mode("light")
            self._theme_btn.configure(text="🌙")
    def _build_main_panel(self):
        p = ctk.CTkFrame(self._content, fg_color="transparent")
        p.grid(row=0, column=0, sticky="nsew", padx=20, pady=16)
        p.grid_columnconfigure(0, weight=1)
        self._main_frame = p

        # ── URL card ─────────────────────────────────────────────────────────
        url_card = glass_frame(p)
        url_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        url_card.grid_columnconfigure(1, weight=1)

        glass_label(url_card, "🖥  Cast URL", size=11,
                    color=TEXT_MUTED).grid(row=0, column=0, columnspan=3,
                                           padx=16, pady=(12,2), sticky="w")
        self._url_lbl = glass_label(url_card, self.cast_url, size=17,
                                    weight="bold", color=PURPLE_LT)
        self._url_lbl.grid(row=1, column=0, padx=16, pady=(0,12), sticky="w")

        btn_row = ctk.CTkFrame(url_card, fg_color="transparent")
        btn_row.grid(row=1, column=2, padx=12, pady=(0,12))
        glass_btn(btn_row, "Copy", self._copy_url, h=32, width=70).pack(side="left", padx=(0,6))
        glass_btn(btn_row, "Open", lambda: webbrowser.open(self.cast_url),
                  fg=GLASS, hover=GLASS_HOVER, h=32, width=70).pack(side="left")

        # ── Mode cards ───────────────────────────────────────────────────────
        mode_row = ctk.CTkFrame(p, fg_color="transparent")
        mode_row.grid(row=1, column=0, sticky="ew", pady=(0, 12))
        mode_row.grid_columnconfigure((0,1), weight=1)

        self._mirror_card = self._mode_card(
            mode_row, "🪞  Mirror Mode",
            "Stream your screen\nto TV or browser",
            "mirror", 0)
        self._extend_card = self._mode_card(
            mode_row, "🖥  Extend Mode",
            "Use TV as a wireless\n2nd monitor",
            "extend", 1)
        self._refresh_mode_cards()

        # ── Monitor selector ─────────────────────────────────────────────────
        mon_card = glass_frame(p)
        mon_card.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        mon_card.grid_columnconfigure(1, weight=1)

        glass_label(mon_card, "Monitor:", size=12,
                    color=TEXT_DIM).grid(row=0, column=0, padx=16, pady=12)
        self._monitors_list = []
        with mss.mss() as sct:
            for i, m in enumerate(sct.monitors):
                self._monitors_list.append(
                    "All Screens" if i == 0
                    else f"Monitor {i}  ({m['width']}×{m['height']})")
        self._mon_menu = ctk.CTkOptionMenu(
            mon_card, values=self._monitors_list,
            fg_color=GLASS, button_color=PURPLE,
            button_hover_color=PURPLE_DK,
            dropdown_fg_color="#1a1a2e",
            font=ctk.CTkFont(size=12),
            command=self._on_monitor_changed)
        self._mon_menu.grid(row=0, column=1, padx=(0,16), pady=12, sticky="ew")
        if len(self._monitors_list) > 1:
            self._mon_menu.set(self._monitors_list[1])

        # ── Start/Stop button ─────────────────────────────────────────────────
        self._cast_btn = glass_btn(
            p, "▶   Start Casting", self._toggle_casting,
            fg=PURPLE, hover=PURPLE_DK, h=52)
        self._cast_btn.grid(row=3, column=0, sticky="ew", pady=(0, 12))
        self._cast_btn.configure(font=ctk.CTkFont(
            family="Segoe UI", size=15, weight="bold"))

        # ── Connected screens ─────────────────────────────────────────────────
        conn_card = glass_frame(p)
        conn_card.grid(row=4, column=0, sticky="nsew", pady=(0, 12))
        conn_card.grid_columnconfigure(0, weight=1)
        conn_card.grid_rowconfigure(1, weight=1)
        p.grid_rowconfigure(4, weight=1)

        glass_label(conn_card, "Connected Screens", size=12,
                    weight="bold").grid(row=0, column=0, padx=16,
                                        pady=(12,4), sticky="w")
        self._clients_box = ctk.CTkTextbox(
            conn_card, font=ctk.CTkFont(family="Segoe UI", size=12),
            fg_color="transparent", text_color=TEXT_DIM,
            border_width=0, height=70)
        self._clients_box.grid(row=1, column=0, sticky="nsew",
                               padx=16, pady=(0,12))
        self._clients_box.insert("1.0",
            "No screens connected yet.\n"
            "Open the URL above in your TV browser, or use the OmniCast Android TV app.")
        self._clients_box.configure(state="disabled")

        # ── Status bar ────────────────────────────────────────────────────────
        self._status_lbl = glass_label(p, "● Servers active. Ready to stream.",
                                       size=11, color=TEXT_MUTED)
        self._status_lbl.grid(row=5, column=0, sticky="w", pady=(0, 4))

        # ── Footer ────────────────────────────────────────────────────────────
        footer = ctk.CTkFrame(p, fg_color="transparent")
        footer.grid(row=6, column=0, sticky="ew")
        footer.grid_columnconfigure(0, weight=1)

        coffee_btn = glass_btn(
            footer, "☕  Buy us a Coffee — Support Omataz Media",
            lambda: webbrowser.open(COFFEE_URL),
            fg="#2d1b4e", hover="#3d2060", h=36)
        coffee_btn.configure(
            font=ctk.CTkFont(family="Segoe UI", size=12),
            border_width=1, border_color=PURPLE)
        coffee_btn.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        brand = glass_label(footer,
            f"Omataz Media  •  {WEBSITE.replace('https://','')}",
            size=10, color=TEXT_MUTED)
        brand.grid(row=1, column=0, sticky="w")
        brand.bind("<Button-1>", lambda e: webbrowser.open(WEBSITE))
        brand.configure(cursor="hand2")

    def _mode_card(self, parent, title, subtitle, mode_val, col):
        card = glass_frame(parent, corner_radius=14)
        card.grid(row=0, column=col, sticky="nsew",
                  padx=(0,8) if col==0 else (8,0))
        card.grid_columnconfigure(0, weight=1)
        card.bind("<Button-1>", lambda e: self._set_mode(mode_val))

        glass_label(card, title, size=13, weight="bold").grid(
            row=0, column=0, padx=14, pady=(14,2), sticky="w")
        glass_label(card, subtitle, size=11, color=TEXT_DIM,
                    justify="left").grid(
            row=1, column=0, padx=14, pady=(0,14), sticky="w")
        return card

    def _set_mode(self, mode_val):
        self.mode = mode_val
        self._refresh_mode_cards()

    def _refresh_mode_cards(self):
        for card, val in [(self._mirror_card,"mirror"),
                          (self._extend_card,"extend")]:
            if self.mode == val:
                card.configure(border_color=PURPLE, fg_color="#2d1b4e")
            else:
                card.configure(border_color=BORDER, fg_color=GLASS)

    # ── Settings Panel ────────────────────────────────────────────────────────
    def _build_settings_panel(self):
        p = ctk.CTkFrame(self._content, fg_color="transparent")
        p.grid(row=0, column=0, sticky="nsew", padx=20, pady=16)
        p.grid_columnconfigure(0, weight=1)
        self._settings_frame = p

        # Header
        hdr = ctk.CTkFrame(p, fg_color="transparent")
        hdr.grid(row=0, column=0, sticky="ew", pady=(0,14))
        glass_btn(hdr, "← Back", self._show_main,
                  fg=GLASS, hover=GLASS_HOVER, h=32, width=80).pack(side="left")
        glass_label(hdr, "Settings", size=18,
                    weight="bold").pack(side="left", padx=14)

        # Scrollable content
        scroll = ctk.CTkScrollableFrame(p, fg_color="transparent",
                                        scrollbar_button_color=GLASS)
        scroll.grid(row=1, column=0, sticky="nsew")
        p.grid_rowconfigure(1, weight=1)
        scroll.grid_columnconfigure(0, weight=1)

        # ── Stream Quality section ────────────────────────────────────────────
        self._section(scroll, "Stream Quality", 0)

        sq = glass_frame(scroll)
        sq.grid(row=1, column=0, sticky="ew", pady=(0,14))
        sq.grid_columnconfigure(1, weight=1)

        sliders = [
            ("fps_limit",    "Frame Rate",       5,  60, 11, "FPS"),
            ("scale_factor_pct","Resolution",   30, 100,  7, "%"),
            ("quality",      "JPEG Quality",    20, 100,  8, "%"),
        ]
        self.scale_factor_pct = int(self.scale_factor * 100)
        for r, (attr, lbl, lo, hi, steps, unit) in enumerate(sliders):
            val = getattr(self, attr)
            lbl_w = glass_label(sq, f"{lbl}:", size=12, color=TEXT_DIM)
            lbl_w.grid(row=r, column=0, padx=16, pady=8, sticky="w")
            val_lbl = glass_label(sq, f"{int(val)} {unit}", size=12, color=TEXT)
            val_lbl.grid(row=r, column=2, padx=16, pady=8)
            sl = ctk.CTkSlider(sq, from_=lo, to=hi, number_of_steps=steps,
                               progress_color=PURPLE, button_color=PURPLE_LT,
                               button_hover_color=PURPLE)
            sl.set(val)
            sl.grid(row=r, column=1, padx=8, pady=8, sticky="ew")
            sl.configure(command=self._make_slider_cb(attr, unit, val_lbl))

        # Algorithm
        glass_label(sq, "Resize Mode:", size=12,
                    color=TEXT_DIM).grid(row=3, column=0, padx=16, pady=8, sticky="w")
        self._algo_menu = ctk.CTkOptionMenu(
            sq, values=["Nearest (Fastest)","Bilinear (Balanced)","Bicubic (Sharpest)"],
            fg_color=GLASS, button_color=PURPLE,
            button_hover_color=PURPLE_DK,
            dropdown_fg_color="#1a1a2e",
            font=ctk.CTkFont(size=12),
            command=self._on_algo_changed)
        self._algo_menu.set("Bilinear (Balanced)")
        self._algo_menu.grid(row=3, column=1, columnspan=2,
                             padx=(8,16), pady=8, sticky="ew")

        # Cursor toggle
        glass_label(sq, "Show Cursor:", size=12,
                    color=TEXT_DIM).grid(row=4, column=0, padx=16, pady=8, sticky="w")
        self._cursor_sw = ctk.CTkSwitch(sq, text="",
                                        progress_color=PURPLE,
                                        button_color=PURPLE_LT,
                                        command=self._on_cursor_toggle)
        self._cursor_sw.select()
        self._cursor_sw.grid(row=4, column=1, padx=8, pady=8, sticky="w")

        # ── Virtual Display section ───────────────────────────────────────────
        self._section(scroll, "Virtual Display  (Wireless 2nd Monitor)", 2)

        vd = glass_frame(scroll)
        vd.grid(row=3, column=0, sticky="ew", pady=(0,14))
        vd.grid_columnconfigure(0, weight=1)

        installed = check_virtual_display()
        status_txt = "✓ Virtual display driver detected" if installed \
                     else "✗ Virtual display driver not installed"
        status_col = GREEN if installed else RED
        self._vd_status = glass_label(vd, status_txt, size=12, color=status_col)
        self._vd_status.grid(row=0, column=0, padx=16, pady=(14,6), sticky="w")

        glass_label(vd,
            "Adds a wireless 2nd monitor — no HDMI cable needed.\n"
            "After install, select the virtual monitor in the main screen\n"
            "and switch to Extend Mode.",
            size=11, color=TEXT_DIM, justify="left").grid(
            row=1, column=0, padx=16, pady=(0,6), sticky="w")

        # Attribution
        attr_frame = ctk.CTkFrame(vd, fg_color="#1a1a2e", corner_radius=8)
        attr_frame.grid(row=2, column=0, padx=16, pady=(0,10), sticky="ew")
        attr_frame.grid_columnconfigure(0, weight=1)
        glass_label(attr_frame, "Virtual Display Driver",
                    size=11, weight="bold", color=PURPLE_LT).grid(
            row=0, column=0, padx=12, pady=(8,2), sticky="w")
        glass_label(attr_frame,
            "Developed by MikeTheTech & Jocke",
            size=11, color=TEXT_DIM).grid(row=1, column=0, padx=12, pady=(0,2), sticky="w")
        attr_link = glass_label(attr_frame,
            "github.com/VirtualDisplay/Virtual-Display-Driver",
            size=11, color=PURPLE_LT)
        attr_link.grid(row=2, column=0, padx=12, pady=(0,8), sticky="w")
        attr_link.bind("<Button-1>",
            lambda e: webbrowser.open("https://github.com/VirtualDisplay/Virtual-Display-Driver"))
        attr_link.configure(cursor="hand2")

        self._vd_btn = glass_btn(
            vd,
            "✓ Driver Installed" if installed else "⬇  Download Virtual Display Driver",
            self._install_vd if not installed else lambda: None,
            fg=GREEN if installed else PURPLE,
            hover=GREEN if installed else PURPLE_DK, h=38)
        self._vd_btn.grid(row=3, column=0, padx=16, pady=(0,8), sticky="w")

        self._vd_log = glass_label(vd, "", size=11, color=TEXT_DIM)
        self._vd_log.grid(row=4, column=0, padx=16, pady=(0,10), sticky="w")

        # ── About section ─────────────────────────────────────────────────────
        self._section(scroll, "About", 4)

        ab = glass_frame(scroll)
        ab.grid(row=5, column=0, sticky="ew", pady=(0,14))
        glass_btn(ab, "ℹ  About Developer & OmniCast",
                  lambda: AboutDialog(self),
                  fg=GLASS, hover=GLASS_HOVER, h=38).grid(
            row=0, column=0, padx=16, pady=14, sticky="w")

    def _section(self, parent, title, row):
        glass_label(parent, title, size=12, weight="bold",
                    color=TEXT_MUTED).grid(row=row, column=0,
                                           sticky="w", pady=(8,4))

    def _make_slider_cb(self, attr, unit, lbl_widget):
        def cb(val):
            v = int(val)
            if attr == "fps_limit":      self.fps_limit    = v
            elif attr == "scale_factor_pct":
                self.scale_factor = v / 100.0
                self.scale_factor_pct = v
            elif attr == "quality":      self.quality      = v
            lbl_widget.configure(text=f"{v} {unit}")
        return cb

    def _install_vd(self):
        self._vd_btn.configure(state="disabled", text="Installing...")
        def status_cb(msg):
            self.after(0, lambda: self._vd_log.configure(text=msg))
        def run():
            install_virtual_display(status_cb)
            self.after(0, self._refresh_vd_status)
        threading.Thread(target=run, daemon=True).start()

    def _refresh_vd_status(self):
        installed = check_virtual_display()
        if installed:
            self._vd_status.configure(
                text="✓ Virtual display driver detected", text_color=GREEN)
            self._vd_btn.configure(
                text="✓ Driver Installed", fg_color=GREEN,
                hover_color=GREEN, state="normal")
        else:
            self._vd_btn.configure(state="normal",
                text="⬇  Install Virtual Display Driver")

    # ── Settings callbacks ────────────────────────────────────────────────────
    def _on_monitor_changed(self, val):
        self.monitor_idx = self._monitors_list.index(val)

    def _on_algo_changed(self, val):
        self.scale_mode = ("Nearest" if "Nearest" in val
                           else "Bicubic" if "Bicubic" in val
                           else "Bilinear")

    def _on_cursor_toggle(self):
        self.show_cursor = self._cursor_sw.get() == 1

    def _copy_url(self):
        self.clipboard_clear(); self.clipboard_append(self.cast_url); self.update()

    # ── Cast toggle ───────────────────────────────────────────────────────────
    def _toggle_casting(self):
        if not self.is_streaming:
            self.is_streaming = True
            self._cast_btn.configure(
                text="⏹   Stop Casting", fg_color=RED, hover_color="#dc2626")
            self._set_status("● Mirroring active — streaming to network...", GREEN)
            self.cap_thread = threading.Thread(
                target=self._capture_loop, daemon=True)
            self.cap_thread.start()
        else:
            self.is_streaming = False
            self._cast_btn.configure(
                text="▶   Start Casting", fg_color=PURPLE, hover_color=PURPLE_DK)
            self._set_status("● Casting stopped. Ready to stream.", TEXT_MUTED)

    def _set_status(self, msg, color=TEXT_MUTED):
        self.after(0, lambda: self._status_lbl.configure(
            text=msg, text_color=color) if hasattr(self,'_status_lbl') else None)

    # ── Servers ───────────────────────────────────────────────────────────────
    def start_http_server(self):
        def run():
            try:
                self.http_server = ThreadingHTTPServer(
                    ("", self.http_port), ClientHTTPRequestHandler)
                self.http_server.serve_forever()
            except Exception as e: print(f"HTTP: {e}")
        threading.Thread(target=run, daemon=True).start()

    def start_ws_server(self):
        async def handler(ws):
            self.connected.add(ws)
            self._update_clients()
            try:
                async for msg in ws:
                    try:
                        d = json.loads(msg)
                        if d.get("type") == "ping":
                            await ws.send(json.dumps({"type":"pong"}))
                    except: pass
            except websockets.exceptions.ConnectionClosed: pass
            finally:
                self.connected.discard(ws); self._update_clients()

        async def ws_run():
            async with websockets.serve(
                handler, "0.0.0.0", self.ws_port,
                max_size=10*1024*1024, compression=None, ping_interval=None):
                await asyncio.Future()

        def start():
            self.ws_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.ws_loop)
            self.ws_loop.run_until_complete(ws_run())

        self.ws_thread = threading.Thread(target=start, daemon=True)
        self.ws_thread.start()
        # Start mDNS broadcast so Android TV can auto-discover this PC
        self.after(500, self.start_mdns)

    def start_mdns(self):
        """Broadcast OmniCast presence on the local network via mDNS."""
        if not ZEROCONF_AVAILABLE:
            return
        def run():
            try:
                ip = self.local_ip.encode()
                self._zeroconf = Zeroconf()
                self._mdns_info = ServiceInfo(
                    "_omnicast._tcp.local.",
                    f"OmniCast-{socket.gethostname()}._omnicast._tcp.local.",
                    addresses=[_socket.inet_aton(self.local_ip)],
                    port=self.ws_port,
                    properties={
                        b"version": APP_VERSION.encode(),
                        b"http":    str(self.http_port).encode(),
                        b"ws":      str(self.ws_port).encode(),
                        b"host":    socket.gethostname().encode(),
                    },
                    server=f"{socket.gethostname()}.local.",
                )
                self._zeroconf.register_service(self._mdns_info)
            except Exception as e:
                print(f"mDNS: {e}")
        threading.Thread(target=run, daemon=True).start()

    def stop_mdns(self):
        if not ZEROCONF_AVAILABLE: return
        try:
            if hasattr(self, '_zeroconf') and self._zeroconf:
                self._zeroconf.unregister_service(self._mdns_info)
                self._zeroconf.close()
        except: pass

    def _update_clients(self):
        self.after(0, self._update_clients_safe)

    def _update_clients_safe(self):
        if not hasattr(self, '_clients_box'): return
        self._clients_box.configure(state="normal")
        self._clients_box.delete("1.0","end")
        if not self.connected:
            self._clients_box.insert("1.0",
                "No screens connected yet.\n"
                "Open the URL above in your TV browser, or use the OmniCast Android TV app.")
        else:
            txt = f"Streaming to {len(self.connected)} screen(s):\n"
            for c in self.connected:
                txt += f"  • {c.remote_address[0]}\n"
            self._clients_box.insert("1.0", txt)
        self._clients_box.configure(state="disabled")

    # ── Capture loop ──────────────────────────────────────────────────────────
    def _capture_loop(self):
        resample = {"Nearest": Image.Resampling.NEAREST,
                    "Bilinear": Image.Resampling.BILINEAR,
                    "Bicubic":  Image.Resampling.BICUBIC}
        with mss.mss() as sct:
            while self.is_streaming:
                t0 = time.perf_counter()
                monitors = sct.monitors
                idx = self.monitor_idx if self.monitor_idx < len(monitors) else 0
                mon = monitors[idx]
                try:
                    raw = sct.grab(mon)
                    img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
                    sf = self.scale_factor
                    if sf < 1.0:
                        img = img.resize(
                            (int(raw.size[0]*sf), int(raw.size[1]*sf)),
                            resample.get(self.scale_mode, Image.Resampling.BILINEAR))
                    if self.show_cursor:
                        img = draw_cursor(img, mon, sf)
                    buf = io.BytesIO()
                    img.save(buf, format="JPEG", quality=self.quality,
                             optimize=False, subsampling=2)
                    payload = struct.pack("!d", time.time()) + buf.getvalue()
                    if self.connected and self.ws_loop:
                        asyncio.run_coroutine_threadsafe(
                            self._broadcast(payload), self.ws_loop)
                except Exception as e:
                    print(f"Capture: {e}")
                wait = (1.0/self.fps_limit) - (time.perf_counter()-t0)
                if wait > 0: time.sleep(wait)

    async def _broadcast(self, payload):
        dead = []
        for ws in list(self.connected):
            try:    await ws.send(payload)
            except: dead.append(ws)
        for ws in dead:
            self.connected.discard(ws)
        if dead: self._update_clients()

    # ── Close ─────────────────────────────────────────────────────────────────
    def _on_close(self):
        self.is_streaming = False
        self.stop_mdns()
        if self.http_server:
            try: self.http_server.shutdown()
            except: pass
        if self.ws_loop:
            self.ws_loop.call_soon_threadsafe(self.ws_loop.stop)
        self.destroy()
        sys.exit(0)


if __name__ == "__main__":
    app = ScreenCastApp()
    app.mainloop()

"""Light-mode minimal grid Windows desktop GUI for the Code Agent."""

from __future__ import annotations

import ctypes
import json
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import Any

from src.agent import CodeAgentRunner, DeepSeekClient
from src.config import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    AgentConfig,
    candidate_app_dirs,
    load_config,
    save_config,
)
from src.parsers import parse_architecture_doc, parse_architecture_views

# Light-mode minimal architectural grid palette
PALETTE = {
    "bg_canvas": "#F8FAFC",
    "grid_minor": "#E8EEF5",
    "grid_major": "#DCE5F0",
    "card_bg": "#FFFFFF",
    "card_border": "#DCE4EE",
    "shadow_near": "#E2E8F0",
    "shadow_far": "#EEF2F7",
    "text_primary": "#0F172A",
    "text_secondary": "#475569",
    "text_muted": "#64748B",
    "input_bg": "#FFFFFF",
    "input_border": "#CBD5E1",
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "accent_pressed": "#1E40AF",
    "accent_focus_ring": "#93C5FD",
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "danger_bg": "#FEF2F2",
    "success": "#059669",
    "success_bg": "#ECFDF5",
    "neutral_pill_bg": "#EEF2F7",
    "console_bg": "#F8FAFC",
}

# Shared layout tokens (8px inner / 16px group / 24px outer rhythm)
LAYOUT = {
    "outer_pad_x": 28,
    "outer_pad_top": 20,
    "outer_pad_bottom": 24,
    "section_gap": 16,
    "card_pad_x": 18,
    "card_pad_y": 14,
    "label_col_width": 172,
    "action_col_width": 168,
    "max_content_width": 960,
    "min_content_width": 640,
    "grid_step": 24,
}


def _enable_windows_dpi_awareness() -> None:
    """Enable sharp high-DPI rendering on Windows."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass


def _build_app_icon() -> tk.PhotoImage:
    """Create a crisp 32x32 geometric app icon replacing the default Tk feather."""
    size = 32
    img = tk.PhotoImage(width=size, height=size)
    # Fill blue rounded-corner badge
    bg = "#2563EB"
    fg = "#FFFFFF"
    accent = "#93C5FD"
    img.put(bg, to=(2, 0, size - 2, size))
    img.put(bg, to=(0, 2, size, size - 2))
    img.put(bg, to=(1, 1, size - 1, size - 1))

    # Minimal geometric `</>` bracket motif centered optically
    # Left chevron `<`
    for i in range(5):
        img.put(fg, to=(10 - i, 15 - i, 12 - i, 17 - i))
        img.put(fg, to=(10 - i, 15 + i, 12 - i, 17 + i))
    # Center slash `/`
    for i in range(10):
        x = 17 - (i // 2)
        y = 11 + i
        img.put(accent, to=(x, y, x + 2, y + 1))
    # Right chevron `>`
    for i in range(5):
        img.put(fg, to=(20 + i, 15 - i, 22 + i, 17 - i))
        img.put(fg, to=(20 + i, 15 + i, 22 + i, 17 + i))
    return img


class CodeAgentApp:
    """Main Tkinter desktop window with a clean light-mode minimal grid background."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Code Agent — DeepSeek V4 Pro")
        self.root.geometry("960x800")
        self.root.minsize(760, 660)
        self.root.configure(bg=PALETTE["bg_canvas"])

        self._icon_image = _build_app_icon()
        self.root.iconphoto(True, self._icon_image)

        self._event_queue: queue.Queue[tuple[str, dict[str, Any]]] = queue.Queue()
        self._cancel_event: threading.Event | None = None
        self._worker_thread: threading.Thread | None = None
        self._show_key = False
        self._last_layout_size: tuple[int, int] = (0, 0)
        self._has_log_content = False
        self._stream_kind: str | None = None

        self._cfg = load_config()
        self._prefill_defaults()
        self._configure_styles()
        self._build_layout()
        self._show_empty_log_state()
        self._poll_events()

    def _prefill_defaults(self) -> None:
        """Auto-detect input files in executable dir, parent dir, or working dir."""
        detected_root: Path | None = None
        for base_dir in candidate_app_dirs():
            doc_candidate = base_dir / "Architecture_Documentation.md"
            view_candidate = base_dir / "Architecture_View.md"
            if not self._cfg.doc_path and doc_candidate.is_file():
                self._cfg.doc_path = str(doc_candidate)
                detected_root = detected_root or base_dir
            if not self._cfg.view_path and view_candidate.is_file():
                self._cfg.view_path = str(view_candidate)
                detected_root = detected_root or base_dir

        if not self._cfg.output_dir:
            fallback_root = detected_root or candidate_app_dirs()[0]
            self._cfg.output_dir = str(fallback_root / "generated_project")

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=PALETTE["card_bg"])

        # Crisp modern checkbox without legacy X glyph sizing
        style.configure(
            "TCheckbutton",
            background=PALETTE["card_bg"],
            foreground=PALETTE["text_primary"],
            font=("Segoe UI", 9),
            indicatorsize=16,
            indicatormargin=(0, 2, 10, 2),
            indicatorbackground="#FFFFFF",
            indicatorforeground="#FFFFFF",
            upperbordercolor=PALETTE["input_border"],
            lowerbordercolor=PALETTE["input_border"],
            focusthickness=1,
            focuscolor=PALETTE["accent_focus_ring"],
            padding=(0, 6),
        )
        style.map(
            "TCheckbutton",
            background=[("active", PALETTE["card_bg"])],
            indicatorbackground=[
                ("selected", "active", PALETTE["accent_hover"]),
                ("selected", PALETTE["accent"]),
                ("active", "#F1F5F9"),
            ],
            upperbordercolor=[("selected", PALETTE["accent"]), ("active", "#94A3B8")],
            lowerbordercolor=[("selected", PALETTE["accent"]), ("active", "#94A3B8")],
        )

        # Flat crisp inputs with blue focus state
        style.configure(
            "TEntry",
            fieldbackground=PALETTE["input_bg"],
            foreground=PALETTE["text_primary"],
            bordercolor=PALETTE["input_border"],
            lightcolor=PALETTE["input_bg"],
            padding=(10, 7),
        )
        style.map(
            "TEntry",
            bordercolor=[("focus", PALETTE["accent"]), ("!focus", PALETTE["input_border"])],
            lightcolor=[("focus", "#DBEAFE"), ("!focus", PALETTE["input_bg"])],
        )

        # Primary CTA button (flat, crisp focus ring, clear hover & press feedback)
        style.configure(
            "Primary.TButton",
            background=PALETTE["accent"],
            foreground="#FFFFFF",
            font=("Segoe UI Semibold", 9),
            padding=(18, 9),
            borderwidth=0,
            relief="flat",
            focusthickness=1,
            focussolid=True,
            focuscolor=PALETTE["accent_focus_ring"],
        )
        style.map(
            "Primary.TButton",
            background=[
                ("disabled", "#94A3B8"),
                ("pressed", PALETTE["accent_pressed"]),
                ("active", PALETTE["accent_hover"]),
            ],
            foreground=[("disabled", "#F8FAFC")],
        )

        # Secondary button (removes clam 3D bevel & jagged focus artifacts)
        style.configure(
            "Secondary.TButton",
            background="#FFFFFF",
            foreground=PALETTE["text_primary"],
            font=("Segoe UI", 9),
            padding=(14, 8),
            borderwidth=1,
            relief="solid",
            bordercolor=PALETTE["input_border"],
            lightcolor="#FFFFFF",
            darkcolor="#FFFFFF",
            focusthickness=1,
            focussolid=True,
            focuscolor=PALETTE["accent_focus_ring"],
        )
        style.map(
            "Secondary.TButton",
            background=[("pressed", "#E2E8F0"), ("active", "#F1F5F9")],
            bordercolor=[("focus", PALETTE["accent"]), ("active", "#94A3B8")],
            lightcolor=[("pressed", "#E2E8F0"), ("active", "#F1F5F9")],
            darkcolor=[("pressed", "#E2E8F0"), ("active", "#F1F5F9")],
        )

        # Danger button (Stop)
        style.configure(
            "Danger.TButton",
            background=PALETTE["danger"],
            foreground="#FFFFFF",
            font=("Segoe UI Semibold", 9),
            padding=(16, 9),
            borderwidth=0,
            relief="flat",
            focusthickness=1,
            focussolid=True,
            focuscolor="#FCA5A5",
        )
        style.map(
            "Danger.TButton",
            background=[
                ("disabled", "#E2E8F0"),
                ("pressed", "#991B1B"),
                ("active", PALETTE["danger_hover"]),
            ],
            foreground=[("disabled", "#94A3B8")],
        )

    def _build_layout(self) -> None:
        self.bg_canvas = tk.Canvas(
            self.root,
            bg=PALETTE["bg_canvas"],
            highlightthickness=0,
            bd=0,
        )
        self.bg_canvas.pack(fill=tk.BOTH, expand=True)
        self.bg_canvas.bind("<Configure>", self._on_canvas_resize)
        self.bg_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Variables
        self.api_key_var = tk.StringVar(value=self._cfg.api_key)
        self.base_url_var = tk.StringVar(value=self._cfg.base_url or DEFAULT_BASE_URL)
        self.model_var = tk.StringVar(value=self._cfg.model or DEFAULT_MODEL)
        self.doc_path_var = tk.StringVar(value=self._cfg.doc_path)
        self.view_path_var = tk.StringVar(value=self._cfg.view_path)
        self.output_dir_var = tk.StringVar(value=self._cfg.output_dir)
        self.allow_commands_var = tk.BooleanVar(value=self._cfg.allow_commands)
        self.status_var = tk.StringVar(value="●  Ready")
        self.metrics_var = tk.StringVar(value="Turns: 0  ·  Tokens: 0")

        # --- Transparent Header Elements drawn directly over the grid canvas ---
        self._header_title_id = self.bg_canvas.create_text(
            0,
            0,
            text="Code Agent",
            anchor="nw",
            fill=PALETTE["text_primary"],
            font=("Segoe UI Semibold", 18),
        )
        self._header_sub_id = self.bg_canvas.create_text(
            0,
            0,
            text="Architecture-to-Code Desktop Workbench  ·  deepseek-v4-pro",
            anchor="nw",
            fill=PALETTE["text_secondary"],
            font=("Segoe UI", 9),
        )
        # Tabular / monospace numerals so live Turn/Token updates never shift horizontally
        self._metrics_text_id = self.bg_canvas.create_text(
            0,
            0,
            text=self.metrics_var.get(),
            anchor="ne",
            fill=PALETTE["text_muted"],
            font=("Consolas", 9),
        )
        self.metrics_var.trace_add(
            "write",
            lambda *_: self.bg_canvas.itemconfigure(self._metrics_text_id, text=self.metrics_var.get()),
        )

        # Borderless status pill (visually distinct from clickable buttons)
        self.status_badge = tk.Label(
            self.bg_canvas,
            textvariable=self.status_var,
            bg=PALETTE["neutral_pill_bg"],
            fg=PALETTE["text_secondary"],
            font=("Segoe UI Semibold", 9),
            padx=12,
            pady=4,
            relief=tk.FLAT,
            bd=0,
        )
        self._status_win_id = self.bg_canvas.create_window(0, 0, window=self.status_badge, anchor="ne")

        # --- Card 1: DeepSeek API Configuration ---
        self.api_card = self._make_card("1. DeepSeek API Configuration")
        api_grid = tk.Frame(self.api_card, bg=PALETTE["card_bg"])
        api_grid.pack(fill=tk.X)
        api_grid.columnconfigure(0, minsize=LAYOUT["label_col_width"])
        api_grid.columnconfigure(1, weight=1)
        api_grid.columnconfigure(2, minsize=LAYOUT["action_col_width"])

        self._label(api_grid, "API Key").grid(row=0, column=0, sticky="w", padx=(0, 12), pady=(0, 8))
        self.api_entry = ttk.Entry(api_grid, textvariable=self.api_key_var, show="•")
        self.api_entry.grid(row=0, column=1, sticky="ew", pady=(0, 8))

        btn_group = tk.Frame(api_grid, bg=PALETTE["card_bg"])
        btn_group.grid(row=0, column=2, sticky="ew", padx=(10, 0), pady=(0, 8))
        btn_group.columnconfigure(0, weight=1)
        btn_group.columnconfigure(1, weight=1)
        self.toggle_key_btn = ttk.Button(
            btn_group, text="Show", style="Secondary.TButton", cursor="hand2", command=self._toggle_api_key
        )
        self.toggle_key_btn.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        ttk.Button(
            btn_group, text="Save", style="Secondary.TButton", cursor="hand2", command=self._save_settings
        ).grid(row=0, column=1, sticky="ew")

        self._label(api_grid, "Endpoint & Model").grid(row=1, column=0, sticky="w", padx=(0, 12))
        ep_row = tk.Frame(api_grid, bg=PALETTE["card_bg"])
        ep_row.grid(row=1, column=1, columnspan=2, sticky="ew")
        ep_row.columnconfigure(0, weight=3)
        ep_row.columnconfigure(1, weight=2)
        ttk.Entry(ep_row, textvariable=self.base_url_var).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        ttk.Entry(ep_row, textvariable=self.model_var).grid(row=0, column=1, sticky="ew")

        self._api_card_id = self.bg_canvas.create_window(0, 0, window=self.api_card, anchor="nw")

        # --- Card 2: Architectural Inputs & Output Workspace ---
        self.io_card = self._make_card("2. Architectural Inputs & Output Workspace")
        io_grid = tk.Frame(self.io_card, bg=PALETTE["card_bg"])
        io_grid.pack(fill=tk.X)
        io_grid.columnconfigure(0, minsize=LAYOUT["label_col_width"])
        io_grid.columnconfigure(1, weight=1)
        io_grid.columnconfigure(2, minsize=LAYOUT["action_col_width"])

        self._add_path_row(io_grid, 0, "Architecture Doc (.md)", self.doc_path_var, self._browse_doc)
        self._add_path_row(io_grid, 1, "Architecture Views (.md)", self.view_path_var, self._browse_view)
        self._add_path_row(io_grid, 2, "Output Directory", self.output_dir_var, self._browse_output, is_last=True)

        ttk.Checkbutton(
            io_grid,
            text="Allow sandboxed syntax & test verification commands inside Output Directory",
            variable=self.allow_commands_var,
            cursor="hand2",
        ).grid(row=3, column=1, columnspan=2, sticky="w", pady=(8, 0))

        self._io_card_id = self.bg_canvas.create_window(0, 0, window=self.io_card, anchor="nw")

        # --- Action Buttons placed directly over the grid background ---
        self.run_btn = ttk.Button(
            self.bg_canvas, text="Run Code Agent", style="Primary.TButton", cursor="hand2", command=self._start_agent
        )
        self.stop_btn = ttk.Button(
            self.bg_canvas, text="Stop", style="Danger.TButton", command=self._stop_agent, state=tk.DISABLED
        )
        self.preview_btn = ttk.Button(
            self.bg_canvas,
            text="Preview Parsed JSON",
            style="Secondary.TButton",
            cursor="hand2",
            command=self._preview_json,
        )
        self.open_out_btn = ttk.Button(
            self.bg_canvas,
            text="Open Output Folder",
            style="Secondary.TButton",
            cursor="hand2",
            command=self._open_output_dir,
        )

        self._run_btn_id = self.bg_canvas.create_window(0, 0, window=self.run_btn, anchor="nw")
        self._stop_btn_id = self.bg_canvas.create_window(0, 0, window=self.stop_btn, anchor="nw")
        self._preview_btn_id = self.bg_canvas.create_window(0, 0, window=self.preview_btn, anchor="nw")
        self._open_out_btn_id = self.bg_canvas.create_window(0, 0, window=self.open_out_btn, anchor="ne")

        # --- Card 3: Execution Log ---
        self.log_card = self._make_card("3. Agent Activity & Tool Execution Log")
        self.log_box = scrolledtext.ScrolledText(
            self.log_card,
            wrap=tk.WORD,
            bg=PALETTE["console_bg"],
            fg=PALETTE["text_primary"],
            font=("Consolas", 9),
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=PALETTE["card_border"],
            padx=14,
            pady=12,
            state=tk.DISABLED,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)
        self._configure_log_tags()
        self._log_card_id = self.bg_canvas.create_window(0, 0, window=self.log_card, anchor="nw")

        self.root.update_idletasks()
        self._relayout(self.root.winfo_width(), self.root.winfo_height())

    def _configure_log_tags(self) -> None:
        self.log_box.tag_configure("muted", foreground=PALETTE["text_muted"])
        self.log_box.tag_configure("tool", foreground=PALETTE["accent"])
        self.log_box.tag_configure("result", foreground=PALETTE["text_secondary"])
        self.log_box.tag_configure("assistant", foreground=PALETTE["text_primary"], font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("success", foreground=PALETTE["success"], font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("error", foreground=PALETTE["danger"], font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("reasoning", foreground=PALETTE["text_muted"], font=("Consolas", 9, "italic"))
        self.log_box.tag_configure("stream", foreground=PALETTE["text_primary"])
        self.log_box.tag_configure("turn_header", foreground=PALETTE["accent"], font=("Consolas", 9, "bold"))

    def _show_empty_log_state(self) -> None:
        self._has_log_content = False
        self._stream_kind = None
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.insert(
            tk.END,
            "Ready. Enter your DeepSeek API key, verify the input files above, and click Run Code Agent.\n",
            "muted",
        )
        self.log_box.configure(state=tk.DISABLED)

    def _on_canvas_resize(self, event: tk.Event) -> None:
        if (event.width, event.height) == self._last_layout_size:
            return
        self._relayout(event.width, event.height)

    def _relayout(self, width: int, height: int) -> None:
        """Position floating cards, elevation shadows, header text, and buttons cleanly over the grid."""
        w = max(width, 680)
        h = max(height, 560)
        self._last_layout_size = (w, h)

        content_w = max(
            LAYOUT["min_content_width"],
            min(LAYOUT["max_content_width"], w - 2 * LAYOUT["outer_pad_x"]),
        )
        start_x = (w - content_w) // 2
        end_x = start_x + content_w

        # Header positioned on the grid using measured bounding boxes (DPI-safe)
        y = LAYOUT["outer_pad_top"]
        self.bg_canvas.coords(self._header_title_id, start_x, y)
        title_bbox = self.bg_canvas.bbox(self._header_title_id)
        sub_y = (title_bbox[3] + 4) if title_bbox else (y + 34)
        self.bg_canvas.coords(self._header_sub_id, start_x, sub_y)
        sub_bbox = self.bg_canvas.bbox(self._header_sub_id)

        self.bg_canvas.coords(self._status_win_id, end_x, y + 2)
        status_h = self.status_badge.winfo_reqheight()
        self.bg_canvas.coords(self._metrics_text_id, end_x, y + 2 + status_h + 6)
        metrics_bbox = self.bg_canvas.bbox(self._metrics_text_id)

        header_bottom = max(
            sub_bbox[3] if sub_bbox else (y + 58),
            metrics_bbox[3] if metrics_bbox else (y + 58),
        )
        y = header_bottom + LAYOUT["section_gap"]

        card_rects: list[tuple[int, int, int, int]] = []

        # Card 1: API Configuration
        api_h = self.api_card.winfo_reqheight()
        self.bg_canvas.coords(self._api_card_id, start_x, y)
        self.bg_canvas.itemconfigure(self._api_card_id, width=content_w, height=api_h)
        card_rects.append((start_x, y, start_x + content_w, y + api_h))
        y += api_h + LAYOUT["section_gap"]

        # Card 2: Architectural Inputs
        io_h = self.io_card.winfo_reqheight()
        self.bg_canvas.coords(self._io_card_id, start_x, y)
        self.bg_canvas.itemconfigure(self._io_card_id, width=content_w, height=io_h)
        card_rects.append((start_x, y, start_x + content_w, y + io_h))
        y += io_h + LAYOUT["section_gap"]

        # Action Bar (uniform button heights, crisp 10px spacing)
        btn_gap = 10
        run_w = self.run_btn.winfo_reqwidth()
        stop_w = self.stop_btn.winfo_reqwidth()
        btn_h = max(
            40,
            self.run_btn.winfo_reqheight(),
            self.stop_btn.winfo_reqheight(),
            self.preview_btn.winfo_reqheight(),
            self.open_out_btn.winfo_reqheight(),
        )
        self.bg_canvas.coords(self._run_btn_id, start_x, y)
        self.bg_canvas.coords(self._stop_btn_id, start_x + run_w + btn_gap, y)
        self.bg_canvas.coords(self._preview_btn_id, start_x + run_w + btn_gap + stop_w + btn_gap, y)
        self.bg_canvas.coords(self._open_out_btn_id, end_x, y)
        for btn_id in (self._run_btn_id, self._stop_btn_id, self._preview_btn_id, self._open_out_btn_id):
            self.bg_canvas.itemconfigure(btn_id, height=btn_h)
        y += btn_h + LAYOUT["section_gap"]

        # Card 3: Activity Log fills remaining viewport height
        log_h = max(210, h - y - LAYOUT["outer_pad_bottom"])
        self.bg_canvas.coords(self._log_card_id, start_x, y)
        self.bg_canvas.itemconfigure(self._log_card_id, width=content_w, height=log_h)
        card_rects.append((start_x, y, start_x + content_w, y + log_h))

        total_h = max(h, y + log_h + LAYOUT["outer_pad_bottom"])
        self._draw_grid(w, total_h)
        self._draw_card_shadows(card_rects)
        self.bg_canvas.configure(scrollregion=(0, 0, w, total_h))

    def _draw_grid(self, width: int, height: int) -> None:
        """Render subtle architectural grid lines across the full canvas."""
        self.bg_canvas.delete("grid")
        step = LAYOUT["grid_step"]
        for idx, x in enumerate(range(0, width + 1, step)):
            color = PALETTE["grid_major"] if idx % 5 == 0 else PALETTE["grid_minor"]
            self.bg_canvas.create_line(x, 0, x, height, fill=color, width=1, tags="grid")
        for idx, y in enumerate(range(0, height + 1, step)):
            color = PALETTE["grid_major"] if idx % 5 == 0 else PALETTE["grid_minor"]
            self.bg_canvas.create_line(0, y, width, y, fill=color, width=1, tags="grid")
        self.bg_canvas.tag_lower("grid")

    def _draw_card_shadows(self, rects: list[tuple[int, int, int, int]]) -> None:
        """Render subtle layered elevation shadows beneath cards on the grid canvas."""
        self.bg_canvas.delete("card_shadow")
        for x1, y1, x2, y2 in rects:
            self.bg_canvas.create_rectangle(
                x1 + 2,
                y1 + 3,
                x2 + 2,
                y2 + 4,
                fill=PALETTE["shadow_far"],
                outline="",
                tags="card_shadow",
            )
            self.bg_canvas.create_rectangle(
                x1 + 1,
                y1 + 1,
                x2 + 1,
                y2 + 2,
                fill=PALETTE["shadow_near"],
                outline="",
                tags="card_shadow",
            )
        self.bg_canvas.tag_lower("card_shadow")
        self.bg_canvas.tag_lower("grid")

    def _on_mousewheel(self, event: tk.Event) -> None:
        """Allow scrolling when the window is shorter than the full content height."""
        if event.widget is self.log_box:
            return
        scrollregion = self.bg_canvas.cget("scrollregion")
        if not scrollregion:
            return
        parts = [float(p) for p in scrollregion.split()]
        if len(parts) == 4 and parts[3] > self.bg_canvas.winfo_height():
            self.bg_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _make_card(self, title: str) -> tk.Frame:
        outer = tk.Frame(
            self.bg_canvas,
            bg=PALETTE["card_bg"],
            highlightbackground=PALETTE["card_border"],
            highlightthickness=1,
            padx=LAYOUT["card_pad_x"],
            pady=LAYOUT["card_pad_y"],
        )
        tk.Label(
            outer,
            text=title,
            bg=PALETTE["card_bg"],
            fg=PALETTE["text_primary"],
            font=("Segoe UI Semibold", 10),
        ).pack(anchor="w", pady=(0, 10))
        return outer

    def _label(self, parent: tk.Widget, text: str) -> tk.Label:
        return tk.Label(
            parent,
            text=text,
            bg=PALETTE["card_bg"],
            fg=PALETTE["text_secondary"],
            font=("Segoe UI", 9),
        )

    def _add_path_row(
        self,
        parent: tk.Frame,
        row: int,
        label_text: str,
        var: tk.StringVar,
        browse_cmd: Any,
        is_last: bool = False,
    ) -> None:
        pad_bottom = 0 if is_last else 8
        self._label(parent, label_text).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=(0, pad_bottom))
        ttk.Entry(parent, textvariable=var).grid(row=row, column=1, sticky="ew", pady=(0, pad_bottom))
        ttk.Button(parent, text="Browse…", style="Secondary.TButton", cursor="hand2", command=browse_cmd).grid(
            row=row, column=2, sticky="ew", padx=(10, 0), pady=(0, pad_bottom)
        )

    def _toggle_api_key(self) -> None:
        self._show_key = not self._show_key
        self.api_entry.configure(show="" if self._show_key else "•")
        self.toggle_key_btn.configure(text="Hide" if self._show_key else "Show")

    def _browse_doc(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Architecture Documentation",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
        )
        if path:
            self.doc_path_var.set(path)

    def _browse_view(self) -> None:
        path = filedialog.askopenfilename(
            title="Select Architecture Views",
            filetypes=[("Markdown files", "*.md"), ("All files", "*.*")],
        )
        if path:
            self.view_path_var.set(path)

    def _browse_output(self) -> None:
        path = filedialog.askdirectory(title="Select Output Directory")
        if path:
            self.output_dir_var.set(path)

    def _current_config(self) -> AgentConfig:
        return AgentConfig(
            api_key=self.api_key_var.get().strip(),
            base_url=self.base_url_var.get().strip() or DEFAULT_BASE_URL,
            model=self.model_var.get().strip() or DEFAULT_MODEL,
            doc_path=self.doc_path_var.get().strip(),
            view_path=self.view_path_var.get().strip(),
            output_dir=self.output_dir_var.get().strip(),
            allow_commands=self.allow_commands_var.get(),
        )

    def _save_settings(self) -> None:
        env_path = save_config(self._current_config())
        self._append_log(f"Saved DEEPSEEK_API_KEY and settings to {env_path}", tag="muted")

    def _preview_json(self) -> None:
        doc_path = Path(self.doc_path_var.get().strip())
        view_path = Path(self.view_path_var.get().strip())
        if not doc_path.is_file() or not view_path.is_file():
            messagebox.showerror("Missing Files", "Select valid Architecture Documentation and Views files first.")
            return

        doc_json = parse_architecture_doc(doc_path)
        views_json = parse_architecture_views(view_path)

        win = tk.Toplevel(self.root)
        win.title("Preprocessed Architectural JSON Preview")
        win.geometry("760x560")
        win.configure(bg=PALETTE["card_bg"])

        summary_text = (
            f"Documentation: {doc_path.name} ({len(doc_json['sections'])} sections, "
            f"{len(doc_json['summary']['components'])} components, "
            f"{len(doc_json['summary']['traceability_matrix'])} traceability rows)\n"
            f"Views: {view_path.name} ({views_json['diagram_count']} PlantUML diagrams across "
            f"{len(views_json['views'])} views)"
        )
        tk.Label(
            win,
            text=summary_text,
            bg=PALETTE["card_bg"],
            fg=PALETTE["text_primary"],
            font=("Segoe UI Semibold", 9),
            justify=tk.LEFT,
            padx=12,
            pady=10,
        ).pack(anchor="w")

        txt = scrolledtext.ScrolledText(win, bg=PALETTE["console_bg"], fg=PALETTE["text_primary"], font=("Consolas", 9))
        txt.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))
        combined = {"architecture_doc": doc_json, "architecture_views": views_json}
        txt.insert(tk.END, json.dumps(combined, indent=2, ensure_ascii=False))
        txt.configure(state=tk.DISABLED)

    def _open_output_dir(self) -> None:
        out_dir = Path(self.output_dir_var.get().strip())
        out_dir.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(str(out_dir))  # noqa: S606
        else:
            messagebox.showinfo("Output Directory", str(out_dir))

    def _start_agent(self) -> None:
        cfg = self._current_config()
        if not cfg.api_key:
            messagebox.showerror("API Key Required", "Please enter your DeepSeek API key.")
            return
        if not cfg.doc_path or not Path(cfg.doc_path).is_file():
            messagebox.showerror("Invalid Input", "Please select a valid Architecture Documentation (.md) file.")
            return
        if not cfg.view_path or not Path(cfg.view_path).is_file():
            messagebox.showerror("Invalid Input", "Please select a valid Architecture Views (.md) file.")
            return
        if not cfg.output_dir:
            messagebox.showerror("Output Required", "Please select an Output Directory.")
            return

        save_config(cfg)
        self._set_running_state(True)
        self._set_status("●  Starting…", "#DBEAFE", PALETTE["accent"])
        self.metrics_var.set("Turns: 0  ·  Tokens: 0")
        self._clear_log()
        self._append_log(f"Starting Code Agent using model `{cfg.model}` -> {cfg.output_dir}", tag="assistant")

        self._cancel_event = threading.Event()
        self._worker_thread = threading.Thread(
            target=self._run_worker,
            args=(cfg, self._cancel_event),
            daemon=True,
        )
        self._worker_thread.start()

    def _stop_agent(self) -> None:
        if self._cancel_event:
            self._cancel_event.set()
            self._append_log("Cancellation requested; waiting for current step to finish…", tag="muted")
            self._set_status("●  Stopping…", PALETTE["danger_bg"], PALETTE["danger"])

    def _run_worker(self, cfg: AgentConfig, cancel_event: threading.Event) -> None:
        def on_event(event_type: str, data: dict[str, Any]) -> None:
            self._event_queue.put((event_type, data))

        try:
            client = DeepSeekClient(
                api_key=cfg.api_key,
                base_url=cfg.base_url,
                model=cfg.model,
            )
            runner = CodeAgentRunner(
                llm_client=client,
                output_dir=Path(cfg.output_dir),
                allow_commands=cfg.allow_commands,
                max_turns=cfg.max_turns,
                on_event=on_event,
            )
            result = runner.run(Path(cfg.doc_path), Path(cfg.view_path), cancel_event=cancel_event)
            self._event_queue.put(("finished", {"result": result}))
        except Exception as exc:
            self._event_queue.put(("fatal", {"error": str(exc)}))

    def _poll_events(self) -> None:
        try:
            while True:
                event_type, data = self._event_queue.get_nowait()
                if event_type == "delta":
                    # Coalesce consecutive streamed fragments of the same kind into one insert.
                    kind, text = data["kind"], data["text"]
                    pending = [text]
                    while True:
                        try:
                            nxt_type, nxt_data = self._event_queue.get_nowait()
                        except queue.Empty:
                            nxt_type = None
                            break
                        if nxt_type == "delta" and nxt_data["kind"] == kind:
                            pending.append(nxt_data["text"])
                            continue
                        break
                    self._append_stream(kind, "".join(pending))
                    if nxt_type is None:
                        break
                    event_type, data = nxt_type, nxt_data
                self._handle_event(event_type, data)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def _append_stream(self, kind: str, text: str) -> None:
        """Append streamed model output inline (reasoning in muted italics, answer in normal text)."""
        if not text:
            return
        if kind != self._stream_kind:
            header = {"reasoning": "  [thinking] ", "content": "  [assistant] "}.get(kind, "")
            prefix = "" if self._stream_kind is None else "\n"
            self._insert_raw(prefix + header, "turn_header")
            self._stream_kind = kind
        tag = {"reasoning": "reasoning", "content": "stream"}.get(kind, "muted")
        self._insert_raw(text, tag)

    def _insert_raw(self, text: str, tag: str = "") -> None:
        if not self._has_log_content:
            self._clear_log()
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.insert(tk.END, text, tag) if tag else self.log_box.insert(tk.END, text)
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _handle_event(self, event_type: str, data: dict[str, Any]) -> None:
        if event_type == "turn_start":
            self._stream_kind = None
            self._append_log(f"\n── Turn {data['turn']} ──", tag="turn_header")
        elif event_type == "turn_end":
            if self._stream_kind is not None:
                self._insert_raw("\n")
            self._stream_kind = None
        elif event_type == "delta":
            self._append_stream(data["kind"], data["text"])
        elif event_type == "status":
            self._set_status(f"●  {data['message']}", "#DBEAFE", PALETTE["accent"])
        elif event_type == "log":
            msg = data["message"]
            if msg.lstrip().startswith("-> Tool"):
                tag = "tool"
            elif msg.lstrip().startswith("<-"):
                tag = "result"
            elif msg.startswith("[Assistant"):
                tag = "assistant"
            else:
                tag = ""
            self._append_log(msg, tag=tag)
        elif event_type == "tokens":
            self.metrics_var.set(f"Turns: {data['turn']}  ·  Tokens: {data['total_tokens']:,}")
        elif event_type == "finished":
            result = data["result"]
            self._set_running_state(False)
            self.metrics_var.set(f"Turns: {result.turns_used}  ·  Tokens: {result.total_tokens:,}")
            if result.cancelled:
                self._set_status("●  Cancelled", PALETTE["danger_bg"], PALETTE["danger"])
                self._append_log("Agent run cancelled.", tag="error")
            elif result.success:
                self._set_status("●  Completed", PALETTE["success_bg"], PALETTE["success"])
                self._append_log(
                    f"\n=== Completed ({len(result.written_files)} files written) ===\n{result.final_message}",
                    tag="success",
                )
            elif result.incomplete:
                self._set_status("●  Incomplete", PALETTE["danger_bg"], PALETTE["danger"])
                self._append_log(f"\n[Incomplete] {result.error}", tag="error")
            else:
                self._set_status("●  Error", PALETTE["danger_bg"], PALETTE["danger"])
                self._append_log(f"\n[Error] {result.error}", tag="error")
                messagebox.showerror("Agent Error", result.error)
            if result.deliverables:
                self._append_log("Deliverables check:", tag="assistant")
                for label, ok in result.deliverables.items():
                    self._append_log(f"  {'✓' if ok else '✗'} {label}", tag="success" if ok else "error")
        elif event_type == "fatal":
            self._set_running_state(False)
            self._set_status("●  Error", PALETTE["danger_bg"], PALETTE["danger"])
            self._append_log(f"\n[Fatal Error] {data['error']}", tag="error")
            messagebox.showerror("Fatal Error", data["error"])

    def _set_running_state(self, running: bool) -> None:
        self.run_btn.configure(state=tk.DISABLED if running else tk.NORMAL, cursor="" if running else "hand2")
        self.stop_btn.configure(state=tk.NORMAL if running else tk.DISABLED, cursor="hand2" if running else "")

    def _set_status(self, text: str, bg: str, fg: str) -> None:
        self.status_var.set(text)
        self.status_badge.configure(bg=bg, fg=fg)

    def _clear_log(self) -> None:
        self._has_log_content = True
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _append_log(self, message: str, tag: str = "") -> None:
        if not self._has_log_content:
            self._clear_log()
        self.log_box.configure(state=tk.NORMAL)
        if tag:
            self.log_box.insert(tk.END, message + "\n", tag)
        else:
            self.log_box.insert(tk.END, message + "\n")
        self.log_box.see(tk.END)
        self.log_box.configure(state=tk.DISABLED)


def launch_app() -> None:
    """Initialize DPI awareness and start the Tkinter event loop."""
    _enable_windows_dpi_awareness()
    root = tk.Tk()
    CodeAgentApp(root)
    root.mainloop()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Rat Scenario Runner — Business Logic Hacking (A/B/C) Trainer
v1.0.3
- macOS-friendly buttons
- Gotcha stays until user clicks "Next"
"""

import json
import os
import sys
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

APP_NAME = "Rat Scenario Runner"
VERSION = "1.0.3"

# --------------------------- Theming --------------------------- #
COLOR_BG = "#0a0f0a"
COLOR_PANEL = "#101612"
COLOR_ACCENT = "#00ff88"
COLOR_ACCENT_2 = "#00ffd5"
COLOR_TEXT = "#c8f7dc"
COLOR_MUTED = "#7bd9b3"
COLOR_DANGER = "#ff4d4d"

FONT_STACK = ("JetBrains Mono", "Consolas", "Menlo", "Courier New", "monospace")


def neon_border(widget, color=COLOR_ACCENT):
    widget.configure(highlightthickness=1, highlightbackground=color, highlightcolor=color)


def make_style(root):
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except Exception:
        pass

    style.configure("Neon.TFrame", background=COLOR_BG)
    style.configure("Panel.TFrame", background=COLOR_PANEL)
    style.configure("Neon.TLabel", background=COLOR_BG, foreground=COLOR_TEXT, font=(FONT_STACK[0], 22))
    style.configure("Title.TLabel", background=COLOR_BG, foreground=COLOR_ACCENT, font=(FONT_STACK[0], 32, "bold"))
    style.configure("Muted.TLabel", background=COLOR_BG, foreground=COLOR_MUTED, font=(FONT_STACK[0], 22))
    style.configure("Prompt.TLabel", background=COLOR_PANEL, foreground=COLOR_TEXT, font=(FONT_STACK[0], 24, "bold"), padding=12)
    style.configure("Header.TLabel", background=COLOR_BG, foreground=COLOR_ACCENT_2, font=(FONT_STACK[0], 22, "bold"))
    style.configure("Path.TLabel", background=COLOR_BG, foreground=COLOR_MUTED, font=(FONT_STACK[0], 22))

    style.configure("Danger.TButton",
                    background=COLOR_PANEL,
                    foreground=COLOR_DANGER,
                    font=(FONT_STACK[0], 22, "bold"))

    style.configure("Neon.TSeparator", background=COLOR_ACCENT_2)

    style.configure("Neon.Horizontal.TProgressbar",
                    troughcolor=COLOR_PANEL,
                    bordercolor=COLOR_ACCENT_2,
                    background=COLOR_ACCENT_2,
                    lightcolor=COLOR_ACCENT_2,
                    darkcolor=COLOR_ACCENT_2)


# --------------------------- Data Model --------------------------- #
class ScenarioError(Exception):
    pass


class Scenario:
    def __init__(self, data: dict):
        self.title = data.get("title", "Untitled Scenario")
        self.intro = data.get("intro", "")
        self.start = data.get("start")
        self.nodes = data.get("nodes", {})
        self.final_gotcha = data.get("final_gotcha", "No more paths — the hidden flaw reveals itself.")
        if not self.start or self.start not in self.nodes:
            raise ScenarioError("Scenario must define 'start' and corresponding node in 'nodes'.")


# --------------------------- Typewriter Effect --------------------------- #
class TypewriterLabel(ttk.Label):
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.full_text = ""
        self.speed_ms = 12
        self._job = None

    def type_text(self, text, speed_ms=12):
        self.full_text = text
        self.speed_ms = speed_ms
        if self._job:
            self.after_cancel(self._job)
            self._job = None
        self.configure(text="")
        self._animate(0)

    def _animate(self, idx):
        if idx <= len(self.full_text):
            self.configure(text=self.full_text[:idx])
            self._job = self.after(self.speed_ms, self._animate, idx + 1)


# --------------------------- Glitch Header --------------------------- #
class GlitchLabel(ttk.Label):
    def __init__(self, master, base_text, **kwargs):
        super().__init__(master, text=base_text, **kwargs)
        self.base_text = base_text
        self.after(1200, self._glitch)

    def _glitch(self):
        if random.random() < 0.25:
            noise = ''.join(random.choice('^*#&%$@!') for _ in range(random.randint(1, 3)))
            original = self.base_text
            self.configure(text=original + " " + noise)
            self.after(120, lambda: self.configure(text=original))
        self.after(1200, self._glitch)


# --------------------------- Main App --------------------------- #
class ScenarioApp(tk.Tk):
    def __init__(self, scenario: Scenario = None, json_path: str = None):
        super().__init__()
        self.title(f"{APP_NAME} v{VERSION}")
        self.geometry("920x680")
        self.minsize(820, 600)
        self.configure(bg=COLOR_BG)

        make_style(self)
        self.scenario = scenario
        self.json_path = json_path

        self.current_node_id = None
        self.path_taken = []
        self.node_count = len(self.scenario.nodes) if self.scenario else 0
        self._pending_next = None

        self._build_ui()
        if self.scenario:
            self._load_scenario()

    def _build_ui(self):
        header = ttk.Frame(self, style="Neon.TFrame")
        header.pack(side="top", fill="x", padx=12, pady=(12, 6))
        title = GlitchLabel(header, base_text=APP_NAME, style="Title.TLabel")
        title.pack(side="left")
        version = ttk.Label(header, text=f"v{VERSION}", style="Header.TLabel")
        version.pack(side="left", padx=10)

        controls = ttk.Frame(header, style="Neon.TFrame")
        controls.pack(side="right")
        ttk.Button(controls, text="Load JSON", style="Neon.TButton", command=self._open_json).pack(side="left", padx=6)
        ttk.Button(controls, text="Restart", style="Danger.TButton", command=self._restart).pack(side="left", padx=6)

        sep = ttk.Separator(self, style="Neon.TSeparator")
        sep.pack(fill="x", padx=12)

        content = ttk.Frame(self, style="Neon.TFrame")
        content.pack(fill="both", expand=True, padx=12, pady=12)

        left = ttk.Frame(content, style="Neon.TFrame")
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        self.lblScenarioTitle = ttk.Label(left, text="No scenario loaded", style="Title.TLabel")
        self.lblScenarioTitle.pack(anchor="w", pady=(0, 8))

        self.lblIntro = ttk.Label(left, text="", style="Muted.TLabel", wraplength=560, justify="left")
        self.lblIntro.pack(anchor="w", pady=(0, 8))

        self.promptPanel = tk.Frame(left, bg=COLOR_PANEL)
        self.promptPanel.pack(fill="both", expand=True)
        neon_border(self.promptPanel, COLOR_ACCENT_2)
        self.lblPrompt = ttk.Label(self.promptPanel, text="", style="Prompt.TLabel", wraplength=560, justify="left")
        self.lblPrompt.pack(anchor="w", padx=12, pady=12)

        # Choice buttons row
        btn_row = tk.Frame(left, bg=COLOR_BG)
        btn_row.pack(fill="x", pady=10)

        self.btnA = tk.Button(btn_row, text="Choice A", fg=COLOR_ACCENT, bg=COLOR_PANEL,
                              font=(FONT_STACK[0], 22, "bold"), relief="raised",
                              command=lambda: self._choose("A"))
        self.btnA.pack(side="left", padx=12, pady=6)

        self.btnB = tk.Button(btn_row, text="Choice B", fg=COLOR_ACCENT, bg=COLOR_PANEL,
                              font=(FONT_STACK[0], 22, "bold"), relief="raised",
                              command=lambda: self._choose("B"))
        self.btnB.pack(side="left", padx=12, pady=6)

        self.btnC = tk.Button(btn_row, text="Choice C", fg=COLOR_ACCENT, bg=COLOR_PANEL,
                              font=(FONT_STACK[0], 22, "bold"), relief="raised",
                              command=lambda: self._choose("C"))
        self.btnC.pack(side="left", padx=12, pady=6)

        right = ttk.Frame(content, style="Neon.TFrame")
        right.pack(side="right", fill="y")

        path_frame = tk.Frame(right, bg=COLOR_PANEL)
        path_frame.pack(fill="both", expand=False, pady=(0, 12))
        neon_border(path_frame, COLOR_ACCENT)
        ttk.Label(path_frame, text="Path Taken", style="Header.TLabel").pack(anchor="w", padx=10, pady=(8, 2))
        self.lblPath = ttk.Label(path_frame, text="—", style="Path.TLabel", justify="left", wraplength=260)
        self.lblPath.pack(anchor="w", padx=10, pady=(0, 10))

        gotcha_frame = tk.Frame(right, bg=COLOR_PANEL)
        gotcha_frame.pack(fill="both", expand=True)
        neon_border(gotcha_frame, COLOR_ACCENT)
        ttk.Label(gotcha_frame, text="Gotcha", style="Header.TLabel").pack(anchor="w", padx=10, pady=(8, 2))
        self.gotchaLabel = TypewriterLabel(gotcha_frame, style="Neon.TLabel", wraplength=260, justify="left")
        self.gotchaLabel.pack(anchor="w", padx=10, pady=(0, 10))

        # ✅ New Next button
        self.nextBtn = tk.Button(gotcha_frame, text="Next ➡️",
                                 fg=COLOR_ACCENT, bg=COLOR_PANEL,
                                 font=(FONT_STACK[0], 22, "bold"),
                                 relief="raised",
                                 command=self._next_click)
        self.nextBtn.pack(anchor="e", padx=10, pady=6)
        self.nextBtn.pack_forget()

        self.progress = ttk.Progressbar(self, style="Neon.Horizontal.TProgressbar", orient="horizontal", mode="determinate")
        self.progress.pack(side="bottom", fill="x", padx=12, pady=(0, 10))

        footer = ttk.Label(self, text="The XSS Rat • Live Scenario Trainer", style="Muted.TLabel")
        footer.pack(side="bottom", anchor="e", padx=12, pady=(0, 10))

    # --------------- Scenario Handling --------------- #
    def _load_scenario(self):
        self.current_node_id = self.scenario.start
        self.path_taken = []
        self.node_count = len(self.scenario.nodes)
        self.lblScenarioTitle.config(text=self.scenario.title)
        self.lblIntro.config(text=self.scenario.intro or "")
        self._render_node()

    def _open_json(self):
        path = filedialog.askopenfilename(
            title="Load Scenario JSON",
            filetypes=[("JSON files", "*.json"), ("All Files", "*.*")]
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            scenario = Scenario(data)
            self.scenario = scenario
            self.json_path = path
            self._load_scenario()
        except Exception as ex:
            messagebox.showerror("Load Error", f"Failed to load scenario JSON:\n\n{ex}")

    def _restart(self):
        if not self.scenario:
            return
        self._load_scenario()
        self.gotchaLabel.type_text("Ready. Choose A/B/C to begin.", speed_ms=6)

    def _render_node(self):
        node = self.scenario.nodes[self.current_node_id]
        self.lblPrompt.config(text=node["prompt"])
        self.btnA.config(text=f"A) {node['choices']['A']['label']}")
        self.btnB.config(text=f"B) {node['choices']['B']['label']}")
        self.btnC.config(text=f"C) {node['choices']['C']['label']}")
        self._update_path_label()
        prog = 0 if self.node_count == 0 else min(100, int(100 * (len(self.path_taken) / max(1, self.node_count))))
        self.progress["value"] = prog
        self.gotchaLabel.type_text("…", speed_ms=1)
        self.nextBtn.pack_forget()

    def _choose(self, key: str):
        node = self.scenario.nodes[self.current_node_id]
        choice = node["choices"][key]
        self.path_taken.append((self.current_node_id, key))
        gotcha_text = choice.get("gotcha", "Gotcha.")
        self.gotchaLabel.type_text(gotcha_text, speed_ms=8)
        self._pending_next = choice.get("next")
        self.nextBtn.pack(anchor="e", padx=10, pady=6)
        self._update_path_label()

    def _next_click(self):
        self.nextBtn.pack_forget()
        nxt = self._pending_next
        if nxt and nxt in self.scenario.nodes:
            self._go_next(nxt)
        else:
            self._finish()

    def _go_next(self, next_node_id):
        self.current_node_id = next_node_id
        self._render_node()

    def _finish(self):
        if self.scenario and self.scenario.final_gotcha:
            self.gotchaLabel.type_text(self.scenario.final_gotcha, speed_ms=8)
            self.nextBtn.pack(anchor="e", padx=10, pady=6)
            self._pending_next = None
        else:
            if messagebox.askyesno("Restart", "Run this scenario again?"):
                self._restart()

    def _update_path_label(self):
        if not self.path_taken:
            self.lblPath.config(text="—")
            return
        lines = []
        for idx, (node_id, key) in enumerate(self.path_taken, 1):
            lines.append(f"{idx}. {node_id} → {key}")
        self.lblPath.config(text="\n".join(lines))


# --------------------------- Demo JSON --------------------------- #
DEMO_JSON = {
  "title": "Coupon Chaos — Live",
  "intro": "A webshop offers €10 coupons. Every choice looks promising… but every step hides a gotcha.",
  "start": "n1",
  "nodes": {
    "n1": {
      "prompt": "Node 1 — You discover the coupon field at checkout. What do you try?",
      "choices": {
        "A": {"label": "Use coupon once", "gotcha": "It applies… but discount is calculated before VAT — suspicious.", "next": "n2"},
        "B": {"label": "Reuse same coupon", "gotcha": "Stacking appears to work, but a late-stage validator blocks it.", "next": "n2"},
        "C": {"label": "Inspect API", "gotcha": "You see 'value':10 — edits ignored server-side.", "next": "n2"}
      }
    },
    "n2": {
      "prompt": "Node 2 — The cart math looks odd. Where next?",
      "choices": {
        "A": {"label": "Compare pre/post tax totals", "gotcha": "Shipping and fees are discounted unexpectedly."},
        "B": {"label": "Try a different coupon", "gotcha": "Device fingerprint limits reuse across accounts."},
        "C": {"label": "Gift card angle", "gotcha": "Gift cards validated server-side; no change."}
      }
    }
  },
  "final_gotcha": "Reveal: The true flaw is the ORDER OF OPERATIONS — coupons apply before tax/fees/shipping."
}


def main():
    scenario = None
    json_path = None

    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if os.path.exists(arg):
            try:
                with open(arg, "r", encoding="utf-8") as f:
                    data = json.load(f)
                scenario = Scenario(data)
                json_path = arg
            except Exception as ex:
                print(f"[!] Failed to load scenario JSON: {ex}")
                print("[*] Falling back to demo JSON.")
                scenario = Scenario(DEMO_JSON)
        else:
            print(f"[!] File not found: {arg}")
            print("[*] Falling back to demo JSON.")
            scenario = Scenario(DEMO_JSON)
    else:
        scenario = Scenario(DEMO_JSON)

    app = ScenarioApp(scenario=scenario, json_path=json_path)
    app.gotchaLabel.type_text("Ready. Choose A/B/C to begin.", speed_ms=6)
    app.mainloop()


if __name__ == "__main__":
    main()

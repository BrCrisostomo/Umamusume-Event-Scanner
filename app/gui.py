from __future__ import annotations

import os
import threading
import tkinter as tk
from difflib import SequenceMatcher
from tkinter import filedialog, messagebox, ttk

from .scanner import create_default_scanner, EventScanResult
from .umapyoi_client import UmapyoiClient
from .utils import resource_path


class EventScannerGUI(tk.Tk):
    def __init__(self, template_path: str) -> None:
        super().__init__()
        self.title("Umapyoi Event Scanner")
        self.geometry("780x620")
        self.template_path = template_path

        self._build_ui()

    def _build_ui(self) -> None:
        frm = ttk.Frame(self)
        frm.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        # Template info
        template_row = ttk.Frame(frm)
        template_row.pack(fill=tk.X)
        ttk.Label(template_row, text="Template:").pack(side=tk.LEFT)
        self.template_var = tk.StringVar(value=self.template_path)
        template_entry = ttk.Entry(template_row, textvariable=self.template_var)
        template_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(template_row, text="Browse", command=self._pick_template).pack(side=tk.LEFT)

        # Image to scan
        image_row = ttk.Frame(frm)
        image_row.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(image_row, text="Image:").pack(side=tk.LEFT)
        self.image_var = tk.StringVar(value="")
        image_entry = ttk.Entry(image_row, textvariable=self.image_var)
        image_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)
        ttk.Button(image_row, text="Browse", command=self._pick_image).pack(side=tk.LEFT)

        # Actions
        action_row = ttk.Frame(frm)
        action_row.pack(fill=tk.X, pady=(12, 8))
        self.scan_btn = ttk.Button(action_row, text="Scan Event", command=self._on_scan)
        self.scan_btn.pack(side=tk.LEFT)

        # Results
        self.result_text = tk.Text(frm, height=20)
        self.result_text.pack(fill=tk.BOTH, expand=True)

        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        status = ttk.Label(frm, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status.pack(fill=tk.X, pady=(8, 0))

    def _pick_template(self) -> None:
        path = filedialog.askopenfilename(title="Choose Template Image", filetypes=[("Images", ".png .jpg .jpeg")])
        if path:
            self.template_var.set(path)

    def _pick_image(self) -> None:
        path = filedialog.askopenfilename(title="Choose Image to Scan", filetypes=[("Images", ".png .jpg .jpeg")])
        if path:
            self.image_var.set(path)

    def _on_scan(self) -> None:
        template = self.template_var.get().strip()
        image_path = self.image_var.get().strip()
        if not template or not os.path.exists(template):
            messagebox.showerror("Error", "Please select a valid template image.")
            return
        if not image_path or not os.path.exists(image_path):
            messagebox.showerror("Error", "Please select a valid image to scan.")
            return

        self.scan_btn.config(state=tk.DISABLED)
        self.status_var.set("Scanning...")
        self.result_text.delete("1.0", tk.END)

        def worker() -> None:
            try:
                scanner = create_default_scanner(template)
                result: EventScanResult = scanner.scan(image_path, debug_dir=os.path.join(os.path.dirname(image_path), "_debug"))
                # Perform lookup against Umapyoi API using extracted title/effect text
                suggestions = self._lookup_umapyoi_suggestions(result)
                self._display_result(result, suggestions)
            except Exception as exc:
                messagebox.showerror("Scan Failed", str(exc))
            finally:
                self.scan_btn.config(state=tk.NORMAL)
                self.status_var.set("Done")

        threading.Thread(target=worker, daemon=True).start()

    def _display_result(self, result: EventScanResult, suggestions: dict | None = None) -> None:
        self.result_text.insert(tk.END, f"Matched: {result.matched}\n")
        self.result_text.insert(tk.END, f"Template: {result.template_name}\n")
        self.result_text.insert(tk.END, f"Confidence: {result.match_confidence:.3f}\n")
        if result.debug_image_path:
            self.result_text.insert(tk.END, f"Debug image: {result.debug_image_path}\n")
        self.result_text.insert(tk.END, "\nExtracted Text:\n")
        for k, v in result.extracted_text.items():
            self.result_text.insert(tk.END, f"- {k}: {v}\n")

        if suggestions:
            self.result_text.insert(tk.END, "\nUmapyoi Suggestions (best-effort):\n")
            chars = suggestions.get("characters", [])
            cards = suggestions.get("support_cards", [])
            if chars:
                self.result_text.insert(tk.END, "Characters:\n")
                for c in chars:
                    self.result_text.insert(tk.END, f"- {c['name']} (id={c['id']}, rarity={c.get('rarity')}) score={c['score']:.2f}\n")
            if cards:
                self.result_text.insert(tk.END, "Support Cards:\n")
                for s in cards:
                    self.result_text.insert(tk.END, f"- {s['name']} (id={s['id']}, type={s.get('type')}) score={s['score']:.2f}\n")

    def _lookup_umapyoi_suggestions(self, result: EventScanResult) -> dict:
        """Best-effort fuzzy search against Umapyoi names based on extracted text."""
        try:
            query_text = result.extracted_text.get("title") or ""
            if not query_text:
                # fallback to effect or concatenated text
                parts = [result.extracted_text.get(k, "") for k in ("effect", "choice_1", "choice_2")]
                query_text = " ".join(p for p in parts if p)
            query = query_text.strip()
            if not query:
                return {}

            client = UmapyoiClient()
            characters = client.list_characters()
            support_cards = client.list_support_cards()

            def score(a: str, b: str) -> float:
                return SequenceMatcher(None, a, b).ratio()

            char_scored = [
                {
                    "id": c.id,
                    "name": c.name,
                    "rarity": c.rarity,
                    "score": score(query, c.name or ""),
                }
                for c in characters
            ]
            card_scored = [
                {
                    "id": s.id,
                    "name": s.name,
                    "type": s.type,
                    "score": score(query, s.name or ""),
                }
                for s in support_cards
            ]

            char_scored.sort(key=lambda x: x["score"], reverse=True)
            card_scored.sort(key=lambda x: x["score"], reverse=True)

            # Keep top-5 above minimal threshold
            return {
                "characters": [c for c in char_scored[:5] if c["score"] >= 0.45],
                "support_cards": [s for s in card_scored[:5] if s["score"] >= 0.45],
            }
        except Exception:
            return {}


def main() -> None:
    # Default to a template under assets if present
    default_template = resource_path(os.path.join("assets", "template.png"))
    app = EventScannerGUI(template_path=default_template)
    app.mainloop()


if __name__ == "__main__":
    main()

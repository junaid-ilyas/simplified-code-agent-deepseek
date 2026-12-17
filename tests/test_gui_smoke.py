"""Layout, alignment, and responsiveness tests for the Tkinter GUI."""

import tkinter as tk
from pathlib import Path

from src.gui.app import CodeAgentApp


def test_gui_layout_alignment_and_resize() -> None:
    root = tk.Tk()
    try:
        app = CodeAgentApp(root)

        # Verify both input files are pre-filled when launched from project root
        assert Path(app.doc_path_var.get()).name == "Architecture_Documentation.md"
        assert Path(app.view_path_var.get()).name == "Architecture_View.md"

        # Test both minimum and large viewport sizes
        for geom in ("760x660", "1600x900"):
            root.geometry(geom)
            root.update_idletasks()
            root.update()

            # Grid and layered card shadows cover the canvas behind all floating cards
            grid_items = app.bg_canvas.find_withtag("grid")
            shadow_items = app.bg_canvas.find_withtag("card_shadow")
            assert len(grid_items) > 0
            assert len(shadow_items) >= 6
            assert app.log_box.get("1.0", "end").strip() != ""

            # Shared leading edge between API Card and IO Card inputs
            api_entry_x = app.api_entry.winfo_x()
            io_children = [w for w in app.io_card.winfo_children() if isinstance(w, tk.Frame)]
            io_entries = [w for w in io_children[0].winfo_children() if w.winfo_class() == "TEntry"]
            assert io_entries
            assert abs(api_entry_x - io_entries[0].winfo_x()) <= 2

            # Cards share identical outer x and width
            assert app.api_card.winfo_x() == app.io_card.winfo_x() == app.log_card.winfo_x()
            assert app.api_card.winfo_width() == app.io_card.winfo_width() == app.log_card.winfo_width()
    finally:
        root.destroy()

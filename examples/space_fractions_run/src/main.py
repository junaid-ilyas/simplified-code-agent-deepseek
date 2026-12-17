"""Space Fractions desktop application entry point.

Run with::

    python src/main.py
"""

from __future__ import annotations

import tkinter as tk

from ui.app import SpaceFractionsApp


def main() -> None:
    root = tk.Tk()
    SpaceFractionsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()

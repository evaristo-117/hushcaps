"""A small floating window, with nothing but what Python brings, for when there
is no PySide6.

It runs `subtitula --json` apart and only draws its lines. Drag it to move it,
double click or Esc to close it.
"""

import json
import queue
import subprocess
import sys
import threading

ROWS = 3
COLORS = ("#ffffff", "#a0a0a0", "#686868")  # from the newest line to the oldest
BACK = "#101010"
HIDE_AFTER = 8000  # milliseconds without anybody talking


def run(args):
    try:
        import tkinter as tk
        from tkinter import font
    except ImportError:
        print("subtitula: the window needs tkinter (python3-tk on Debian and Ubuntu, "
              "tk on Arch, python-tk on Homebrew)", file=sys.stderr)  # fmt: skip
        return 1
    try:
        root = tk.Tk()
    except tk.TclError as e:
        print(f"subtitula: {e}", file=sys.stderr)
        return 1

    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    engine = subprocess.Popen(
        [sys.executable, "-m", "subtitula", "--json", *args],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        creationflags=flags)  # fmt: skip
    events = queue.Queue()

    def read():
        for text in engine.stdout:
            events.put(json.loads(text))
        events.put(None)

    threading.Thread(target=read, daemon=True).start()

    root.title("subtitula")
    root.overrideredirect(True)
    root.configure(bg=BACK)
    root.attributes("-topmost", True)
    try:
        root.attributes("-alpha", 0.9)
    except tk.TclError:
        pass
    size = max(16, root.winfo_screenheight() // 45)
    bold = font.Font(size=-size, weight="bold")
    labels = [tk.Label(root, bg=BACK, fg=COLORS[i], font=bold, anchor="w", padx=size)
              for i in range(ROWS)]  # fmt: skip
    for label in reversed(labels):
        label.pack(fill="x", pady=2)
    width = min(root.winfo_screenwidth() - 80, bold.measure("n" * 56) + 2 * size)
    height = ROWS * (bold.metrics("linespace") + 8) + 8
    x, y = (root.winfo_screenwidth() - width) // 2, root.winfo_screenheight() - height - 80
    root.geometry(f"{width}x{height}+{x}+{y}")

    lines, grabbed, hiding = [], [0, 0], [None]

    def grab(e):
        grabbed[:] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()

    def drag(e):
        root.geometry(f"+{e.x_root - grabbed[0]}+{e.y_root - grabbed[1]}")

    def close(_=None):
        engine.kill()
        root.destroy()

    root.bind("<Button-1>", grab)
    root.bind("<B1-Motion>", drag)
    root.bind("<Double-Button-1>", close)
    root.bind("<Escape>", close)

    def show(texts):
        for i, label in enumerate(labels):
            label.config(text=texts[-1 - i] if i < len(texts) else "")

    def silence():
        lines.clear()
        root.withdraw()

    def poll():
        while not events.empty():
            event = events.get()
            if event is None:
                return close() if not lines else None
            if "line" in event:
                lines.append(event["line"])
                del lines[:-ROWS]
                show(lines)
                root.deiconify()
                if hiding[0]:
                    root.after_cancel(hiding[0])
                hiding[0] = root.after(HIDE_AFTER, silence)
            elif event.get("state") == "downloading":
                show([f"Downloading the model (only once)... {event['percent']}%"])
            elif event.get("state") == "listening":
                show(["Listening..."])
            elif "error" in event:
                lines.append(event["error"])
                show(lines)
        root.after(60, poll)

    poll()
    root.mainloop()
    engine.kill()
    return 0

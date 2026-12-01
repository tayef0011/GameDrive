"""GameDrive live dashboard. The caller owns the virtual controller."""
import queue
import sys
import threading
import tkinter as tk

from game_input import worker

BG = "#14171D"
PANEL = "#20252E"
INSET = "#171B22"
LINE = "#343D4A"
TEXT = "#F1F4FA"
MUTED = "#A8B3C5"
ACCENT = "#8B9CFF"
GREEN = "#73CA9B"
RED = "#FCA5A5"
FONT = "DejaVu Sans"
MONO = "DejaVu Sans Mono"


def run_dashboard(keyboard_path, allowed_keys, mapper, controller):
    messages = queue.Queue()
    stop_event = threading.Event()
    root = tk.Tk()
    root.title("GameDrive | Linux Virtual Controller Manager")
    root.configure(bg=BG)
    root.geometry("920x620")
    root.minsize(760, 540)

    values = {"ABS_X": 0, "ABS_Y": 0, "BTN_SOUTH": 0, "BTN_TR": 0}
    held = set()
    mapping = dict(mapper.mapping)
    physical = tk.StringVar(root, "Waiting for input...")
    mapped = tk.StringVar(root, "Waiting for mapped output...")
    status = tk.StringVar(root, "Active")
    axes = {name: tk.StringVar(root, "0") for name in values}
    keys = {}
    closing = False
    failed = False

    def label(parent, text="", size=11, color=TEXT, bold=False,
              variable=None, font=FONT, **kwargs):
        options = {"textvariable": variable} if variable is not None else {"text": text}
        return tk.Label(parent, **options, bg=parent.cget("bg"), fg=color,
                        font=(font, size, "bold" if bold else "normal"),
                        anchor="w", **kwargs)

    def panel(parent):
        return tk.Frame(parent, bg=PANEL, highlightbackground=LINE,
                        highlightthickness=1, padx=14, pady=12)

    def heading(parent, text):
        label(parent, text, 10, MUTED, True).pack(anchor="w", pady=(0, 8))

    shell = tk.Frame(root, bg=BG, padx=20, pady=16)
    shell.pack(fill="both", expand=True)
    header = tk.Frame(shell, bg=BG)
    header.pack(fill="x", pady=(0, 12))
    brand = tk.Frame(header, bg=BG)
    brand.pack(side="left")
    label(brand, "GameDrive", 25, ACCENT, True).pack(anchor="w")
    label(brand, "LINUX VIRTUAL CONTROLLER MANAGER", 9, MUTED).pack(anchor="w")
    status_label = label(header, size=12, color=GREEN, bold=True, variable=status)
    status_label.pack(side="right", padx=6)

    device = panel(shell)
    device.pack(fill="x", pady=(0, 10))
    left_device = tk.Frame(device, bg=PANEL)
    left_device.pack(side="left", fill="x", expand=True)
    heading(left_device, "PHYSICAL INPUT DEVICE")
    label(left_device, str(keyboard_path), 13, TEXT, True, font=MONO).pack(anchor="w")
    right_device = tk.Frame(device, bg=PANEL)
    right_device.pack(side="right")
    heading(right_device, "VIRTUAL OUTPUT DEVICE")
    label(right_device, "RUET Linux Virtual Gamepad", 11, TEXT, True).pack(anchor="w")

    body = tk.Frame(shell, bg=BG)
    body.pack(fill="both", expand=True)
    body.grid_columnconfigure(0, weight=5, uniform="body")
    body.grid_columnconfigure(1, weight=4, uniform="body")
    body.grid_rowconfigure(0, weight=1)
    visual = panel(body)
    visual.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
    info = panel(body)
    info.grid(row=0, column=1, sticky="nsew", padx=(6, 0))
    heading(visual, "LIVE CONTROLLER")

    canvas = tk.Canvas(visual, bg=INSET, height=160, width=240,
                       highlightthickness=0)
    canvas.pack(fill="both", expand=True, pady=(0, 8))

    def draw_controller(event=None):
        canvas.delete("all")
        w = max(canvas.winfo_width(), 1)
        h = max(canvas.winfo_height(), 1)
        # Scale the diagram to the available area without stretching it.
        scale = min(w / 320, h / 175)
        ox, oy = (w - 320 * scale) / 2, (h - 175 * scale) / 2

        def coords(*points):
            return [v * scale + (ox if i % 2 == 0 else oy)
                    for i, v in enumerate(points)]

        def oval(x, y, r, fill, outline=LINE):
            canvas.create_oval(*coords(x-r, y-r, x+r, y+r), fill=fill,
                               outline=outline, width=max(1, int(scale*2)))

        def text(x, y, string, color=MUTED, size=11):
            canvas.create_text(*coords(x, y), text=string, fill=color,
                               font=(FONT, max(8, int(size*scale)), "bold"))

        canvas.create_polygon(*coords(85, 27, 235, 27, 268, 36, 285, 68,
                              305, 133, 299, 155, 277, 157, 238, 119,
                              82, 119, 43, 157, 21, 155, 15, 133, 35, 68,
                              52, 36), smooth=True, fill="#303744", outline=LINE,
                              width=max(1, int(2*scale)))
        canvas.create_rectangle(*coords(211, 16, 270, 32),
                                fill=ACCENT if values["BTN_TR"] else "#465162",
                                outline="")
        text(240, 24, "RB", BG if values["BTN_TR"] else TEXT, 10)
        oval(91, 80, 34, INSET, "#596579")
        canvas.create_line(*coords(57, 80, 125, 80), fill=LINE, dash=(3, 3))
        canvas.create_line(*coords(91, 46, 91, 114), fill=LINE, dash=(3, 3))
        x = max(-1, min(1, values["ABS_X"] / 32767))
        y = max(-1, min(1, values["ABS_Y"] / 32767))
        oval(91 + x*19, 80 + y*19, 13, ACCENT, "")
        text(91, 139, "LEFT STICK", MUTED, 9)
        oval(240, 83, 23, GREEN if values["BTN_SOUTH"] else INSET,
             GREEN if values["BTN_SOUTH"] else "#596579")
        text(240, 83, "A", BG if values["BTN_SOUTH"] else TEXT, 15)
        text(240, 139, "JUMP", MUTED, 9)
        text(160, 78, "GD", ACCENT, 14)

    canvas.bind("<Configure>", draw_controller)

    key_row = tk.Frame(visual, bg=PANEL)
    key_row.pack(fill="x")
    actions = [("move_up", "W"), ("move_left", "A"), ("move_down", "S"),
               ("move_right", "D"), ("jump", "SPACE"), ("sprint", "SHIFT")]
    for col, (action, fallback) in enumerate(actions):
        name = mapping.get(action, "")
        display = name.removeprefix("KEY_").replace("LEFTSHIFT", "SHIFT") or fallback
        key_row.grid_columnconfigure(col, weight=1)
        widget = tk.Label(key_row, text=display, bg=INSET, fg=MUTED,
                          font=(FONT, 9, "bold"), pady=8, padx=2)
        widget.grid(row=0, column=col, sticky="ew", padx=2)
        keys[name] = widget

    heading(info, "LIVE OUTPUT VALUES")
    stats = tk.Frame(info, bg=PANEL)
    stats.pack(fill="x")
    for i, (code, description) in enumerate([
        ("ABS_X", "X AXIS"), ("ABS_Y", "Y AXIS"),
        ("BTN_SOUTH", "JUMP / A"), ("BTN_TR", "SPRINT / RB")
    ]):
        col = i % 2
        stats.grid_columnconfigure(col, weight=1, uniform="stats")
        cell = tk.Frame(stats, bg=INSET, padx=9, pady=8)
        cell.grid(row=i//2, column=col, sticky="nsew", padx=3, pady=3)
        label(cell, description, 9, MUTED, True).pack(anchor="w")
        label(cell, size=15, color=ACCENT, bold=True, variable=axes[code],
              font=MONO).pack(anchor="w")

    def event_box(title, variable):
        box = tk.Frame(info, bg=INSET, padx=10, pady=8)
        box.pack(fill="x", pady=(8, 0))
        heading(box, title)
        widget = label(box, size=10, variable=variable, font=MONO,
                       justify="left", wraplength=250)
        widget.pack(fill="x")
        box.bind("<Configure>", lambda event: widget.configure(
            wraplength=max(80, event.width-24)))

    event_box("LAST PHYSICAL EVENT", physical)
    event_box("LAST VIRTUAL OUTPUT", mapped)

    footer = tk.Frame(shell, bg=BG)
    footer.pack(fill="x", pady=(12, 0))
    label(footer, "evdev  /  Python mapper  /  uinput", 10, MUTED).pack(side="left")

    def handle_event(key, value):
        # No Tkinter calls in the input worker thread.
        if stop_event.is_set():
            return
        transitions = mapper.process(key, value)
        if transitions:
            controller.emit(transitions)
        messages.put(("event", key, value, list(transitions)))

    def runner():
        try:
            worker.listen(keyboard_path, allowed_keys, handle_event,
                          should_stop=stop_event.is_set)
            if not stop_event.is_set():
                messages.put(("error", "Input monitoring ended unexpectedly."))
        except Exception as error:
            if not stop_event.is_set():
                messages.put(("error", str(error)))

    thread = threading.Thread(target=runner, daemon=True)

    def stop():
        nonlocal closing
        if closing:
            return
        closing = True
        stop_event.set()
        if not failed:
            status.set("Stopping...")
            status_label.configure(fg=MUTED)
        stop_button.configure(state="disabled")
        # Wait without freezing the UI; main.py closes the virtual device
        # after this function returns.
        wait_for_worker()

    def wait_for_worker():
        if thread.is_alive():
            root.after(50, wait_for_worker)
        else:
            root.destroy()

    stop_button = tk.Button(footer, text="Stop Controller", command=stop,
                            bg="#492B32", fg=RED, activebackground="#603740",
                            activeforeground=TEXT, disabledforeground=MUTED,
                            font=(FONT, 11, "bold"), relief="flat", bd=0,
                            padx=18, pady=9, cursor="hand2")
    stop_button.pack(side="right")

    def poll():
        nonlocal failed
        if closing:
            return
        # Limit each batch to keep the GUI responsive.
        for _ in range(100):
            try:
                message = messages.get_nowait()
            except queue.Empty:
                break
            if message[0] == "error":
                failed = True
                status.set("Input error - closing")
                status_label.configure(fg=RED)
                mapped.set(message[1])
                print("GameDrive input error:", message[1], file=sys.stderr)
                # Stop promptly so main.py releases any held controller state.
                stop()
                return
            _, key, value, transitions = message
            physical.set(f"{key} - {'Pressed' if value == 1 else 'Released'}")
            if value == 1:
                held.add(key)
            elif value == 0:
                held.discard(key)
            for name, widget in keys.items():
                active = name in held
                widget.configure(bg=ACCENT if active else INSET,
                                 fg=BG if active else MUTED)
            for code, val in transitions:
                if code in values:
                    values[code] = val
                    axes[code].set(str(val))
            mapped.set(", ".join(f"{code}={val}" for code, val in transitions)
                       if transitions else "No output change")
            draw_controller()
        root.after(40, poll)

    root.protocol("WM_DELETE_WINDOW", stop)
    thread.start()
    root.after(40, poll)
    try:
        root.mainloop()
    finally:
        stop_event.set()
        thread.join(timeout=1.0)

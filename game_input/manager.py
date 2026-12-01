"""GameDrive desktop manager: select, start and stop a Linux virtual gamepad."""
import queue
import json
import os
import tempfile
from pathlib import Path
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from game_input import worker
from game_input.devices import enumerate_devices
from game_input.controller import VirtualController
from game_input.mapping import ControllerMapper
from game_input.keymap_loader import load_mapping

KEYMAP = Path(__file__).resolve().parent.parent / "keymap.json"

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


def main():
    messages = queue.Queue()
    stop_event = threading.Event()
    thread = None
    controller = None
    mapper = None
    allowed_keys = set()
    keyboard_path = None
    paths = {}
    stopping = False
    error_text = None
    root = tk.Tk()
    root.title("GameDrive | Linux Virtual Controller Manager")
    root.configure(bg=BG)
    root.geometry("980x660")
    root.minsize(800, 580)

    values = {"ABS_X": 0, "ABS_Y": 0, "BTN_SOUTH": 0, "BTN_TR": 0}
    held = set()
    mapping = {}
    physical = tk.StringVar(root, "Start the controller to monitor input.")
    mapped = tk.StringVar(root, "No output yet.")
    status = tk.StringVar(root, "Inactive")
    axes = {name: tk.StringVar(root, "0") for name in values}
    keys = {}
    closing = False
    selected = tk.StringVar(root)
    device_hint = tk.StringVar(root, "")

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
    status_label = label(header, size=12, color=MUTED, bold=True, variable=status)
    status_label.pack(side="right", padx=6)

    device = panel(shell)
    device.pack(fill="x", pady=(0, 10))
    left_device = tk.Frame(device, bg=PANEL)
    left_device.pack(side="left", fill="x", expand=True)
    heading(left_device, "PHYSICAL INPUT DEVICE")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("GameDrive.TCombobox", fieldbackground=INSET,
                    background=PANEL, foreground=TEXT, arrowcolor=ACCENT)
    style.map("GameDrive.TCombobox", fieldbackground=[("readonly", INSET)],
              foreground=[("readonly", TEXT)], selectbackground=[("readonly", INSET)],
              selectforeground=[("readonly", TEXT)])
    root.option_add("*TCombobox*Listbox.background", INSET)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    select_row = tk.Frame(left_device, bg=PANEL)
    select_row.pack(fill="x")
    selector = ttk.Combobox(select_row, textvariable=selected, state="readonly",
                            style="GameDrive.TCombobox", width=40)
    selector.pack(side="left", fill="x", expand=True, padx=(0, 8))
    refresh_button = tk.Button(select_row, text="Refresh", bg=LINE, fg=TEXT,
                               activebackground=PANEL, activeforeground=TEXT,
                               relief="flat", padx=8, pady=3, command=lambda: refresh())
    refresh_button.pack(side="right")
    label(left_device, size=9, color=MUTED, variable=device_hint,
          wraplength=500, justify="left").pack(anchor="w", pady=(5, 0))
    right_device = tk.Frame(device, bg=PANEL)
    right_device.pack(side="right", padx=(14, 0))
    heading(right_device, "VIRTUAL OUTPUT DEVICE")
    label(right_device, "RUET Linux Virtual Gamepad", 10, TEXT, True).pack(anchor="w")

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
        keys[action] = widget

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
    label(footer, "evdev  /  mapper  /  uinput", 10, MUTED).pack(side="left")

    def reset_visuals():
        held.clear()
        for code in values:
            values[code] = 0
            axes[code].set("0")
        for widget in keys.values():
            widget.configure(bg=INSET, fg=MUTED)
        draw_controller()

    def set_status(text, color=MUTED):
        status.set(text)
        status_label.configure(fg=color)

    def refresh():
        if controller is not None or stopping or closing:
            return
        previous = paths.get(selected.get())
        paths.clear()
        try:
            for path, name, kind in enumerate_devices():
                if kind == "keyboard-like":
                    paths[f"{name}  [{path}]"] = path
        except Exception as exc:
            paths.clear()
            device_hint.set(f"Device scan failed: {exc}")
        else:
            if paths:
                device_hint.set("Select an authorized keyboard, then press Start.")
            else:
                device_hint.set("No accessible keyboard. Check device permissions, then Refresh.")
        selector.configure(values=list(paths))
        selected.set(next((name for name, path in paths.items() if path == previous),
                          next(iter(paths), "")))
        start_button.configure(state="normal" if paths else "disabled")

    def handle_event(key, value):
        # Only the worker owns mapping and emission while it is running.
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
        except Exception as exc:
            if not stop_event.is_set():
                messages.put(("error", str(exc)))

    def start():
        nonlocal controller, mapper, allowed_keys, keyboard_path, thread, error_text, mapping
        if controller is not None or stopping or closing:
            return
        keyboard_path = paths.get(selected.get())
        if not keyboard_path:
            return
        error_text = None
        try:
            # Recheck the selected device; event numbers can change on reconnect.
            if not any(path == keyboard_path and kind == "keyboard-like"
                       for path, _, kind in enumerate_devices()):
                raise RuntimeError("Keyboard unavailable. Refresh devices and select again.")
            mapping = load_mapping(str(KEYMAP))
            mapper = ControllerMapper()
            mapper.mapping = mapping
            allowed_keys = set(mapping.values())
            controller = VirtualController()
        except Exception as exc:
            set_status("Start failed", RED)
            mapped.set(str(exc))
            return
        stop_event.clear()
        while True:
            try:
                messages.get_nowait()
            except queue.Empty:
                break
        reset_visuals()
        for action, fallback in actions:
            name = mapping.get(action, "")
            keys[action].configure(text=name.removeprefix("KEY_").replace("LEFTSHIFT", "SHIFT") or fallback)
        physical.set("Waiting for input...")
        mapped.set("Waiting for mapped output...")
        selector.configure(state="disabled")
        refresh_button.configure(state="disabled")
        mapping_button.configure(state="disabled")
        start_button.configure(state="disabled")
        stop_button.configure(state="normal")
        set_status("Active", GREEN)
        thread = threading.Thread(target=runner, daemon=True)
        try:
            thread.start()
        except Exception as exc:
            error_text = str(exc)
            stop()

    def stop():
        nonlocal stopping
        if stopping:
            return
        if controller is None:
            if closing:
                root.destroy()
            return
        stopping = True
        stop_event.set()
        set_status("Stopping...")
        stop_button.configure(state="disabled")
        wait_for_worker()

    def wait_for_worker():
        nonlocal controller, thread, stopping, error_text
        if thread is not None and thread.is_alive():
            root.after(50, wait_for_worker)
            return
        # The worker has finished; no emissions can race with close().
        try:
            if controller is not None:
                controller.close()
        except Exception as exc:
            error_text = f"Controller cleanup failed: {exc}"
        finally:
            controller = None
            thread = None
            stopping = False
        reset_visuals()
        physical.set("Input monitoring stopped.")
        if error_text:
            set_status("Error", RED)
            mapped.set(error_text)
        else:
            set_status("Inactive")
            mapped.set("Virtual controller removed.")
        if closing:
            root.destroy()
            return
        selector.configure(state="readonly")
        refresh_button.configure(state="normal")
        mapping_button.configure(state="normal")
        refresh()

    def close_window():
        nonlocal closing
        closing = True
        if controller is None and not stopping:
            root.destroy()
        else:
            stop()

    def edit_keymap():
        nonlocal mapping
        if controller is not None or stopping or closing:
            return
        try:
            current = load_mapping(str(KEYMAP))
        except Exception as exc:
            messagebox.showerror("Key mapping", str(exc), parent=root)
            return
        dialog = tk.Toplevel(root)
        dialog.title("GameDrive | Custom key mapping")
        dialog.configure(bg=BG, padx=20, pady=16)
        dialog.transient(root)
        dialog.grab_set()
        label(dialog, "Custom key mapping", 18, ACCENT, True).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 8))
        label(dialog, "Type key names, e.g. I, UP, SPACE, LEFTSHIFT.", 10, MUTED).grid(
            row=1, column=0, columnspan=2, sticky="w", pady=(0, 10))
        defaults = {"move_up": "KEY_W", "move_down": "KEY_S",
                    "move_left": "KEY_A", "move_right": "KEY_D",
                    "jump": "KEY_SPACE", "sprint": "KEY_LEFTSHIFT"}
        fields = {}
        for row, action in enumerate(defaults, 2):
            label(dialog, action.replace("_", " ").title()).grid(
                row=row, column=0, sticky="w", padx=(0, 16), pady=4)
            fields[action] = tk.StringVar(dialog, current[action])
            tk.Entry(dialog, textvariable=fields[action], bg=INSET, fg=TEXT,
                     insertbackground=TEXT, relief="flat", width=24).grid(
                row=row, column=1, sticky="ew", pady=4, ipady=4)

        def restore_defaults():
            for action, code in defaults.items():
                fields[action].set(code)

        def save():
            nonlocal mapping
            candidate = {}
            for action, field in fields.items():
                code = field.get().strip().upper()
                candidate[action] = code if code.startswith("KEY_") else "KEY_" + code
            temporary = None
            try:
                with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8",
                        dir=KEYMAP.parent, prefix=".keymap-", suffix=".json",
                        delete=False) as file:
                    temporary = Path(file.name)
                    json.dump(candidate, file, indent=4)
                    file.write("\n")
                validated = load_mapping(str(temporary))
                os.replace(temporary, KEYMAP)
            except Exception as exc:
                messagebox.showerror("Invalid or unsaved mapping", str(exc), parent=dialog)
                return
            finally:
                if temporary is not None:
                    temporary.unlink(missing_ok=True)
            mapping = validated
            for action, fallback in actions:
                keys[action].configure(text=mapping[action].removeprefix("KEY_").replace("LEFTSHIFT", "SHIFT"))
            mapped.set("Key mapping saved. Press Start to apply.")
            dialog.destroy()

        controls = tk.Frame(dialog, bg=BG)
        controls.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(14, 0))
        tk.Button(controls, text="Defaults", command=restore_defaults).pack(side="left")
        tk.Button(controls, text="Cancel", command=dialog.destroy).pack(side="right")
        tk.Button(controls, text="Save", command=save, bg=ACCENT, fg=BG).pack(side="right", padx=8)
        dialog.grid_columnconfigure(1, weight=1)

    mapping_button = tk.Button(footer, text="Key Mapping", command=edit_keymap,
                               bg=LINE, fg=TEXT, activebackground=PANEL,
                               activeforeground=TEXT, disabledforeground=MUTED,
                               font=(FONT, 10, "bold"), relief="flat", padx=10, pady=9)
    mapping_button.pack(side="right", padx=(8, 0))

    stop_button = tk.Button(footer, text="Stop Controller", command=stop,
                            bg="#492B32", fg=RED, activebackground="#603740",
                            activeforeground=TEXT, disabledforeground=MUTED,
                            font=(FONT, 11, "bold"), relief="flat", bd=0,
                            padx=18, pady=9, cursor="hand2", state="disabled")
    stop_button.pack(side="right")
    start_button = tk.Button(footer, text="Start Controller", command=start,
                             bg="#254438", fg=GREEN, activebackground="#36594B",
                             activeforeground=TEXT, disabledforeground=MUTED,
                             font=(FONT, 11, "bold"), relief="flat", bd=0,
                             padx=18, pady=9, cursor="hand2", state="disabled")
    start_button.pack(side="right", padx=(0, 8))

    def poll():
        nonlocal error_text
        if closing:
            return
        if controller is not None and not stopping:
            for _ in range(100):
                try:
                    message = messages.get_nowait()
                except queue.Empty:
                    break
                if message[0] == "error":
                    error_text = message[1]
                    stop()
                    break
                _, key, value, transitions = message
                physical.set(f"{key} - {'Pressed' if value == 1 else 'Released'}")
                if value == 1:
                    held.add(key)
                elif value == 0:
                    held.discard(key)
                for action, widget in keys.items():
                    active = mapping.get(action) in held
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

    root.protocol("WM_DELETE_WINDOW", close_window)
    refresh()
    root.after(40, poll)
    try:
        root.mainloop()
    finally:
        stop_event.set()
        if thread is not None and thread.is_alive():
            thread.join()
        if controller is not None:
            controller.close()


if __name__ == "__main__":
    main()

import queue
import threading
import tkinter as tk
from tkinter import ttk

from game_input import worker


def run_dashboard(keyboard_path, allowed_keys, mapper, controller):
    messages = queue.Queue()
    stop_event = threading.Event()

    root = tk.Tk()
    root.title("Linux Game Input Driver Manager")
    root.geometry("620x360")

    keyboard_var = tk.StringVar(value=keyboard_path)
    status_var = tk.StringVar(value="Running")
    physical_var = tk.StringVar(value="Waiting for input...")
    mapped_var = tk.StringVar(value="Waiting for mapped output...")
    controller_var = tk.StringVar(
        value="RUET Linux Virtual Gamepad - Active"
    )

    frame = ttk.Frame(root, padding=20)
    frame.pack(fill="both", expand=True)

    title = ttk.Label(
        frame,
        text="Linux Game Input Driver Manager",
        font=("Arial", 18, "bold")
    )
    title.pack(pady=(0, 20))

    ttk.Label(
        frame,
        text="Keyboard Device:",
        font=("Arial", 11, "bold")
    ).pack(anchor="w")

    ttk.Label(
        frame,
        textvariable=keyboard_var
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(
        frame,
        text="Input Status:",
        font=("Arial", 11, "bold")
    ).pack(anchor="w")

    ttk.Label(
        frame,
        textvariable=status_var
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(
        frame,
        text="Last Physical Event:",
        font=("Arial", 11, "bold")
    ).pack(anchor="w")

    ttk.Label(
        frame,
        textvariable=physical_var
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(
        frame,
        text="Mapped Virtual Output:",
        font=("Arial", 11, "bold")
    ).pack(anchor="w")

    ttk.Label(
        frame,
        textvariable=mapped_var
    ).pack(anchor="w", pady=(0, 10))

    ttk.Label(
        frame,
        text="Virtual Controller:",
        font=("Arial", 11, "bold")
    ).pack(anchor="w")

    ttk.Label(
        frame,
        textvariable=controller_var
    ).pack(anchor="w", pady=(0, 20))

    def handle_event(key, value):
        state_text = "Pressed" if value == 1 else "Released"

        transitions = mapper.process(key, value)

        if transitions:
            controller.emit(transitions)

        messages.put(
            {
                "key": key,
                "state": state_text,
                "transitions": transitions,
            }
        )

    def runner():
        try:
            worker.listen(
                keyboard_path,
                allowed_keys,
                handle_event,
                should_stop=stop_event.is_set
            )

        except Exception as error:
            messages.put(
                {
                    "error": str(error)
                }
            )

    thread = threading.Thread(
        target=runner,
        daemon=True
    )

    def poll():
        try:
            while True:
                message = messages.get_nowait()

                if "error" in message:
                    status_var.set("Error")
                    mapped_var.set(message["error"])
                    continue

                physical_var.set(
                    f'{message["key"]} - {message["state"]}'
                )

                transitions = message["transitions"]

                if transitions:
                    output = ", ".join(
                        f"{code} = {value}"
                        for code, value in transitions
                    )

                    mapped_var.set(output)
                else:
                    mapped_var.set("No output change")

        except queue.Empty:
            pass

        if not stop_event.is_set():
            root.after(80, poll)

    def stop():
        if stop_event.is_set():
            return

        stop_event.set()
        status_var.set("Stopping...")
        controller_var.set(
            "RUET Linux Virtual Gamepad - Closing"
        )

        root.after(300, root.destroy)

    stop_button = ttk.Button(
        frame,
        text="Stop",
        command=stop
    )
    stop_button.pack()

    root.protocol("WM_DELETE_WINDOW", stop)

    thread.start()

    root.after(80, poll)

    try:
        root.mainloop()

    finally:
        stop_event.set()
        thread.join(timeout=1.0)

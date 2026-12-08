import tkinter as tk
from tkinter import messagebox
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODES = {
    "Standard Controller":
        ".venv/bin/python -m game_input.manager",

    "Fault Simulator":
        ".venv/bin/python -m game_input.fault_simulator",

    "Adaptive Fault Correction":
        'read -rp "Source event path: " dev; '
        '.venv/bin/python -m game_input.corrected_controller '
        '--device "$dev" '
        '--profile ~/.config/gamedrive/fault_simulator.json',

    "Multi-Device Recovery":
        ".venv/bin/python -m game_input.multi_manager "
        "--slots players.json",

    "Live Diagnostic Dashboard":
        'read -rp "Source event path: " src; '
        'read -rp "Output event path: " out; '
        '.venv/bin/python -m game_input.fault_dashboard '
        '--source "$src" --output "$out"',

    "Gameplay Keyboard Bridge":
        'read -rp "Keyboard event path: " kb; '
        'read -rp "Simulator event path: " src; '
        '.venv/bin/python -m game_input.keyboard_fault_bridge '
        '--keyboard "$kb" --source "$src"',

    "Synthetic Keyboards":
        ".venv/bin/python scripts/sim_multi_keyboard.py",

    "Multi-Device Demonstration":
        ".venv/bin/python demo_multi.py",

    "Run All Tests":
        ".venv/bin/python -m unittest discover -s tests -v"
}


def launch(command):
    try:
        subprocess.Popen(
            [
                "gnome-terminal", "--",
                "bash", "-c",
                command + '; status=$?; echo "Exit status: $status"; '
                'read -rp "Press Enter to close..."'
            ],
            cwd=ROOT
        )
    except OSError as error:
        messagebox.showerror("Error", str(error))


root = tk.Tk()
root.title("GameDrive 2.0")
root.geometry("600x680")
root.configure(bg="#111827")

tk.Label(
    root, text="GAMEDRIVE 2.0",
    font=("Arial", 26, "bold"),
    bg="#111827", fg="white"
).pack(pady=(20, 5))

tk.Label(
    root, text="Linux Virtual Input Management System",
    bg="#111827", fg="#94A3B8"
).pack(pady=(0, 15))

for name, command in MODES.items():
    tk.Button(
        root, text=name,
        font=("Arial", 12, "bold"),
        bg="#1E293B", fg="white",
        activebackground="#334155",
        activeforeground="white",
        relief="flat", cursor="hand2",
        command=lambda c=command: launch(c)
    ).pack(fill="x", padx=40, pady=4, ipady=6)

tk.Button(
    root, text="Exit",
    bg="#991B1B", fg="white",
    command=root.destroy
).pack(fill="x", padx=40, pady=12)

root.mainloop()

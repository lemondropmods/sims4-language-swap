"""Simple window for Sims 4 Language Swap (no terminal needed)."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import sims4_language_swap as core


def run_gui():
    root = tk.Tk()
    root.title("Sims 4 Language Swap")
    root.geometry("460x330")
    root.resizable(False, False)

    state = {"langs": {}}
    pad = {"padx": 16, "pady": 6}

    status = tk.StringVar(value="Looking for The Sims 4...")
    show_var = tk.StringVar()
    locked_var = tk.StringVar()

    tk.Label(root, text="Sims 4 Language Swap",
             font=("Helvetica", 16, "bold")).pack(pady=(14, 2))
    tk.Label(root, text="Show your game's text in another language.",
             fg="#555").pack()

    tk.Label(root, text="I want to SEE text in:").pack(anchor="w", **pad)
    show_box = ttk.Combobox(root, textvariable=show_var, state="readonly")
    show_box.pack(fill="x", padx=16)

    tk.Label(root, text="My game is LOCKED to:").pack(anchor="w", **pad)
    locked_box = ttk.Combobox(root, textvariable=locked_var, state="readonly")
    locked_box.pack(fill="x", padx=16)

    def load(roots):
        langs = core.find_string_packages(roots)
        state["langs"] = langs
        names = sorted(langs)
        show_box["values"] = names
        locked_box["values"] = names
        if "ENG_US" in names:
            show_var.set("ENG_US")
        if names and not locked_var.get():
            locked_var.set(names[0])
        status.set("Found %d languages." % len(names) if names
                   else "No language files found.")

    def pick_folder():
        folder = filedialog.askdirectory(title="Choose your The Sims 4 folder")
        if folder:
            load([folder])

    def make():
        if not state["langs"]:
            messagebox.showerror("Not found", "Choose your Sims 4 folder first.")
            return
        try:
            out, count = core.build_mod(state["langs"], show_var.get(),
                                        locked_var.get())
        except core.SwapError as e:
            messagebox.showerror("Problem", str(e))
            return
        except Exception as e:  # unexpected
            messagebox.showerror("Something went wrong", str(e))
            return
        status.set("Done!")
        messagebox.showinfo(
            "Done!",
            "Mod created:\n%s\n\nNext: open The Sims 4, go to Game Options > "
            "Other, turn on Custom Content and Mods, then restart the game.\n\n"
            "To undo, delete that file." % out)

    ttk.Button(root, text="Create mod", command=make).pack(pady=(14, 4))
    ttk.Button(root, text="Choose game folder...", command=pick_folder).pack()
    tk.Label(root, textvariable=status, fg="#555").pack(pady=8)

    roots = core.candidate_game_dirs()
    if roots:
        load(roots)
    else:
        status.set("Game not found. Click 'Choose game folder...'.")
    root.mainloop()

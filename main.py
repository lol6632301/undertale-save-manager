import os
import json
import shutil
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import pygame
import re

#all comments are ai unless stated otherwise - lol663

# ---------------- HELPERS ----------------

def natural_key(s):
    return [int(text) if text.isdigit() else text.lower()
            for text in re.split(r'(\d+)', s)]

def nsorted(items):
    try:
        return sorted(items, key=natural_key)
    except Exception:
        return sorted(items)

# ---------------- PATHS ----------------

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SAVES_DIR = os.path.join(APP_DIR, "saves")
CONFIG_PATH = os.path.join(APP_DIR, "config.json")
MUSIC_PATH = os.path.join(APP_DIR, "assets", "music", "menu.ogg")
GAME_SAVE_DIR = os.path.expandvars(r"%LOCALAPPDATA%\UNDERTALE")

VALID_SAVE_FILES = {
    "file0", "file8", "file9",
    "undertale.ini", "config.ini",
    "system_information_963",
    "system_information_962"
}

# ---------------- CONFIG ----------------

class Config:
    DEFAULT = {"music": True, "custom_names": {}, "game_path": None}

    def __init__(self, path):
        self.path = path
        self.data = self.load()

    def load(self):
        if not os.path.exists(self.path):
            return self.DEFAULT.copy()
        try:
            with open(self.path, "r", encoding="utf8") as f:
                data = json.load(f)
        except Exception:
            return self.DEFAULT.copy()
        fixed = self.DEFAULT.copy()
        fixed.update(data)
        return fixed

    def save(self):
        try:
            with open(self.path, "w", encoding="utf8") as f:
                json.dump(self.data, f, indent=4)
        except Exception:
            pass

    def get(self, key):
        return self.data.get(key)

    def set(self, key, value):
        self.data[key] = value
        self.save()

# ---------------- SAVE MANAGER ----------------

class SaveManager:

    def ensure_game_folder(self):
        try:
            os.makedirs(GAME_SAVE_DIR, exist_ok=True)
        except Exception as e:
            raise RuntimeError(f"Cannot create save folder:\n{e}")

    def scan_save(self, folder):
        if not os.path.isdir(folder):
            return {}
        result = {}
        for f in os.listdir(folder):
            name = f.lower()
            if name in VALID_SAVE_FILES:
                result[name] = os.path.join(folder, f)
        return result

    def install_save(self, folder):
        self.ensure_game_folder()
        files = self.scan_save(folder)
        if not files:
            raise RuntimeError("No valid save files found.")
        for name, src in files.items():
            try:
                shutil.copy2(src, os.path.join(GAME_SAVE_DIR, name))
            except Exception as e:
                raise RuntimeError(f"Failed to copy '{name}':\n{e}")

    def read_file0_preview(self, path):
        try:
            with open(path, "r", encoding="utf8", errors="ignore") as f:
                lines = f.read().splitlines()
        except Exception:
            return "Preview unavailable"

        name = lines[0] if len(lines) > 0 else "UNKNOWN"
        lv = lines[1] if len(lines) > 1 else "?"
        room = lines[547] if len(lines) > 547 else "?"
        time_seconds = lines[548] if len(lines) > 548 else "0"
        try:
            time_seconds = int(time_seconds)
            hours = time_seconds // 3600
            minutes = (time_seconds % 3600) // 60
            time_str = f"{hours}:{minutes:02d}"
        except Exception:
            time_str = "?" #there are at least some files that throw this, but i can't be bothered to check why - lol663
        return f"NAME: {name}\nLV: {lv}\nTIME: {time_str}\nROOM: {room}"

    def update_file0_name(self, file0_path, new_name):
        try:
            with open(file0_path, "r", encoding="utf8", errors="ignore") as f:
                lines = f.read().splitlines()
            if not lines:
                lines = ["UNKNOWN"]
            lines[0] = new_name
            with open(file0_path, "w", encoding="utf8") as f:
                f.write("\n".join(lines) + "\n")
            return True
        except Exception as e:
            raise RuntimeError(f"Cannot update file0:\n{e}")

# ---------------- MUSIC ----------------

class MusicPlayer:
    def __init__(self, config):
        self.cfg = config
        self.initialized = False
        try:
            pygame.mixer.init()
            self.initialized = True
        except Exception:
            self.initialized = False

    def start(self):
        if not self.initialized or not os.path.exists(MUSIC_PATH):
            return
        try:
            pygame.mixer.music.load(MUSIC_PATH)
            pygame.mixer.music.play(-1)
        except Exception:
            pass

    def stop(self):
        if not self.initialized:
            return
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def toggle(self):
        value = not self.cfg.get("music")
        self.cfg.set("music", value)
        if value:
            self.start()
        else:
            self.stop()
        return value

# ---------------- APP ----------------

class App:
    def __init__(self):
        self.cfg = Config(CONFIG_PATH)
        self.saves = SaveManager()
        self.music = MusicPlayer(self.cfg)

        self.root = tk.Tk()
        self.root.title("Undertale Save Manager")
        self.root.geometry("1000x600")
        self.root.configure(bg="black")

        self.build_ui()

        if self.cfg.get("music"):
            self.music.start()

        self.build_tree()

    # ---------------- UI ----------------

    def build_ui(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Treeview",
            background="#0a0a0a",
            foreground="white",
            fieldbackground="#0a0a0a",
            rowheight=26
        )
        style.map("Treeview", background=[("selected", "#333333")])

        header = tk.Frame(self.root, bg="black", height=40)
        header.pack(fill="x")

        title = tk.Label(header, text="UNDERTALE SAVE MANAGER", fg="white",
                         bg="black", font=("Determination Mono", 20))
        title.pack(side="left", padx=15, pady=8)

        self.music_btn = tk.Button(header, text="🔊" if self.cfg.get("music") else "🔇",
                                   command=self.toggle_music, bg="black", fg="white", relief="flat")
        self.music_btn.pack(side="right", padx=10)

        # main area
        main = tk.Frame(self.root, bg="black")
        main.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(main)
        self.tree.pack(side="left", fill="both", expand=True, padx=10, pady=10)
        self.tree.bind("<<TreeviewSelect>>", self.on_tree_select)

        info_panel = tk.Frame(main, bg="black", width=260)
        info_panel.pack(side="right", fill="y")

        self.info_text = tk.StringVar(value="Select a save")
        info_label = tk.Label(info_panel, textvariable=self.info_text, bg="black",
                              fg="white", justify="left", font=("Determination Mono", 12))
        info_label.pack(anchor="n", pady=30, padx=10)

        # поле редагування і кнопка (спочатку приховані)
        self.name_var = tk.StringVar()
        self.name_entry = tk.Entry(info_panel, textvariable=self.name_var, bg="#111111",
                                   fg="white", font=("Determination Mono", 12), insertbackground="white")
        self.save_name_btn = tk.Button(info_panel, text="Save Name",
                                       command=self.save_new_name, bg="#222222", fg="white",
                                       relief="flat", font=("Determination Mono", 10))
        self.name_entry.pack_forget()
        self.save_name_btn.pack_forget()

        # buttons
        buttons = tk.Frame(self.root, bg="black")
        buttons.pack(fill="x")

        btn_style = dict(bg="#111111", fg="white", relief="flat",
                         padx=12, pady=6, font=("Determination Mono", 11))

        tk.Button(buttons, text="LOAD SAVE", command=self.load_selected_save, **btn_style).pack(
            side="left", padx=10, pady=10)
        tk.Button(buttons, text="ADD SAVE", command=self.add_save, **btn_style).pack(side="left", padx=10)
        tk.Button(buttons, text="REFRESH", command=self.build_tree, **btn_style).pack(side="left", padx=10)
        tk.Button(buttons, text="LAUNCH GAME", command=self.launch_game, **btn_style).pack(side="right", padx=10)

    # ---------------- TREE ----------------

    def build_tree(self):
        self.tree.delete(*self.tree.get_children())
        os.makedirs(SAVES_DIR, exist_ok=True)

        for category in nsorted(os.listdir(SAVES_DIR)):
            cat_path = os.path.join(SAVES_DIR, category)
            if not os.path.isdir(cat_path):
                continue
            cat_id = self.tree.insert("", "end", text=category, values=(cat_path,))
            for sub in nsorted(os.listdir(cat_path)):
                sub_path = os.path.join(cat_path, sub)
                if not os.path.isdir(sub_path):
                    continue
                sub_id = self.tree.insert(cat_id, "end", text=sub, values=(sub_path,))
                for save in nsorted(os.listdir(sub_path)):
                    save_path = os.path.join(sub_path, save)
                    if os.path.isdir(save_path):
                        self.tree.insert(sub_id, "end", text=save, values=(save_path,))

    # ---------------- EVENTS ----------------

    def on_tree_select(self, event):
        item = self.tree.focus()
        if not item:
            return
        values = self.tree.item(item).get("values")
        if not values:
            return
        path = values[0]
        file0 = os.path.join(path, "file0")
        if os.path.exists(file0):
            preview = self.saves.read_file0_preview(file0)
            self.info_text.set(preview)
            # set editable name field
            name_line = preview.split("\n")[0]
            self.name_var.set(name_line.replace("NAME: ", ""))
            # показуємо поле та кнопку
            self.name_entry.pack(anchor="n", padx=10, pady=(10,5))
            self.save_name_btn.pack(anchor="n", padx=10, pady=(0,20))
        else:
            self.info_text.set("No file0 preview available")
            self.name_var.set("")
            # ховаємо поле та кнопку
            self.name_entry.pack_forget()
            self.save_name_btn.pack_forget()

    # ---------------- ACTIONS ----------------

    def toggle_music(self):
        state = self.music.toggle()
        self.music_btn.config(text="🔊" if state else "🔇")

    def load_selected_save(self):
        item = self.tree.focus()
        if not item:
            return
        path = self.tree.item(item)["values"][0]
        try:
            self.saves.install_save(path)
            self.info_text.set("Save installed successfully")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def add_save(self):
        item = self.tree.focus()
        if not item:
            messagebox.showinfo("Info", "Select a target folder first.")
            return
        target = self.tree.item(item)["values"][0]
        folder = filedialog.askdirectory(title="Select save folder")
        if not folder:
            return
        name = os.path.basename(folder.rstrip("/\\"))
        dest = os.path.join(target, name)
        if os.path.exists(dest):
            messagebox.showerror("Error", "Save already exists.")
            return
        try:
            shutil.copytree(folder, dest)
            self.build_tree()
        except Exception as e:
            messagebox.showerror("Error", f"Cannot copy save:\n{e}")

    def save_new_name(self):
        item = self.tree.focus()
        if not item:
            messagebox.showinfo("Info", "Select a save first.")
            return
        path = self.tree.item(item)["values"][0]
        file0 = os.path.join(path, "file0")
        if not os.path.exists(file0):
            messagebox.showerror("Error", "file0 not found!")
            return
        new_name = self.name_var.get().strip()
        if not new_name:
            messagebox.showerror("Error", "Name cannot be empty!")
            return
        try:
            self.saves.update_file0_name(file0, new_name)
            preview = self.saves.read_file0_preview(file0)
            self.info_text.set(preview)
            messagebox.showinfo("Success", "Name updated successfully.")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    # ---------------- GAME LAUNCH ----------------

    def launch_game(self):
        path = self.cfg.get("game_path")
        if not path or not os.path.exists(path):
            messagebox.showinfo("Select Game", "Select Undertale executable")
            path = filedialog.askopenfilename(
                title="Select Undertale.exe",
                filetypes=[("Executable", "*.exe")]
            )
            if not path:
                return
            self.cfg.set("game_path", path)
        try:
            subprocess.Popen(path, cwd=os.path.dirname(path))
        except Exception as e:
            messagebox.showerror("Launch error", str(e))

    # ---------------- RUN ----------------

    def run(self):
        self.root.mainloop()

# ---------------- START ----------------

if __name__ == "__main__":
    App().run()
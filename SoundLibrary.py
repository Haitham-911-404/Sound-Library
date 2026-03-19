import os
import customtkinter as ctk
import pygame
import struct
import win32clipboard
import tkinter as tk
from tkinter import filedialog, messagebox
import re
import json
import webbrowser  # مكتبة لفتح الروابط

# إعداد المظهر
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

LANGUAGES = {
    "ar": {
        "title": "Sound Library Beta v1.2",
        "add_group": "إضافة مجموعة +",
        "search": "...ابحث هنا 🔍",
        "groups_title": "المجموعات الصوتية",
        "rename_group": "إعادة تسمية ✏️",
        "remove_group": "إزالة 🗑️",
        "rename_file": "إعادة تسمية الملف ✏️",
        "copy_file": "نسخ الملف 📋",
        "delete_file": "حذف نهائياً 🗑️",
        "confirm_delete": "هل أنت متأكد؟",
        "lang_btn": "English 🌐",
        "mode_dark": "وضع الليل 🌙",
        "mode_light": "وضع النهار ☀️",
        "support": "ادعم البرنامج ☕"
    },
    "en": {
        "title": "Sound Library Beta v1.2",
        "add_group": "Add Group +",
        "search": "Search here... 🔍",
        "groups_title": "Sound Groups",
        "rename_group": "Rename Group ✏️",
        "remove_group": "Remove 🗑️",
        "rename_file": "Rename File ✏️",
        "copy_file": "Copy File 📋",
        "delete_file": "Delete 🗑️",
        "confirm_delete": "Are you sure?",
        "lang_btn": "العربية 🌐",
        "mode_dark": "Dark Mode 🌙",
        "mode_light": "Light Mode ☀️",
        "support": "Support Me ☕"
    }
}

class ProSoundLibrary(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.app_name = "ProSoundLibrary"
        self.appdata_dir = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), self.app_name)
        if not os.path.exists(self.appdata_dir): os.makedirs(self.appdata_dir)
        self.settings_file = os.path.join(self.appdata_dir, "settings.json")

        self.folders_list = [] 
        self.current_lang = "ar" 
        self.appearance_mode = "Dark"
        self.current_folder = ""
        self.buttons_data = [] 
        self.current_playing_btn = None
        self.selected_group_btn = None
        self.active_menu = None 

        self.load_settings()
        ctk.set_appearance_mode(self.appearance_mode)
        
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('mycompany.soundlibrary.v1.1')
            icon_path = os.path.join(os.path.dirname(__file__), "logo.ico")
            if os.path.exists(icon_path): self.iconbitmap(icon_path)
        except: pass

        self.after(0, lambda: self.state('zoomed'))
        self.title(LANGUAGES[self.current_lang]["title"])
        
        self.font_bold_main = ("Segoe UI", 12, "bold")
        self.font_bold_small = ("Segoe UI", 11, "bold")

        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
            pygame.mixer.init()
        except: pass

        self.setup_main_ui()
        self.bind("<Button-1>", self.close_active_menu)

    def setup_main_ui(self):
        self.header = ctk.CTkFrame(self, corner_radius=0, height=90, fg_color=("#ffffff", "#121212"))
        self.header.pack(fill=tk.X)

        # زر إضافة مجموعة
        self.btn_add = ctk.CTkButton(self.header, text=LANGUAGES[self.current_lang]["add_group"], 
                                     command=self.add_new_folder, width=170, height=48, 
                                     corner_radius=10, font=self.font_bold_main, cursor="hand2")
        self.btn_add.pack(side=tk.LEFT, padx=25, pady=20)

        # زر اللغة
        self.btn_lang = ctk.CTkButton(self.header, text=LANGUAGES[self.current_lang]["lang_btn"], 
                                      command=self.toggle_language, width=120, height=38, 
                                      fg_color=("#f0f0f0", "#1e1e1e"), text_color=("#000", "#fff"),
                                      font=self.font_bold_small, cursor="hand2")
        self.btn_lang.pack(side=tk.RIGHT, padx=25)

        # زر وضع المظهر
        mode_key = "mode_light" if self.appearance_mode == "Dark" else "mode_dark"
        self.btn_appearance = ctk.CTkButton(self.header, text=LANGUAGES[self.current_lang][mode_key], 
                                            command=self.toggle_appearance, width=120, height=38, 
                                            fg_color=("#f0f0f0", "#1e1e1e"), text_color=("#000", "#fff"),
                                            font=self.font_bold_small, cursor="hand2")
        self.btn_appearance.pack(side=tk.RIGHT, padx=5)

        # زر دعم المطور (شراء قهوة)
        self.btn_support = ctk.CTkButton(self.header, text=LANGUAGES[self.current_lang]["support"], 
                                         command=self.open_support_link, width=130, height=38, 
                                         fg_color="#FFDD00", text_color="#000",
                                         hover_color="#FFC000",
                                         font=self.font_bold_small, cursor="hand2")
        self.btn_support.pack(side=tk.RIGHT, padx=5)

        # حقل البحث
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self.filter_sounds)
        self.search_entry = ctk.CTkEntry(self.header, textvariable=self.search_var, 
                                        placeholder_text=LANGUAGES[self.current_lang]["search"], 
                                        height=48, corner_radius=12, font=self.font_bold_small)
        self.search_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)

        self.main_body = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        self.main_body.pack(fill=tk.BOTH, expand=True)

        self.sidebar = ctk.CTkFrame(self.main_body, width=280, corner_radius=0, fg_color=("#f9f9f9", "#0d0d0d"))
        self.sidebar.pack(side=tk.LEFT, fill=tk.Y)
        
        self.groups_label = ctk.CTkLabel(self.sidebar, text=LANGUAGES[self.current_lang]["groups_title"], 
                                         text_color=("#333", "#888"), font=self.font_bold_main)
        self.groups_label.pack(pady=20)
        
        self.groups_scroll_frame = ctk.CTkScrollableFrame(self.sidebar, fg_color="transparent")
        self.groups_scroll_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.content_area = ctk.CTkScrollableFrame(self.main_body, corner_radius=15, fg_color=("#f2f2f2", "#070707"))
        self.content_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        self.refresh_sidebar_ui()

    def open_support_link(self):
        # استبدل هذا الرابط برابط حسابك الحقيقي
        support_url = "https://www.ko-fi.com/haitham911 "
        webbrowser.open(support_url)

    def remove_group(self, group_data):
        if self.current_folder == group_data['path']:
            for widget in self.content_area.winfo_children():
                widget.destroy()
            self.buttons_data = []
            self.current_folder = ""
            self.selected_group_btn = None
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except: pass
        self.folders_list.remove(group_data)
        group_data['btn'].destroy()
        self.save_settings()

    def show_pro_menu(self, event, type, data):
        self.close_active_menu()
        menu_x, menu_y = event.x_root, event.y_root
        self.active_menu = tk.Toplevel(self)
        self.active_menu.overrideredirect(True)
        self.active_menu.geometry(f"+{menu_x}+{menu_y}")
        inner_frame = ctk.CTkFrame(self.active_menu, corner_radius=8, fg_color=("#ffffff", "#1e1e1e"), border_width=1, border_color=("#ccc", "#333"))
        inner_frame.pack(padx=1, pady=1)

        def create_item(text, command, color=None):
            btn = ctk.CTkButton(inner_frame, text=text, anchor="w", fg_color="transparent", text_color=color if color else ("#222", "#eee"),
                                 hover_color=("#e5e5e5", "#2b2b2b"), height=35, corner_radius=5, font=self.font_bold_small,
                                 command=lambda: [command(), self.close_active_menu()])
            btn.pack(fill=tk.X, padx=5, pady=2)

        if type == "group":
            create_item(LANGUAGES[self.current_lang]["rename_group"], lambda: self.rename_group(data))
            create_item(LANGUAGES[self.current_lang]["remove_group"], lambda: self.remove_group(data), "#ff4d4d")
        else:
            create_item(LANGUAGES[self.current_lang]["rename_file"], lambda: self.rename_file(data))
            create_item(LANGUAGES[self.current_lang]["copy_file"], lambda: self.copy_to_clip(data['file']))
            create_item(LANGUAGES[self.current_lang]["delete_file"], lambda: self.delete_file(data), "#ff4d4d")

    def load_sounds_from_folder(self, folder_path):
        self.current_folder = folder_path
        SUPPORTED = ('.mp3', '.wav', '.ogg')
        try: files = sorted([f for f in os.listdir(folder_path) if f.lower().endswith(SUPPORTED)])
        except: return
        for widget in self.content_area.winfo_children(): widget.destroy()
        self.buttons_data = []
        for file in files:
            name = os.path.splitext(file)[0]
            btn = ctk.CTkButton(self.content_area, text=name, width=220, height=110, corner_radius=18,
                                font=self.font_bold_small, cursor="hand2", fg_color=("#e5e5e5", "#161616"), 
                                text_color=("#222", "#eee"), hover_color=("#d0d0d0", "#252525"), border_width=1, border_color=("#ccc", "#222"))
            data_ref = {'file': file, 'name': name.lower(), 'btn': btn, 'visible': True}
            btn.configure(command=lambda d=data_ref: self.play_sound(d))
            btn.bind("<Button-3>", lambda e, d=data_ref: self.show_pro_menu(e, "sound", d))
            self.buttons_data.append(data_ref)
        self.reorganize_grid()

    def play_sound(self, data_ref):
        if self.current_playing_btn and self.current_playing_btn.winfo_exists():
            self.current_playing_btn.configure(fg_color=("#e5e5e5", "#161616"), text_color=("#222", "#eee"), border_color=("#ccc", "#222"))
        try:
            pygame.mixer.music.stop(); pygame.mixer.music.unload()
            pygame.mixer.music.load(os.path.join(self.current_folder, data_ref['file']))
            pygame.mixer.music.play()
            data_ref['btn'].configure(fg_color="#00dcff", text_color="#000000", border_color="#00dcff")
            self.current_playing_btn = data_ref['btn']
        except: pass

    def reorganize_grid(self):
        if not self.buttons_data: return
        self.update_idletasks()
        width = self.content_area.winfo_width()
        cols = max(1, (width - 40) // 250)
        for i in range(cols): self.content_area.grid_columnconfigure(i, weight=1, uniform="tiles")
        idx = 0
        for item in self.buttons_data:
            if item['btn'].winfo_exists() and item['visible']:
                item['btn'].grid(row=idx//cols, column=idx%cols, padx=12, pady=12, sticky="nsew")
                idx += 1
            elif item['btn'].winfo_exists(): item['btn'].grid_forget()

    def save_settings(self):
        data = {"paths": [f['path'] for f in self.folders_list], "lang": self.current_lang, "mode": self.appearance_mode}
        with open(self.settings_file, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)

    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.current_lang = data.get("lang", "ar"); self.appearance_mode = data.get("mode", "Dark")
                    self.saved_paths = data.get("paths", [])
            except: self.saved_paths = []
        else: self.saved_paths = []

    def refresh_sidebar_ui(self):
        for widget in self.groups_scroll_frame.winfo_children(): widget.destroy()
        paths = self.saved_paths if hasattr(self, 'saved_paths') else [f['path'] for f in self.folders_list]
        self.folders_list = []
        for p in paths:
            if os.path.exists(p): self.create_group_ui(p)

    def create_group_ui(self, folder_path):
        btn = ctk.CTkButton(self.groups_scroll_frame, text=f"{os.path.basename(folder_path)}  📁", anchor="w", height=45, corner_radius=12,
                            fg_color="transparent", text_color=("#1a1a1a", "#dce4ee"), hover_color=("#e0e0e0", "#2b2b2b"), font=self.font_bold_small, cursor="hand2")
        btn.pack(fill=tk.X, pady=4, padx=5)
        group_data = {'path': folder_path, 'btn': btn}
        btn.configure(command=lambda d=group_data: self.select_group(group_data))
        btn.bind("<Button-3>", lambda e, d=group_data: self.show_pro_menu(e, "group", d))
        self.folders_list.append(group_data)

    def select_group(self, group_data):
        if self.selected_group_btn: self.selected_group_btn.configure(fg_color="transparent")
        group_data['btn'].configure(fg_color=("#cfcfcf", "#1e1e1e"))
        self.selected_group_btn = group_data['btn']
        self.load_sounds_from_folder(group_data['path'])

    def add_new_folder(self):
        p = filedialog.askdirectory()
        if p:
            p = os.path.abspath(p)
            if not any(f['path'] == p for f in self.folders_list): self.create_group_ui(p); self.save_settings()

    def rename_group(self, group_data):
        dialog = ctk.CTkInputDialog(text=LANGUAGES[self.current_lang]["rename_group"], title="Rename")
        new_name = dialog.get_input()
        if new_name:
            new_path = os.path.join(os.path.dirname(group_data['path']), new_name)
            try:
                os.rename(group_data['path'], new_path)
                group_data['path'] = new_path; group_data['btn'].configure(text=f"{new_name}  📁"); self.save_settings()
            except Exception as e: messagebox.showerror("Error", str(e))

    def rename_file(self, data_ref):
        dialog = ctk.CTkInputDialog(text=LANGUAGES[self.current_lang]["rename_file"], title="Rename")
        new_name = dialog.get_input()
        if new_name:
            old_p = os.path.join(self.current_folder, data_ref['file']); new_p = os.path.join(self.current_folder, new_name + os.path.splitext(data_ref['file'])[1])
            try:
                pygame.mixer.music.stop(); pygame.mixer.music.unload()
                os.replace(old_p, new_p); data_ref['file'] = os.path.basename(new_p); data_ref['btn'].configure(text=new_name)
            except Exception as e: messagebox.showerror("Error", str(e))

    def delete_file(self, data_ref):
        if messagebox.askyesno("Confirm", LANGUAGES[self.current_lang]["confirm_delete"]):
            try:
                pygame.mixer.music.stop(); pygame.mixer.music.unload()
                os.remove(os.path.join(self.current_folder, data_ref['file']))
                data_ref['btn'].destroy(); self.buttons_data.remove(data_ref); self.reorganize_grid()
            except: pass

    def toggle_appearance(self):
        self.appearance_mode = "Light" if self.appearance_mode == "Dark" else "Dark"
        ctk.set_appearance_mode(self.appearance_mode)
        mode_key = "mode_light" if self.appearance_mode == "Dark" else "mode_dark"
        self.btn_appearance.configure(text=LANGUAGES[self.current_lang][mode_key])
        self.save_settings()

    def toggle_language(self):
        self.current_lang = "en" if self.current_lang == "ar" else "ar"
        self.title(LANGUAGES[self.current_lang]["title"])
        self.btn_add.configure(text=LANGUAGES[self.current_lang]["add_group"])
        self.btn_lang.configure(text=LANGUAGES[self.current_lang]["lang_btn"])
        self.btn_support.configure(text=LANGUAGES[self.current_lang]["support"])
        self.search_entry.configure(placeholder_text=LANGUAGES[self.current_lang]["search"])
        self.groups_label.configure(text=LANGUAGES[self.current_lang]["groups_title"])
        mode_key = "mode_light" if self.appearance_mode == "Dark" else "mode_dark"
        self.btn_appearance.configure(text=LANGUAGES[self.current_lang][mode_key])
        self.save_settings()

    def filter_sounds(self, *args):
        query = self.search_var.get().lower().strip()
        for item in self.buttons_data: item['visible'] = True if query in item['name'] else False
        self.reorganize_grid()

    def close_active_menu(self, event=None):
        if self.active_menu: self.active_menu.destroy(); self.active_menu = None

    def copy_to_clip(self, filename):
        path = os.path.normpath(os.path.join(self.current_folder, filename))
        data = struct.pack('IIIII', 20, 0, 0, 0, 1) + (path + '\0').encode('utf-16-le') + b'\0\0'
        try:
            win32clipboard.OpenClipboard(); win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardData(win32clipboard.CF_HDROP, data); win32clipboard.CloseClipboard()
        except: pass

if __name__ == "__main__":
    app = ProSoundLibrary()
    app.mainloop()
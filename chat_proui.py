import base64
import io
import os
import threading
from socket import socket, AF_INET, SOCK_STREAM

from customtkinter import *
from tkinter import filedialog
from PIL import Image

HOST = 'localhost'
PORT = 8080
MARGIN = 10


def change_theme(value):
    if value == 'Темна':
        set_appearance_mode('dark')
    else:
        set_appearance_mode('light')


class MainWindow(CTk):
    def __init__(self):
        super().__init__()
        
        self.save_btn = None
        self.geometry('500x300')
        
        self.title("Chat Client")
        
        self.username = "Artem"
        self.menu_width = 30
        
        # Меню
        self.label = None
        self.entry = None
        self.save_btn = None
        
        self.frame = CTkFrame(self, width=30, height=300)
        self.configure(fg_color=self.frame.cget('fg_color'))
        self.frame.pack_propagate(False)
        self.frame.place(x=0, y=0)
        
        self.is_show_menu = False
        self.speed_animate_menu = -20
        
        self.label = CTkLabel(self.frame, text='Імʼя')
        self.entry = CTkEntry(self.frame, placeholder_text="Ваш нік...")
        self.save_btn = CTkButton(self.frame, text="Зберегти", command=self.save_name)
        
        self.btn = CTkButton(self, text='▶️', command=self.toggle_show_menu, width=30)
        self.btn.place(x=0, y=0)
        
        # Основне поле чату
        self.chat_field = CTkScrollableFrame(self)
        self.chat_field.place(x=0, y=0)
        
        # Поле для вибору теми додатка
        self.label_theme = CTkOptionMenu(self.frame, values=['Темна', 'Світла'],
                                         command=change_theme)

        self.theme = None
        
        # Поле введення та кнопки
        self.message_input = CTkEntry(self, placeholder_text='Введіть повідомлення:', height=40)
        self.message_input.place(x=0, y=0)
        
        self.send_btn = CTkButton(self, text='➡️', width=50, height=40, command=self.send_message)
        self.send_btn.place(x=0, y=0)
        
        self.open_img_btn = CTkButton(self, text='📂', width=50, height=40, command=self.open_image)
        self.open_img_btn.place(x=0, y=0)
        
        self.adaptive_ui()
        
        try:
            self.sock = socket(AF_INET, SOCK_STREAM)
            self.sock.connect((HOST, PORT))
            hello = f"TEXT@{self.username}@[SYSTEM] {self.username} приєднався(лась) до чату!\n"
            self.sock.send(hello.encode('utf-8'))
            threading.Thread(target=self.recv_message, daemon=True).start()
        except Exception as e:
            self.add_message(f"Не вдалося підключитися до сервера: {e}")
    
    def toggle_show_menu(self):
        self.btn.configure(state='disabled')
        if self.is_show_menu:
            self.is_show_menu = False
            self.speed_animate_menu *= -1
            self.btn.configure(text='▶️')
            self.label.pack_forget()
            self.entry.pack_forget()
            self.save_btn.pack_forget()
            self.label_theme.pack_forget()
            self.show_menu()
        else:
            self.is_show_menu = True
            self.speed_animate_menu *= -1
            self.btn.configure(text='◀️')
            self.label.pack(pady=30)
            self.entry.pack()
            self.save_btn.pack()
            self.label_theme.pack(side='bottom', pady=30)
            self.show_menu()
    
    def show_menu(self):
        self.menu_width += self.speed_animate_menu
        self.frame.configure(width=self.menu_width)
        if self.menu_width < 200 and self.is_show_menu:
            self.after(10, self.show_menu)
        elif self.menu_width > 30 and not self.is_show_menu:
            self.after(10, self.show_menu)
        else:
            self.btn.configure(state='normal')
    
    def save_name(self):
        new_name = self.entry.get().strip()
        if new_name and "@" not in new_name:
            self.username = new_name
            self.add_message(f"Ваш новий нік: {self.username}")
    
    def adaptive_ui(self):
        self.frame.configure(height=self.winfo_height())
        
        self.chat_field.place(x=self.frame.winfo_width())
        chat_width = self.winfo_width() - self.frame.winfo_width() - 20
        self.chat_field.configure(width=max(chat_width, 10),
                                  height=self.winfo_height() - 40 - MARGIN * 2)
        
        self.send_btn.place(x=self.winfo_width() - 50 - MARGIN, y=self.winfo_height() - 40 - MARGIN)
        
        self.message_input.place(x=self.frame.winfo_width() - MARGIN, y=self.send_btn.winfo_y())
        self.message_input.configure(width=self.winfo_width() - self.frame.winfo_width() - 110)
        
        self.open_img_btn.place(x=self.winfo_width() - 105 - MARGIN, y=self.send_btn.winfo_y())
        
        self.after(50, self.adaptive_ui)
    
    def add_message(self, message, img=None):
        message_frame = CTkFrame(self.chat_field, fg_color='grey')
        message_frame.pack(pady=5, anchor='w')
        wrap_length_size = self.winfo_width() - self.frame.winfo_width() - 40
        
        if not img:
            CTkLabel(message_frame, text=message, wraplength=wrap_length_size,
                     text_color='white', justify='left').pack(padx=10, pady=5)
        else:
            CTkLabel(message_frame, text=message, wraplength=wrap_length_size,
                     text_color='white', image=img, compound='top',
                     justify='left').pack(padx=10, pady=5)
    
    def send_message(self):
        message = self.message_input.get()
        if message:
            data = f"TEXT@{self.username}@{message}\n"
            try:
                self.sock.sendall(data.encode())
                self.add_message(f"{self.username}: {message}")
            except OSError:
                self.add_message("Повідомлення не надіслано: немає зʼєднання з сервером")
                
        self.message_input.delete(0, END)
    
    def recv_message(self):
        buffer = b""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    text = line.decode('utf-8', errors='replace').strip()
                    self.after(0, self.handle_line, text)
            except OSError:
                break
        self.sock.close()
        self.after(0, self.add_message, ("Зʼєднання з сервером втрачено"))
    
    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 3)
        msg_type = parts[0]
        
        if msg_type == "TEXT":
            parts = line.split("@", 2)
            if len(parts) >= 3:
                author = parts[1]
                message = parts[2]
                self.add_message(f"{author}: {message}")
        elif msg_type == "IMAGE":
            if len(parts) >= 4:
                author = parts[1]
                filename = parts[2]
                b64_img = parts[3]
                try:
                    img_data = base64.b64decode(b64_img)
                    pil_img = Image.open(io.BytesIO(img_data))
                    pil_img.thumbnail((300, 300))
                    ctk_img = CTkImage(pil_img, size=pil_img.size)
                    self.add_message(f"{author} надіслав(ла) зображення: {filename}", img=ctk_img)
                except Exception as e:
                    self.add_message(f"Помилка відображення зображення: {e}")
        else:
            self.add_message(line)
    
    def open_image(self):
        file_name = filedialog.askopenfilename(
            filetypes=[("Зображення", "*.png *.jpg *.jpeg *.gif")])
        if not file_name:
            return
        try:
            if os.path.getsize(file_name) > 1000000:
                self.add_message("Файл завеликий (максимум 1 МБ)")
                return
            pil_img = Image.open(file_name)
            with open(file_name, "rb") as f:
                raw = f.read()
            b64_data = base64.b64encode(raw).decode()
            short_name = os.path.basename(file_name)
            data = f"IMAGE@{self.username}@{short_name}@{b64_data}\n"
            self.sock.sendall(data.encode())
            pil_img.thumbnail((300, 300))
            self.add_message('', CTkImage(light_image=pil_img, size=pil_img.size))
        except Exception as e:
            self.add_message(f"Не вдалося надіслати зображення: {e}")


win = MainWindow()
win.mainloop()

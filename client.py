import tkinter as tk
from tkinter import scrolledtext, messagebox
import tkinter.ttk as ttk
import socket
import threading

# KONFIGURASI WARNA & STYLE
BG_COLOR = "#2C3E50"      
FG_COLOR = "#ECF0F1"      
SUCCESS_COLOR = "#27AE60" 
WARNING_COLOR = "#E74C3C" 
INFO_COLOR = "#3498DB"    
CHAT_BG = "#34495E"       

SERVER_PORT = 5000
BUFFER_SIZE = 1024

# VARIABEL GLOBAL
client_socket = None
connected = False
is_host = False
my_name = ""

# FUNGSI NETWORK
def connect_to_server():
    global client_socket, connected, my_name

    name = entry_name.get().strip()
    ip = entry_ip.get().strip()

    if not name or not ip:
        messagebox.showwarning("Warning", "Nama dan IP harus diisi")
        return

    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((ip, SERVER_PORT))
        connected = True
        my_name = name
    except Exception as e:
        messagebox.showerror("Error", f"Gagal terhubung: {e}")
        return

    try:
        msg = client_socket.recv(BUFFER_SIZE).decode() 
        client_socket.sendall(name.encode())

        # Tunggu validasi dari server (Cek Duplicate/Length)
        validasi = client_socket.recv(BUFFER_SIZE).decode()
        
        if validasi.startswith("[ERROR]"):
            # Jika server menolak, tampilkan pesan error
            pesan_error = validasi.replace("[ERROR]", "").strip()
            messagebox.showerror("Gagal Masuk", pesan_error)
            client_socket.close()
            return 
    except:
        return

    login_frame.destroy()
    setup_game_ui()
    
    threading.Thread(target=receive_message, daemon=True).start()

def quit_app():
    global connected, client_socket
    connected = False
    if client_socket:
        try:
            client_socket.close()
        except:
            pass
    root.destroy()

def receive_message():
    global connected, is_host

    try:
        while connected:
            data = client_socket.recv(BUFFER_SIZE)
            if not data:
                break
            
            raw_msg = data.decode().strip()
            messages = raw_msg.split('\n')
            
            for msg in messages:
                msg = msg.strip() # <--- PERBAIKAN PENTING: Hapus spasi/enter sisa
                if not msg: continue
                
                # Filter agar simbol list kosong '[]' tidak muncul di chat
                if msg == "[]": 
                    continue

                # --- COMMAND HANDLER ---
                if msg == "[IS_HOST]":
                    is_host = True
                    # Cek label text secara aman
                    if lbl_turn and "LOBI" in lbl_turn.cget("text"):
                         root.after(0, enable_start_button)
                
                elif msg == "[GAME_STARTED]":
                    root.after(0, lambda: update_status("GAME BERJALAN", INFO_COLOR))
                    root.after(0, lambda: btn_start.pack_forget()) 
                    root.after(0, clear_chat) 

                elif msg == "[ROUND_START]":
                    # Ini menangani kasus jika waktu voting habis tapi player belum nge-klik vote
                    root.after(0, lambda: vote_frame.pack_forget())
                    root.after(0, lambda: chat_frame.pack(fill="x", padx=5, pady=5))
                    
                    # Chat akan tetap ada history-nya dari ronde sebelumnya.
                    root.after(0, lambda: update_status("RONDE BARU", INFO_COLOR))

                elif msg == "[GAME_OVER]":
                    root.after(0, lambda: update_status("MENUNGGU LOBI", "#7F8C8D"))
                    root.after(0, lambda: lbl_word.config(text="???"))
                    if is_host:
                        root.after(0, enable_start_button)
                
                elif msg.startswith("[WIN_SPY]"):
                    root.after(0, lambda: messagebox.showinfo("Game Over", "SPY MENANG!"))

                elif msg.startswith("[WIN_AGENT]"):
                    root.after(0, lambda: messagebox.showinfo("Game Over", "AGENT MENANG!"))

                elif msg.startswith("[ROLE]"):
                    try:
                        role_text = msg.split("Kata kamu:", 1)[1].strip()
                        root.after(0, lambda t=role_text: lbl_word.config(text=t))
                    except IndexError:
                        pass
                
                elif msg == "[YOUR_TURN]":
                    root.after(0, enable_chat_input)

                elif msg.startswith("[VOTE_LIST]"):
                    players_str = msg.replace("[VOTE_LIST]", "").strip()
                    player_list = players_str.split(",")
                    root.after(0, lambda l=player_list: show_voting_ui(l))
                
                elif msg.startswith("[CHAT]"):
                    content = msg.replace("[CHAT]", "")
                    if "|" in content:
                        sender, message = content.split("|", 1)
                        root.after(0, lambda s=sender, m=message: append_chat_msg(s, m))
                    else:
                        root.after(0, lambda t=content: append_system_msg(t))

                elif msg.startswith("[BOLD]"):
                     text = msg.replace("[BOLD]", "")
                     root.after(0, lambda t=text: append_bold_msg(t))
                
                else:
                    root.after(0, lambda t=msg: append_system_msg(t))

    except Exception as e:
        print(f"Error receive: {e}")
    finally:
        connected = False

def send_start_game():
    if client_socket:
        client_socket.sendall("START".encode())

def send_chat():
    msg = entry_chat.get().strip()
    if not msg:
        return

    client_socket.sendall(msg.encode())
    entry_chat.delete(0, tk.END)
    
    entry_chat.config(state="disabled")
    update_status("MENUNGGU GILIRAN LAIN", "#7F8C8D")

def send_vote():
    selected = combo_vote.get()
    if not selected:
        return
    
    client_socket.sendall(selected.encode())
    
    vote_frame.pack_forget()
    chat_frame.pack(fill="x", padx=5, pady=5)
    append_system_msg(f"Kamu memilih: {selected}")
    update_status("MENUNGGU HASIL VOTE", INFO_COLOR)

# UI HELPERS
def enable_start_button():
    btn_start.pack(side="top", pady=5)

def enable_chat_input():
    entry_chat.config(state="normal")
    entry_chat.focus()
    update_status("GILIRAN ANDA (Silakan Chat)", SUCCESS_COLOR)

def update_status(text, color):
    lbl_turn.config(text=text, bg=color)

def clear_chat():
    chat_area.config(state="normal")
    chat_area.delete('1.0', tk.END)
    chat_area.config(state="disabled")

def show_voting_ui(player_list):
    entry_chat.config(state="disabled")
    update_status("SAATNYA VOTING", WARNING_COLOR)
    
    combo_vote['values'] = player_list
    if player_list:
        combo_vote.current(0)
    
    vote_frame.pack(fill="x", padx=5, pady=5)

# --- CHAT STYLING ---
def append_system_msg(text):
    chat_area.config(state="normal")
    chat_area.insert(tk.END, text + "\n", "server")
    chat_area.see(tk.END)
    chat_area.config(state="disabled")

def append_bold_msg(text):
    chat_area.config(state="normal")
    chat_area.insert(tk.END, text + "\n", "bold_msg")
    chat_area.see(tk.END)
    chat_area.config(state="disabled")

def append_chat_msg(sender, message):
    chat_area.config(state="normal")
    
    if sender == my_name:
        chat_area.insert(tk.END, f"{sender}: {message}\n", "self")
    else:
        chat_area.insert(tk.END, f"{sender}: {message}\n", "player")
        
    chat_area.see(tk.END)
    chat_area.config(state="disabled")

# SETUP GUI
root = tk.Tk()
root.title("Spy Network")
root.geometry("400x600")
root.configure(bg=BG_COLOR)
root.protocol("WM_DELETE_WINDOW", quit_app) 

# Frame Login
login_frame = tk.Frame(root, bg=BG_COLOR)
login_frame.place(relx=0.5, rely=0.5, anchor="center")

tk.Label(login_frame, text="🕵️", bg=BG_COLOR, fg=FG_COLOR, font=("Segoe UI Emoji", 50)).pack(pady=0)
tk.Label(login_frame, text="Spy in the Network", fg=FG_COLOR, bg=BG_COLOR, font=("Arial", 16, "bold")).pack(pady=10)

tk.Label(login_frame, text="Username:", fg=FG_COLOR, bg=BG_COLOR).pack()
entry_name = tk.Entry(login_frame)
entry_name.pack(pady=5)

tk.Label(login_frame, text="Server IP:", fg=FG_COLOR, bg=BG_COLOR).pack()
entry_ip = tk.Entry(login_frame)
entry_ip.insert(0, "127.0.0.1")
entry_ip.pack(pady=5)

tk.Button(login_frame, text="MASUK", command=connect_to_server, bg=SUCCESS_COLOR, fg="white", width=20).pack(pady=10)
tk.Button(login_frame, text="KELUAR", command=quit_app, bg=WARNING_COLOR, fg="white", width=20).pack(pady=0)

# Global UI Elements
lbl_word = None
lbl_turn = None
chat_area = None
entry_chat = None
btn_start = None
vote_frame = None
chat_frame = None
combo_vote = None

def setup_game_ui():
    global lbl_word, lbl_turn, chat_area, entry_chat, btn_start, vote_frame, chat_frame, combo_vote

    header_frame = tk.Frame(root, bg=BG_COLOR)
    header_frame.pack(fill="x", pady=10)
    
    btn_exit = tk.Button(header_frame, text="✖", command=quit_app, bg=WARNING_COLOR, fg="white", font=("Arial", 8))
    btn_exit.place(relx=0.95, rely=0.0, anchor="ne")

    tk.Label(header_frame, text="KATA ANDA:", fg=FG_COLOR, bg=BG_COLOR).pack()
    lbl_word = tk.Label(header_frame, text="???", bg=BG_COLOR, fg=WARNING_COLOR, font=("Arial", 14, "bold"))
    lbl_word.pack()

    btn_start = tk.Button(header_frame, text="MULAI GAME", command=send_start_game, bg=WARNING_COLOR, fg="white")
    
    lbl_turn = tk.Label(root, text="MENUNGGU LOBI", bg="#7F8C8D", fg="white", font=("Arial", 10, "bold"), pady=5)
    lbl_turn.pack(fill="x")

    chat_area = scrolledtext.ScrolledText(root, state="disabled", bg=CHAT_BG, fg=FG_COLOR, font=("Arial", 10))
    chat_area.pack(fill="both", expand=True, padx=5, pady=5)
    
    chat_area.tag_config("server", foreground="#F1C40F", justify="center", font=("Arial", 9, "italic")) 
    chat_area.tag_config("self", foreground="#2ECC71", font=("Arial", 10, "bold"))    
    chat_area.tag_config("player", foreground="#ECF0F1", font=("Arial", 10))
    chat_area.tag_config("bold_msg", foreground="#E74C3C", justify="center", font=("Arial", 12, "bold"))

    chat_frame = tk.Frame(root, bg=BG_COLOR)
    chat_frame.pack(fill="x", padx=5, pady=5)
    
    entry_chat = tk.Entry(chat_frame, state="disabled") 
    entry_chat.pack(fill="x", side="left", expand=True)
    entry_chat.bind("<Return>", lambda e: send_chat())
    tk.Button(chat_frame, text="Kirim", command=send_chat).pack(side="right")

    vote_frame = tk.Frame(root, bg=BG_COLOR)
    
    tk.Label(vote_frame, text="Pilih Spy:", fg=FG_COLOR, bg=BG_COLOR).pack(side="left")
    combo_vote = ttk.Combobox(vote_frame, state="readonly")
    combo_vote.pack(side="left", padx=5, expand=True, fill="x")
    tk.Button(vote_frame, text="VOTE", command=send_vote, bg=WARNING_COLOR, fg="white").pack(side="right")

root.mainloop()
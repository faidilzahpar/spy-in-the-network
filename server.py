import socket
import threading
import random
import signal
import sys
import time
import queue

# KONFIGURASI SERVER
HOST = "0.0.0.0"
PORT = 5000
MIN_PLAYERS = 3
VOTING_TIME = 30  # detik

# VARIABEL GLOBAL
server_socket = None
server_running = True
clients = []          
players = []          
host_index = 0        
spy_index = None      
game_running = False

# LOAD WORD PAIRS
def load_word_pairs():
    pairs = []
    try:
        with open("roles.txt", "r", encoding="utf-8") as f:
            for line in f:
                if "," in line:
                    a, b = line.strip().split(",")
                    pairs.append((a.strip(), b.strip()))
    except FileNotFoundError:
        print("[ERROR] File roles.txt tidak ditemukan. Menggunakan default.")
        pairs.append(("Pantai", "Gunung")) 
    return pairs

WORD_PAIRS = load_word_pairs()

# UTILITAS
def broadcast(message):
    for p in players:
        if p["socket"]:
            try:
                p["socket"].sendall(message.encode())
            except:
                pass

def send_private(sock, message):
    try:
        sock.sendall(message.encode())
    except:
        pass

def remove_player(sock):
    global host_index, spy_index, game_running
    
    for i, p in enumerate(players):
        if p["socket"] == sock:
            p["alive"] = False
            p["socket"] = None 
            broadcast(f"{p['name']} telah keluar dari permainan.\n")
            
            # --- LOGIKA PINDAH HOST ---
            if i == host_index:
                found_new = False
                for idx, pl in enumerate(players):
                    if pl["socket"] is not None:
                        host_index = idx
                        broadcast(f"Host baru adalah {pl['name']}.\n")
                        send_private(pl["socket"], "[IS_HOST]")
                        found_new = True
                        break
                if not found_new:
                    game_running = False

            # --- LOGIKA CEK MENANG SAAT ADA YANG KELUAR ---
            if game_running:
                # Beri jeda sedikit agar pesan "Telah keluar" sampai duluan
                time.sleep(0.1) 

                # KASUS A: Jika SPY yang keluar
                if i == spy_index:
                    broadcast("[BOLD]Spy kabur! Agent Menang!\n")
                    time.sleep(0.1) # PENTING: Jeda biar paket tidak nempel
                    broadcast("[WIN_AGENT]") 
                    end_game()
                    return 

                # KASUS B: Jika AGENT yang keluar
                alive_players = [pl for pl in players if pl["alive"] and pl["socket"] is not None]
                
                # Jika sisa pemain <= 2 (1 Spy vs 1 Agent) -> Spy Menang
                if len(alive_players) <= 2:
                    broadcast("[BOLD]2. Spy Menang!\n")
                    time.sleep(0.1) # PENTING: Jeda biar paket tidak nempel
                    broadcast("[WIN_SPY]") 
                    end_game()
                    return
                
                # Jika pemain masih cukup, skip giliran dia agar game tidak macet
                p["msg_queue"].put("SKIP_TURN_DISCONNECT") 

            break

def end_game():
    global game_running
    game_running = False
    broadcast("Game selesai. Menunggu Host memulai lagi.\n")
    broadcast("[GAME_OVER]") 

# GAME LOGIC THREAD
def game_thread_func():
    global game_running, spy_index
    
    # --- 0. PERSIAPAN GAME ---
    active_count = 0
    alive_indices = []
    
    for i, p in enumerate(players):
        # Kosongkan queue pesan lama
        while not p["msg_queue"].empty():
            p["msg_queue"].get()
            
        if p["socket"] is not None:
            p["alive"] = True
            active_count += 1
            alive_indices.append(i)
    
    if active_count < MIN_PLAYERS:
        broadcast("Pemain kurang untuk memulai ulang. Game berhenti.\n")
        game_running = False
        broadcast("[GAME_OVER]")
        return

    broadcast("Game dimulai.\n")
    broadcast("[GAME_STARTED]") 
    time.sleep(0.5)

    # --- 1. ASSIGN ROLES (DILAKUKAN SEKALI DI AWAL) ---
    spy_index = random.choice(alive_indices)
    word_a, word_b = random.choice(WORD_PAIRS)
    
    spy_gets = random.choice([word_a, word_b])
    non_spy_gets = word_b if spy_gets == word_a else word_a

    # Kirim role
    for i in alive_indices:
        if i == spy_index:
            send_private(players[i]["socket"], f"[ROLE] Kata kamu: {spy_gets}\n")
        else:
            send_private(players[i]["socket"], f"[ROLE] Kata kamu: {non_spy_gets}\n")
    
    time.sleep(1)

    # --- LOOP RONDE (DISKUSI & VOTING) ---
    while game_running:
        # Cek jumlah pemain aktif sebelum ronde mulai
        curr_alive = [p for p in players if p["alive"] and p["socket"] is not None]
        if len(curr_alive) <= 2:
            broadcast("[BOLD]Spy Menang!\n")
            broadcast("[WIN_SPY]")
            end_game()
            return

        # Signal ronde baru (untuk clear chat di client)
        broadcast("[ROUND_START]")
        time.sleep(0.5)

        # 2. Discussion Phase
        broadcast("Sesi diskusi dimulai.\n")
        
        # Ambil ulang list pemain hidup (siapa tau ada yg DC)
        curr_alive = [p for p in players if p["alive"] and p["socket"] is not None]
        
        for p in curr_alive:
            if not game_running: break # Safety check

            send_private(p["socket"], f"Giliran {p['name']} berbicara.\n")
            send_private(p["socket"], "[YOUR_TURN]") 
            
            # Info ke pemain lain
            for other in curr_alive:
                if other != p:
                    send_private(other["socket"], f"Menunggu {p['name']}...\n")

            # Tunggu pesan (Blocking)
            try:
                msg = p["msg_queue"].get()
                broadcast(f"[CHAT]{p['name']}|{msg}\n")
            except:
                pass # Handle jika thread mati/queue error
            
            time.sleep(0.5)

        if not game_running: break

        broadcast("Diskusi selesai.\n")
        time.sleep(1)

        # 3. Voting Phase
        curr_alive_names = [p["name"] for p in players if p["alive"] and p["socket"] is not None]
        list_str = ",".join(curr_alive_names) + ",SKIP"
        broadcast(f"[VOTE_LIST] {list_str}\n")
        broadcast("Silakan vote siapa spy (30 detik).\n")
        
        # Bersihkan queue dari sisa chat
        for p in players:
            while not p["msg_queue"].empty():
                p["msg_queue"].get()

        voting_start = time.time()
        votes = {} 

        while time.time() - voting_start < VOTING_TIME and game_running:
            for p in players:
                if p["alive"] and p["socket"] is not None and p["socket"] not in votes:
                    try:
                        v = p["msg_queue"].get_nowait()
                        votes[p["socket"]] = v
                        send_private(p["socket"], f"Kamu memilih {v}\n")
                    except queue.Empty:
                        pass
            
            # Cek kelengkapan vote
            curr_alive_count = len([p for p in players if p["alive"] and p["socket"] is not None])
            if len(votes) == curr_alive_count and curr_alive_count > 0:
                break
            time.sleep(0.5)
        
        # Hitung Vote
        vote_counts = {}
        for target in votes.values():
            vote_counts[target] = vote_counts.get(target, 0) + 1
        
        broadcast("Hasil Voting:\n")
        for name, count in vote_counts.items():
            broadcast(f"- {name}: {count}\n")

        # Logika Eliminasi & SKIP
        if not vote_counts:
            broadcast("Tidak ada vote. Skip.\n")
        else:
            top_target = max(vote_counts, key=vote_counts.get)
            top_score = vote_counts[top_target]
            
            # Cek seri
            winners = [k for k, v in vote_counts.items() if v == top_score]
            
            if len(winners) > 1:
                broadcast("Voting seri. Tidak ada yang dieliminasi.\n")
            elif top_target == "SKIP":
                broadcast("Mayoritas memilih SKIP. Permainan lanjut.\n")
            else:
                # Eliminasi
                player_eliminated = False
                for i, p in enumerate(players):
                    if p["name"] == top_target and p["alive"]:
                        p["alive"] = False
                        player_eliminated = True
                        broadcast(f"{p['name']} dieliminasi.\n")
                        
                        if i == spy_index:
                            broadcast("[BOLD]Spy tertangkap! Agent Menang!\n")
                            broadcast("[WIN_AGENT]")
                            end_game()
                            return 
                        break
                
                if not player_eliminated:
                     broadcast("Target vote tidak valid.\n")

        # Cek kondisi menang Spy setelah eliminasi
        curr_alive = [p for p in players if p["alive"] and p["socket"] is not None]
        if len(curr_alive) <= 2:
            broadcast("[BOLD]Spy Menang!\n")
            broadcast("[WIN_SPY]")
            end_game()
            return
            
        if game_running:
            broadcast("Melanjutkan ke ronde berikutnya...\n")
            time.sleep(2)

# CLIENT HANDLER
def handle_client(sock, addr):
    global game_running, players, host_index
    
    try:
        sock.sendall("Masukkan nama: ".encode())
        name = sock.recv(1024).decode().strip()
        
        # 1. Cek Panjang Nama (Misal Max 12 Karakter)
        if len(name) > 12:
            sock.sendall("[ERROR] Nama terlalu panjang (Max 12).".encode())
            return  # Langsung putus koneksi (masuk ke finally)

        # 2. Cek Nama Duplikat
        # Cek apakah nama sudah ada di list players yang aktif
        nama_terpakai = [p["name"] for p in players if p["socket"] is not None]
        if name in nama_terpakai:
            sock.sendall("[ERROR] Nama sudah dipakai orang lain.".encode())
            return  # Langsung putus koneksi

        # 3. Jika Lolos, kirim sinyal OK
        sock.sendall("[OK]".encode())

        player_queue = queue.Queue()
        
        player_entry = {
            "name": name,
            "socket": sock,
            "alive": True,
            "join_time": time.time(),
            "msg_queue": player_queue
        }
        players.append(player_entry)
        clients.append(sock)
        
        broadcast(f"{name} bergabung.\n")
        
        # Cek Host
        active_players = [p for p in players if p["socket"] is not None]
        if len(active_players) == 1:
            send_private(sock, "Kamu adalah host.\n")
            send_private(sock, "[IS_HOST]") 
            for i, p in enumerate(players):
                if p["socket"] == sock:
                    host_index = i
                    break

        while True:
            data = sock.recv(1024).decode().strip()
            if not data:
                break
            
            if data.upper() == "START":
                is_host = (players[host_index]["socket"] == sock)
                if is_host and not game_running:
                    alive_cnt = len([p for p in players if p["socket"] is not None])
                    if alive_cnt >= MIN_PLAYERS:
                        game_running = True
                        threading.Thread(target=game_thread_func, daemon=True).start()
                    else:
                        send_private(sock, f"Pemain belum cukup (Min {MIN_PLAYERS}).\n")
                elif game_running:
                    send_private(sock, "Game sedang berjalan.\n")
            else:
                if game_running:
                    player_queue.put(data)
                else:
                    pass 

    except Exception as e:
        print(f"Error client {addr}: {e}")
    finally:
        remove_player(sock)
        try:
            sock.close()
        except:
            pass

# SERVER START
def shutdown_server(sig, frame):
    global server_running
    server_running = False

def start_server():
    global server_socket, server_running
    
    signal.signal(signal.SIGINT, shutdown_server)
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_socket.bind((HOST, PORT))
    server_socket.listen()
    server_socket.settimeout(1.0) 
    
    print(f"[SERVER] Running on port {PORT}")

    while server_running:
        try:
            sock, addr = server_socket.accept()
            threading.Thread(target=handle_client, args=(sock, addr), daemon=True).start()
        except socket.timeout:
            continue
        except OSError:
            break
            
    if server_socket:
        server_socket.close()
    sys.exit(0)

if __name__ == "__main__":
    start_server()
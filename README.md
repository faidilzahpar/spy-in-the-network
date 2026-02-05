# Spy in the Network 🕵️‍♂️💻

**Spy in the Network** adalah game strategi multiplayer berbasis *client-server* di jaringan lokal. Game ini dirancang untuk menguji kemampuan deduksi dan komunikasi antar pemain, di mana setiap pemain harus menemukan siapa "Spy" yang bersembunyi di antara "Agent" melalui diskusi interaktif.

Proyek ini dibuat sebagai Tugas Besar mata kuliah **Network Programming**.

---

## 📋 Prasyarat (Requirements)

Aplikasi ini dibangun menggunakan **Python Standard Library**, sehingga tidak memerlukan instalasi library eksternal (seperti `pip install`).

---

## ⚙️ Struktur File

Pastikan folder proyek Anda memiliki file berikut:
1.  `server.py` - Script untuk menjalankan server.
2.  `client.py` - Script aplikasi pemain (GUI).
3.  `roles.txt` - Database pasangan kata (Format: `KataA, KataB`).

---

## 🚀 Cara Menjalankan Aplikasi

### 1. Menjalankan Server (Host)
Server harus dinyalakan terlebih dahulu sebelum pemain bisa bergabung.

1.  Buka Terminal atau Command Prompt (CMD).
2.  Arahkan ke folder proyek.
3.  Jalankan perintah:
    ```bash
    python server.py
    ```
4.  Jika berhasil, akan muncul pesan: `[SERVER] Running on port 5000`.
5.  **Jangan tutup terminal ini** selama permainan berlangsung.

### 2. Menjalankan Client (Pemain)
Setiap pemain (termasuk Host) harus menjalankan script client.

1.  Buka Terminal **baru** (jangan gunakan terminal server).
2.  Jalankan perintah:
    ```bash
    python client.py
    ```
3.  Akan muncul jendela Login GUI.
4.  Ulangi langkah ini untuk membuka pemain kedua, ketiga, dst (Minimal 3 pemain).

---

## 🌐 Panduan Login & IP Address

Pada halaman Login, Anda diminta memasukkan **Username** dan **IP Server**.

### Skenario A: Bermain Sendiri (Testing di 1 Laptop)
* **IP Server:** Masukkan `127.0.0.1` atau `localhost`.
* Buka 3 terminal berbeda untuk mensimulasikan 3 pemain.

### Skenario B: Bermain Multiplayer (Beda Laptop dalam 1 Wi-Fi)
1.  **Di Laptop Server:**
    * Cek IP Address laptop server (buka CMD ketik `ipconfig`).
    * Cari **IPv4 Address** pada adapter Wi-Fi.
    * Server otomatis berjalan di IP ini.
2.  **Di Laptop Client (Teman):**
    * Masukkan IP Laptop Server tersebut pada kolom IP Server.
    * Pastikan semua laptop terhubung ke Wi-Fi yang sama.

---

## 🎮 Cara Bermain

1.  **Lobi:** Pemain pertama yang masuk dianggap sebagai **Host**.
2.  **Mulai:** Setelah minimal 3 pemain bergabung, Host menekan tombol **"MULAI GAME"**.
3.  **Peran:** Lihat bagian atas layar.
    * **Agent:** Mendapat kata mayoritas (Misal: "Pantai").
    * **Spy:** Mendapat kata minoritas (Misal: "Gunung").
4.  **Diskusi:** Pemain berdiskusi secara bergiliran. Berikan deskripsi tentang kata Anda tanpa membukanya terlalu jelas.
5.  **Voting:** Setelah semua bicara, pilih nama pemain yang dicurigai sebagai Spy.
6.  **Pemenang:**
    * **Agent Menang:** Jika berhasil mem-voting Spy hingga tereliminasi.
    * **Spy Menang:** Jika berhasil bertahan hingga sisa pemain tinggal 2 orang.

---

## 📝 Format File `roles.txt`

Jika ingin menambahkan kata-kata baru, edit file `roles.txt`. Contoh:

```text
Pantai, Gunung
Kopi, Teh
Kucing, Anjing
Emas, Perak
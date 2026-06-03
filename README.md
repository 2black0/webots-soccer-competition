# Simulator RoboCupJunior (RCJ) Soccer 1v1 - Edisi Turnamen Daring

Repositori ini berisi simulator RoboCupJunior Soccer berbasis **Webots R2025b** dengan integrasi panel manajemen turnamen lokal berbasis **FastAPI**. Simulator ini dirancang untuk mendukung pertandingan kategori **1v1** (satu robot per tim: `B1` vs `Y1`). Peserta dapat mengunggah program robot (`robot1.py`) mereka secara daring, dan juri/administrator dapat memantau serta meluncurkan simulasi secara otomatis melalui panel kontrol juri.

---

## 1. Struktur Direktori Utama

* **`web/`**: Server FastAPI (port 8000) yang menyediakan halaman login, dasbor peserta/juri, database SQLite kompetisi, serta penanganan berkas unggahan.
* **`controllers/`**: Kontroler aktif Webots:
  - `rcj_soccer_referee_supervisor`: Wasit simulasi yang mengatur jalannya pertandingan, mencatat skor, waktu, dan kejadian pelanggaran ke berkas JSON.
  - `rcj_soccer_ball`: Mengontrol logika pergerakan bola inframerah.
  - `rcj_soccer_team_blue` / `rcj_soccer_team_yellow`: Kontroler wrapper tim Biru dan Kuning yang memuat file `robot1.py` milik peserta.
* **`worlds/`**: File arena simulasi Webots (`soccer_1v1.wbt`) yang dikonfigurasi untuk format pertandingan 1v1.
* **`scripts/`**: Kumpulan skrip Python pembantu yang dipanggil oleh server web untuk mempersiapkan file kontestan, memulai simulator Webots, dan membersihkan arena setelah pertandingan selesai.
* **`participant_template/`**: Berkas contoh proyek yang dapat diunduh oleh peserta untuk melakukan pengujian algoritma secara mandiri (lokal) di komputer mereka.

---

## 2. Prasyarat Sistem (Requirements)

Sebelum menjalankan aplikasi, pastikan komputer Anda telah memenuhi prasyarat berikut:
1. **Python 3.10+** (Pastikan sudah terdaftar di sistem PATH Anda).
2. **Webots R2025b** terinstal di sistem Anda.
3. Dependensi Python:
   ```bash
   pip3 install -r web/requirements.txt
   ```

---

## 3. Langkah Memulai (Quick Start)

### Langkah 1: Inisialisasi Database Turnamen
Sebelum menjalankan server, buat dan isi database SQLite dengan skrip seed untuk mendaftarkan akun juri, admin, peserta, dan pertandingan perdana (MATCH-001):
```bash
cd web
python3 -m app.seed
```
Tindakan ini akan menghasilkan file database di `web/data/competition.db`.

### Langkah 2: Jalankan Server FastAPI
Luncurkan aplikasi web menggunakan uvicorn server pada localhost:
```bash
cd web
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Buka peramban (browser) Anda dan akses ke [http://localhost:8000](http://localhost:8000).

---

## 4. Akun Pengguna Bawaan (Default Credentials)

Berikut adalah akun demo hasil seeding basis data yang dapat digunakan untuk masuk ke sistem:

| Peran (Role) | Email | Kata Sandi | Kegunaan |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@local.test` | `admin123` | Mengelola data peserta dan jadwal tanding secara global. |
| **Juri (Judge)** | `juri@local.test` | `juri123` | Menjalankan, memantau, dan mereset simulasi pertandingan. |
| **Peserta Alpha (Blue)** | `alpha@local.test` | `alpha123` | Masuk ke ruangan tanding Tim Biru, mengunggah kode kontroler. |
| **Peserta Beta (Yellow)**| `beta@local.test` | `beta123` | Masuk ke ruangan tanding Tim Kuning, mengunggah kode kontroler. |

---

## 5. Daur Hidup & Alur Jalannya Pertandingan

1. **Unggah Kode**: Anggota Tim Alpha dan Beta masuk ke dasbor masing-masing, mengunduh template, menulis algoritma, dan mengunggah berkas `robot1.py` mereka. Server web menjalankan pemindaian AST untuk memvalidasi syntax error serta memblokir pustaka terlarang (seperti `os`, `sys`, `subprocess`, dll.) dengan ukuran file maksimum **1MB**.
2. **Penguncian Kesiapan (Ready Lock)**: Setelah unggahan lolos validasi keamanan, peserta mengklik tombol **Set READY**. Jika kedua tim telah siap, pertandingan berubah status menjadi `READY_FOR_JUDGE`.
3. **Memulai Pertandingan**: Juri melihat kedua tim siap dan mengklik tombol **Start Match** di dasbor juri. Server akan:
   - Merubah status pertandingan menjadi `PREPARING` lalu `READY_TO_RUN`.
   - Memanggil `scripts/competition_prepare_match.py` untuk menyalin file `robot1.py` peserta ke folder kontroler aktif Webots.
   - Memanggil `scripts/competition_run_match.py` yang meluncurkan Webots dengan file dunia `worlds/soccer_1v1.wbt` secara otomatis dalam mode realtime.
4. **Pemantauan Live (Spectating)**: Saat simulasi berjalan, wasit Webots akan menulis koordinat, skor, dan riwayat log kejadian ke `web/runtime/live_state.json`. Penonton dapat melihat visualisasi skor dan log live pada halaman `/watch/MATCH-001`.
5. **Pertandingan Selesai**: Simulasi akan selesai secara otomatis setelah durasi **20 detik** terlampaui (default durasi testing). Webots akan berhenti berjalan dan wasit menulis hasil laga final ke `web/results/MATCH-001/result.json`. Server mendeteksi file hasil tersebut lalu menghentikan proses latar belakang dan memperbarui status pertandingan di database menjadi `FINISHED`.
6. **Reset Lapangan**: Juri dapat menggunakan alat bantu reset di dasbor juri:
   - **Soft Reset**: Mengembalikan kontroler asli bawaan dan menghapus skor/waktu, tetapi **tetap menyimpan file unggahan** dan status READY peserta agar pertandingan dapat langsung diulang secara cepat.
   - **Hard Reset**: Menghapus seluruh file unggahan dan status ready peserta, memaksa pertandingan kembali ke status awal `WAITING_UPLOAD`.

# Dokumentasi Skrip Otomatisasi Simulasi (Match Orchestration Scripts)

Direktori `scripts/` berisi kumpulan skrip Python yang dipanggil secara otomatis oleh backend FastAPI untuk mengatur daur hidup (lifecycle) simulasi pertandingan di Webots, serta utilitas pembangun dunia Webots.

---

## 1. Daftar Skrip Utama Pertandingan

Skrip-skrip berikut digunakan oleh server juri untuk mempersiapkan, menjalankan, dan mereset simulasi pertandingan secara otomatis.

### A. `competition_prepare_match.py`
Skrip ini dipanggil sebelum simulasi dimulai untuk menyiapkan file kontroler peserta ke direktori controller Webots yang aktif.

* **Cara Menjalankan Manual**:
  ```bash
  python3 competition_prepare_match.py <match_code>
  # Contoh: python3 competition_prepare_match.py MATCH-001
  ```
* **Cara Kerja & Logika**:
  1. Membaca data pertandingan terkini dari `web/runtime/current_match.json`.
  2. Mencari file unggahan `robot1.py` milik tim Biru dan Kuning pada folder `web/uploads/<match_code>/{blue|yellow}/`.
  3. Mencadangkan (backup) berkas asli kontroler bawaan ke `web/backups/controllers/` jika cadangan belum dibuat sebelumnya.
  4. Menyalin berkas `robot1.py` unggahan peserta ke tujuan aktif Webots:
     - Roda Biru -> `controllers/rcj_soccer_team_blue/robot1.py`
     - Roda Kuning -> `controllers/rcj_soccer_team_yellow/robot1.py`
  5. Menghapus file sisa pertandingan sebelumnya `web/runtime/live_state.json` agar skor & status bersih kembali.

### B. `competition_run_match.py`
Skrip ini digunakan untuk meluncurkan simulator Webots dalam mode otomatis (headless-capable/realtime) dan membatasi jalannya simulasi.

* **Cara Menjalankan Manual**:
  ```bash
  python3 competition_run_match.py
  ```
* **Cara Kerja & Logika**:
  1. Menyiapkan environment variables penting:
     - `RCJ_SIM_AUTO_MODE=true` -> Menandakan ke supervisor juri untuk langsung menjalankan simulasi secara otomatis tanpa menekan tombol "Start" di Webots, serta menonaktifkan penutupan jendela otomatis agar juri bisa melihat posisi akhir pertandingan.
     - `RCJ_SIM_1V1=true` -> Membatasi simulasi agar menggunakan aturan dan jumlah robot 1v1 (hanya mendeteksi robot B1 dan Y1 di arena).
  2. Memanggil perintah Webots di sistem:
     ```bash
     webots --stdout --stderr --mode=realtime worlds/soccer_1v1.wbt
     ```
  3. Berjalan sebagai subprocess dan menunggu hingga proses Webots selesai (setelah batas waktu pertandingan terlampaui).

### C. `competition_reset_match.py`
Skrip ini digunakan oleh juri untuk membersihkan lingkungan pertandingan dan mengembalikan kontroler asli agar arena siap digunakan kembali.

* **Cara Menjalankan Manual**:
  ```bash
  python3 competition_reset_match.py
  ```
* **Cara Kerja & Logika**:
  1. Mengirim perintah `pkill -9 -f webots` (dan `Webots`) untuk memastikan tidak ada instansi Webots yang menggantung (zombie process).
  2. Menyalin kembali berkas cadangan asli dari `web/backups/controllers/` ke `controllers/rcj_soccer_team_blue/robot1.py` dan `controllers/rcj_soccer_team_yellow/robot1.py`.
  3. Menghapus file sisa di folder runtime:
     - `web/runtime/current_match.json`
     - `web/runtime/live_state.json`

---

## 2. Skrip Utilitas Generator Lapangan

### `generate-soccer-world.py`
Skrip pembangun dunia Webots yang digunakan untuk merancang arena pertandingan berdasarkan template. Berguna untuk membuat variasi dunia pertandingan, merubah warna tiang/lantai, atau mengganti kontroler default yang terikat pada robot di arena.

* **Cara Menjalankan**:
  ```bash
  python3 generate-soccer-world.py \
      --template=templates/soccer.wbt.template \
      --blue_rgb='0 0 1' --yellow_rgb='1 1 0' \
      --blue_png_url='soccer/blue.png' \
      --yellow_png_url='soccer/yellow.png' \
      --controller_blue='rcj_soccer_team_blue' \
      --controller_yellow='rcj_soccer_team_yellow' > worlds/soccer_1v1.wbt
  ```
* Skrip ini mengambil template di `scripts/templates/soccer.wbt.template` dan mengisi parameter-parameter yang diberikan, kemudian mencetaknya ke standard output.

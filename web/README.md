# Antarmuka Web Manajemen Turnamen (FastAPI Web Server)

Direktori `web/` berisi aplikasi web berbasis **FastAPI** yang berjalan secara lokal pada komputer juri/operator. Aplikasi ini dirancang untuk mengelola pendaftaran file kode robot peserta, memvalidasi keamanan kode, mencatat status kesiapan (Ready Lock), serta mengontrol jalannya simulasi Webots dan menampilkan papan skor interaktif (real-time scoreboard).

---

## 1. Fitur Utama

1. **Autentikasi Berbasis Peran (Role-Based Auth)**:
   Halaman login dan dasbor terpisah untuk **Admin**, **Juri (Judge)**, dan **Peserta (Teams)**.
2. **Pindai Keamanan AST (AST Security Scan)**:
   Memastikan integritas server dengan memindai struktur pohon kode Python (`robot1.py`) yang diunggah peserta. Program yang menggunakan library terlarang atau memiliki syntax error akan otomatis ditolak.
3. **Orkestrasi Simulator Webots**:
   Integrasi dengan skrip background (`scripts/`) untuk menyiapkan file, memicu instansi Webots dalam mode realtime, dan mereset keadaan dunia/kontroler setelah selesai.
4. **watch Screen Real-Time**:
   Halaman `/watch/{match_code}` yang melakukan polling data skor, sisa waktu, dan riwayat log kejadian wasit secara dinamis langsung dari database dan file runtime.
5. **Mode Reset Ganda**:
   - **Soft Reset**: Mengembalikan arena ke keadaan semula dan menghapus hasil skor, tetapi tetap menyimpan kode unggahan peserta agar siap dijalankan ulang secara cepat.
   - **Hard Reset**: Menghapus seluruh riwayat unggahan dan kesiapan peserta, mengembalikan status pertandingan ke tahap `WAITING_UPLOAD`.

---

## 2. Struktur Direktori

* **`app/`**: Logika inti FastAPI.
  - `main.py`: Pengatur rute URL (endpoints), otentikasi sesi, validasi kode AST, penanganan unggahan file, dan pemanggilan skrip orkestrasi Webots secara asinkron.
  - `database.py`: Fungsi koneksi basis data SQLite dan pemrosesan query.
  - `seed.py`: Skrip untuk menginisialisasi tabel basis data kompetisi dan mengisi data default.
  - `templates/`: File layout HTML menggunakan template engine Jinja2.
  - `static/`: File pendukung UI seperti CSS (Vanilla CSS modern), JavaScript untuk interaktivitas watch page, dan template kode dasar robot (`robot1.py`).
* **`data/`**: Berisi database SQLite `competition.db` yang menyimpan status pengguna, tim, pertandingan, dan kejadian.
* **`runtime/`**: File status sementara yang sedang berjalan.
  - `current_match.json`: Informasi pertandingan yang sedang dipersiapkan untuk dijalankan.
  - `live_state.json`: Skor live, sisa waktu, dan log kejadian terbaru dari supervisor Webots.
* **`uploads/`**: Folder tempat menyimpan file `robot1.py` yang berhasil diunggah oleh peserta, dikelompokkan berdasarkan kode match dan warna tim.
* **`results/`**: Hasil akhir pertandingan berupa data JSON (`result.json`) yang disimpan setelah batas durasi tuntas (default: 20 detik).
* **`backups/`**: Cadangan kontroler asli bawaan simulasi Webots.

---

## 3. Akun Pengguna Bawaan (Seeded Credentials)

Jalankan perintah seeding untuk mengaktifkan akun-akun demo berikut:

| Peran (Role) | Email | Kata Sandi | Tim |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin@local.test` | `admin123` | *Tidak ada* (Akses Global) |
| **Juri (Judge)** | `juri@local.test` | `juri123` | *Tidak ada* (Operator Pertandingan) |
| **Tim Alpha (Blue)** | `alpha@local.test` | `alpha123` | ID 1 (Alpha - Gawang Biru) |
| **Tim Beta (Yellow)**| `beta@local.test` | `beta123` | ID 2 (Beta - Gawang Kuning) |

---

## 4. Alur Pertandingan

```mermaid
graph TD
    A[WAITING_UPLOAD] -->|Peserta Unggah robot1.py| B(AST Scan & Size Check)
    B -->|Lolos & Valid| C[Set READY]
    C -->|Kedua Tim Lock Ready| D[READY_FOR_JUDGE]
    D -->|Juri Klik Start Match| E[PREPARING]
    E -->|Salin Kode & Hapus Runtime lama| F[READY_TO_RUN]
    F -->|Jalankan Webots Subprocess| G[RUNNING]
    G -->|Tulis live_state & Polling Web| G
    G -->|Timer 20s Habis / result.json keluar| H[FINISHED]
    H -->|Juri Klik Reset Match| A
```

---

## 5. Keamanan & Validasi Kode (Banned Imports)

File unggahan peserta harus berupa file Python tunggal (`robot1.py`) berukuran **maksimum 1MB**. Untuk mencegah eksploitasi server juri, impor modul berikut **dilarang**:
* Operasi OS & Proses: `os`, `sys`, `subprocess`, `multiprocessing`, `threading`
* Operasi File & Path: `shutil`, `pathlib`
* Operasi Jaringan: `socket`, `requests`, `urllib`, `http`, `ftplib`

Jika salah satu modul di atas terdeteksi di dalam file peserta, status unggahan akan diset sebagai **INVALID** dan peserta tidak dapat mengunci status **READY**.

---

## 6. Persiapan & Cara Menjalankan

### Langkah 1: Instalasi Paket Dependensi
Gunakan terminal untuk menginstal pustaka Python yang dibutuhkan:
```bash
pip3 install -r requirements.txt
```

### Langkah 2: Inisialisasi Basis Data
Lakukan seeding database kompetisi awal:
```bash
python3 -m app.seed
```
*Tindakan ini akan membuat database baru di `web/data/competition.db` serta mendaftarkan MATCH-001.*

### Langkah 3: Menjalankan Server FastAPI
Luncurkan aplikasi web menggunakan uvicorn:
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Buka peramban (browser) Anda dan kunjungi halaman dasbor di [http://localhost:8000](http://localhost:8000).

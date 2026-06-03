# Rencana Teknis Lomba Soccer Webots Daring

## 1. Konsep Utama

Lomba menggunakan Webots untuk pertandingan soccer 1 vs 1, dengan ketentuan:

* Setiap pertandingan terdiri dari 2 tim.
* Setiap tim mengendalikan 1 robot.
* Peserta mengembangkan dan menguji kode di komputer masing-masing dengan menginstal Webots secara mandiri.
* Saat lomba resmi, peserta mengupload kode melalui web interface.
* Webots hanya dijalankan di komputer juri.
* Web interface online berjalan dari sisi juri dan dapat diakses peserta dari lokasi masing-masing.
* Juri menekan tombol start untuk memulai pertandingan setelah kedua peserta upload kode dan menyatakan ready.
* Timer, skor, deteksi goal, reset bola, dan hasil pertandingan berjalan otomatis di Webots.
* Tampilan Webots dari komputer juri disiarkan melalui live stream agar peserta bisa menonton robotnya bertanding secara langsung.

---

## 2. Arsitektur Sistem

Arsitektur dibuat lebih sederhana karena tidak menggunakan Docker dan tidak ada server simulasi terpisah.

```text
Peserta
  ↓ akses internet
Web Interface di Komputer Juri
  ↓
Backend Lokal di Komputer Juri
  ↓
Folder Upload Kode Peserta
  ↓
Webots di Komputer Juri
  ↓
Supervisor Controller Webots
  ↓
Skor, Timer, Hasil Pertandingan
  ↓
Live Stream dari Komputer Juri
```

Komponen utama:

1. **Komputer juri**

   * Menjalankan web server.
   * Menyimpan kode peserta.
   * Menjalankan Webots.
   * Menjalankan sistem live stream.
   * Menjalankan backend untuk mengatur pertandingan.

2. **Komputer peserta**

   * Menginstal Webots untuk latihan mandiri.
   * Mengembangkan controller robot.
   * Mengupload kode ke web lomba.
   * Menonton live stream pertandingan.

3. **Web interface**

   * Diakses peserta secara online.
   * Digunakan untuk login, upload kode, status ready, dan melihat jadwal pertandingan.
   * Digunakan juri untuk memulai pertandingan.

4. **Webots world**

   * Berisi lapangan soccer, 2 robot, bola, gawang, kamera, dan supervisor.
   * Supervisor bertindak sebagai wasit otomatis.

5. **Live stream**

   * Berasal dari tampilan Webots di komputer juri.
   * Dapat menggunakan OBS, YouTube Live, RTMP, HLS, atau platform streaming lain.

---

## 3. Alur Peserta

Alur peserta adalah sebagai berikut:

```text
Install Webots
  ↓
Download template lomba
  ↓
Kembangkan controller robot
  ↓
Uji coba mandiri di komputer masing-masing
  ↓
Login ke web lomba
  ↓
Upload kode controller
  ↓
Tekan tombol Ready
  ↓
Menunggu juri memulai pertandingan
  ↓
Menonton pertandingan melalui live stream
```

Peserta sebaiknya diberi paket template berisi:

```text
soccer_template/
├── worlds/
│   └── soccer_1v1_practice.wbt
├── controllers/
│   └── my_robot_controller/
│       └── my_robot_controller.py
├── README.md
└── rules.pdf
```

Template lokal peserta harus dibuat semirip mungkin dengan world resmi di komputer juri agar hasil pengujian mandiri tidak jauh berbeda.

---

## 4. Alur Juri

Alur juri adalah sebagai berikut:

```text
Menyalakan komputer juri
  ↓
Menjalankan backend dan web interface
  ↓
Menjalankan Webots
  ↓
Membuka dashboard juri
  ↓
Memilih match
  ↓
Memastikan kedua peserta sudah upload kode
  ↓
Memastikan kedua peserta sudah Ready
  ↓
Menekan tombol Start Match
  ↓
Webots menjalankan pertandingan
  ↓
Supervisor menghitung timer dan skor otomatis
  ↓
Live stream menampilkan pertandingan
  ↓
Hasil akhir tersimpan otomatis
```

Tombol **Start Match** hanya aktif jika:

```text
Kode Team A sudah diupload
Kode Team B sudah diupload
Team A sudah Ready
Team B sudah Ready
Status match = Ready for Judge
```

---

## 5. Web Interface Online di Sisi Juri

Karena web interface berjalan di komputer juri, komputer juri harus bisa diakses dari internet.

Ada beberapa opsi teknis:

### Opsi A — Port Forwarding Router

Komputer juri menjalankan web server lokal, misalnya:

```text
http://localhost:3000
```

Lalu router diarahkan agar domain atau IP publik menuju komputer juri.

Contoh:

```text
https://lomba-namaevent.com → komputer juri port 3000
```

Kelebihan:

* Bisa mandiri.
* Tidak tergantung layanan tunneling.

Kekurangan:

* Perlu akses ke router.
* Perlu IP publik.
* Perlu pengaturan firewall.
* Lebih sulit jika jaringan kampus/sekolah memakai NAT berlapis.

### Opsi B — Cloudflare Tunnel / Ngrok / Tailscale Funnel

Komputer juri menjalankan web server lokal, lalu dibuat tunnel agar bisa diakses online.

Contoh:

```text
Komputer Juri localhost:3000
  ↓
Tunnel
  ↓
https://lomba-webots.example.com
```

Kelebihan:

* Tidak perlu port forwarding.
* Cocok untuk jaringan kampus/sekolah.
* Lebih mudah untuk uji coba.

Kekurangan:

* Tergantung layanan pihak ketiga.
* Perlu koneksi internet stabil.

Rekomendasi:

* Untuk prototype dan lomba kecil, gunakan **Cloudflare Tunnel atau Ngrok**.
* Untuk lomba resmi dengan banyak peserta, gunakan domain tetap dan konfigurasi yang lebih stabil.

---

## 6. Backend Lokal di Komputer Juri

Backend bertugas mengatur:

* Login peserta.
* Upload kode.
* Status ready peserta.
* Jadwal match.
* Tombol start dari juri.
* Penyimpanan hasil pertandingan.
* Komunikasi dengan Webots runner.
* Penyimpanan log dan skor.

Stack yang sederhana:

```text
Frontend: React / Next.js
Backend: FastAPI / Flask / Express.js
Database: SQLite untuk MVP, PostgreSQL untuk versi lebih serius
Storage: Folder lokal di komputer juri
Realtime status: WebSocket atau polling
```

Untuk MVP, SQLite sudah cukup karena semua berjalan di satu komputer juri.

Contoh struktur folder:

```text
competition-system/
├── web/
│   ├── frontend/
│   └── backend/
├── uploads/
│   ├── match_001/
│   │   ├── team_a/
│   │   │   └── controller.py
│   │   └── team_b/
│   │       └── controller.py
├── webots_project/
│   ├── worlds/
│   │   └── soccer_1v1_official.wbt
│   ├── controllers/
│   │   ├── team_a_controller/
│   │   ├── team_b_controller/
│   │   └── match_supervisor/
│   └── results/
└── livestream/
```

---

## 7. Upload Kode Peserta

Format upload sebaiknya dibatasi agar mudah dikelola.

Rekomendasi awal:

```text
Peserta hanya boleh upload file .py atau .zip
Bahasa utama: Python
Nama file utama: controller.py
Ukuran maksimal file: misalnya 5 MB
Tidak boleh upload file executable
Tidak boleh upload file world Webots
Tidak boleh mengubah robot model
```

Contoh upload:

```text
team_a_submission.zip
├── controller.py
├── helper.py
└── config.json
```

Setelah peserta upload, backend menyimpan file ke folder match:

```text
uploads/
└── match_001/
    ├── team_a/
    │   └── controller.py
    └── team_b/
        └── controller.py
```

Saat juri menekan Start Match, sistem menyalin kode peserta ke controller Webots resmi:

```text
webots_project/
└── controllers/
    ├── team_a_controller/
    │   └── team_a_controller.py
    └── team_b_controller/
        └── team_b_controller.py
```

---

## 8. Menjalankan Webots dari Komputer Juri

Ada dua pendekatan.

### Opsi A — Webots dijalankan manual oleh juri

Juri membuka Webots secara manual, lalu sistem web hanya membantu menyalin kode peserta dan mengatur status pertandingan.

Alur:

```text
Juri buka Webots
Juri buka world resmi
Peserta upload kode
Juri klik Start Match di web
Sistem salin kode ke folder controller
Juri menjalankan simulasi
Supervisor otomatis menghitung skor
```

Kelebihan:

* Lebih mudah dibuat.
* Cocok untuk prototype.

Kekurangan:

* Masih ada langkah manual.
* Risiko juri lupa reset world atau salah membuka file.

### Opsi B — Webots dijalankan otomatis oleh backend

Juri cukup klik **Start Match**, lalu backend menjalankan Webots menggunakan command line.

Contoh:

```bash
webots --stdout --stderr --mode=realtime worlds/soccer_1v1_official.wbt
```

Kelebihan:

* Lebih otomatis.
* Lebih rapi untuk lomba resmi.
* Hasil dan log bisa lebih mudah dikontrol.

Kekurangan:

* Perlu konfigurasi path Webots di komputer juri.
* Perlu handling jika Webots crash.

Rekomendasi:

* Prototype: gunakan opsi manual.
* Versi lomba resmi: gunakan opsi otomatis dari backend.

---

## 9. Supervisor Controller sebagai Wasit Otomatis

Supervisor Webots menjadi komponen paling penting.

Tugas supervisor:

```text
Memulai timer
Mendeteksi posisi bola
Mendeteksi goal
Menambah skor
Mereset bola setelah goal
Mereset robot setelah goal jika diperlukan
Menghentikan pertandingan saat waktu habis
Menentukan pemenang
Menulis hasil akhir
Mengirim update skor ke backend
```

Logika pertandingan:

```text
Jika bola melewati garis gawang Team A:
    Team B mendapat 1 poin
    Bola di-reset ke tengah
    Robot di-reset ke posisi awal

Jika bola melewati garis gawang Team B:
    Team A mendapat 1 poin
    Bola di-reset ke tengah
    Robot di-reset ke posisi awal

Jika timer habis:
    Pertandingan selesai
    Simulasi dihentikan
    Hasil disimpan
```

Contoh hasil akhir:

```json
{
  "match_id": "match_001",
  "team_a": "Alpha",
  "team_b": "Beta",
  "score_a": 2,
  "score_b": 1,
  "winner": "Alpha",
  "duration_seconds": 180,
  "events": [
    {
      "time": 34.2,
      "type": "GOAL",
      "team": "Alpha"
    },
    {
      "time": 98.5,
      "type": "GOAL",
      "team": "Beta"
    },
    {
      "time": 144.1,
      "type": "GOAL",
      "team": "Alpha"
    }
  ]
}
```

---

## 10. Tampilan Timer dan Skor

Timer dan skor sebaiknya tampil langsung di visual Webots agar ikut masuk ke live stream.

Tampilan minimal:

```text
MATCH 001
Team A 2 - 1 Team B
Time: 01:24
```

Dapat dibuat dengan:

1. **Display overlay di Webots**, atau
2. **Objek 3D di world**, misalnya papan skor virtual di atas lapangan, atau
3. **Overlay OBS**, jika live stream menggunakan OBS.

Rekomendasi:

* Untuk tampilan resmi live stream, gunakan **overlay OBS** atau **Display Webots**.
* Untuk data pertandingan di web, gunakan update dari backend.

---

## 11. Live Stream dari Komputer Juri

Live stream berasal dari tampilan Webots di komputer juri.

Alur sederhana:

```text
Webots di komputer juri
  ↓
OBS menangkap window Webots
  ↓
OBS mengirim stream ke YouTube / platform streaming
  ↓
Link stream ditampilkan di web peserta
```

Opsi live stream:

### Opsi A — YouTube Live

Kelebihan:

* Mudah ditonton banyak peserta.
* Stabil.
* Bisa otomatis tersimpan sebagai rekaman.
* Link bisa di-embed ke web lomba.

Kekurangan:

* Latency bisa beberapa detik.
* Perlu akun YouTube yang sudah siap live.

### Opsi B — OBS ke server RTMP sendiri

Kelebihan:

* Lebih fleksibel.
* Bisa dibuat lebih private.

Kekurangan:

* Butuh server tambahan.
* Lebih sulit disiapkan.

### Opsi C — Screen sharing melalui Zoom/Meet

Kelebihan:

* Paling mudah.
* Cocok untuk uji coba kecil.

Kekurangan:

* Kurang rapi untuk lomba resmi.
* Kualitas dan latency bergantung aplikasi meeting.

Rekomendasi:

* Uji coba kecil: Zoom/Google Meet screen share.
* Lomba resmi: OBS + YouTube Live.
* Jika ingin semua di satu web: embed YouTube Live ke halaman match.

---

## 12. Pengujian Mandiri Peserta

Peserta perlu diberi environment latihan yang konsisten.

Panitia menyediakan:

```text
Template world latihan
Robot model resmi
Contoh controller
Dokumentasi sensor dan motor
Aturan lomba
Cara menjalankan simulasi
Cara upload kode
Checklist sebelum upload
```

Peserta menguji kode dengan Webots di komputer masing-masing.

Struktur template:

```text
participant_template/
├── worlds/
│   └── soccer_1v1_practice.wbt
├── controllers/
│   └── participant_controller/
│       └── participant_controller.py
├── protos/
├── README.md
└── rules.md
```

Agar hasil pengujian mendekati pertandingan resmi:

```text
Versi Webots harus sama
World latihan harus sama dengan world resmi, kecuali bagian lawan
Robot model harus sama
Time step harus sama
Sensor dan aktuator harus sama
Ukuran lapangan harus sama
Posisi awal robot dan bola harus sama
```

Peserta sebaiknya diwajibkan menggunakan versi Webots tertentu, misalnya:

```text
Webots R2025a atau versi yang ditentukan panitia
```

---

## 13. Keamanan Tanpa Docker

Karena kode peserta dijalankan langsung di komputer juri, aspek keamanan harus diperhatikan.

Risiko utama:

```text
Kode peserta membaca file komputer juri
Kode peserta menghapus file
Kode peserta mengakses internet
Kode peserta menjalankan perintah sistem
Kode peserta membuat infinite loop
Kode peserta membuat komputer juri hang
```

Minimal mitigasi:

```text
Gunakan komputer khusus lomba, bukan komputer pribadi juri
Gunakan akun OS khusus non-admin
Backup semua file penting
Batasi folder kerja peserta
Scan file upload
Batasi format upload
Jalankan tanpa hak administrator
Matikan akses ke folder sensitif
Matikan koneksi internet untuk Webots jika memungkinkan setelah file terupload
Gunakan antivirus atau security scan
Simpan log stdout dan stderr
```

Rekomendasi tambahan:

* Jika benar-benar tidak memakai Docker, gunakan minimal **komputer khusus** atau **virtual machine** untuk menjalankan Webots.
* Jangan menjalankan kode peserta di laptop pribadi utama.
* Jangan simpan password, token, atau file penting di komputer yang menjalankan kode peserta.
* Lakukan reset environment sebelum sesi lomba.

Catatan penting:
Tanpa Docker atau sandbox setara, kode peserta memiliki risiko keamanan lebih tinggi. Sistem masih bisa dibuat, tetapi harus dianggap sebagai sistem lomba internal/terkontrol, bukan platform publik terbuka.

---

## 14. State Machine Pertandingan

Status pertandingan:

```text
CREATED
WAITING_UPLOAD
WAITING_READY
READY_FOR_JUDGE
RUNNING
FINISHED
FAILED
```

Detail status:

```text
CREATED:
Match baru dibuat oleh admin/juri.

WAITING_UPLOAD:
Salah satu atau kedua peserta belum upload kode.

WAITING_READY:
Kedua peserta sudah upload, tetapi belum semua menekan Ready.

READY_FOR_JUDGE:
Kedua peserta sudah upload dan Ready. Juri bisa menekan Start Match.

RUNNING:
Pertandingan sedang berjalan di Webots komputer juri.

FINISHED:
Pertandingan selesai dan hasil sudah tersimpan.

FAILED:
Terjadi error, misalnya Webots crash atau controller tidak bisa dijalankan.
```

---

## 15. Rencana Implementasi Bertahap

### Tahap 1 — Template Webots

Target:

```text
Membuat world soccer 1v1
Membuat 2 robot
Membuat bola dan gawang
Membuat supervisor
Membuat timer dan skor otomatis
Membuat contoh controller peserta
```

Output:

```text
soccer_1v1_official.wbt
match_supervisor.py
sample_controller.py
```

---

### Tahap 2 — Pengujian Lokal

Target:

```text
Dua controller dummy bisa bertanding
Goal terdeteksi otomatis
Skor bertambah otomatis
Timer berjalan otomatis
Pertandingan berhenti saat waktu habis
Hasil tersimpan ke file JSON
```

Output:

```text
result.json
events.jsonl
```

---

### Tahap 3 — Web Upload Lokal

Target:

```text
Web interface berjalan di komputer juri
Peserta bisa upload kode
Kode tersimpan per match
Peserta bisa tekan Ready
Juri bisa melihat status upload dan ready
```

Output:

```text
Dashboard peserta
Dashboard juri
Folder upload otomatis
Database match sederhana
```

---

### Tahap 4 — Integrasi Web dengan Webots

Target:

```text
Juri klik Start Match
Sistem menyalin kode peserta ke folder controller Webots
Webots membuka world resmi
Supervisor menjalankan pertandingan
Hasil pertandingan masuk ke backend
Status match berubah menjadi Finished
```

Output:

```text
Start match otomatis
Hasil skor muncul di dashboard
Log pertandingan tersimpan
```

---

### Tahap 5 — Akses Online

Target:

```text
Web interface di komputer juri bisa diakses peserta dari internet
Domain atau tunnel aktif
Peserta bisa login dan upload dari lokasi masing-masing
```

Output:

```text
URL web lomba
Akun peserta
Sistem upload online
```

---

### Tahap 6 — Live Stream

Target:

```text
OBS menangkap window Webots
Skor dan timer terlihat di stream
Stream bisa ditonton peserta
Link stream tampil di halaman match
```

Output:

```text
Live stream aktif
Embed stream di web lomba
Rekaman pertandingan jika diperlukan
```

---

## 16. Kebutuhan Komputer Juri

Spesifikasi minimum yang disarankan:

```text
CPU: Intel i5 / Ryzen 5 atau lebih baik
RAM: minimal 8 GB, disarankan 16 GB
GPU: integrated cukup untuk world sederhana, dedicated GPU lebih baik
Storage: minimal 20 GB kosong
OS: Windows / Linux / macOS sesuai dukungan Webots
Internet: stabil, minimal upload 5–10 Mbps untuk live stream
```

Jika menggunakan OBS + YouTube Live, koneksi upload menjadi penting.

Rekomendasi:

* Gunakan koneksi kabel LAN.
* Hindari Wi-Fi jika memungkinkan.
* Tutup aplikasi berat lain saat pertandingan.
* Siapkan charger dan backup koneksi internet.

---

## 17. Rekomendasi Teknis Final

Untuk implementasi yang paling masuk akal:

```text
Webots berjalan di komputer juri
Peserta menguji kode di Webots lokal masing-masing
Peserta upload kode lewat web online
Web server berjalan di komputer juri
Akses online menggunakan Cloudflare Tunnel atau Ngrok
Backend menggunakan FastAPI atau Express.js
Database awal menggunakan SQLite
Juri memulai pertandingan dari dashboard
Supervisor Webots mengatur skor, timer, goal, dan hasil
OBS menangkap tampilan Webots
Live stream dikirim ke YouTube Live
Link live stream ditampilkan di dashboard peserta
```

---

## 18. Alur Akhir Sistem

```text
Peserta install Webots
Peserta download template
Peserta membuat kode robot
Peserta menguji di komputer masing-masing
Peserta login ke web lomba
Peserta upload kode
Peserta tekan Ready
Juri melihat kedua peserta sudah Ready
Juri menekan Start Match
Kode peserta dimasukkan ke project Webots resmi
Webots berjalan di komputer juri
Supervisor memulai timer
Robot bertanding
Goal dihitung otomatis
Skor tampil otomatis
OBS menyiarkan tampilan Webots
Peserta menonton live stream
Saat waktu habis, hasil disimpan otomatis
Dashboard menampilkan skor akhir dan pemenang
```

---

## 19. Kesimpulan

Dengan revisi ini, sistem menjadi lebih sederhana karena tidak membutuhkan Docker atau server simulasi terpisah. Semua proses resmi berjalan di komputer juri.

Komponen paling penting adalah:

```text
1. Template Webots yang konsisten untuk peserta dan juri
2. Supervisor Webots sebagai wasit otomatis
3. Web interface online yang berjalan dari komputer juri
4. Mekanisme upload dan ready peserta
5. Tombol start khusus juri
6. Live stream dari tampilan Webots di komputer juri
```

Pendekatan ini cocok untuk lomba skala kecil hingga menengah, terutama jika peserta sudah dipercaya dan jumlah pertandingan tidak terlalu banyak. Untuk skala besar atau peserta publik, perlu dipertimbangkan sandbox tambahan karena kode peserta akan dijalankan langsung di komputer juri.

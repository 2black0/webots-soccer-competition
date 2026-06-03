Berikut **update rencana pengembangan Webots + web interface** berdasarkan struktur project yang sudah ada di repo `rcj-soccersim`.

Intinya: **jangan mulai dari nol**. Repo ini sudah punya fondasi Webots yang bagus: world, referee supervisor, recorder, controller blue/yellow, script generator world, dan dokumentasi. Jadi pengembangan sebaiknya difokuskan ke:

```text
1. Mengubah mode lomba menjadi 1v1, bukan 3 robot per tim
2. Membuat mekanisme upload kode peserta
3. Menghubungkan web interface dengan controller blue/yellow
4. Membuat juri bisa start match dari web
5. Membuat supervisor menulis live_state dan result untuk dibaca web
6. Menyiapkan live stream dari komputer juri
```

---

# 1. Kondisi Project Saat Ini

Struktur penting saat ini:

```text
controllers/
├── rcj_soccer_ball/
├── rcj_soccer_referee_supervisor/
├── rcj_soccer_team_blue/
└── rcj_soccer_team_yellow/

worlds/
└── soccer.wbt

scripts/
├── generate-soccer-world.py
└── templates/
    └── soccer.wbt.template

web/
├── description.md
└── plan.md
```

Artinya repo ini sudah memiliki:

```text
- World Webots utama: worlds/soccer.wbt
- Referee supervisor: controllers/rcj_soccer_referee_supervisor/
- Recorder / reflog: controllers/rcj_soccer_referee_supervisor/recorder/
- Log pertandingan: controllers/rcj_soccer_referee_supervisor/reflog/
- Controller tim biru: controllers/rcj_soccer_team_blue/
- Controller tim kuning: controllers/rcj_soccer_team_yellow/
- Script generate world: scripts/generate-soccer-world.py
- Template world: scripts/templates/soccer.wbt.template
```

Project ini kemungkinan masih mengikuti model RCJ Soccer standar yang mendukung beberapa robot per tim, terlihat dari adanya:

```text
robot1.py
robot2.py
robot3.py
```

di masing-masing team controller.

Untuk lomba yang Anda inginkan, mode resmi perlu dibuat menjadi:

```text
Blue team   : 1 robot
Yellow team : 1 robot
Ball        : 1
Referee     : otomatis
```

---

# 2. Target Revisi Arsitektur

Arsitektur baru tetap memakai project yang ada:

```text
Peserta
  ↓ upload kode
Web interface di komputer juri
  ↓ simpan submission
Backend lokal
  ↓ copy kode ke controller resmi
controllers/rcj_soccer_team_blue/robot1.py
controllers/rcj_soccer_team_yellow/robot1.py
  ↓
worlds/soccer.wbt
  ↓
rcj_soccer_referee_supervisor
  ↓ tulis live_state/result
web dashboard
  ↓
OBS / live stream
```

Komponen yang dipertahankan:

```text
worlds/soccer.wbt
controllers/rcj_soccer_ball/
controllers/rcj_soccer_referee_supervisor/
controllers/rcj_soccer_team_blue/
controllers/rcj_soccer_team_yellow/
scripts/generate-soccer-world.py
scripts/templates/soccer.wbt.template
```

Komponen baru yang perlu ditambahkan:

```text
web/app/
web/data/
web/runtime/
web/uploads/
web/results/
scripts/competition_prepare_match.py
scripts/competition_run_match.py
scripts/competition_reset_match.py
```

---

# 3. Update Struktur Project yang Disarankan

Struktur project setelah pengembangan:

```text
rcj-soccersim/
├── controllers/
│   ├── rcj_soccer_ball/
│   ├── rcj_soccer_referee_supervisor/
│   │   ├── rcj_soccer_referee_supervisor.py
│   │   ├── referee/
│   │   ├── recorder/
│   │   ├── reflog/
│   │   └── competition_bridge.py          # baru
│   │
│   ├── rcj_soccer_team_blue/
│   │   ├── rcj_soccer_team_blue.py
│   │   ├── rcj_soccer_robot.py
│   │   ├── robot1.py                      # diganti dari upload peserta Blue
│   │   ├── robot2.py                      # nonaktif / dummy
│   │   ├── robot3.py                      # nonaktif / dummy
│   │   └── utils.py
│   │
│   └── rcj_soccer_team_yellow/
│       ├── rcj_soccer_team_yellow.py
│       ├── rcj_soccer_robot.py
│       ├── robot1.py                      # diganti dari upload peserta Yellow
│       ├── robot2.py                      # nonaktif / dummy
│       ├── robot3.py                      # nonaktif / dummy
│       └── utils.py
│
├── worlds/
│   ├── soccer.wbt                         # world utama
│   └── soccer_1v1.wbt                     # world resmi lomba 1v1, baru
│
├── scripts/
│   ├── generate-soccer-world.py
│   ├── competition_prepare_match.py        # baru
│   ├── competition_run_match.py            # baru, opsional
│   ├── competition_reset_match.py          # baru
│   └── templates/
│       ├── soccer.wbt.template
│       └── soccer_1v1.wbt.template         # baru, opsional
│
├── web/
│   ├── app/
│   │   ├── main.py
│   │   ├── database.py
│   │   ├── models.py
│   │   ├── routes/
│   │   │   ├── auth.py
│   │   │   ├── participant.py
│   │   │   ├── judge.py
│   │   │   ├── upload.py
│   │   │   └── match.py
│   │   ├── services/
│   │   │   ├── upload_service.py
│   │   │   ├── match_service.py
│   │   │   ├── webots_service.py
│   │   │   └── live_state_service.py
│   │   ├── templates/
│   │   │   ├── login.html
│   │   │   ├── participant_dashboard.html
│   │   │   ├── participant_match.html
│   │   │   ├── judge_dashboard.html
│   │   │   ├── judge_match.html
│   │   │   └── watch.html
│   │   └── static/
│   │       ├── css/
│   │       └── js/
│   │
│   ├── data/
│   │   └── competition.db
│   │
│   ├── uploads/
│   │   └── match_001/
│   │       ├── blue/
│   │       │   └── robot1.py
│   │       └── yellow/
│   │           └── robot1.py
│   │
│   ├── runtime/
│   │   ├── current_match.json
│   │   ├── command.json
│   │   └── live_state.json
│   │
│   ├── results/
│   │   └── match_001/
│   │       ├── result.json
│   │       ├── events.jsonl
│   │       └── logs/
│   │
│   ├── description.md
│   └── plan.md
│
├── participant_template/
│   ├── worlds/
│   │   └── soccer_1v1_practice.wbt
│   ├── controllers/
│   │   └── my_robot/
│   │       └── robot1.py
│   ├── README.md
│   └── rules.md
```

---

# 4. Rencana Pengembangan Webots

## 4.1 Buat World Khusus 1v1

Saat ini ada:

```text
worlds/soccer.wbt
```

Untuk lomba, sebaiknya buat world baru:

```text
worlds/soccer_1v1.wbt
```

Tujuannya agar world asli tetap aman dan bisa menjadi referensi.

Pilihan implementasi:

### Opsi A — Edit dari `worlds/soccer.wbt`

Duplikasi file:

```bash
cp worlds/soccer.wbt worlds/soccer_1v1.wbt
```

Lalu edit agar hanya ada:

```text
- 1 robot Blue
- 1 robot Yellow
- 1 ball
- 1 referee supervisor
```

### Opsi B — Ubah generator world

Karena sudah ada:

```text
scripts/generate-soccer-world.py
scripts/templates/soccer.wbt.template
```

tambahkan mode generate 1v1:

```bash
python scripts/generate-soccer-world.py --mode 1v1
```

Output:

```text
worlds/soccer_1v1.wbt
```

Rekomendasi: gunakan **Opsi B** untuk jangka panjang, tapi untuk cepatnya boleh mulai dari **Opsi A**.

---

## 4.2 Nonaktifkan Robot 2 dan Robot 3

Karena controller saat ini punya:

```text
robot1.py
robot2.py
robot3.py
```

untuk tiap tim, ada dua pendekatan.

### Pendekatan cepat

Di world 1v1, hanya spawn robot 1.

Jadi controller `robot2.py` dan `robot3.py` tetap ada di repo, tetapi tidak dipakai.

### Pendekatan aman

`robot2.py` dan `robot3.py` dibuat dummy:

```python
from controller import Robot

robot = Robot()
timestep = int(robot.getBasicTimeStep())

while robot.step(timestep) != -1:
    pass
```

Namun pendekatan terbaik adalah: **world 1v1 memang tidak memiliki robot2 dan robot3**.

---

## 4.3 Controller Peserta Masuk ke `robot1.py`

Untuk lomba 1 robot per tim, peserta cukup upload satu file:

```text
robot1.py
```

Saat match dimulai:

```text
web/uploads/match_001/blue/robot1.py
  ↓ copy ke
controllers/rcj_soccer_team_blue/robot1.py

web/uploads/match_001/yellow/robot1.py
  ↓ copy ke
controllers/rcj_soccer_team_yellow/robot1.py
```

File utama team tetap:

```text
rcj_soccer_team_blue.py
rcj_soccer_team_yellow.py
```

Jadi web tidak perlu mengubah struktur besar controller. Web hanya mengganti strategi robot pertama.

---

## 4.4 Backup Controller Asli

Sebelum kode peserta menimpa `robot1.py`, buat folder backup:

```text
web/backups/controllers/
├── blue_robot1_original.py
└── yellow_robot1_original.py
```

Script `competition_prepare_match.py` wajib:

```text
1. Backup robot1.py saat pertama kali
2. Copy submission Blue ke controller Blue
3. Copy submission Yellow ke controller Yellow
4. Tulis current_match.json
5. Bersihkan live_state/result lama
```

Contoh alur:

```text
Juri klik Start
  ↓
competition_prepare_match.py
  ↓
copy robot1.py peserta
  ↓
current_match.json dibuat
  ↓
Webots siap run
```

---

## 4.5 Modifikasi Referee Supervisor

Saat ini ada:

```text
controllers/rcj_soccer_referee_supervisor/
├── rcj_soccer_referee_supervisor.py
├── referee/
├── recorder/
└── reflog/
```

Ini bagian yang perlu dimanfaatkan, bukan diganti.

Target perubahan:

```text
1. Referee tetap mengatur aturan pertandingan
2. Recorder tetap menulis reflog
3. Tambahkan output live_state.json
4. Tambahkan output result.json
5. Tambahkan pembacaan current_match.json
```

Tambahkan file baru:

```text
controllers/rcj_soccer_referee_supervisor/competition_bridge.py
```

Isi tanggung jawabnya:

```text
- Baca web/runtime/current_match.json
- Tulis web/runtime/live_state.json
- Tulis web/results/match_xxx/result.json
- Tulis web/results/match_xxx/events.jsonl
```

Jangan terlalu banyak mengubah `referee.py` kalau belum perlu. Lebih aman menambahkan bridge layer.

---

## 4.6 File Runtime Webots ↔ Web

Gunakan file sebagai penghubung antara Webots dan web backend.

### `web/runtime/current_match.json`

Ditulis oleh web backend saat juri klik Start.

```json
{
  "match_id": "match_001",
  "blue": {
    "team_id": 1,
    "team_name": "Alpha"
  },
  "yellow": {
    "team_id": 2,
    "team_name": "Beta"
  },
  "duration_seconds": 180,
  "status": "READY_TO_RUN"
}
```

### `web/runtime/live_state.json`

Ditulis oleh referee supervisor setiap 0.5–1 detik.

```json
{
  "match_id": "match_001",
  "status": "RUNNING",
  "blue_score": 1,
  "yellow_score": 0,
  "elapsed_seconds": 54.2,
  "remaining_seconds": 125.8,
  "last_event": "GOAL_BLUE"
}
```

### `web/results/match_001/result.json`

Ditulis saat selesai.

```json
{
  "match_id": "match_001",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "blue_score": 2,
  "yellow_score": 1,
  "winner": "Alpha",
  "status": "FINISHED",
  "duration_seconds": 180
}
```

### `web/results/match_001/events.jsonl`

Format event:

```json
{"time": 0.0, "event": "MATCH_START"}
{"time": 42.5, "event": "GOAL", "team": "BLUE", "blue_score": 1, "yellow_score": 0}
{"time": 180.0, "event": "MATCH_END", "winner": "BLUE"}
```

---

## 4.7 Scoreboard di Tampilan Webots

Karena live stream menangkap tampilan Webots dari komputer juri, scoreboard harus tampil di jendela Webots.

Ada tiga pilihan:

```text
1. Pakai overlay Webots Display
2. Pakai object papan skor di dalam world
3. Pakai overlay OBS
```

Rekomendasi:

```text
Tahap awal : overlay OBS atau text sederhana di Webots
Tahap final: scoreboard di Webots + overlay OBS opsional
```

Minimal yang wajib terlihat di live stream:

```text
Match ID
Nama tim Blue
Nama tim Yellow
Skor Blue - Yellow
Timer
Status: Countdown / Running / Finished
```

Contoh tampilan:

```text
MATCH 001
ALPHA 2 - 1 BETA
TIME 01:24
```

---

## 4.8 Recorder dan Reflog

Saat ini sudah ada:

```text
controllers/rcj_soccer_referee_supervisor/recorder/
controllers/rcj_soccer_referee_supervisor/reflog/
```

Jangan dihapus. Justru ini bisa menjadi basis audit match.

Rencana:

```text
1. Biarkan reflog tetap berjalan
2. Tambahkan copy/symlink reflog ke web/results/match_xxx/
3. Buat result.json ringkas agar mudah dibaca web
4. Buat events.jsonl standar untuk tampilan dashboard
```

Output akhir per match:

```text
web/results/match_001/
├── result.json
├── events.jsonl
├── referee_reflog.jsonl
└── logs/
```

---

# 5. Rencana Pengembangan Web Interface

## 5.1 Gunakan Folder `web/` yang Sudah Ada

Saat ini:

```text
web/
├── description.md
└── plan.md
```

Ubah menjadi aplikasi web penuh:

```text
web/
├── app/
├── data/
├── uploads/
├── runtime/
├── results/
├── static/
├── requirements.txt
├── description.md
└── plan.md
```

Rekomendasi stack:

```text
Backend  : FastAPI
Template : Jinja2
Interaksi ringan : HTMX atau JavaScript biasa
Database : SQLite
Auth     : session cookie sederhana
```

Untuk project lokal di komputer juri, **tidak perlu React dulu**. FastAPI + Jinja sudah cukup dan lebih cepat dikembangkan.

---

## 5.2 Role User

Minimal ada dua role:

```text
participant
judge
```

Opsional:

```text
admin
```

Untuk MVP:

```text
Judge:
- membuat match
- melihat status upload
- start match
- input link live stream
- lihat hasil

Participant:
- login
- lihat match
- upload robot1.py
- tekan Ready
- lihat status
- buka live stream
```

---

## 5.3 Halaman Web

### 1. Login

```text
/login
```

Fitur:

```text
- Login peserta
- Login juri
- Redirect sesuai role
```

---

### 2. Dashboard Peserta

```text
/participant/dashboard
```

Isi:

```text
- Nama tim
- Daftar match
- Lawan
- Status upload
- Status ready
- Status match
- Link masuk detail match
```

Contoh card:

```text
Match 001
Alpha vs Beta
Your color: Blue
Upload: Uploaded
Ready: Ready
Match: Waiting for Judge
[Open Match]
```

---

### 3. Detail Match Peserta

```text
/participant/matches/{match_id}
```

Isi:

```text
- Upload robot1.py
- Validasi upload
- Tombol Ready
- Tombol Unready, jika belum running
- Status lawan
- Status juri
- Link live stream
- Hasil akhir
```

Aturan tombol:

```text
Upload aktif jika match belum RUNNING
Ready aktif jika upload valid
Ready tidak bisa ditekan jika belum upload
Upload dikunci setelah peserta Ready, kecuali Unready
```

---

### 4. Dashboard Juri

```text
/judge/dashboard
```

Isi:

```text
- Daftar match
- Blue team
- Yellow team
- Status upload Blue
- Status upload Yellow
- Status ready Blue
- Status ready Yellow
- Status match
- Tombol Start jika siap
```

Contoh:

```text
Match 001
Blue: Alpha | Uploaded | Ready
Yellow: Beta | Uploaded | Ready
Status: Ready for Judge
[Start Match]
```

---

### 5. Detail Match Juri

```text
/judge/matches/{match_id}
```

Isi:

```text
- Informasi match
- File upload Blue
- File upload Yellow
- Tombol Start Match
- Tombol Reset Match
- Tombol Mark Failed
- Tombol Reload Result
- Live score
- Event log
- Input stream URL
```

---

### 6. Watch Page

```text
/watch/{match_id}
```

Isi:

```text
- Embed live stream
- Live scoreboard dari live_state.json
- Event log sederhana
- Status pertandingan
```

Untuk MVP, live stream cukup berupa embed YouTube:

```text
YouTube Live URL disimpan oleh juri
Peserta membuka halaman watch
Halaman menampilkan iframe live stream
```

---

# 6. Database Web

Gunakan SQLite:

```text
web/data/competition.db
```

## Tabel Minimal

### `users`

```sql
CREATE TABLE users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL,
  team_id INTEGER,
  created_at TEXT NOT NULL
);
```

### `teams`

```sql
CREATE TABLE teams (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  institution TEXT,
  created_at TEXT NOT NULL
);
```

### `matches`

```sql
CREATE TABLE matches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  code TEXT UNIQUE NOT NULL,
  blue_team_id INTEGER NOT NULL,
  yellow_team_id INTEGER NOT NULL,
  status TEXT NOT NULL,
  blue_score INTEGER DEFAULT 0,
  yellow_score INTEGER DEFAULT 0,
  winner_team_id INTEGER,
  stream_url TEXT,
  scheduled_at TEXT,
  started_at TEXT,
  finished_at TEXT,
  created_at TEXT NOT NULL
);
```

### `submissions`

```sql
CREATE TABLE submissions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  match_id INTEGER NOT NULL,
  team_id INTEGER NOT NULL,
  color TEXT NOT NULL,
  file_path TEXT NOT NULL,
  original_filename TEXT NOT NULL,
  status TEXT NOT NULL,
  validation_message TEXT,
  uploaded_at TEXT NOT NULL
);
```

### `ready_states`

```sql
CREATE TABLE ready_states (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  match_id INTEGER NOT NULL,
  team_id INTEGER NOT NULL,
  is_ready INTEGER DEFAULT 0,
  ready_at TEXT
);
```

### `match_events`

```sql
CREATE TABLE match_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  match_id INTEGER NOT NULL,
  time_seconds REAL,
  event_type TEXT NOT NULL,
  payload_json TEXT,
  created_at TEXT NOT NULL
);
```

---

# 7. Match State Machine

Gunakan status yang tegas:

```text
CREATED
WAITING_UPLOAD
WAITING_READY
READY_FOR_JUDGE
PREPARING
RUNNING
FINISHED
FAILED
CANCELLED
```

Transisi:

```text
CREATED
  ↓
WAITING_UPLOAD
  ↓ kedua tim upload
WAITING_READY
  ↓ kedua tim ready
READY_FOR_JUDGE
  ↓ juri klik Start
PREPARING
  ↓ controller berhasil dicopy
RUNNING
  ↓ result.json ditemukan
FINISHED
```

Jika error:

```text
PREPARING → FAILED
RUNNING → FAILED
```

---

# 8. Alur Upload Kode

## Format upload

Untuk MVP, batasi hanya:

```text
robot1.py
```

Jangan terima ZIP dulu.

Validasi:

```text
- Ekstensi harus .py
- Ukuran maksimal, misalnya 1 MB
- File tidak kosong
- Syntax Python valid
- Tidak mengandung import yang dilarang
```

Import yang sebaiknya diblokir minimal:

```text
os
sys
subprocess
socket
shutil
pathlib
requests
urllib
```

Karena tidak memakai Docker, validasi ini tidak menjamin aman penuh, tapi tetap perlu.

## Path upload

Contoh:

```text
web/uploads/match_001/blue/robot1.py
web/uploads/match_001/yellow/robot1.py
```

Peserta tidak pernah boleh langsung menulis ke folder:

```text
controllers/
worlds/
scripts/
```

---

# 9. Alur Start Match

Saat juri klik **Start Match**, backend menjalankan proses:

```text
1. Cek match status = READY_FOR_JUDGE
2. Cek Blue sudah upload
3. Cek Yellow sudah upload
4. Cek Blue sudah Ready
5. Cek Yellow sudah Ready
6. Ubah status menjadi PREPARING
7. Backup controller lama
8. Copy upload Blue ke controllers/rcj_soccer_team_blue/robot1.py
9. Copy upload Yellow ke controllers/rcj_soccer_team_yellow/robot1.py
10. Buat web/runtime/current_match.json
11. Bersihkan web/runtime/live_state.json lama
12. Bersihkan result lama untuk match tersebut
13. Ubah status menjadi RUNNING atau READY_TO_RUN
14. Juri menjalankan Webots / backend menjalankan Webots
```

Ada dua mode.

## Mode 1 — Semi-manual

Ini paling cocok untuk awal.

```text
Juri buka Webots manual
Juri buka worlds/soccer_1v1.wbt
Juri klik Start Match di web
Backend menyiapkan file
Juri klik Run di Webots
Supervisor menjalankan match
```

## Mode 2 — Otomatis

Untuk tahap berikutnya.

```text
Juri klik Start Match
Backend menjalankan Webots command
World langsung dibuka
Match langsung running
```

Contoh command:

```bash
webots --stdout --stderr --mode=realtime worlds/soccer_1v1.wbt
```

Untuk tahap awal, pakai **mode semi-manual** dulu agar debugging lebih mudah.

---

# 10. Integrasi Supervisor dengan Web

Tambahkan satu modul bridge:

```text
controllers/rcj_soccer_referee_supervisor/competition_bridge.py
```

Tugasnya:

```text
- load_current_match()
- write_live_state()
- append_event()
- write_result()
```

Contoh fungsi:

```python
def write_live_state(match_id, status, blue_score, yellow_score, elapsed, remaining, last_event=None):
    ...
```

Referee supervisor memanggil fungsi ini setiap beberapa step, misalnya setiap 0.5 detik.

Output:

```text
web/runtime/live_state.json
```

Backend membaca file tersebut dan memperbarui dashboard.

Untuk awal, backend cukup polling file setiap 1 detik. WebSocket bisa ditambahkan setelah polling stabil.

---

# 11. Live Stream

Karena live stream dari komputer juri, web hanya perlu menyimpan link stream.

Alur:

```text
Webots window di komputer juri
  ↓
OBS Window Capture
  ↓
YouTube Live / platform streaming
  ↓
URL dimasukkan ke dashboard juri
  ↓
Peserta menonton dari /watch/{match_id}
```

Field yang ditambahkan di match:

```text
stream_url
```

Dashboard juri:

```text
Input Stream URL
[Save]
```

Halaman peserta:

```text
Watch Live
```

Untuk awal, satu link stream boleh dipakai untuk semua match. Nanti bisa dibuat per match.

---

# 12. Rencana Milestone

## Milestone 1 — Stabilkan World 1v1

Target:

```text
- Buat worlds/soccer_1v1.wbt
- Hanya ada 1 robot Blue dan 1 robot Yellow
- Ball dan referee tetap berjalan
- robot1.py Blue dan Yellow bisa mengontrol robot masing-masing
```

Acceptance criteria:

```text
Webots bisa menjalankan pertandingan 1v1 tanpa web interface.
```

---

## Milestone 2 — Referee Output untuk Web

Target:

```text
- Referee membaca current_match.json
- Referee menulis live_state.json
- Referee menulis result.json
- Referee menulis events.jsonl
```

Acceptance criteria:

```text
Saat match berjalan, file live_state.json berubah.
Saat match selesai, result.json muncul.
```

---

## Milestone 3 — Web Upload Peserta

Target:

```text
- FastAPI app di folder web/app
- Login sederhana
- Peserta bisa upload robot1.py
- File masuk ke web/uploads/match_xxx/color/robot1.py
- Peserta bisa Ready
```

Acceptance criteria:

```text
Dua peserta bisa upload kode dan status match berubah menjadi READY_FOR_JUDGE.
```

---

## Milestone 4 — Dashboard Juri dan Start Match

Target:

```text
- Juri melihat status Blue/Yellow
- Tombol Start aktif saat keduanya ready
- Start menjalankan competition_prepare_match.py
- Controller peserta tercopy ke folder controllers resmi
- current_match.json dibuat
```

Acceptance criteria:

```text
Juri klik Start, lalu Webots menggunakan kode peserta yang baru diupload.
```

---

## Milestone 5 — Live Score di Web

Target:

```text
- Backend membaca live_state.json
- Dashboard juri menampilkan skor dan timer
- Watch page menampilkan skor dan event
```

Acceptance criteria:

```text
Skor di dashboard mengikuti skor yang dihitung referee.
```

---

## Milestone 6 — Result Integration

Target:

```text
- Backend membaca result.json
- Database match diperbarui menjadi FINISHED
- Peserta bisa melihat hasil akhir
```

Acceptance criteria:

```text
Setelah match selesai di Webots, web otomatis menampilkan pemenang.
```

---

## Milestone 7 — Live Stream Page

Target:

```text
- Juri input stream URL
- Peserta melihat embed stream
- Scoreboard web berada di samping stream
```

Acceptance criteria:

```text
Peserta bisa menonton live stream dan melihat skor/status dari dashboard.
```

---

# 13. File Baru yang Direkomendasikan

## Script

```text
scripts/competition_prepare_match.py
```

Tugas:

```text
- Validasi match
- Copy upload Blue
- Copy upload Yellow
- Backup controller lama
- Tulis current_match.json
- Bersihkan runtime lama
```

```text
scripts/competition_reset_match.py
```

Tugas:

```text
- Restore controller original
- Hapus runtime
- Reset status lokal jika diperlukan
```

```text
scripts/competition_run_match.py
```

Tugas opsional:

```text
- Jalankan Webots dari command line
- Simpan stdout/stderr
```

---

## Supervisor Bridge

```text
controllers/rcj_soccer_referee_supervisor/competition_bridge.py
```

Tugas:

```text
- Integrasi referee dengan file runtime web
```

---

## Web App

```text
web/app/main.py
web/app/database.py
web/app/models.py
web/app/routes/
web/app/services/
web/app/templates/
web/app/static/
```

---

# 14. Prioritas Pengerjaan

Urutan paling aman:

```text
1. Duplikasi dan ubah world menjadi soccer_1v1.wbt
2. Pastikan robot1 Blue dan robot1 Yellow berjalan
3. Pastikan robot2/robot3 tidak muncul di world 1v1
4. Tambahkan output live_state.json dari supervisor
5. Tambahkan output result.json dari supervisor
6. Buat script prepare_match untuk copy controller
7. Buat web upload sederhana
8. Buat dashboard juri
9. Integrasikan tombol Start
10. Buat dashboard live score
11. Tambahkan halaman watch + stream URL
12. Rapikan UI dan dokumentasi peserta
```

---

# 15. Hal yang Tidak Perlu Dikerjakan Dulu

Agar scope tidak membesar, tunda dulu:

```text
- Docker
- Multi-match paralel
- React kompleks
- Bracket otomatis
- Replay viewer
- Upload ZIP
- Multi-language controller
- Cloud server
- Auto-scaling
- Sistem rating/ranking
```

Untuk versi pertama, cukup:

```text
1 match berjalan satu waktu di komputer juri.
```

---

# 16. Checklist MVP

MVP selesai jika:

```text
- Ada worlds/soccer_1v1.wbt
- Hanya 1 robot per tim
- Peserta bisa upload robot1.py
- Peserta bisa Ready
- Juri bisa Start Match
- Kode peserta tercopy ke controller Blue/Yellow
- Webots menjalankan kode peserta
- Referee menghitung skor otomatis
- live_state.json tersedia
- result.json tersedia
- Dashboard juri menampilkan skor
- Peserta bisa melihat hasil
- Peserta bisa membuka live stream
```

---

# 17. Rekomendasi Final

Dengan struktur repo saat ini, pendekatan terbaik adalah:

```text
Jangan ubah besar-besaran arsitektur rcj-soccersim.
Tambahkan layer competition mode di atas struktur yang sudah ada.
```

Pusat perubahan sebaiknya hanya di:

```text
worlds/soccer_1v1.wbt
scripts/competition_prepare_match.py
controllers/rcj_soccer_referee_supervisor/competition_bridge.py
web/app/
web/uploads/
web/runtime/
web/results/
```

Sedangkan struktur lama seperti:

```text
controllers/rcj_soccer_team_blue/
controllers/rcj_soccer_team_yellow/
controllers/rcj_soccer_referee_supervisor/referee/
controllers/rcj_soccer_referee_supervisor/recorder/
```

sebaiknya tetap dipertahankan.

Dengan cara ini, project lama tetap bisa berjalan, sementara fitur lomba daring dibangun sebagai lapisan tambahan yang lebih aman dan terkontrol.

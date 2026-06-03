Berikut spesifikasi fokus untuk **API web + user level dummy** agar pengembangan web lebih mudah dan tetap cocok dengan alur Webots di repo `rcj-soccersim`.

# Spesifikasi API dan User Level untuk Web RCJ SoccerSim

## 1. Tujuan

API ini dibuat untuk menghubungkan web interface lomba dengan struktur Webots yang sudah ada di project `rcj-soccersim`.

Fokus utama:

* Membuat sistem user level: **admin**, **juri**, dan **peserta**.
* Peserta bisa login, melihat match, upload `robot1.py`, dan menekan Ready.
* Juri bisa melihat status match, menekan Start Match, melihat live state, dan menyimpan link live stream.
* Admin bisa membuat user, team, dan match.
* Backend web bisa menyiapkan file untuk Webots.
* Webots supervisor bisa menulis status pertandingan agar dibaca web.

Untuk tahap awal, user bisa dibuat dummy terlebih dahulu tanpa sistem registrasi kompleks.

---

# 2. Role User

## 2.1 Admin

Admin bertugas mengatur data lomba.

Hak akses:

```text
- Melihat semua user
- Membuat user dummy
- Membuat team
- Membuat match
- Mengubah pairing match
- Melihat semua match
- Reset match
- Melihat hasil semua match
```

Admin tidak wajib terlibat saat pertandingan berjalan.

---

## 2.2 Juri

Juri bertugas menjalankan pertandingan.

Hak akses:

```text
- Melihat daftar match
- Melihat status upload peserta
- Melihat status ready peserta
- Menekan Start Match
- Menekan Reset Match
- Menandai match sebagai Failed
- Menginput link live stream
- Melihat live score
- Melihat event log
- Melihat hasil akhir
```

Juri adalah operator utama di komputer yang menjalankan Webots.

---

## 2.3 Peserta

Peserta adalah perwakilan tim.

Hak akses:

```text
- Login
- Melihat match milik timnya
- Download template
- Upload robot1.py
- Melihat status validasi upload
- Menekan Ready
- Menekan Unready sebelum match berjalan
- Melihat status lawan secara terbatas
- Membuka halaman live stream
- Melihat hasil akhir match miliknya
```

Peserta tidak boleh:

```text
- Melihat file kode lawan
- Mengubah match
- Start match
- Reset match
- Melihat semua match jika bukan miliknya
```

---

# 3. Dummy User Awal

Untuk memudahkan pengembangan web, buat data dummy berikut.

## 3.1 Dummy Users

```json
[
  {
    "id": 1,
    "name": "Admin Demo",
    "email": "admin@local.test",
    "password": "admin123",
    "role": "admin",
    "team_id": null
  },
  {
    "id": 2,
    "name": "Juri Demo",
    "email": "juri@local.test",
    "password": "juri123",
    "role": "juri",
    "team_id": null
  },
  {
    "id": 3,
    "name": "Alpha Player",
    "email": "alpha@local.test",
    "password": "alpha123",
    "role": "peserta",
    "team_id": 1
  },
  {
    "id": 4,
    "name": "Beta Player",
    "email": "beta@local.test",
    "password": "beta123",
    "role": "peserta",
    "team_id": 2
  }
]
```

## 3.2 Dummy Teams

```json
[
  {
    "id": 1,
    "name": "Alpha",
    "institution": "Sekolah A"
  },
  {
    "id": 2,
    "name": "Beta",
    "institution": "Sekolah B"
  }
]
```

## 3.3 Dummy Match

```json
{
  "id": 1,
  "code": "MATCH-001",
  "blue_team_id": 1,
  "yellow_team_id": 2,
  "status": "WAITING_UPLOAD",
  "blue_score": 0,
  "yellow_score": 0,
  "winner_team_id": null,
  "stream_url": null
}
```

Mapping warna:

```text
Blue   = Team Alpha
Yellow = Team Beta
```

---

# 4. Match Status

Gunakan status berikut agar backend, frontend, dan Webots sinkron.

```text
CREATED
WAITING_UPLOAD
WAITING_READY
READY_FOR_JUDGE
PREPARING
READY_TO_RUN
RUNNING
FINISHED
FAILED
CANCELLED
```

## 4.1 Arti Status

```text
CREATED:
Match baru dibuat, belum ada upload.

WAITING_UPLOAD:
Salah satu atau kedua peserta belum upload kode.

WAITING_READY:
Kedua peserta sudah upload, tetapi belum semua Ready.

READY_FOR_JUDGE:
Kedua peserta sudah upload dan Ready. Juri bisa Start Match.

PREPARING:
Backend sedang menyalin kode peserta ke folder controller Webots.

READY_TO_RUN:
File sudah siap, current_match.json sudah dibuat. Webots bisa dijalankan.

RUNNING:
Match sedang berjalan di Webots.

FINISHED:
Match selesai dan result.json sudah dibaca backend.

FAILED:
Terjadi error, misalnya file gagal dicopy, Webots crash, atau result tidak muncul.

CANCELLED:
Match dibatalkan admin/juri.
```

## 4.2 Transisi Status

```text
CREATED
  ↓
WAITING_UPLOAD
  ↓ kedua tim upload
WAITING_READY
  ↓ kedua tim ready
READY_FOR_JUDGE
  ↓ juri start
PREPARING
  ↓ file Webots siap
READY_TO_RUN
  ↓ Webots supervisor mulai match
RUNNING
  ↓ result.json tersedia
FINISHED
```

---

# 5. Struktur Folder Web

Tambahkan struktur ini di dalam folder `web/`.

```text
web/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── seed.py
│   ├── models.py
│   ├── schemas.py
│   ├── deps.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── admin.py
│   │   ├── judge.py
│   │   ├── participant.py
│   │   ├── matches.py
│   │   ├── uploads.py
│   │   └── webots.py
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── match_service.py
│   │   ├── upload_service.py
│   │   ├── webots_service.py
│   │   ├── live_state_service.py
│   │   └── result_service.py
│   ├── templates/
│   └── static/
│
├── data/
│   └── competition.db
│
├── uploads/
│   └── match_001/
│       ├── blue/
│       │   └── robot1.py
│       └── yellow/
│           └── robot1.py
│
├── runtime/
│   ├── current_match.json
│   ├── command.json
│   └── live_state.json
│
├── results/
│   └── match_001/
│       ├── result.json
│       ├── events.jsonl
│       └── referee_reflog.jsonl
│
└── requirements.txt
```

---

# 6. Database Minimal

Untuk MVP, gunakan SQLite.

## 6.1 Tabel `users`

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

Role yang valid:

```text
admin
juri
peserta
```

---

## 6.2 Tabel `teams`

```sql
CREATE TABLE teams (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  institution TEXT,
  created_at TEXT NOT NULL
);
```

---

## 6.3 Tabel `matches`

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

---

## 6.4 Tabel `submissions`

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

Status submission:

```text
UPLOADED
VALID
INVALID
REPLACED
```

---

## 6.5 Tabel `ready_states`

```sql
CREATE TABLE ready_states (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  match_id INTEGER NOT NULL,
  team_id INTEGER NOT NULL,
  is_ready INTEGER DEFAULT 0,
  ready_at TEXT
);
```

---

## 6.6 Tabel `match_events`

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

# 7. Konsep Integrasi dengan Webots

Karena Webots berjalan di komputer juri tanpa Docker, integrasi dibuat lewat file dan script lokal.

## 7.1 Input dari Web ke Webots

Backend menulis file:

```text
web/runtime/current_match.json
```

Contoh:

```json
{
  "match_id": 1,
  "match_code": "MATCH-001",
  "blue": {
    "team_id": 1,
    "team_name": "Alpha",
    "controller_path": "controllers/rcj_soccer_team_blue/robot1.py"
  },
  "yellow": {
    "team_id": 2,
    "team_name": "Beta",
    "controller_path": "controllers/rcj_soccer_team_yellow/robot1.py"
  },
  "duration_seconds": 180,
  "status": "READY_TO_RUN"
}
```

File ini dibaca oleh:

```text
controllers/rcj_soccer_referee_supervisor/competition_bridge.py
```

---

## 7.2 Output dari Webots ke Web

Webots supervisor menulis:

```text
web/runtime/live_state.json
web/results/match_001/result.json
web/results/match_001/events.jsonl
```

### `live_state.json`

```json
{
  "match_id": 1,
  "match_code": "MATCH-001",
  "status": "RUNNING",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "blue_score": 1,
  "yellow_score": 0,
  "elapsed_seconds": 64.5,
  "remaining_seconds": 115.5,
  "last_event": "GOAL_BLUE",
  "updated_at": "2026-06-03T10:18:09"
}
```

### `result.json`

```json
{
  "match_id": 1,
  "match_code": "MATCH-001",
  "status": "FINISHED",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "blue_score": 2,
  "yellow_score": 1,
  "winner_color": "blue",
  "winner_team_id": 1,
  "winner_team_name": "Alpha",
  "duration_seconds": 180,
  "finished_at": "2026-06-03T10:21:09"
}
```

### `events.jsonl`

```json
{"time": 0.0, "event": "MATCH_START"}
{"time": 42.3, "event": "GOAL", "team": "blue", "blue_score": 1, "yellow_score": 0}
{"time": 121.7, "event": "GOAL", "team": "yellow", "blue_score": 1, "yellow_score": 1}
{"time": 160.1, "event": "GOAL", "team": "blue", "blue_score": 2, "yellow_score": 1}
{"time": 180.0, "event": "MATCH_END", "winner": "blue"}
```

---

# 8. Webots Service

Buat service:

```text
web/app/services/webots_service.py
```

Service ini bertanggung jawab untuk operasi lokal terkait Webots.

## 8.1 Fungsi Utama

```python
def prepare_match(match_id: int) -> dict:
    """
    Menyiapkan match untuk dijalankan di Webots.
    - Cek submission blue dan yellow
    - Backup controller lama
    - Copy upload peserta ke controller Webots
    - Tulis current_match.json
    - Bersihkan live_state.json lama
    - Bersihkan result lama
    """
```

```python
def reset_match(match_id: int) -> dict:
    """
    Mengembalikan match ke kondisi sebelum running.
    - Restore controller backup jika perlu
    - Hapus runtime file
    - Reset status match
    """
```

```python
def get_live_state(match_id: int) -> dict:
    """
    Membaca web/runtime/live_state.json.
    Jika match_id cocok, return data.
    Jika tidak ada, return status kosong.
    """
```

```python
def get_result(match_id: int) -> dict:
    """
    Membaca web/results/match_xxx/result.json.
    """
```

```python
def sync_result_to_database(match_id: int) -> dict:
    """
    Membaca result.json lalu update tabel matches.
    """
```

---

# 9. API Auth

## 9.1 Login

```http
POST /api/auth/login
```

Request:

```json
{
  "email": "juri@local.test",
  "password": "juri123"
}
```

Response:

```json
{
  "ok": true,
  "user": {
    "id": 2,
    "name": "Juri Demo",
    "email": "juri@local.test",
    "role": "juri",
    "team_id": null
  }
}
```

Untuk MVP, auth bisa memakai session cookie.

---

## 9.2 Logout

```http
POST /api/auth/logout
```

Response:

```json
{
  "ok": true
}
```

---

## 9.3 Current User

```http
GET /api/auth/me
```

Response:

```json
{
  "id": 2,
  "name": "Juri Demo",
  "email": "juri@local.test",
  "role": "juri",
  "team_id": null
}
```

---

# 10. API Admin

## 10.1 List Users

```http
GET /api/admin/users
```

Role:

```text
admin
```

Response:

```json
[
  {
    "id": 1,
    "name": "Admin Demo",
    "email": "admin@local.test",
    "role": "admin",
    "team_id": null
  },
  {
    "id": 3,
    "name": "Alpha Player",
    "email": "alpha@local.test",
    "role": "peserta",
    "team_id": 1
  }
]
```

---

## 10.2 Create Dummy User

```http
POST /api/admin/users
```

Request:

```json
{
  "name": "Gamma Player",
  "email": "gamma@local.test",
  "password": "gamma123",
  "role": "peserta",
  "team_id": 3
}
```

Response:

```json
{
  "ok": true,
  "user_id": 5
}
```

---

## 10.3 List Teams

```http
GET /api/admin/teams
```

Response:

```json
[
  {
    "id": 1,
    "name": "Alpha",
    "institution": "Sekolah A"
  },
  {
    "id": 2,
    "name": "Beta",
    "institution": "Sekolah B"
  }
]
```

---

## 10.4 Create Team

```http
POST /api/admin/teams
```

Request:

```json
{
  "name": "Gamma",
  "institution": "Sekolah C"
}
```

Response:

```json
{
  "ok": true,
  "team_id": 3
}
```

---

## 10.5 Create Match

```http
POST /api/admin/matches
```

Request:

```json
{
  "code": "MATCH-002",
  "blue_team_id": 1,
  "yellow_team_id": 3,
  "scheduled_at": "2026-06-03T13:00:00"
}
```

Response:

```json
{
  "ok": true,
  "match_id": 2,
  "status": "WAITING_UPLOAD"
}
```

---

# 11. API Peserta

## 11.1 List Match Milik Peserta

```http
GET /api/participant/matches
```

Role:

```text
peserta
```

Response:

```json
[
  {
    "id": 1,
    "code": "MATCH-001",
    "blue_team": "Alpha",
    "yellow_team": "Beta",
    "my_team": "Alpha",
    "my_color": "blue",
    "status": "WAITING_UPLOAD",
    "my_upload_status": null,
    "my_ready": false,
    "opponent_ready": false,
    "stream_url": null
  }
]
```

---

## 11.2 Detail Match Peserta

```http
GET /api/participant/matches/{match_id}
```

Response:

```json
{
  "id": 1,
  "code": "MATCH-001",
  "status": "WAITING_READY",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "my_team": "Alpha",
  "my_color": "blue",
  "my_upload": {
    "status": "VALID",
    "filename": "robot1.py",
    "uploaded_at": "2026-06-03T09:30:00"
  },
  "my_ready": true,
  "opponent_status": {
    "uploaded": true,
    "ready": false
  },
  "stream_url": null,
  "result": null
}
```

---

## 11.3 Upload Controller Peserta

```http
POST /api/participant/matches/{match_id}/upload
```

Content-Type:

```text
multipart/form-data
```

Field:

```text
file = robot1.py
```

Validasi:

```text
- User harus peserta
- User harus bagian dari match
- Match belum RUNNING / FINISHED
- File harus .py
- Ukuran maksimal 1 MB
- Syntax Python valid
- Tidak mengandung import terlarang
```

Response sukses:

```json
{
  "ok": true,
  "submission": {
    "match_id": 1,
    "team_id": 1,
    "color": "blue",
    "status": "VALID",
    "file_path": "web/uploads/match_001/blue/robot1.py"
  },
  "match_status": "WAITING_READY"
}
```

Response gagal:

```json
{
  "ok": false,
  "error": "INVALID_FILE",
  "message": "File harus bernama robot1.py dan berekstensi .py"
}
```

---

## 11.4 Ready

```http
POST /api/participant/matches/{match_id}/ready
```

Syarat:

```text
- Peserta sudah upload file valid
- Match belum RUNNING
```

Response:

```json
{
  "ok": true,
  "match_status": "READY_FOR_JUDGE",
  "ready": true
}
```

Jika lawan belum ready:

```json
{
  "ok": true,
  "match_status": "WAITING_READY",
  "ready": true
}
```

---

## 11.5 Unready

```http
POST /api/participant/matches/{match_id}/unready
```

Syarat:

```text
- Match belum PREPARING
- Match belum RUNNING
- Match belum FINISHED
```

Response:

```json
{
  "ok": true,
  "match_status": "WAITING_READY",
  "ready": false
}
```

---

## 11.6 Download Template

```http
GET /api/participant/template/download
```

Response:

```text
participant_template.zip
```

Untuk MVP, file template bisa disimpan statis di:

```text
participant_template.zip
```

---

# 12. API Juri

## 12.1 List Match

```http
GET /api/judge/matches
```

Role:

```text
juri
admin
```

Response:

```json
[
  {
    "id": 1,
    "code": "MATCH-001",
    "blue_team": "Alpha",
    "yellow_team": "Beta",
    "status": "READY_FOR_JUDGE",
    "blue_upload": "VALID",
    "yellow_upload": "VALID",
    "blue_ready": true,
    "yellow_ready": true,
    "blue_score": 0,
    "yellow_score": 0
  }
]
```

---

## 12.2 Detail Match Juri

```http
GET /api/judge/matches/{match_id}
```

Response:

```json
{
  "id": 1,
  "code": "MATCH-001",
  "status": "READY_FOR_JUDGE",
  "blue": {
    "team_id": 1,
    "team_name": "Alpha",
    "upload_status": "VALID",
    "ready": true,
    "file_path": "web/uploads/match_001/blue/robot1.py"
  },
  "yellow": {
    "team_id": 2,
    "team_name": "Beta",
    "upload_status": "VALID",
    "ready": true,
    "file_path": "web/uploads/match_001/yellow/robot1.py"
  },
  "stream_url": null,
  "score": {
    "blue": 0,
    "yellow": 0
  }
}
```

---

## 12.3 Start Match

```http
POST /api/judge/matches/{match_id}/start
```

Syarat:

```text
- User role juri atau admin
- Status match READY_FOR_JUDGE
- Blue upload VALID
- Yellow upload VALID
- Blue ready true
- Yellow ready true
```

Backend menjalankan:

```text
webots_service.prepare_match(match_id)
```

Yang dilakukan:

```text
1. Ubah status ke PREPARING
2. Copy web/uploads/match_001/blue/robot1.py
   ke controllers/rcj_soccer_team_blue/robot1.py
3. Copy web/uploads/match_001/yellow/robot1.py
   ke controllers/rcj_soccer_team_yellow/robot1.py
4. Buat web/runtime/current_match.json
5. Hapus web/runtime/live_state.json lama
6. Siapkan web/results/match_001/
7. Ubah status ke READY_TO_RUN
```

Response:

```json
{
  "ok": true,
  "match_id": 1,
  "status": "READY_TO_RUN",
  "message": "Match sudah disiapkan. Jalankan Webots world soccer_1v1.wbt di komputer juri."
}
```

Catatan:

Untuk tahap awal, API ini belum perlu menjalankan Webots otomatis. Juri tetap bisa membuka Webots manual.

---

## 12.4 Mark Running

```http
POST /api/judge/matches/{match_id}/mark-running
```

Dipakai jika Webots sudah dijalankan manual oleh juri.

Response:

```json
{
  "ok": true,
  "status": "RUNNING"
}
```

Alternatif: status RUNNING bisa otomatis diubah ketika backend mendeteksi `live_state.json` berstatus `RUNNING`.

---

## 12.5 Reset Match

```http
POST /api/judge/matches/{match_id}/reset
```

Syarat:

```text
- Role juri atau admin
- Match tidak sedang RUNNING
```

Response:

```json
{
  "ok": true,
  "status": "WAITING_READY",
  "message": "Match reset. Upload dan ready peserta tetap dipertahankan."
}
```

Mode reset:

```text
soft reset:
- Hapus runtime
- Hapus live_state
- Hapus result
- Status kembali READY_FOR_JUDGE jika upload dan ready masih valid

hard reset:
- Hapus upload
- Ready false
- Status kembali WAITING_UPLOAD
```

Untuk API awal, sediakan parameter:

```json
{
  "mode": "soft"
}
```

---

## 12.6 Mark Failed

```http
POST /api/judge/matches/{match_id}/mark-failed
```

Request:

```json
{
  "reason": "Webots crash saat match berjalan"
}
```

Response:

```json
{
  "ok": true,
  "status": "FAILED"
}
```

---

## 12.7 Save Stream URL

```http
POST /api/judge/matches/{match_id}/stream-url
```

Request:

```json
{
  "stream_url": "https://www.youtube.com/embed/xxxx"
}
```

Response:

```json
{
  "ok": true,
  "stream_url": "https://www.youtube.com/embed/xxxx"
}
```

---

# 13. API Match Umum

API ini bisa dipakai oleh peserta dan juri sesuai permission.

## 13.1 Get Live State

```http
GET /api/matches/{match_id}/live-state
```

Response jika ada:

```json
{
  "match_id": 1,
  "match_code": "MATCH-001",
  "status": "RUNNING",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "blue_score": 1,
  "yellow_score": 0,
  "elapsed_seconds": 64.5,
  "remaining_seconds": 115.5,
  "last_event": "GOAL_BLUE"
}
```

Response jika belum running:

```json
{
  "match_id": 1,
  "status": "READY_TO_RUN",
  "blue_score": 0,
  "yellow_score": 0,
  "elapsed_seconds": 0,
  "remaining_seconds": 180
}
```

---

## 13.2 Get Result

```http
GET /api/matches/{match_id}/result
```

Response:

```json
{
  "match_id": 1,
  "match_code": "MATCH-001",
  "status": "FINISHED",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "blue_score": 2,
  "yellow_score": 1,
  "winner_color": "blue",
  "winner_team_name": "Alpha"
}
```

---

## 13.3 Get Events

```http
GET /api/matches/{match_id}/events
```

Response:

```json
[
  {
    "time": 0.0,
    "event": "MATCH_START"
  },
  {
    "time": 42.3,
    "event": "GOAL",
    "team": "blue",
    "blue_score": 1,
    "yellow_score": 0
  }
]
```

---

## 13.4 Watch Match

```http
GET /api/matches/{match_id}/watch
```

Response:

```json
{
  "match_id": 1,
  "code": "MATCH-001",
  "blue_team": "Alpha",
  "yellow_team": "Beta",
  "status": "RUNNING",
  "stream_url": "https://www.youtube.com/embed/xxxx",
  "live_state_url": "/api/matches/1/live-state",
  "events_url": "/api/matches/1/events"
}
```

---

# 14. API Khusus Webots / Internal

API ini tidak wajib dibuka untuk peserta. Digunakan backend untuk debug dan integrasi.

## 14.1 Prepare Match

```http
POST /api/webots/matches/{match_id}/prepare
```

Role:

```text
admin
juri
```

Fungsinya sama dengan Start Match, tetapi lebih teknis.

Response:

```json
{
  "ok": true,
  "current_match_path": "web/runtime/current_match.json",
  "blue_controller": "controllers/rcj_soccer_team_blue/robot1.py",
  "yellow_controller": "controllers/rcj_soccer_team_yellow/robot1.py"
}
```

---

## 14.2 Read Runtime State

```http
GET /api/webots/runtime
```

Response:

```json
{
  "current_match_exists": true,
  "live_state_exists": true,
  "current_match": {
    "match_id": 1,
    "match_code": "MATCH-001",
    "status": "READY_TO_RUN"
  },
  "live_state": {
    "status": "RUNNING",
    "blue_score": 1,
    "yellow_score": 0
  }
}
```

---

## 14.3 Sync Result

```http
POST /api/webots/matches/{match_id}/sync-result
```

Backend membaca:

```text
web/results/match_001/result.json
```

Lalu update database.

Response:

```json
{
  "ok": true,
  "match_status": "FINISHED",
  "blue_score": 2,
  "yellow_score": 1,
  "winner_team_id": 1
}
```

---

# 15. Permission Matrix

| Endpoint          | Admin |  Juri |                 Peserta |
| ----------------- | ----: | ----: | ----------------------: |
| Login             |    Ya |    Ya |                      Ya |
| List users        |    Ya | Tidak |                   Tidak |
| Create user       |    Ya | Tidak |                   Tidak |
| Create team       |    Ya | Tidak |                   Tidak |
| Create match      |    Ya | Tidak |                   Tidak |
| List all matches  |    Ya |    Ya |                   Tidak |
| List own matches  |    Ya | Tidak |                      Ya |
| Upload controller | Tidak | Tidak |                      Ya |
| Ready / Unready   | Tidak | Tidak |                      Ya |
| Start match       |    Ya |    Ya |                   Tidak |
| Reset match       |    Ya |    Ya |                   Tidak |
| Mark failed       |    Ya |    Ya |                   Tidak |
| Save stream URL   |    Ya |    Ya |                   Tidak |
| View live state   |    Ya |    Ya | Ya, jika match miliknya |
| View result       |    Ya |    Ya | Ya, jika match miliknya |
| View events       |    Ya |    Ya | Ya, jika match miliknya |

---

# 16. Validasi Upload Peserta

Untuk MVP, peserta hanya upload:

```text
robot1.py
```

Validasi minimal:

```text
- Nama file harus robot1.py
- Ekstensi .py
- Ukuran maksimal 1 MB
- Bisa di-parse oleh Python AST
- Tidak ada import dilarang
```

Import dilarang awal:

```text
os
sys
subprocess
socket
shutil
pathlib
requests
urllib
http
ftplib
multiprocessing
threading
```

Catatan:

Validasi ini bukan sandbox penuh. Karena tidak menggunakan Docker, tetap gunakan komputer khusus lomba atau user OS non-admin.

---

# 17. Kontrak File Controller ke Webots

Upload peserta akan masuk ke:

```text
web/uploads/match_001/blue/robot1.py
web/uploads/match_001/yellow/robot1.py
```

Saat juri Start Match, file dicopy ke:

```text
controllers/rcj_soccer_team_blue/robot1.py
controllers/rcj_soccer_team_yellow/robot1.py
```

File yang tidak boleh diubah oleh peserta:

```text
controllers/rcj_soccer_team_blue/rcj_soccer_team_blue.py
controllers/rcj_soccer_team_blue/rcj_soccer_robot.py
controllers/rcj_soccer_team_blue/utils.py

controllers/rcj_soccer_team_yellow/rcj_soccer_team_yellow.py
controllers/rcj_soccer_team_yellow/rcj_soccer_robot.py
controllers/rcj_soccer_team_yellow/utils.py

controllers/rcj_soccer_referee_supervisor/
worlds/
scripts/
```

Dengan kontrak ini, peserta hanya mengubah strategi robot, bukan environment lomba.

---

# 18. Halaman Web yang Menggunakan API

## 18.1 Login Page

Memakai:

```text
POST /api/auth/login
```

---

## 18.2 Participant Dashboard

Memakai:

```text
GET /api/participant/matches
```

---

## 18.3 Participant Match Detail

Memakai:

```text
GET  /api/participant/matches/{match_id}
POST /api/participant/matches/{match_id}/upload
POST /api/participant/matches/{match_id}/ready
POST /api/participant/matches/{match_id}/unready
GET  /api/matches/{match_id}/live-state
GET  /api/matches/{match_id}/result
```

---

## 18.4 Judge Dashboard

Memakai:

```text
GET /api/judge/matches
```

---

## 18.5 Judge Match Detail

Memakai:

```text
GET  /api/judge/matches/{match_id}
POST /api/judge/matches/{match_id}/start
POST /api/judge/matches/{match_id}/reset
POST /api/judge/matches/{match_id}/mark-failed
POST /api/judge/matches/{match_id}/stream-url
GET  /api/matches/{match_id}/live-state
GET  /api/matches/{match_id}/events
GET  /api/matches/{match_id}/result
```

---

## 18.6 Watch Page

Memakai:

```text
GET /api/matches/{match_id}/watch
GET /api/matches/{match_id}/live-state
GET /api/matches/{match_id}/events
```

---

# 19. Seed Data untuk Development

Buat file:

```text
web/app/seed.py
```

Tugas:

```text
- Membuat database jika belum ada
- Membuat dummy admin
- Membuat dummy juri
- Membuat team Alpha dan Beta
- Membuat peserta Alpha dan Beta
- Membuat MATCH-001
```

Command:

```bash
cd web
python -m app.seed
```

Output:

```text
Created admin@local.test / admin123
Created juri@local.test / juri123
Created alpha@local.test / alpha123
Created beta@local.test / beta123
Created MATCH-001 Alpha vs Beta
```

---

# 20. Urutan Implementasi API

## Tahap 1 — Auth dan Dummy Data

Target:

```text
- SQLite aktif
- Seed dummy user
- Login bisa
- Role terbaca
```

Endpoint:

```text
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

---

## Tahap 2 — Admin Basic

Target:

```text
- Admin bisa melihat teams
- Admin bisa melihat users
- Admin bisa melihat matches
- Admin bisa membuat match dummy
```

Endpoint:

```text
GET  /api/admin/users
GET  /api/admin/teams
POST /api/admin/teams
POST /api/admin/matches
```

---

## Tahap 3 — Participant Flow

Target:

```text
- Peserta melihat match sendiri
- Peserta upload robot1.py
- Peserta Ready
- Status match berubah otomatis
```

Endpoint:

```text
GET  /api/participant/matches
GET  /api/participant/matches/{match_id}
POST /api/participant/matches/{match_id}/upload
POST /api/participant/matches/{match_id}/ready
POST /api/participant/matches/{match_id}/unready
```

---

## Tahap 4 — Judge Flow

Target:

```text
- Juri melihat match
- Juri start match
- Backend copy controller
- current_match.json dibuat
```

Endpoint:

```text
GET  /api/judge/matches
GET  /api/judge/matches/{match_id}
POST /api/judge/matches/{match_id}/start
POST /api/judge/matches/{match_id}/reset
```

---

## Tahap 5 — Webots Runtime API

Target:

```text
- Backend bisa baca live_state.json
- Backend bisa baca result.json
- Backend bisa sync hasil ke database
```

Endpoint:

```text
GET  /api/matches/{match_id}/live-state
GET  /api/matches/{match_id}/result
GET  /api/matches/{match_id}/events
POST /api/webots/matches/{match_id}/sync-result
```

---

## Tahap 6 — Stream API

Target:

```text
- Juri input link stream
- Peserta bisa buka watch page
```

Endpoint:

```text
POST /api/judge/matches/{match_id}/stream-url
GET  /api/matches/{match_id}/watch
```

---

# 21. Rekomendasi Mode Development

Untuk memudahkan web developer:

## Mode Dummy Tanpa Webots

Buat endpoint debug:

```http
POST /api/dev/matches/{match_id}/fake-live-state
```

Role:

```text
admin
juri
```

Request:

```json
{
  "status": "RUNNING",
  "blue_score": 1,
  "yellow_score": 0,
  "elapsed_seconds": 60,
  "remaining_seconds": 120,
  "last_event": "GOAL_BLUE"
}
```

Endpoint ini menulis:

```text
web/runtime/live_state.json
```

Dengan ini frontend bisa dikembangkan tanpa harus selalu menjalankan Webots.

## Mode Dummy Result

```http
POST /api/dev/matches/{match_id}/fake-result
```

Request:

```json
{
  "blue_score": 2,
  "yellow_score": 1,
  "winner_color": "blue"
}
```

Endpoint ini menulis:

```text
web/results/match_001/result.json
```

Lalu frontend bisa menguji tampilan hasil akhir.

Catatan:

Endpoint `/api/dev/*` hanya aktif saat environment:

```text
APP_ENV=development
```

---

# 22. MVP API Selesai Jika

API dianggap siap untuk pengembangan frontend jika:

```text
- Login dummy berhasil
- Role admin/juri/peserta berjalan
- Admin bisa membuat match
- Peserta bisa melihat match miliknya
- Peserta bisa upload robot1.py
- Peserta bisa Ready
- Juri bisa melihat status upload dan ready
- Juri bisa Start Match
- Start Match menyalin file ke controller Webots
- current_match.json dibuat
- live_state.json bisa dibaca API
- result.json bisa dibaca API
- Stream URL bisa disimpan
```

---

# 23. Rekomendasi Final

Untuk tahap awal, bangun API dengan urutan berikut:

```text
1. Auth dummy
2. Database seed
3. Participant upload dan ready
4. Judge dashboard dan start
5. Webots file bridge
6. Live state API
7. Result sync API
8. Stream URL API
```

Jangan langsung membuat UI kompleks. Pastikan API dan dummy data berjalan dulu, karena setelah itu frontend tinggal mengikuti kontrak endpoint yang sudah jelas.

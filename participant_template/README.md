# Panduan Peserta - Simulasi RCJ Soccer 1v1

Repositori template ini berisi file dan kode contoh yang Anda perlukan untuk memprogram robot soccer Anda. Pada kategori RoboCupJunior (RCJ) Soccer 1v1, Anda hanya mengontrol satu robot (`B1` untuk tim Biru, atau `Y1` untuk tim Kuning).

---

## 1. Struktur Direktori Template

Setelah mengunduh dan mengekstrak template ini, Anda akan menemukan struktur berikut:
* **`worlds/`**: Berisi file dunia Webots (`soccer_1v1_practice.wbt`) untuk pengujian lokal Anda.
* **`controllers/my_robot/`**: Berisi file program utama robot Anda (`robot1.py`). Di sinilah Anda menulis logika pergerakan robot.
* **`rules.md`**: Dokumen aturan dasar simulasi 1v1.

---

## 2. Cara Menjalankan & Menguji Secara Lokal

Untuk menguji algoritma robot Anda di komputer sendiri sebelum mengunggahnya ke server juri:
1. Pastikan Anda telah menginstal **Webots R2025b** dan **Python 3.10+**.
2. Buka aplikasi **Webots**.
3. Buka file dunia practice melalui menu **File** -> **Open World...** -> pilih `worlds/soccer_1v1_practice.wbt` di dalam folder template ini.
4. Ketika simulasi berjalan, robot Anda akan otomatis dikontrol oleh script yang ada di `controllers/my_robot/robot1.py`.
5. Anda dapat mengedit file `controllers/my_robot/robot1.py` menggunakan teks editor pilihan Anda (seperti VS Code atau Notepad++).
6. Setelah melakukan pengeditan dan menyimpan file, tekan tombol **Reset Simulation** di Webots untuk menerapkan perubahan dan menguji ulang.

---

## 3. Struktur Kode Kontroler (`robot1.py`)

Kontroler robot Anda didefinisikan sebagai kelas `MyRobot1` yang mewarisi kelas base `RCJSoccerRobot`. Berikut adalah kerangka dasar kode:

```python
import math
from rcj_soccer_robot import RCJSoccerRobot, TIME_STEP

class MyRobot1(RCJSoccerRobot):
    def run(self):
        while self.robot.step(TIME_STEP) != -1:
            if self.is_new_data():
                # Dapatkan data terbaru dari supervisor pertandingan
                data = self.get_new_data()
                
                # Baca data sensor bola
                if self.is_new_ball_data():
                    ball_data = self.get_new_ball_data()
                    ball_vector = ball_data["direction"] # Vektor arah bola [x, y, z] relative terhadap robot
                    strength = ball_data["strength"]     # Kekuatan sinyal (jarak ke bola)
                    
                    # Logika pergerakan Anda di sini...
                    left_speed = 10
                    right_speed = 10
                else:
                    # Bola tidak terdeteksi, berputar untuk mencari
                    left_speed = 6
                    right_speed = -6
                
                # Atur kecepatan ke motor roda
                self.left_motor.setVelocity(left_speed)
                self.right_motor.setVelocity(right_speed)
```

---

## 4. Referensi API `RCJSoccerRobot`

Kelas base `RCJSoccerRobot` menyediakan beberapa fungsi pembantu untuk membaca sensor dan mengontrol roda:

### Sensor Bola (Infrared Receiver)
* **`self.is_new_ball_data() -> bool`**: Mengembalikan `True` jika ada data pembacaan bola baru.
* **`self.get_new_ball_data() -> dict`**: Membaca data arah dan kekuatan sinyal bola.
  * Struktur data yang dikembalikan:
    ```python
    {
        "direction": [x, y, z],  # Vektor arah bola relatif terhadap robot
        "strength": float        # Kekuatan sinyal (semakin tinggi jika dekat)
    }
    ```

### Sensor Posisi & Navigasi (GPS & Compass)
* **`self.get_gps_coordinates() -> [x, y]`**: Mengembalikan koordinat posisi robot di lapangan simulasi.
* **`self.get_compass_heading() -> float`**: Mengembalikan arah hadap robot dalam satuan radian (0 berarti lurus menghadap gawang lawan).

### Sensor Jarak (Sonar / Distance Sensor)
* **`self.get_sonar_values() -> dict`**: Membaca nilai dari 4 sensor jarak yang terpasang di sekeliling robot.
  * Struktur data yang dikembalikan:
    ```python
    {
        "left": float,
        "right": float,
        "front": float,
        "back": float
    }
    ```

### Aktuator (Motor Roda)
* **`self.left_motor.setVelocity(speed)`**: Mengatur kecepatan roda kiri (kecepatan sudut dalam radian per detik, batas maksimum teoritis sekitar 10.0).
* **`self.right_motor.setVelocity(speed)`**: Mengatur kecepatan roda kanan.

---

## 5. Batasan & Validasi Kode (PENTING)

Saat Anda mengunggah program ke sistem juri, sistem akan menjalankan validasi ketat demi keamanan server dan keadilan pertandingan:

1. **Batas Ukuran File**: File program Anda **maksimal berukuran 1MB**.
2. **Nama File Utama**: File yang diunggah harus bernama tepat **`robot1.py`** dan berisi kelas **`MyRobot1`**.
3. **Pustaka (Libraries) yang Dilarang**:
   Demi keamanan sandbox simulasi, program Anda **TIDAK boleh mengimpor** pustaka-pustaka berikut:
   * `os`
   * `sys`
   * `subprocess`
   * `socket`
   * `shutil`
   * `pathlib`
   * `requests`
   * `urllib`
   * `http`
   * `ftplib`
   * `multiprocessing`
   * `threading`
   
   *Catatan: Impor standar seperti `math`, `json`, dan `random` diperbolehkan.*

---

## 6. Prosedur Pengunggahan ke Sistem Kompetisi

1. Masuk ke halaman dashboard peserta menggunakan akun tim Anda.
2. Buka halaman ruangan pertandingan Anda.
3. Unggah file `robot1.py` Anda.
4. Tunggu sistem selesai memvalidasi sintaksis kode dan memindai pustaka berbahaya.
5. Jika status berubah menjadi **VALID**, tekan tombol **Set READY** untuk mengunci submission Anda.
6. Setelah kedua tim mengunci status READY, juri dapat memulai pertandingan Anda!

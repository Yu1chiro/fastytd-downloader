# YouTube & Spotify Downloader CLI

Downloader berbasis terminal (macOS, Windows, Linux) dengan tampilan interaktif.

- **YouTube**: video MP4 (720p / kualitas tertinggi), audio MP3, audio WAV, single maupun playlist
- **Spotify**: download 1 lagu (single) atau semua lagu dalam playlist / album (bulk) sebagai MP3 / WAV
- Progress bar berwarna, pilihan folder tujuan, dan FFmpeg sudah disediakan otomatis (tidak perlu install manual)

> **Catatan Spotify:** audio tidak diunduh langsung dari Spotify (dilindungi DRM). Program membaca daftar lagu (artis + judul) dari Spotify, lalu mencari dan mengunduh audionya dari YouTube.

---

## 1. Install Python (lewati jika sudah punya)

Cek dulu apakah Python sudah terpasang (disarankan **Python 3.10 atau lebih baru**):

```bash
python --version
```

Jika di macOS / Linux perintah di atas tidak ada, coba:

```bash
python3 --version
```

Jika belum terpasang, install versi terbaru sesuai sistem operasi kamu.

### Windows

Buka **PowerShell** atau **Command Prompt**, lalu jalankan:

```powershell
winget install -e --id Python.Python.3.14
```

Tutup lalu buka ulang terminal, kemudian cek:

```powershell
py --version
```

> Jika `winget` tidak tersedia, download installer dari https://www.python.org/downloads/ dan **centang "Add python.exe to PATH"** saat instalasi.

### macOS

Pakai [Homebrew](https://brew.sh):

```bash
brew install python
```

Belum punya Homebrew? Install dulu:

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### Linux

**Ubuntu / Debian**

```bash
sudo apt update && sudo apt install -y python3 python3-pip python3-venv
```

Ingin versi Python yang lebih baru di Ubuntu? Pakai PPA deadsnakes:

```bash
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update
sudo apt install -y python3.14 python3.14-venv
```

**Fedora**

```bash
sudo dnf install -y python3 python3-pip
```

**Arch / Manjaro**

```bash
sudo pacman -S --noconfirm python python-pip
```

---

## 2. Download project

```bash
git clone https://github.com/<username>/<nama-repo>.git
cd <nama-repo>
```

> Ganti `<username>` dan `<nama-repo>` sesuai repository ini. Belum punya Git? Klik **Code → Download ZIP** di halaman GitHub, ekstrak, lalu buka foldernya di terminal.

---

## 3. Install library

Ada dua cara, pilih salah satu.

### Cara A: Otomatis (paling mudah)

Langsung jalankan `python main.py`. Saat pertama kali dijalankan, library yang kurang akan di-install otomatis.

### Cara B: Manual

**Windows**

```powershell
py -m pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m pip install -r requirements.txt
```

Library yang dipasang: `yt-dlp`, `rich`, `questionary`, `pyfiglet`, `imageio-ffmpeg`.

#### (Opsional) Pakai virtual environment

Disarankan jika Python kamu menolak `pip install` dengan pesan *externally-managed-environment*.

**Windows**

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## 4. Cara pakai

### Mode interaktif (pakai menu panah ↑/↓ lalu Enter)

**Windows**

```powershell
py main.py
```

**macOS / Linux**

```bash
python3 main.py
```

Alur menu: pilih sumber (**YouTube** / **Spotify**) → pilih mode (**bulk playlist** / **single**) → tempel URL → pilih format → pilih folder tujuan.

### Mode command line

| Flag | Fungsi |
|------|--------|
| `-u`, `--url` | Link YouTube atau Spotify (wajib) |
| `-s`, `--single` | Download 1 video / 1 lagu |
| `--all` | Download semua isi playlist (YouTube) atau playlist / album (Spotify) |
| `-e`, `--mp3` | Format MP3 |
| `-a`, `--wav` | Format WAV (lossless) |
| `-b`, `--best` | Video resolusi tertinggi (YouTube) |
| `-d`, `--dir` | Folder penyimpanan manual |

**Contoh YouTube**

```bash
# 1 video, kualitas tertinggi
python main.py -u "https://youtu.be/XXXX" -s -b

# 1 video jadi MP3
python main.py -u "https://youtu.be/XXXX" -s -e

# seluruh playlist jadi MP3
python main.py -u "https://www.youtube.com/playlist?list=XXXX" --all -e
```

**Contoh Spotify**

```bash
# 1 lagu (MP3)
python main.py -u "https://open.spotify.com/track/XXXX" -s

# semua lagu dalam playlist (MP3)
python main.py -u "https://open.spotify.com/playlist/XXXX" --all

# semua lagu dalam album (WAV)
python main.py -u "https://open.spotify.com/album/XXXX" --all -a

# simpan ke folder tertentu
python main.py -u "https://open.spotify.com/track/XXXX" -s -d "~/Music"
```

> Di Windows ganti `python` dengan `py` jika perlu. Link Spotify otomatis dikenali; format Spotify hanya MP3 (default) atau WAV (`-a`).

Hasil download disimpan di folder **`YT Source`** (di sebelah `main.py`). Playlist / album Spotify disimpan dalam subfolder sesuai nama playlist-nya.

---

## 5. Troubleshooting

**Download YouTube gagal / error dari yt-dlp**
YouTube sering berubah. Update yt-dlp:

```bash
python -m pip install --upgrade yt-dlp
```

**`python` tidak dikenali (Windows)**
Pakai `py main.py`, atau install ulang Python dan centang *Add python.exe to PATH*.

**`externally-managed-environment` (macOS Homebrew / Linux)**
Pakai virtual environment (lihat bagian 3), atau:

```bash
python3 -m pip install -r requirements.txt --break-system-packages
```

**Playlist Spotify tidak lengkap**
Untuk playlist besar, Spotify hanya membagikan ±100 lagu pertama. Playlist private dan link pendek `spotify.link/...` tidak didukung; gunakan link dari `open.spotify.com`.

**Lagu Spotify yang terunduh bukan versi yang diinginkan**
Audio dicari lewat YouTube berdasarkan "artis - judul", jadi hasilnya bisa berbeda dari versi di Spotify.

---

## Disclaimer

Project ini dibuat untuk keperluan belajar dan penggunaan pribadi. Pastikan kamu menghormati hak cipta serta Terms of Service YouTube dan Spotify. Segala penggunaan menjadi tanggung jawab masing-masing pengguna.

---

Author: **Hiro** - 2026
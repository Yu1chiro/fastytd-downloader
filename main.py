#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YouTube Downloader CLI - by Hiro (2026)

Cara pakai (macOS & Windows, cukup satu perintah):
    python main.py                      -> mode interaktif
    python main.py -u <URL> -s -b       -> mode command line (YouTube)
    python main.py -u <URL Spotify> -s  -> 1 lagu Spotify (MP3)
    python main.py -u <URL Spotify> --all -a
                                        -> semua lagu playlist/album Spotify (WAV)

Spotify: lagu tidak diunduh dari Spotify (DRM), tetapi daftar lagunya dibaca dari
Spotify lalu audionya dicari & diunduh dari YouTube.

Hasil download disimpan di folder "YT Source" (di sebelah main.py). Subfolder yang
dibuat user di dalamnya otomatis muncul sebagai pilihan (pakai panah atas/bawah).

Saat pertama kali dijalankan, semua library yang dibutuhkan (yt-dlp, rich,
questionary, pyfiglet, imageio-ffmpeg) akan di-install otomatis. FFmpeg juga
disediakan otomatis lewat imageio-ffmpeg, jadi tidak perlu install manual.
"""

import os
import re
import sys
import json
import shutil
import argparse
import importlib
import subprocess
import urllib.request

# ---------------------------------------------------------------------------
# 1. Pastikan terminal Windows/macOS bisa menampilkan karakter Unicode
# ---------------------------------------------------------------------------
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# ---------------------------------------------------------------------------
# 2. Auto-install dependensi yang belum ada
# ---------------------------------------------------------------------------
DEPENDENSI = {
    "yt_dlp": "yt-dlp",
    "rich": "rich",
    "questionary": "questionary",
    "pyfiglet": "pyfiglet",
    "imageio_ffmpeg": "imageio-ffmpeg",
}


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FOLDER_UTAMA = os.path.join(BASE_DIR, "YT Source")  # lokasi simpan lagu/video
FILE_REQ = os.path.join(BASE_DIR, "requirements.txt")


def _pip_install(paket, ekstra=None):
    perintah = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
    if ekstra:
        perintah += ekstra
    perintah += paket
    return subprocess.call(perintah) == 0


def pastikan_dependensi():
    hilang = []
    for modul, paket in DEPENDENSI.items():
        try:
            importlib.import_module(modul)
        except ImportError:
            hilang.append(paket)

    if not hilang:
        return

    print(f"[SETUP] Menginstall library yang dibutuhkan: {', '.join(hilang)}")
    print("[SETUP] Mohon tunggu, hanya dilakukan sekali...\n")

    # Pakai requirements.txt jika ada di sebelah main.py, kalau tidak pakai daftar di atas
    target = ["-r", FILE_REQ] if os.path.isfile(FILE_REQ) else hilang

    # Coba beberapa cara (Python bawaan Homebrew/Linux kadang menolak pip biasa)
    berhasil = (
        _pip_install(target)
        or _pip_install(target, ["--user"])
        or _pip_install(target, ["--break-system-packages"])
    )

    if not berhasil:
        print("\n[ERROR] Gagal menginstall library otomatis.")
        print("Jalankan manual perintah berikut lalu ulangi:")
        print(f"    {sys.executable} -m pip install {' '.join(target)}")
        sys.exit(1)

    importlib.invalidate_caches()
    print("[SETUP] Instalasi selesai.\n")


pastikan_dependensi()

import pyfiglet  # noqa: E402
import questionary  # noqa: E402
import yt_dlp  # noqa: E402
from rich.console import Console  # noqa: E402
from rich.panel import Panel  # noqa: E402
from rich.text import Text  # noqa: E402
from rich.markup import escape  # noqa: E402
from rich.progress import (  # noqa: E402
    Progress,
    SpinnerColumn,
    TextColumn,
    BarColumn,
    TaskProgressColumn,
    TransferSpeedColumn,
    TimeRemainingColumn,
)

console = Console()


# ---------------------------------------------------------------------------
# 3. Utilitas
# ---------------------------------------------------------------------------
def cari_ffmpeg():
    """Pakai ffmpeg sistem jika ada, kalau tidak pakai yang dibawa imageio-ffmpeg."""
    sistem = shutil.which("ffmpeg")
    if sistem:
        return sistem
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def tampilkan_banner():
    raw_banner = pyfiglet.figlet_format("YT Downloader", font="slant")
    console.print(Text(raw_banner, style="bold cyan"))

    info_text = Text("Welcome to YouTube Downloader CLI\n", style="italic white")
    info_text.append("Created as a fun project by ", style="white")
    info_text.append("Hiro\n", style="bold yellow")
    info_text.append("Author: Hiro - 2026", style="dim white")

    console.print(Panel(info_text, border_style="cyan", expand=False, padding=(1, 2)))
    console.print()


class PelacakProgress:
    """Progress bar berwarna (aman di Windows & macOS) untuk hook yt-dlp."""

    def __init__(self):
        self.progress = Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("{task.fields[nama]}", style="bold cyan", markup=False),
            BarColumn(bar_width=25, complete_style="yellow", finished_style="green"),
            TaskProgressColumn(style="bold green"),
            TransferSpeedColumn(),
            TimeRemainingColumn(),
            console=console,
        )
        self.tugas = {}

    def __enter__(self):
        self.progress.start()
        return self

    def __exit__(self, *args):
        self.progress.stop()

    @staticmethod
    def _nama_pendek(path):
        nama = os.path.basename(path or "download")
        return nama if len(nama) <= 32 else nama[:29] + "..."

    def hook(self, d):
        kunci = d.get("filename") or d.get("info_dict", {}).get("id", "x")

        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or None
            sudah = d.get("downloaded_bytes", 0)
            if kunci not in self.tugas:
                self.tugas[kunci] = self.progress.add_task(
                    "", nama=self._nama_pendek(kunci), total=total
                )
            self.progress.update(self.tugas[kunci], completed=sudah, total=total)

        elif d["status"] == "finished":
            if kunci in self.tugas:
                tugas = self.progress.tasks[self.tugas[kunci]]
                total = tugas.total or d.get("downloaded_bytes", 0) or 1
                self.progress.update(self.tugas[kunci], completed=total, total=total)

    def hook_postprocess(self, d):
        if d["status"] == "started":
            self.progress.console.print("[bold cyan]⚙  Memproses file (konversi/merge)...[/bold cyan]")


# ---------------------------------------------------------------------------
# 4. Proses download
# ---------------------------------------------------------------------------
def terapkan_format(opsi, tipe_file):
    """Isi opsi yt-dlp sesuai tipe file (dipakai YouTube & Spotify)."""
    if tipe_file == "mp3":
        opsi.update({
            "format": "bestaudio/best",
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        })
    elif tipe_file == "wav":
        opsi.update({
            "format": "bestaudio/best",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "wav"}],
        })
    elif tipe_file == "video_best":
        opsi.update({
            "format": "bv*[ext=mp4]+ba[ext=m4a]/bv*+ba/b",
            "merge_output_format": "mp4",
        })
    else:  # video_720
        opsi.update({
            "format": "bv*[height<=720][ext=mp4]+ba[ext=m4a]/bv*[height<=720]+ba/b[height<=720]/b",
            "merge_output_format": "mp4",
        })


def proses_download(url, is_playlist, tipe_file, lokasi_folder):
    os.makedirs(lokasi_folder, exist_ok=True)

    pelacak = PelacakProgress()

    opsi = {
        "outtmpl": os.path.join(lokasi_folder, "%(title)s.%(ext)s"),
        "noplaylist": not is_playlist,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "ignoreerrors": bool(is_playlist),  # 1 video gagal tidak menghentikan playlist
        "progress_hooks": [pelacak.hook],
        "postprocessor_hooks": [pelacak.hook_postprocess],
    }

    ffmpeg_path = cari_ffmpeg()
    if ffmpeg_path:
        opsi["ffmpeg_location"] = ffmpeg_path
    elif tipe_file != "video_720_noffmpeg":
        console.print(
            "[bold yellow][PERINGATAN][/bold yellow] FFmpeg tidak ditemukan, "
            "hasil mungkin tidak bisa digabung/dikonversi."
        )

    terapkan_format(opsi, tipe_file)

    console.print("\n[bold cyan][INFO][/bold cyan] Connecting to YouTube...")
    console.print(f"[bold cyan][INFO][/bold cyan] Saving to: [yellow]{escape(lokasi_folder)}[/yellow]\n")

    try:
        with pelacak:
            with yt_dlp.YoutubeDL(opsi) as ydl:
                info = ydl.extract_info(url, download=True)

        if not info:
            console.print("\n[bold red]❌ Download gagal:[/bold red] tidak ada data yang berhasil diambil.")
            return

        if info.get("_type") == "playlist":
            entri = [e for e in (info.get("entries") or []) if e]
            judul = f"Playlist: {info.get('title', 'Unknown Playlist')} ({len(entri)} video)"
            channel = info.get("uploader") or (entri[0].get("uploader") if entri else None) or "Unknown Channel"
        else:
            judul = info.get("title", "Unknown Title")
            channel = info.get("uploader", "Unknown Channel")

        teks_resi = (
            f"[bold white]Title:[/bold white] [cyan]{escape(str(judul))}[/cyan]\n"
            f"[bold white]Channel:[/bold white] [cyan]{escape(str(channel))}[/cyan]\n"
            f"[bold white]Format:[/bold white] [yellow]{tipe_file.upper()}[/yellow]\n"
            f"[bold white]Saved In:[/bold white] [green]{escape(lokasi_folder)}[/green]"
        )
        console.print()
        console.print(Panel(
            teks_resi,
            title="[bold green]🎉 SUCCESS - EXCLUSIVE RECEIPT[/bold green]",
            border_style="green",
            expand=False,
        ))

    except yt_dlp.utils.DownloadError as e:
        console.print(f"\n[bold red]❌ ERROR DOWNLOAD DARI YOUTUBE:[/bold red]\nDetail: {escape(str(e))}")
        console.print(
            "\n[bold yellow][TIPS][/bold yellow] Coba update yt-dlp:\n"
            f"    {escape(sys.executable)} -m pip install --upgrade yt-dlp"
        )
    except Exception as e:
        console.print(f"\n[bold red]❌ ERROR SISTEM:[/bold red] Terjadi kesalahan.\nDetail: {escape(str(e))}")


# ---------------------------------------------------------------------------
# 4b. Spotify (baca daftar lagu dari Spotify -> cari & unduh audio di YouTube)
# ---------------------------------------------------------------------------
SPOTIFY_RE = re.compile(
    r"(?:open\.spotify\.com/(?:intl-[a-zA-Z-]+/)?|spotify:)(track|playlist|album)[/:]([A-Za-z0-9]{22})"
)
_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def parse_url_spotify(url):
    """Return (jenis, id) -> jenis: 'track' | 'playlist' | 'album', atau None jika bukan link Spotify valid."""
    m = SPOTIFY_RE.search(url or "")
    return (m.group(1), m.group(2)) if m else None


def _http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": _UA, "Accept-Language": "en-US,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _rapikan(teks):
    return " ".join(str(teks or "").replace("\u00a0", " ").split())


def _cari_dict_dengan_kunci(obj, kunci):
    """Cari dict pertama (rekursif) yang punya kunci tertentu."""
    if isinstance(obj, dict):
        if kunci in obj:
            return obj
        for v in obj.values():
            hasil = _cari_dict_dengan_kunci(v, kunci)
            if hasil is not None:
                return hasil
    elif isinstance(obj, list):
        for v in obj:
            hasil = _cari_dict_dengan_kunci(v, kunci)
            if hasil is not None:
                return hasil
    return None


def _ambil_next_data(jenis, id_spotify):
    html = _http_get(f"https://open.spotify.com/embed/{jenis}/{id_spotify}")
    m = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not m:
        raise RuntimeError("Struktur halaman Spotify tidak dikenali (mungkin Spotify mengubah format).")
    return json.loads(m.group(1))


def ambil_metadata_spotify(jenis, id_spotify):
    """
    Baca judul & artis lagu dari Spotify tanpa API key.
    Return: {"jenis": ..., "nama": ..., "lagu": [{"artis": ..., "judul": ...}, ...]}
    """
    if jenis == "track":
        try:
            data = _ambil_next_data(jenis, id_spotify)
            ent = _cari_dict_dengan_kunci(data, "artists")
            if ent:
                judul = _rapikan(ent.get("name") or ent.get("title"))
                artis = ", ".join(
                    _rapikan(a.get("name")) for a in ent["artists"] if isinstance(a, dict) and a.get("name")
                )
                if judul:
                    return {"jenis": jenis, "nama": judul, "lagu": [{"artis": artis, "judul": judul}]}
        except Exception:
            pass  # lanjut ke fallback oEmbed

        # Fallback: oEmbed resmi (hanya memberi judul lagu, tanpa artis)
        data = json.loads(_http_get(
            f"https://open.spotify.com/oembed?url=https://open.spotify.com/track/{id_spotify}"
        ))
        judul = _rapikan(data.get("title"))
        if not judul:
            raise RuntimeError("Data lagu tidak ditemukan.")
        return {"jenis": jenis, "nama": judul, "lagu": [{"artis": "", "judul": judul}]}

    # playlist / album
    data = _ambil_next_data(jenis, id_spotify)
    ent = _cari_dict_dengan_kunci(data, "trackList")
    if not ent:
        raise RuntimeError("Daftar lagu tidak ditemukan (playlist private/kosong?).")

    lagu = []
    for t in ent.get("trackList") or []:
        judul = _rapikan(t.get("title"))
        if judul:
            lagu.append({"artis": _rapikan(t.get("subtitle")), "judul": judul})

    nama = _rapikan(ent.get("name") or ent.get("title")) or ("Spotify " + jenis.capitalize())
    return {"jenis": jenis, "nama": nama, "lagu": lagu}


def proses_spotify(url, is_playlist, tipe_file, lokasi_folder):
    ref = parse_url_spotify(url)
    if not ref:
        console.print(
            "\n[bold red]❌ Link Spotify tidak valid.[/bold red] "
            "Gunakan link dari open.spotify.com (track / playlist / album)."
        )
        return
    jenis, id_spotify = ref

    if not is_playlist and jenis != "track":
        console.print(
            "\n[bold red]❌ Mode single hanya untuk link lagu[/bold red] (open.spotify.com/track/...).\n"
            "Untuk playlist/album gunakan mode playlist (--all)."
        )
        return
    if is_playlist and jenis == "track":
        console.print("[bold yellow][INFO][/bold yellow] Link ini adalah 1 lagu, jadi hanya 1 lagu yang diunduh.")

    if tipe_file not in ("mp3", "wav"):
        tipe_file = "mp3"  # Spotify = audio saja

    console.print("\n[bold cyan][INFO][/bold cyan] Membaca data dari Spotify...")
    try:
        meta = ambil_metadata_spotify(jenis, id_spotify)
    except Exception as e:
        console.print(f"\n[bold red]❌ Gagal membaca data Spotify:[/bold red] {escape(str(e))}")
        return

    daftar = meta["lagu"]
    if not daftar:
        console.print("\n[bold red]❌ Tidak ada lagu yang ditemukan di link tersebut.[/bold red]")
        return

    if jenis != "track":
        sub = bersihkan_nama_folder(meta["nama"]) or jenis
        lokasi_folder = os.path.join(lokasi_folder, sub)
        if len(daftar) >= 100:
            console.print(
                "[bold yellow][INFO][/bold yellow] Spotify hanya membagikan ±100 lagu pertama "
                "untuk playlist besar, jadi sisanya mungkin tidak ikut terunduh."
            )
    os.makedirs(lokasi_folder, exist_ok=True)

    console.print(f"[bold cyan][INFO][/bold cyan] {escape(meta['nama'])} - {len(daftar)} lagu")
    console.print(f"[bold cyan][INFO][/bold cyan] Saving to: [yellow]{escape(lokasi_folder)}[/yellow]\n")

    ffmpeg_path = cari_ffmpeg()
    if not ffmpeg_path:
        console.print(
            "[bold yellow][PERINGATAN][/bold yellow] FFmpeg tidak ditemukan, "
            "hasil mungkin tidak bisa dikonversi ke MP3/WAV."
        )

    pelacak = PelacakProgress()
    berhasil, gagal = [], []

    try:
        with pelacak:
            for i, lagu in enumerate(daftar, 1):
                label = f"{lagu['artis']} - {lagu['judul']}" if lagu["artis"] else lagu["judul"]
                pelacak.progress.console.print(
                    f"[bold cyan][{i}/{len(daftar)}][/bold cyan] {escape(label)}"
                )

                nama_file = yt_dlp.utils.sanitize_filename(label)[:150] or f"lagu_{i}"
                opsi = {
                    "outtmpl": os.path.join(lokasi_folder, nama_file.replace("%", "%%") + ".%(ext)s"),
                    "noplaylist": True,
                    "quiet": True,
                    "no_warnings": True,
                    "noprogress": True,
                    "progress_hooks": [pelacak.hook],
                    "postprocessor_hooks": [pelacak.hook_postprocess],
                }
                if ffmpeg_path:
                    opsi["ffmpeg_location"] = ffmpeg_path
                terapkan_format(opsi, tipe_file)

                try:
                    with yt_dlp.YoutubeDL(opsi) as ydl:
                        info = ydl.extract_info(f"ytsearch1:{label} audio", download=True)
                    hasil = [e for e in (info or {}).get("entries") or [] if e]
                    if hasil:
                        berhasil.append(label)
                    else:
                        gagal.append(label)
                except yt_dlp.utils.DownloadError as e:
                    pelacak.progress.console.print(f"[bold red]   ✗ Gagal:[/bold red] {escape(str(e)[:120])}")
                    gagal.append(label)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Dibatalkan oleh pengguna.[/bold yellow]")

    teks_resi = (
        f"[bold white]Source:[/bold white] [cyan]Spotify {jenis} - {escape(meta['nama'])}[/cyan]\n"
        f"[bold white]Berhasil:[/bold white] [green]{len(berhasil)}[/green] / {len(daftar)} lagu\n"
        f"[bold white]Format:[/bold white] [yellow]{tipe_file.upper()}[/yellow]\n"
        f"[bold white]Saved In:[/bold white] [green]{escape(lokasi_folder)}[/green]"
    )
    if gagal:
        teks_resi += f"\n[bold white]Gagal ({len(gagal)}):[/bold white]\n" + "\n".join(
            f"  [red]- {escape(g)}[/red]" for g in gagal
        )
    console.print()
    console.print(Panel(
        teks_resi,
        title="[bold green]🎉 SPOTIFY - EXCLUSIVE RECEIPT[/bold green]",
        border_style="green" if not gagal else "yellow",
        expand=False,
    ))


def alur_spotify(style):
    """Menu interaktif untuk Spotify."""
    pilihan_mode = questionary.select(
        "Pilih mode download Spotify:",
        choices=[
            "1. Download semua lagu dari playlist / album (bulk)",
            "2. Download 1 lagu (Single Track)",
        ],
        style=style,
    ).ask()
    if not pilihan_mode:
        return
    is_playlist = pilihan_mode.startswith("1")

    url_target = (questionary.text("Spotify URL:", style=style).ask() or "").strip()
    ref = parse_url_spotify(url_target)
    if not ref:
        console.print("[bold red]Link Spotify tidak valid (pakai link open.spotify.com).[/bold red]")
        return
    if is_playlist and ref[0] == "track":
        console.print("[bold red]Itu link 1 lagu. Pilih mode 'Download 1 lagu', atau pakai link playlist/album.[/bold red]")
        return
    if not is_playlist and ref[0] != "track":
        console.print("[bold red]Itu link playlist/album. Pilih mode bulk, atau pakai link 1 lagu.[/bold red]")
        return

    pilihan_tipe = questionary.select(
        "Tipe file audio?",
        choices=["1. Audio MP3", "2. Audio WAV (Kualitas Jernih / Lossless)"],
        style=style,
    ).ask()
    if not pilihan_tipe:
        return
    tipe_file = "mp3" if pilihan_tipe.startswith("1") else "wav"

    lokasi_folder = pilih_folder(style)
    if not lokasi_folder:
        console.print("[bold red]Proses dibatalkan.[/bold red]")
        return

    proses_spotify(url_target, is_playlist, tipe_file, lokasi_folder)


# ---------------------------------------------------------------------------
# 5. Pemilih folder (otomatis mendeteksi subfolder di dalam "YT Source")
# ---------------------------------------------------------------------------
def daftar_subfolder():
    """Semua folder di dalam YT Source (dibaca ulang setiap kali menu dibuka)."""
    try:
        return sorted(
            (d for d in os.listdir(FOLDER_UTAMA)
             if os.path.isdir(os.path.join(FOLDER_UTAMA, d)) and not d.startswith(".")),
            key=str.lower,
        )
    except OSError:
        return []


def bersihkan_nama_folder(nama):
    terlarang = '<>:"/\\|?*'
    return "".join(c for c in nama if c not in terlarang).strip().strip(".")


def pilih_folder(style):
    """Menu panah atas/bawah. Return path folder tujuan, atau None jika dibatalkan."""
    os.makedirs(FOLDER_UTAMA, exist_ok=True)

    while True:
        pilihan = [questionary.Choice(title="📂 YT Source (folder utama)", value=FOLDER_UTAMA)]
        for nama in daftar_subfolder():
            pilihan.append(questionary.Choice(
                title=f"📁 YT Source / {nama}",
                value=os.path.join(FOLDER_UTAMA, nama),
            ))
        pilihan.append(questionary.Choice(title="➕ Buat folder baru di dalam YT Source", value="__baru__"))
        pilihan.append(questionary.Choice(title="✏️  Masukkan rute folder manual", value="__manual__"))

        hasil = questionary.select(
            "Pilih folder tujuan download (↑/↓ lalu Enter):",
            choices=pilihan,
            style=style,
        ).ask()

        if hasil is None:
            return None

        if hasil == "__baru__":
            nama = bersihkan_nama_folder(
                questionary.text("Nama folder baru:", style=style).ask() or ""
            )
            if not nama:
                console.print("[bold red]Nama folder tidak valid.[/bold red]")
                continue
            path_baru = os.path.join(FOLDER_UTAMA, nama)
            os.makedirs(path_baru, exist_ok=True)
            return path_baru

        if hasil == "__manual__":
            rute = questionary.path("Masukkan rute tujuan download:", style=style).ask()
            if not rute or not rute.strip():
                console.print("[bold red]Rute folder tidak boleh kosong.[/bold red]")
                continue
            path_manual = os.path.abspath(os.path.expanduser(rute.strip().strip('"')))
            if not os.path.exists(path_manual):
                buat = questionary.confirm(
                    f"Folder '{path_manual}' belum ada. Buat baru?", style=style
                ).ask()
                if not buat:
                    continue
            return path_manual

        return hasil


# ---------------------------------------------------------------------------
# 6. Mode interaktif
# ---------------------------------------------------------------------------
def mode_interaktif():
    custom_style = questionary.Style([
        ("qmark", "fg:#00ffff bold"),
        ("question", "bold"),
        ("answer", "fg:#ffff00 bold"),
        ("pointer", "fg:#00ffff bold"),
        ("highlighted", "fg:#00ffff bold"),
        ("selected", "fg:#00ffff"),
    ])

    pilihan_sumber = questionary.select(
        "Pilih sumber download:",
        choices=["1. YouTube", "2. Spotify (audio dicari via YouTube)"],
        style=custom_style,
    ).ask()
    if not pilihan_sumber:
        return
    if pilihan_sumber.startswith("2"):
        alur_spotify(custom_style)
        return

    pilihan_mode = questionary.select(
        "Pilih mode download:",
        choices=[
            "1. Download by bulk playlist",
            "2. Download 1 persatu (Single Video)",
        ],
        style=custom_style,
    ).ask()
    if not pilihan_mode:
        return

    is_playlist = pilihan_mode.startswith("1")

    url_target = (questionary.text("Youtube URL:", style=custom_style).ask() or "").strip()
    if not url_target:
        console.print("[bold red]URL cannot be empty.[/bold red]")
        return

    pilihan_tipe = questionary.select(
        "Tipe file & kualitas download?",
        choices=[
            "1. Video MP4 - Kualitas Normal (720p)",
            "2. Video MP4 - Kualitas Asli/Tertinggi (Bisa 1080p, 4K, dst)",
            "3. Audio MP3",
            "4. Audio WAV (Kualitas Jernih / Lossless)",
        ],
        style=custom_style,
    ).ask()
    if not pilihan_tipe:
        return

    if pilihan_tipe.startswith("1"):
        tipe_file = "video_720"
    elif pilihan_tipe.startswith("2"):
        tipe_file = "video_best"
    elif pilihan_tipe.startswith("3"):
        tipe_file = "mp3"
    else:
        tipe_file = "wav"

    lokasi_folder = pilih_folder(custom_style)
    if not lokasi_folder:
        console.print("[bold red]Proses dibatalkan.[/bold red]")
        return

    proses_download(url_target, is_playlist, tipe_file, lokasi_folder)


# ---------------------------------------------------------------------------
# 7. Mode command line
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(
        description="YouTube Downloader CLI",
        epilog="example : python main.py -u https://youtu.be/XXX -s -b",
    )
    parser.add_argument("-u", "--url", type=str, help="Link / URL YouTube atau Spotify target")
    parser.add_argument("-s", "--single", action="store_true", help="Set mode download ke Single (1 video / 1 lagu)")
    parser.add_argument("--all", action="store_true", dest="playlist", help="Set mode download ke Bulk/Playlist (juga playlist/album Spotify)")
    parser.add_argument("-e", "--mp3", action="store_true", help="Download dalam format MP3")
    parser.add_argument("-a", "--wav", action="store_true", help="Download dalam format WAV (Lossless)")
    parser.add_argument("-b", "--best", action="store_true", help="Download Video Resolusi Tertinggi (Best Quality)")
    parser.add_argument("-d", "--dir", type=str, help="Tentukan rute folder penyimpanan manual")

    if len(sys.argv) == 1:
        tampilkan_banner()
        mode_interaktif()
        return

    args = parser.parse_args()

    if not args.url:
        console.print("[bold red]❌ ERROR: Anda harus memasukkan URL menggunakan flag -u[/bold red]")
        return

    if args.wav:
        tipe_file = "wav"
    elif args.mp3:
        tipe_file = "mp3"
    elif args.best:
        tipe_file = "video_best"
    else:
        tipe_file = "video_720"

    if args.dir:
        lokasi_folder = os.path.abspath(os.path.expanduser(args.dir))
    else:
        lokasi_folder = FOLDER_UTAMA

    console.print("\n🚀 [bold cyan][MEMULAI MODE COMMAND LINE][/bold cyan]")

    # Link Spotify -> otomatis pakai mode Spotify (audio saja: MP3 default, -a untuk WAV)
    if "spotify" in args.url.lower():
        ref = parse_url_spotify(args.url)
        # Tanpa flag apa pun: link track = single, link playlist/album = bulk
        is_playlist = args.playlist or (not args.single and ref is not None and ref[0] != "track")
        proses_spotify(args.url.strip(), is_playlist, "wav" if args.wav else "mp3", lokasi_folder)
        return

    proses_download(args.url.strip(), args.playlist, tipe_file, lokasi_folder)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Dibatalkan oleh pengguna.[/bold yellow]")
    finally:
        # Di Windows (double-click), jendela bisa langsung tertutup; tahan sebentar
        if sys.platform == "win32" and len(sys.argv) == 1:
            try:
                input("\nTekan Enter untuk keluar...")
            except Exception:
                pass
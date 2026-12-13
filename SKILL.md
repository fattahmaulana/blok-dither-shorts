---
name: motivasi-blok-dither
description: Buat video motivasi pendek 9:16 bergaya "Blok Dither Emas" (tokoh balok 3D tanpa wajah, dither 8-bit, teks serif emas, suara pelan) untuk topik motivasi apa pun, dari naskah sampai MP4 dan caption.
---

# Motivasi Blok Dither

Skill ini membuat video motivasi pendek dengan satu gaya tetap. Baca `DESIGN.md` dulu. Di sana ada aturan tokoh, warna, font, kamera, suara, dan struktur naskah. Semua keputusan visual harus mengikuti file itu.

## Alur kerja

1. **Naskah.** Tulis naskah 45 sampai 60 detik mengikuti bagian 12 di DESIGN.md. Tambahkan tag ElevenLabs yang tenang (`[calm]`, `[softly]`, `[pause]`). Sebut nama suara: "Dimas - Cool and Relaxed". Tunggu file suara dari pengguna.
2. **Rencana adegan.** Pilih 4 sampai 7 shot. Tiap shot = satu dunia + satu pose (DESIGN.md bagian 4 dan 5). Mulai gelap, akhiri di fajar.
3. **Siapkan folder proyek.** Simpan suara sebagai `vo_raw.wav` (mono 44.1 kHz):
   `ffmpeg -i suara.mp3 -ac 1 -ar 44100 vo_raw.wav`
4. **jobs.json.** Tulis satu job per shot 3D. Contoh ada di `examples/jobs.json`. Kunci job:
   `pose, frames, world, sky, cam, look, lens, at, face, scroll, bag, outfit, friend, friend_outfit, glow_square, pieces`.
   Job bawaan (tanpa jobs.json): walk, stand, sit, friend, rise, dawn, room, street, hill.
5. **Render 3D.** Satu frame dulu untuk cek komposisi, lalu semua frame:
   ```
   pip install bpy --break-system-packages      # sekali saja
   SAMPLES=8  python3 scripts/blok3d.py -- kamar 0        # cek satu frame
   SAMPLES=12 python3 scripts/blok3d.py -- kamar          # semua frame
   MASK=1     python3 scripts/blok3d.py -- papan           # hanya jika memakai efek marks
   ```
   Loop jalan 39 frame dan loop diam 60 frame sudah cukup. Video memutar ulang frame ini.
6. **Sinkron teks.** `python3 scripts/align_words.py vo_raw.wav naskah.txt` menulis blok teks ke `video.json`. Periksa tabel waktu yang dicetak. Gabungkan potongan yang terlalu pendek. Tandai kata emas dengan `*kata*` dan satu kata besar dengan `#Kata`.
7. **video.json.** Isi `total`, `vo`, `shots`, `blocks`, `notes`, `cards`. Lihat `examples/zugzwang_video.json` (lengkap) dan `examples/capek_video.json` (singkat).
8. **Cek gambar dulu.** `python3 scripts/render_video.py sheet cek 2 10 20 30 45 55` lalu lihat `cek.png`. Perbaiki fokus, zoom, dan waktu teks sebelum render penuh.
9. **Musik.** Tulis `sound.json` (contoh di `examples/`), lalu `python3 scripts/audio_piano.py`. Hasilnya `mix_vo.wav` dan `mix_music.wav`.
10. **Render penuh dan gabung suara.**
    ```
    python3 scripts/render_video.py all video
    ffmpeg -i video.mp4 -i mix_vo.wav    -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -af volume=1.5dB -shortest "Final dengan suara.mp4"
    ffmpeg -i video.mp4 -i mix_music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest "Musik tanpa suara.mp4"
    ```
    Cek loudness: `ffmpeg -i "Final dengan suara.mp4" -af ebur128 -f null -` (target sekitar -14 LUFS).
11. **Caption.** Tulis caption TikTok, Instagram, dan YouTube Shorts. Nada tetap tenang. Taruh nomor layanan bantuan (Healing119, 119 ekstensi 8) di komentar yang disematkan bila topiknya berat.

## Batas

- Tokoh adalah desain asli. Jangan memakai aset, nama, logo, atau tag game mana pun, walau pengguna menyebut gaya itu dengan nama game.
- Jangan menggambar wajah tokoh nyata, nabi, atau tokoh agama. Pakai kartu sumber berisi teks.
- Mesin render hanya CPU. Satu frame 432x768 dengan 12 sampel butuh sekitar 5 sampai 10 detik. Rencanakan jumlah frame dengan hemat.

## Isi folder

- `DESIGN.md`: aturan gaya lengkap.
- `scripts/blok3d.py`: tokoh, pose, dunia, cahaya, render 3D.
- `scripts/render_video.py`: dither, efek, teks kinetik, kartu, encode.
- `scripts/post.py`, `scripts/common.py`: palet dan dither Bayer.
- `scripts/align_words.py`: sinkron naskah ke suara tanpa pengenalan ucapan.
- `scripts/audio_piano.py`: piano tenang, efek suara, dan mixing.
- `assets/fonts`: Cormorant Garamond (OFL).
- `examples/`: jobs.json, video.json, dan sound.json untuk dua contoh.

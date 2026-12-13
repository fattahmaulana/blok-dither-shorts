# blok-dither-shorts

Alat untuk membuat video motivasi pendek 9:16 dengan gaya **Blok Dither Emas**:
tokoh balok 3D tanpa wajah, gambar piksel 8-bit dengan dither, teks serif emas yang muncul kata demi kata, dan musik piano yang tenang.

Semua dibuat dengan kode. Tidak perlu aplikasi edit video.

![Contoh gaya](preview.png)

## Isi

| File | Fungsi |
|---|---|
| `DESIGN.md` | Aturan gaya: tokoh, pose, dunia, warna, font, kamera, suara, naskah |
| `SKILL.md` | Alur kerja langkah demi langkah |
| `scripts/blok3d.py` | Render 3D tokoh dan latar (Blender sebagai modul Python) |
| `scripts/render_video.py` | Dither, efek, teks, kartu sumber, encode MP4 |
| `scripts/align_words.py` | Mencocokkan naskah dengan file suara |
| `scripts/audio_piano.py` | Musik piano, efek suara, mixing |
| `examples/` | Contoh lengkap "Zugzwang" dan contoh singkat "Capek" |
| `assets/fonts/` | Cormorant Garamond |

## Kebutuhan

- Python 3.11 atau lebih baru
- `pip install bpy numpy opencv-python pillow scipy`
- ffmpeg

## Coba cepat

```bash
mkdir proyek && cd proyek
cp ../examples/jobs.json .
cp ../examples/capek_video.json video.json
SAMPLES=8 python3 ../scripts/blok3d.py -- kamar
SAMPLES=8 python3 ../scripts/blok3d.py -- jalan
SAMPLES=8 python3 ../scripts/blok3d.py -- bukit
python3 ../scripts/render_video.py sheet cek 2 7 12
python3 ../scripts/render_video.py all video
```

## Lisensi

- Kode: bebas dipakai dan diubah untuk channel sendiri.
- Font Cormorant Garamond: SIL Open Font License (lihat `assets/fonts/OFL.txt`).
- Tokoh balok adalah desain asli dan tidak memakai aset game mana pun.

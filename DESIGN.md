# DESIGN.md: Gaya "Blok Dither Emas"

Panduan gaya untuk video motivasi pendek 9:16 (TikTok, Reels, Shorts).
Topiknya bebas: anak pertama, capek kerja, patah hati, gagal, kehilangan, mulai lagi.
Gayanya tetap sama. Penonton harus langsung kenal: "ini dari channel itu."

---

## 1. Inti gaya dalam satu kalimat

Satu tokoh balok 3D tanpa wajah, di dunia kecil yang gelap dan hangat, digambar ulang jadi piksel 8-bit dengan dither, lalu ditimpa teks serif emas yang muncul kata demi kata, dengan suara pelan seperti nasihat.

## 2. Lima aturan yang tidak boleh dilanggar

1. **Tokoh tanpa wajah.** Penonton mengisi wajahnya dengan wajah mereka sendiri. Emosi dibaca dari pose dan arah kepala, bukan dari mata atau mulut.
2. **Gambar boleh kasar, teks harus tajam.** Latar dan tokoh di-dither di 216x384 lalu diperbesar 5x tanpa haluskan. Teks ditulis langsung di 1080x1920 supaya tetap tajam.
3. **Satu warna emas untuk makna.** Hanya kata penting yang emas dan miring. Sisanya krem. Jangan lebih dari 2 sampai 3 kata emas per layar.
4. **Tenang dari awal sampai akhir.** Tidak ada potongan cepat, tidak ada efek kejut, tidak ada suara yang tiba-tiba semangat. Perubahan terjadi lewat cahaya, bukan lewat kecepatan.
5. **Desain sendiri, bukan milik orang lain.** Tokoh balok ini desain asli channel. Jangan pakai aset, logo, nama, atau tag game apa pun.

## 3. Tokoh

| Bagian | Bentuk | Warna utama |
|---|---|---|
| Kepala | kubus 1.15, sudut sedikit bulat | kulit `#DBAD85` |
| Badan | balok 2.0 x 1.0 x 1.8 | baju krem emas `#C79E66` |
| Lengan atas | balok, warna baju | `#C79E66` |
| Lengan bawah | balok, warna kulit | `#DBAD85` |
| Kaki | balok | celana biru gelap `#292E45` |
| Sepatu | pipih, gelap | `#1F1A1A` |

Varian pakaian (`outfit` di jobs.json):

- `main`: tokoh utama. Selalu ini. Penonton harus mengenali dia di setiap video.
- `friend`: teman, baju biru abu.
- `elder`: orang tua, baju abu cokelat.
- `child`: anak atau adik, baju merah bata.

Tas selempang (`bag: true`) dipakai saat tokoh pulang kerja atau sekolah.

## 4. Bahasa tubuh (pose)

Wajah tidak ada, jadi pose adalah kata-kata tokoh.

| Pose | Arti | Kapan dipakai |
|---|---|---|
| `walk` | berjalan lesu, kepala turun | pembuka, rutinitas, pulang |
| `walk_bag` | sama, sambil bawa tas | pulang kerja, sekolah |
| `walk_up` | berjalan tegak | penutup, sudah berdamai |
| `stand` | berdiri, kepala tertunduk | bingung, terjebak, pilihan sulit |
| `stand_up` | berdiri, kepala lurus | tenang, menerima |
| `look_up` | berdiri, menatap langit | harapan, titik balik |
| `sit_floor` | duduk di lantai, memeluk lutut | titik paling bawah |
| `sit_edge` | duduk di pinggir kasur, tangan di lutut | lelah setelah hari panjang |
| `rise` | duduk, bangkit, satu langkah kecil (5 detik) | klimaks, "pelan-pelan saja" |

Teman (`friend` di jobs.json) duduk di samping dan merangkul. Dipakai untuk bagian "kamu tidak sendiri".

## 5. Dunia (latar)

| Dunia | Isi | Rasa |
|---|---|---|
| `board` | papan catur besar yang hilang ke gelap, bidak raja dan pion | pilihan, strategi, hidup sebagai permainan |
| `void` | lantai gelap kosong, satu lampu sorot | sendiri, pikiran, hening |
| `room` | kamar malam, jendela biru, kasur, meja, lampu kuning, laptop | capek, insomnia, overthinking |
| `street` | jalan basah malam, lampu jalan, gedung jauh | pulang kerja, rutinitas, kota |
| `hill` | bukit rumput, satu pohon balok, matahari terbit | harapan, akhir cerita |

Langit (`sky`): `night` (bintang), `dusk` (senja merah ungu), `dawn` (fajar oranye), `void` (hampir hitam).

**Aturan arah cerita:** mulai dari gelap (`night` atau `void`), akhiri di terang (`dawn`). Penonton harus merasa cahaya naik pelan selama video.

## 6. Warna

| Peran | Nilai |
|---|---|
| Latar paling gelap | `#0A0808` |
| Bayangan hangat | `#2A1E16` |
| Cahaya utama (lampu sorot) | emas hangat `#FFC773` |
| Cahaya pinggir (rim) | biru dingin `#7380FF` saat malam, oranye saat fajar |
| Teks utama | krem `#F1E8D6` |
| Kata penting | emas `#E8B860`, miring |
| Teks kecil (catatan, sumber) | abu hangat `#AAA096` |
| Bahaya / pilihan salah | merah `#BE231C`, hanya di efek `marks` |
| Hujan | biru abu `#788CBE` |

Palet dither dibuat otomatis dari tiap adegan (40 warna, median cut). Hasilnya tetap hangat karena cahayanya hangat.

## 7. Tipografi

- Font: **Cormorant Garamond** (lisensi OFL, ada di `assets/fonts`).
- Teks biasa: 70 px, tebal 500, krem.
- Kata penting `*kata*`: 74 px, miring, tebal 600, emas.
- Kata besar `#Kata`: 150 px, tebal 600, emas, satu baris sendiri. Maksimal satu per video, untuk istilah kunci (contoh: Zugzwang).
- Catatan kecil: 42 px miring abu, di bawah blok (contoh: arti istilah).
- Posisi teks: mulai y = 330 dari atas (zona aman TikTok dan Reels). Lebar maksimal 880 px, rata tengah.
- Gerak: tiap kata muncul sesuai suku kata suara, naik 14 px sambil memudar masuk (0.35 detik). Ada bayangan hitam lembut 3 px.
- Satu layar = satu kalimat pendek. Blok hilang 0.15 detik sebelum blok berikutnya.

## 8. Bahasa kamera

Tidak ada kamera 3D yang bergerak. Semua gerak dibuat dengan zoom 2D halus pada render (lebih murah dan lebih tenang).

| Gerak | Pengaturan | Kapan |
|---|---|---|
| Dorong pelan | `zoom: [1.0, 1.2]` | mendekat ke perasaan |
| Tarik pelan | `zoom: [1.2, 1.0]` | membuka, lega |
| Diam | `zoom: [1.08, 1.08]` | momen hening |

- Satu shot 4 sampai 9 detik. Jangan lebih cepat.
- Pergantian shot: dissolve 0.5 detik. Potong langsung (`cut: true`) hanya saat kata kunci jatuh.
- Fokus (`focus`) ditaruh di dada atau kepala tokoh, di koordinat 216x384.

## 9. Efek (semua lembut)

| Efek | Arti |
|---|---|
| `darken` | awal video, atau saat cerita berat |
| `desat` + `tint` biru + `rain` | sedih, menangis, hari buruk |
| `rays` | cahaya dari atas, saat kalimat yang memberi harapan |
| `warm_flash` | satu kalimat kunci, kilau hangat singkat |
| `tint` merah | tekanan, terjebak |
| `marks` | kotak merah bertanda silang di papan (khusus dunia `board`) |
| debu emas | selalu ada, pelan, seperti partikel di cahaya |
| vinyet | selalu ada, menarik mata ke tengah |

## 10. Kartu sumber

Kalau naskah mengutip buku atau tokoh nyata, tampilkan kartu kecil: kotak gelap, bingkai emas ganda, judul huruf kapital, nama penulis miring emas, tahun abu. Cukup 5 sampai 8 detik. Kartu membuat nasihat terasa punya dasar.

Jangan menggambar wajah tokoh nyata. Jangan menggambar nabi atau tokoh agama.

## 11. Suara

- **Suara narator:** ElevenLabs "Dimas - Cool and Relaxed". Pelan, rendah, seperti kakak yang duduk di sebelah. Tag yang cocok: `[calm]`, `[softly]`, `[pause]`, `[sighs]`. Hindari `[excited]` dan `[shouting]`.
- **Musik:** piano tenang 66 BPM, tanpa drum.
  - `mood: sad` memakai Am F C G. Cocok untuk topik berat.
  - `mood: warm` memakai C G Am F. Cocok untuk topik yang lebih ringan.
  - Akhir video selalu ke Fmaj7, G, C (terasa pulang).
- **Efek suara** (pelan, di bawah suara): gong rendah saat kata kunci, detak jantung saat dilema, hujan saat sedih, swell hangat saat titik balik, denting kecil saat cahaya muncul, desir saat kartu masuk.
- **Campuran:** suara dinormalkan, musik turun 35% saat ada suara. Target akhir sekitar -14 LUFS.

## 12. Struktur naskah (45 sampai 60 detik)

1. **Sapa yang spesifik (0 sampai 5 detik).** "Ini untuk kamu yang ..." dengan detail yang sangat nyata. Contoh: "yang pulang paling malam, tapi tetap bilang aku baik-baik saja."
2. **Nama rasanya (5 sampai 20 detik).** Gambarkan dilema atau rasa lelah dengan kalimat pendek.
3. **Satu ide besar (20 sampai 35 detik).** Satu istilah, satu teori, atau satu tokoh. Contoh: Zugzwang, Viktor Frankl, efek Zeigarnik, stoikisme.
4. **Balik sudut pandang (35 sampai 48 detik).** "Tapi hidup bukan ..." Beri izin: boleh istirahat, boleh menangis, boleh bilang capek.
5. **Penutup pelan (48 sampai 60 detik).** Satu kalimat yang bisa diulang di kepala penonton. Tanpa ajakan follow di suara.

Aturan tulisan:

- Kalimat pendek. Kata sehari-hari. Kalimat aktif.
- Tidak ada tanda pisah panjang.
- Tidak ada klise seperti "semangat ya!" atau "kamu pasti bisa!".
- Tidak ada nada tiba-tiba semangat. Naik turunnya hanya dari pelan ke hangat.
- Nomor layanan bantuan (Healing119, 119 ekstensi 8) ditaruh di komentar yang disematkan, bukan di suara.

## 13. Daftar periksa sebelum unggah

- [ ] Tokoh utama memakai pakaian `main`.
- [ ] Video mulai gelap dan berakhir lebih terang.
- [ ] Tiap layar maksimal 3 kata emas.
- [ ] Teks tidak tertutup tombol aplikasi (mulai di y 330, tidak lewat y 1400).
- [ ] Tidak ada potongan cepat dan tidak ada suara kejut.
- [ ] Kutipan dan sumber benar.
- [ ] Musik lebih pelan dari suara di semua bagian.
- [ ] Loudness sekitar -14 LUFS.

# Cara memakai Location Maps

[English](HOWTO.md) | Bahasa Indonesia

Location Maps menyisipkan peta negara dan wilayah administratifnya ke LibreOffice Calc, Writer, Draw, dan Impress: peta lokasi yang
menunjukkan letak suatu tempat, dan peta tematik yang diwarnai dari sebuah tabel. Panduan ini membahas cara memasang,
membuat dan mengubah peta, mengunduh negara, hal yang belum bisa dilakukan, dan cara melepasnya. Versi 2026.12.1.

Diuji dengan LibreOffice 26.8.3.1 di Windows (versi 2026.12 dengan 26.2.4.1). Diperlukan versi 26.2 atau yang lebih baru, karena versi yang lebih lama
belum pernah dicoba. Draw dan Impress memerlukan LibreOffice 26.8.3 atau yang lebih baru, dan sudah diuji dengan
26.8.3.1. Keduanya baru di versi 2026.12.1.

**Bahasa dalam panduan ini.** Teks Location Maps ditulis seperti yang tampil dalam bahasa Indonesia. Ekstensi memakai
bahasa yang dipakai LibreOffice untuk menunya sendiri; untuk melihat teksnya dalam bahasa Indonesia di LibreOffice
berbahasa Inggris, lihat [translations/README.md](translations/README.md). Menu milik LibreOffice sendiri ditulis dalam
bahasa Inggris, dengan perkiraan nama Indonesianya di dalam kurung. Nama Indonesia itu belum kami periksa di LibreOffice
berbahasa Indonesia, jadi bisa sedikit berbeda.

**Negara.** Indonesia sudah disertakan dalam ekstensi. Negara lain diunduh saat pertama kali dipilih, setelah Anda setuju
(lihat [Mengunduh negara](#mengunduh-negara)). Daftar lengkapnya ada di [COUNTRIES.md](COUNTRIES.md).

## Memasang atau memperbarui

1. Simpan pekerjaan Anda di LibreOffice.
2. Buka Calc, lalu **Tools > Extensions** (Alat > Ekstensi), dan tekan **Add** (Tambah).
3. Pilih `location-maps-2026.12.1.oxt`, yang diunduh dari [situs LibreOffice Extensions](https://extensions.libreoffice.org/en/extensions/show/99808) atau
   [rilis](https://github.com/bennyistanto/geo-oxt/releases/tag/location-maps-2026.12.1). Untuk membuatnya sendiri dari repositori,
   jalankan `python extensions/location-maps/tools/build_oxt.py`; hasilnya ada di `extensions/location-maps/dist/`.
4. Jika versi lama sudah terpasang, LibreOffice bertanya apakah akan menggantinya. Jawab ya.
5. Mulai ulang LibreOffice saat diminta.

Mulai versi 2026.12.1, **Tools > Extensions > Check for Updates** (Alat > Ekstensi > Periksa Pembaruan) menemukan versi yang
lebih baru dan memasangnya. Versi 2026.12 belum bisa, jadi perbarui sekali secara manual dengan langkah di atas.

Ekstensi menambahkan dua tombol di samping **Sisipkan Bagan** (Insert Chart) pada bilah alat standar, dan dua butir di
menu **Sisipkan** (Insert), di Calc, Writer, Draw, dan Impress. Ekstensi memakai internet untuk dua hal:

- **Batas wilayah:** mengunduh batas wilayah suatu negara, dan hanya setelah bertanya.
- **Pembaruan:** LibreOffice membaca sebuah berkas kecil di GitHub untuk melihat apakah ada versi yang lebih baru. Ini terjadi
  saat Anda menekan Check for Updates, dan juga pada pemeriksaan berkala LibreOffice sendiri bila diaktifkan (Tools > Options >
  LibreOffice > Online Update). LibreOffice mengirim versinya, sistem operasi Anda dan bahasanya, dan tidak mengirim apa pun
  tentang peta Anda.

| Di | Peta lokasi | Peta tematik |
|---|---|---|
| Calc | Di lembar yang sedang dibuka, pada sel yang dipilih | Di lembar baru bersama tabelnya |
| Writer | Di dalam teks pada posisi kursor, seperti sebuah karakter besar, diperkecil agar muat selebar teks | Tidak tersedia: memerlukan tabel |
| Draw, Impress (LibreOffice 26.8.3 atau yang lebih baru) | Di tengah halaman atau salindia yang sedang dibuka, diperkecil agar muat di dalam marginnya | Tidak tersedia: memerlukan tabel |

## Menyisipkan peta

Pilih **Sisipkan > Peta Lokasi...**, atau tombol peta di samping Sisipkan Bagan. Jendela pertama menanyakan apa yang
ingin Anda petakan:

![Apa yang ingin Anda petakan?](examples/screenshots/id/chooser.png)

Gambar-gambar di panduan ini dibuat oleh `tools/screenshots.py` dengan ekstensi berbahasa Indonesia, di LibreOffice
dengan tema gelap.

### Peta lokasi: wilayah administratif, koordinat, atau kotak batas

Menunjukkan letak sesuatu: tempat itu berwarna merah, wilayah sekitarnya, grid derajat, judul, arah utara, dan skala
batang. Di Calc, peta digambar di lembar yang sedang dibuka, pada sel yang dipilih. Di Writer, peta masuk ke dalam teks
di posisi kursor dan ikut bergeser bersama teks. Di Draw dan Impress, peta berada di tengah halaman atau salindia. Peta lokasi tidak punya tabel dan tidak berubah dengan sendirinya.

![Peta lokasi Sleman di halaman Writer, di antara dua baris teks](examples/screenshots/id/location_writer.png)

![Peta yang sama di salindia Impress](examples/screenshots/id/location_impress.png)

| Tampilkan | Yang Anda isi | Yang ditampilkan peta |
|---|---|---|
| Wilayah administratif | Negara, lalu satu daftar per tingkat, masing-masing berisi unit di dalam pilihan di atasnya. Pilihan terakhir adalah wilayahnya | Wilayah itu berwarna merah di antara tetangganya pada tingkat yang sama |
| Koordinat | Lintang dan bujur, seperti `-6.2`, `6.2 LS` atau `6°12'00"LS`, dan label jika perlu | Titik merah di tengah, dengan labelnya |
| Kotak batas | Batas barat, selatan, timur, dan utara dalam derajat | Kotak itu berwarna merah |

**Cakupan peta** mengatur seberapa luas sekelilingnya: untuk wilayah atau kotak, 1 sampai 5 kali ukurannya; untuk
titik, selebar 2 sampai 1.000 km. Judul awalnya adalah nama wilayah beserta wilayah di atasnya, dan menjadi milik Anda
begitu Anda mengetik di dalamnya.

**Penanda** menambahkan tempat Anda sendiri ke peta lokasi mana pun, satu per baris: lintang, bujur, lalu label jika
perlu.

```
-6.9175, 107.6191, Bandung
-7.2575, 112.7521, Surabaya
6 12 LS; 106 49 BT; Jakarta, ibu kota
```

Pakai titik koma di antara bagian-bagiannya jika angka Anda memakai koma desimal. Huruf arah LU, LS, BT, dan BB dipahami
saat ekstensi berbahasa Indonesia; N, S, E, dan W selalu dipahami. Pilih satu simbol (lingkaran, persegi, segitiga,
belah ketupat, bintang, atau teks saja) dan satu warna untuk semuanya. Label diletakkan di samping simbolnya, dengan
latar terang, dan nama wilayah otomatis bergeser memberi ruang untuknya. Penanda di luar peta tidak digambar. **Catatan** adalah teks Anda
sendiri di bawah peta, misalnya sumber data atau penafian. Penanda dan catatan disimpan bersama peta, jadi tetap ada
setiap kali pengaturan diubah.

![Penanda di Bandar Lampung, Bandung, dan Semarang di sekitar Jakarta, dengan catatan](examples/screenshots/id/location_markers.png)

![Jendela peta lokasi](examples/screenshots/id/location_dialog.png)

Untuk memperbesar, memperkecil, atau mengubah apa pun nanti, buka pengaturannya dengan tiga cara yang sama seperti untuk
peta tematik (di bawah). Jendela yang sama muncul lagi, dan **OK** menggambar ulang peta di tempat dan ukurannya.

| Kabupaten, 3 kali ukurannya | Titik, selebar 25 km | Kotak, 2 kali ukurannya |
|---|---|---|
| ![Sleman](examples/screenshots/id/location_admin.png) | ![Jakarta](examples/screenshots/id/location_point.png) | ![Bali](examples/screenshots/id/location_box.png) |

Garis wilayah sekitar mengikuti lebar peta: provinsi untuk peta di atas 400 km, kabupaten/kota untuk 100 sampai 400 km,
dan tingkat ketiga di bawah 100 km. Di luar negara yang ada di komputer ini, peta berwarna abu-abu. Di bawah peta titik
atau kotak, sebuah catatan menyebut negara di sana yang bisa diunduh, dan **Unduh...** mengambilnya.

### Peta tematik dari tabel

1. Pilih negara, tingkat, wilayah, dan nama kolom datanya. **Wilayah** bisa dipilih mulai dari admin 2.

   ![Jendela sisipkan peta tematik](examples/screenshots/id/dialog.png)

2. Tekan **Sisipkan**. Lembar baru muncul, dengan tabel di kiri dan peta di kanan.
3. Ketik atau tempel nilai di kolom terakhir. Peta dan legenda akan mengikuti.

## Mengunduh negara

Negara yang belum ada di komputer Anda tampil di daftar negara beserta ukurannya, misalnya "Timor-Leste (unduh 0.2 MB)".

1. Pilih negaranya dan tekan **Sisipkan**, atau tekan **Unduh...**.
2. Sebuah pertanyaan menyebut negara, ukuran, dan folder tempat berkas disimpan. **Yes** (Ya) mengunduhnya; **No**
   (Tidak) tidak mengubah apa pun.
3. Setelah **Sisipkan**, peta dibuat begitu unduhan selesai.

Setiap berkas diperiksa sebelum disimpan, jadi unduhan yang rusak tidak meninggalkan apa pun. Negara yang sudah diunduh
tetap ada di komputer dan sejak itu bisa dipakai tanpa internet. Untuk menghapusnya, hapus folder tersebut; pertanyaan
unduhan menunjukkan letaknya.

## Mengubah tampilan

Buka pengaturan dengan salah satu dari tiga cara:

- klik kanan peta dan pilih **Pengaturan Peta Lokasi...**
- tombol bergambar roda gigi, di samping Sisipkan Bagan
- **Sisipkan > Pengaturan Peta Lokasi...** saat lembar yang memuat peta sedang dibuka

Pilih dari atas ke bawah. Pilihan yang tidak berlaku berwarna abu-abu. Legenda di kanan menunjukkan kelas dan jumlah unit
di setiap kelas, dan berubah saat Anda memilih. **Terapkan** menggambar ulang peta dan membiarkan jendela tetap terbuka.

| Pilihan | Isinya |
|---|---|
| Simbologi | **Simbol tunggal**: semua unit satu warna, tanpa legenda. **Nilai unik**: satu warna per nilai, untuk teks seperti fase atau sektor. **Bergradasi**: kelas-kelas angka |
| Kolom data | Kolom mana pun di tabel, atau kolom yang Anda tambahkan di sebelah kanannya. Kolom itu perlu judul |
| Dibagi dengan, Per | Untuk Bergradasi. Membagi setiap nilai dengan kolom lain, misalnya **Luas (km²)** untuk kepadatan, atau kolom jumlah penduduk yang Anda tambahkan untuk angka per 100.000 |
| Warna isian | Untuk Simbol tunggal. Enam warna, atau warna apa pun lewat **Warna lain...** |
| Skema warna | Berurutan (rendah ke tinggi), Divergen (di bawah dan di atas nilai tengah), atau Kualitatif (tanpa urutan). Bergradasi menawarkan dua yang pertama |
| Metode | Jeda alami (Jenks), Kuantil (jumlah sama), Interval sama, Manual, Jeda kepala/ekor, Interval geometris, Deret aritmetika |
| Jumlah kelas | 3 sampai 9, atau 3 sampai 11 untuk Divergen. Ditentukan oleh data untuk Nilai unik dan Jeda kepala/ekor |
| Batas kelas | Untuk Manual, misalnya `10; 50; 100`. Metode lain mengisinya, sebagai titik awal untuk Manual |
| Nilai tengah | Untuk Divergen. Kelas dicerminkan di sekitarnya |
| Rona, Gradasi warna | Gradasi ColorBrewer, disaring menurut satu rona atau banyak rona dan keamanan bagi buta warna |
| Balik urutan warna | Membalik urutan warna |
| Unit tanpa data, Latar | Arsiran, abu-abu, atau putih. Putih, abu-abu muda, atau tanpa latar |
| Label, Ukuran label | Tidak ada, nama, nilai, atau nama dan nilai, dari 5 sampai 10 pt |
| Sembunyikan label yang tidak muat | Aktif sejak awal. Jika dimatikan, semua label tampil, walau melewati batas wilayah |
| Judul | Jika kosong, mengikuti judul kolom. Apa pun yang diketik di sini tetap dipakai |
| Skala batang, Arah utara | Skala batang aktif dan arah utara mati sejak awal. Utara selalu di atas di setiap peta |
| Tampilkan wilayah tetangga | Aktif sejak awal: peta diberi bingkai, dengan wilayah lain di negara yang sama berwarna krem muda, negara lain krem lebih tua dengan garis batas setebal garis tepi peta tetapi berwarna abu-abu, dan laut biru pucat. Tidak satu pun warna ini dipakai untuk "tanpa data". Jika dimatikan, hanya unit yang digambar, tanpa bingkai |

![Jendela pengaturan](examples/screenshots/id/settings.png)

### Cara kerja metode di sini

- **Jeda alami** mencari nilai optimum yang tepat (Fisher-Jenks), bukan perkiraan.
- **Kuantil** dan **jeda alami** tidak pernah memisahkan nilai yang sama, jadi jumlah kelas bisa lebih sedikit dari yang
  diminta. Jendela pengaturan memberitahukannya.
- **Jeda kepala/ekor** mengikuti [Jiang (2013)](https://arxiv.org/pdf/1209.2801): membagi pada rata-rata, lalu membagi
  lagi di antara nilai di atasnya, selama nilai-nilai itu kurang dari 40% kelompoknya. Cocok untuk data dengan sedikit
  nilai yang sangat besar.
- **Interval geometris**: lebar kelas bertambah dengan faktor tetap, dipilih agar jumlah unit di setiap kelas serata
  mungkin. Ini mengikuti uraian di
  [dokumentasi ArcGIS](https://pro.arcgis.com/en/pro-app/3.5/help/mapping/layer-properties/data-classification-methods.htm),
  tetapi penerapannya buatan kami sendiri, jadi batas kelasnya bisa berbeda dari ArcGIS.
- **Deret aritmetika**: lebar kelas bertambah dengan jumlah tetap: w, 2w, 3w, dan seterusnya. Kami tidak menemukan rujukan
  baku untuk metode ini, jadi yang dipakai adalah arti sederhana di buku teks.
- Batas kelas dibulatkan ke angka terpendek yang tetap menjaga setiap unit di kelas yang sama. Dengan Interval sama dan
  Deret aritmetika, pembulatan bisa memindahkan unit yang tepat berada di sebuah batas.

## Kepadatan dan angka per penduduk

Mewarnai jumlah mentah menyesatkan: kabupaten yang luas dengan banyak penduduk mendapat warna gelap karena luasnya.
Bagilah dengan sesuatu:

- **Per km²:** pilih **Dibagi dengan: Luas (km²)**. Luas itu berasal dari data batas wilayah untuk setiap unit.
- **Per 100.000 penduduk:** tambahkan kolom dengan judul seperti `Penduduk` atau `Population` beserta angkanya, lalu
  pilih kolom itu di **Dibagi dengan**. **Per** berganti ke 100,000 dengan sendirinya untuk judul yang mengandung "pop"
  atau "penduduk".
  Ekstensi tidak menyertakan angka jumlah penduduk.

Judulnya menjadi, misalnya, *Kasus per 100,000 Penduduk*. Pembagi yang kosong atau 0 dihitung sebagai tidak ada data.
Jika nilainya tampak seperti jumlah (bilangan bulat di atas 10, tidak ada yang di bawah 0) dan tidak ada yang membaginya,
jendela pengaturan menyarankan untuk membagi.

## Label

Pilih **Label** di pengaturan. Nama diambil dari kolom **Nama**, jadi Anda bisa memendekkannya di sana. Nilai adalah
yang ditampilkan peta, sudah dibagi jika Anda membaginya. Setiap label diletakkan di bagian unitnya yang paling lebar,
dan hanya tampil jika muat di dalamnya, setengah huruf dari batas wilayah. Label berwarna putih di atas warna gelap.

Pada peta Jawa Barat di bawah, dengan 27 unit admin 2, nama dan nilai muat pada ukuran 7 pt di 14 unit. Kota-kota kecil,
seperti Kota Bogor dan Kota Bandung, tidak berlabel.

![Jawa Barat dengan nama dan nilai](examples/screenshots/id/labels.png)

Nilai di gambar ini adalah bagian luas setiap kabupaten dan kota terhadap luas provinsinya, dihitung dari kolom luas di
tabel.

## Memetakan kolom lain

1. Ketik judul di kolom kosong pertama di sebelah kanan tabel, misalnya `Kasus 2024`.
2. Isi nilainya.
3. Buka pengaturan dan pilih kolom itu di **Kolom data**.

Beberapa kolom bisa dipetakan bergantian. Setiap peta menampilkan satu kolom. Untuk dua peta wilayah yang sama
berdampingan, sisipkan peta kedua.

## Hal yang bisa dicoba

Daftar periksa untuk mencoba setiap bagian, juga untuk penguji.

| Coba | Yang seharusnya terlihat |
|---|---|
| Setiap simbologi, skema, dan metode pada data yang sama | Legenda di jendela berubah sebelum Anda menekan OK |
| Teks seperti `3 Krisis` dengan Nilai unik | Satu warna per teks. `n/a`, `-`, dan sel kosong berarti "tidak ada data" |
| Batas kelas Manual dengan salah ketik | OK dan Terapkan berwarna abu-abu, dengan pesan |
| Ctrl+Z setelah mengubah pengaturan, lalu Ctrl+Y | Tampilan sebelumnya kembali, dan peta tetap mengikuti tabel |
| Perkecil peta, lalu ubah pengaturan | Peta tetap pada ukuran dan tempat barunya |
| Simpan sebagai ODS atau XLSX, buka lagi, ubah satu nilai | Peta tetap mengikuti, dengan pengaturannya |
| Tambahkan kolom `Penduduk`, lalu bagi dengan kolom itu | Judul menyebut per 100,000, dan mengubah jumlah penduduk mengubah warna |
| Label: nama dan nilai, lalu ketik nilai baru | Label berubah dan tetap di tengah unitnya |
| Ukuran label yang lebih besar | Label lebih sedikit, tidak ada yang melewati batas wilayah |
| Koordinat dalam derajat dan menit, seperti `6 12 LS` | Titik di tengah peta |
| Kotak dengan barat lebih besar dari timur | OK berwarna abu-abu, dengan pesan |
| Peta lokasi diperkecil, lalu cakupan diperbesar | Peta tetap pada ukuran dan tempat barunya |
| Penanda, lalu cakupan diperbesar atau diperkecil | Penanda tetap di tempatnya |
| Baris penanda dengan salah ketik | OK berwarna abu-abu, dan pesannya menyebut nomor baris |
| Semua program: salin peta lokasi, lalu ubah pengaturan salinannya | Hanya salinannya yang berubah |
| Writer: ketik satu baris, sisipkan peta lokasi, lanjutkan mengetik | Peta berada di dalam teks dan bergeser bersamanya |
| Writer: klik kanan peta, atau pilih peta lalu Sisipkan > Pengaturan Peta Lokasi | Pengaturan terbuka, dan OK menggambar ulang di tempat |
| Writer, Draw, Impress: Sisipkan > Peta Lokasi | "Peta tematik" berwarna abu-abu dan menyebut bahwa ia memerlukan Calc |
| Draw atau Impress: sisipkan peta lokasi, urungkan, ulangi | Peta hilang lalu muncul kembali, masing-masing satu langkah |
| Wilayah administratif di negara bertanda "(unduh ... MB)", lalu Sisipkan | Pertanyaan menyebut negara, ukuran, dan folder. No tidak mengunduh apa pun; Yes mengunduh, lalu menyisipkan peta |
| Hal yang sama di jendela peta tematik | Pertanyaan yang sama, lalu lembar baru dengan tabel dan peta |
| Unduh... tanpa koneksi internet | Pesan menyebut bahwa batas wilayah tidak dapat diunduh. Tidak ada berkas setengah jadi yang tertinggal |
| Peta titik atau kotak yang melewati perbatasan | Catatan menyebut negara tetangga yang belum ada di komputer ini; Unduh... menawarkannya |
| LibreOffice berbahasa Inggris, atau `LOCATIONMAPS_LANGUAGE=en` | Jendela, legenda, keterangan sumber, dan huruf grid dalam bahasa Inggris; `6 12 S` dan `106.8 E` dipahami |

## Tentang batas wilayah

Batas wilayah di Location Maps adalah salinan yang disederhanakan dari data sumbernya, dibuat untuk peta di dokumen dan
presentasi, bukan untuk pengukuran atau keperluan hukum.

- **Apa yang dilakukan penyederhanaan.** Berkas sumber memuat jutaan titik di sepanjang batas wilayah dan garis pantai.
  Agar berkas tetap kecil dan peta cepat digambar, titik yang hampir tidak mengubah bentuk dihapus dan koordinat
  dibulatkan. Di dalam satu negara, wilayah yang bertetangga tetap berbagi batas yang sama, jadi tidak muncul celah atau
  tumpang tindih. Setiap negara disederhanakan sendiri-sendiri, jadi di perbatasan dua negara bisa tampak celah atau
  tumpang tindih kecil.
- **Artinya bagi peta.** Batas wilayah dan garis pantai bisa bergeser dari letak sebenarnya, paling terlihat pada peta
  wilayah kecil. Pulau dan karang yang sangat kecil bisa tidak digambar. Luas yang diukur dari bentuk yang disederhanakan
  berbeda dari luas resmi; kolom luas di tabel peta tematik tetap memakai nilai dari sumbernya.
- **Bukan penetapan batas resmi.** Batas wilayah dan nama yang ditampilkan, serta sebutan yang dipakai, pada peta buatan
  ekstensi ini tidak berarti pengesahan atau penerimaan resmi oleh pembuatnya maupun oleh penyedia data. Untuk keperluan
  hukum, pertanahan, atau survei, pakai sumber resminya.

Keterangan sumber di setiap peta menyebut sumbernya dan menyatakan bahwa batasnya disederhanakan.

## Batasan yang diketahui

- 318 negara dan wilayah ([COUNTRIES.md](COUNTRIES.md)). 93 di antaranya, kebanyakan pulau kecil dan wilayah seberang
  laut, hanya punya garis batas negara, karena FieldMaps tidak punya wilayah administratif di bawah tingkat negara untuk
  mereka.
- Batas wilayah disederhanakan untuk peta seluruh negara, jadi pada peta satu wilayah kecil batasnya kasar. Indonesia
  lebih sedikit disederhanakan (250 m) agar peta satu kabupaten/kota atau kecamatan tetap terlihat baik; meski begitu,
  luas kecamatan di pulau kecil bisa berubah sampai 44%. Karang dan pulau kecil yang lebih kecil dari penyederhanaan
  bisa hilang.
- Unduhan berasal dari GitHub Release `packs-2026.12`, jadi memerlukan koneksi ke github.com. Jika unduhan gagal,
  sebuah pesan menjelaskan sebabnya, dan tidak ada berkas rusak yang disimpan.
- Negara yang sudah diunduh tetap ada di komputer. Untuk menghapusnya, hapus `locationmaps/packs` di profil pengguna
  LibreOffice.
- Bahasa: Inggris dan Indonesia. Nama tingkat administratif (Province, District) tetap dalam bahasa Inggris, dan angka
  tetap memakai titik desimal. Teks di peta memakai bahasa yang dipakai saat peta terakhir digambar.
- Di Draw dan Impress, menunya hanya menampilkan pesan pada LibreOffice yang lebih lama dari 26.8.3. LibreOffice 26.2.4.1
  macet saat dokumen Draw atau Impress ditutup setelah sebuah skrip memberi teks pada bentuk-bentuknya, dengan atau tanpa
  ekstensi ini ([tdf#174787](https://bugs.documentfoundation.org/show_bug.cgi?id=174787)). Pada 26.8.3.1 tidak.
- Dalam pemeriksaan otomatis, menutup dokumen Writer setelah rangkaian langkah yang panjang (sisipkan, pengaturan,
  urungkan, ulangi, simpan, buka lagi, dengan belasan jendela terbuka) membuat LibreOffice macet pada 2 dari 3 kali
  percobaan, di tempat yang sama dengan masalah Draw. Menyisipkan peta lalu menutup dokumen berjalan lancar pada 9 dari 9
  kali percobaan. Mohon laporkan jika Anda mengalaminya.
- Di Writer, peta yang lebih lebar dari area teks diperkecil agar muat saat disisipkan. Ubah jangkar atau pembungkusan
  teksnya seperti gambar lain: pengaturan peta tetap mempertahankannya.
- Kotak merah pada peta lokasi belum bisa diseret. Ubah batasnya di pengaturan.
- Teks dan bentuk yang digambar sendiri di atas peta lokasi (Insert > Text Box, Insert > Shape) bukan bagian dari peta:
  tidak ikut bergeser dan tidak mengikuti cakupan baru. Pakai penanda dan catatan untuk apa pun yang terikat pada tempat.
- Peta lokasi tidak punya citra latar, seperti OpenStreetMap.
- Biarkan kode di kolom pertama. Mengurutkan hanya sebagian tabel memisahkan nilai dari kodenya, seperti di lembar kerja
  mana pun.
- Lebih dari 12 nilai berbeda dengan Nilai unik: nilai yang paling sering tetap punya warnanya, sisanya berbagi warna
  abu-abu sebagai "lainnya".
- Berkas XLSX tetap terhubung (dinamis) di LibreOffice. Tampilannya di Excel belum diuji, dan Excel tidak akan mewarnai ulang.
- Salinan lembar bukan peta dinamis kedua yang terhubung ke tabel. Sisipkan peta baru saja.
- Berkas yang dibuka tersembunyi oleh makro tidak disambungkan kembali.
- Mengubah pengaturan menggambar ulang peta, jadi suntingan manual di dalam grup peta akan hilang.
- Label tetap pada ukurannya saat peta diperkecil atau diperbesar. Label mana yang muat dihitung ulang saat nilai atau
  pengaturan berubah lagi.
- Letak label memakai aturan kami sendiri, bukan mesin penempatan kartografi. Label yang tidak muat disembunyikan, tidak
  pernah dipindah, dipendekkan, atau ditaruh di luar dengan garis penunjuk.
- Di Calc, hanya di layar, peta yang digambar oleh versi 2026.12 bisa tampak bercelah tipis 1-3 piksel
  antarwilayah, atau wilayahnya melewati garis pantai, bila peta melintasi beberapa kolom. Ekspor PDF dan gambar tidak
  terpengaruh. Calc menggeser tiap bentuk sesuai pembulatan piksel kolom tempat bentuk itu bermula. Sejak 2026.12.1, Location Maps
  menggambar semua wilayah dari satu sudut bersama sehingga celah ini tidak muncul; ubah salah satu pengaturan peta lama untuk
  menggambarnya ulang. Lihat [docs/calc-screen-drift.md](docs/calc-screen-drift.md) (bahasa Inggris).

## Melepas ekstensi

**Tools > Extensions** (Alat > Ekstensi), pilih **Location Maps**, tekan **Remove** (Hapus), lalu mulai ulang. Peta di
berkas yang sudah disimpan tetap ada sebagai bentuk biasa.

## Kredit

Produk ini memuat spesifikasi dan desain warna yang dikembangkan oleh Cynthia Brewer (http://colorbrewer.org/).
Batas wilayah semua negara kecuali Indonesia: batas wilayah kemanusiaan [FieldMaps](https://fieldmaps.io/data) yang
sudah diselaraskan di perbatasannya (edge-matched), dengan data dari UNOCHA, geoBoundaries, U.S. Department of State,
dan OpenStreetMap, di bawah [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Berkas
batas wilayah ini disederhanakan dari data tersebut dan tetap berlisensi sama. Keterangan sumber di setiap peta menyebut
lembaga di balik negaranya, begitu pula [COUNTRIES.md](COUNTRIES.md).

Batas wilayah Indonesia: Badan Informasi Geospasial (BIG), rilis 2026-06-01, disederhanakan, hanya untuk penggunaan
nonkomersial. Kodenya adalah kode BPS (Badan Pusat Statistik).

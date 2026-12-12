# Location Maps: Bahasa Indonesia

language: id
name: Bahasa Indonesia

Terjemahan dari [en.md](en.md). Cara menambah atau memperbaiki bahasa ada di [README.md](README.md).

Cara kerja berkas ini:

- Baris yang diawali `## ` adalah nama teks. Jangan diubah.
- Baris di bawahnya, sampai `## ` berikutnya, adalah teksnya. Itulah yang diterjemahkan.
- Baris yang diawali `>` adalah catatan untuk penerjemah dan tidak ditampilkan.
- Kata dalam kurung kurawal, seperti `{n}` atau `{name}`, diisi oleh ekstensi. Biarkan apa adanya, di tempat yang
  sesuai dengan kalimat.
- Satu teks boleh beberapa baris; baris-baris itu digabung dengan spasi. Baris kosong di dalam teks memulai paragraf baru.

# Menu dan ekstensi

## extension.name
Location Maps

## extension.description
Sisipkan peta lokasi untuk wilayah administratif, koordinat, atau kotak batas, atau peta unit administratif beserta
tabel yang mewarnainya. Isi tabelnya dan peta akan mengikuti.

Di Calc, Writer, Draw, atau Impress, pilih Sisipkan > Peta Lokasi, atau tombol peta di samping Sisipkan Bagan. Klik kanan pada peta
untuk pengaturannya. Peta tematik, yang diwarnai dari tabel, hanya bisa di Calc. Indonesia sudah disertakan dalam ekstensi,
hingga tingkat admin 3; 317 negara dan wilayah lainnya diunduh saat pertama kali dipilih.

Batas wilayah: FieldMaps, batas wilayah kemanusiaan yang diselaraskan di perbatasan (UNOCHA, geoBoundaries, U.S.
Department of State, OpenStreetMap), ODbL 1.0, disederhanakan. Indonesia: Badan Informasi Geospasial (BIG), hanya untuk
penggunaan nonkomersial, disederhanakan.
Produk ini memuat spesifikasi dan desain warna yang dikembangkan oleh Cynthia Brewer (http://colorbrewer.org/).

## menu.insert
Peta Lokasi...

## menu.settings
Pengaturan Peta Lokasi...

## toolbar.insert
Peta Lokasi

## toolbar.settings
Pengaturan Peta Lokasi

# Pesan

## message.title
Location Maps

## message.open_document
Buka lembar kerja, dokumen teks, gambar, atau presentasi terlebih dahulu.

## message.drawing_needs_newer
Peta lokasi di Draw dan Impress memerlukan LibreOffice {needed} atau yang lebih baru. Versi yang lebih lama bisa macet saat dokumen ditutup. Ini versi {version}.

## message.thematic_calc_only
Peta tematik hanya bisa dibuat di Calc, karena warnanya berasal dari tabel.

Buka lembar kerja untuk membuat peta tematik. Peta lokasi tetap bisa dibuat di sini.

## message.open_map_first
Buka dokumen yang berisi peta lokasi terlebih dahulu.

## message.select_map
Pilih sebuah peta lokasi terlebih dahulu, atau buka lembar, halaman, atau salindia yang memuatnya.

## message.insert_failed
Peta tidak dapat disisipkan.

## message.settings_failed
Pengaturan tidak dapat diubah.

# Tombol

## button.insert
Sisipkan

## button.ok
OK

## button.cancel
Batal

## button.apply
Terapkan


## button.download
Unduh...
# Jendela pertama: apa yang dipetakan

## chooser.title
Sisipkan peta

## chooser.question
Apa yang ingin Anda petakan?

## chooser.admin
Wilayah administratif

## chooser.admin.text
Provinsi, kabupaten/kota, atau wilayah yang lebih kecil, ditandai merah di antara wilayah sekitarnya

## chooser.point
Koordinat

## chooser.point.text
Satu titik dari lintang dan bujurnya

## chooser.box
Kotak batas

## chooser.box.text
Persegi panjang dari batas barat, selatan, timur, dan utaranya

## chooser.thematic
Peta tematik

## chooser.thematic.text
Unit diwarnai menurut nilai yang Anda ketik di tabel

## chooser.thematic.elsewhere
Memerlukan tabel, jadi hanya bisa di Calc. Buka lembar kerja untuk membuatnya

# Jendela peta lokasi

## location.title.insert
Sisipkan peta lokasi

## location.title.settings
Pengaturan peta lokasi

## location.show
Tampilkan

## location.country
Negara


## location.country_download
{name} (unduh {mb} MB)
## location.level
Admin {n}

## location.lat
Lintang

## location.lon
Bujur

## location.point_label
Label

## location.west
Barat

## location.south
Selatan

## location.east
Timur

## location.north
Utara

## location.around
Cakupan peta

## location.title
Judul

## location.background
Latar

## location.markers
Penanda

## location.marker_style
Gaya penanda

## location.note
Catatan

## location.scalebar
Skala batang

## location.north_arrow
Arah utara

## location.grid
Grid derajat

## location.names
Nama wilayah

## location.help.lat
Contoh: -6.2, 6.2 LS, 6.2 S, atau 6°12'00"LS

## location.help.lon
Contoh: 106.8167, 106.8167 BT, 106.8167 E, atau 106°49'00"BT

## location.help.point_label
Ditulis di samping titik. Kosongkan jika tidak perlu

## location.help.title
Kosongkan untuk peta tanpa judul

## location.help.markers
Satu penanda per baris: lintang, bujur, label. Label boleh dikosongkan. Gunakan ; sebagai pemisah jika angka Anda
memakai koma desimal

## location.help.note
Teks Anda sendiri di bawah peta, misalnya sumber data atau penafian

## location.whole
(seluruh {name})

## location.not_available
(tidak tersedia)

## location.no_level
Batas admin {n} belum ada di komputer ini

## location.level_named
{name} (admin {n}, {count} unit)

## location.level_plain
Admin {n} ({count} unit)

## location.no_boundaries
Belum ada batas wilayah di komputer ini, jadi peta hanya menampilkan grid.

## around.point
Selebar {km} km

## around.just
Wilayahnya saja

## around.times
{times} kali wilayahnya

## symbol.circle
Lingkaran

## symbol.square
Persegi

## symbol.triangle
Segitiga

## symbol.diamond
Belah ketupat

## symbol.star
Bintang

## symbol.none
Teks saja

## colour.dark_blue
Biru tua

## colour.black
Hitam

## colour.red
Merah

## colour.orange
Jingga

## colour.green
Hijau

## colour.purple
Ungu

## paper.white
Putih

## paper.grey
Abu-abu muda

## paper.none
Tanpa latar (transparan)


# Unduhan

## download.title
Unduh batas wilayah

## download.ask
Location Maps perlu mengunduh batas wilayah {names} dari {host}.

Sekitar {mb} MB akan disimpan di komputer ini, di {folder}

Unduh sekarang?

## download.note
Batas wilayah {names} belum ada di komputer ini ({mb} MB untuk diunduh).

## download.needed
Unduh batas wilayah {name} terlebih dahulu.

## download.failed
Batas wilayah tidak dapat diunduh. Periksa koneksi internet, lalu coba lagi.

# Koordinat

## hemisphere.n
> Lintang Utara, Lintang Selatan, Bujur Timur, Bujur Barat.
LU

## hemisphere.s
LS

## hemisphere.e
BT

## hemisphere.w
BB

## coord.empty.lat
Masukkan lintang.

## coord.empty.lon
Masukkan bujur.

## coord.direction.lat
{letter} bukan arah untuk lintang.

## coord.direction.lon
{letter} bukan arah untuk bujur.

## coord.degrees.lat
Lintang bukan angka derajat.

## coord.degrees.lon
Bujur bukan angka derajat.

## coord.both.lat
Tulis lintang dengan tanda minus atau dengan arah, jangan keduanya.

## coord.both.lon
Tulis bujur dengan tanda minus atau dengan arah, jangan keduanya.

## coord.range.lat
Lintang berada antara -90 dan 90.

## coord.range.lon
Bujur berada antara -180 dan 180.

## box.order
Barat harus lebih kecil dari timur, dan selatan lebih kecil dari utara.

## markers.missing
Penanda baris {n}: tulis lintang dan bujur, dipisahkan dengan koma.

## markers.line
Penanda baris {n}: {error}

## markers.too_many
Paling banyak {most} penanda.

# Di peta

## map.area_of_interest
Wilayah kajian

## map.north
U

## map.point_title
{lat}, {lon}

## map.credit_hdx
Batas wilayah: {source} melalui OCHA HDX, diperbarui {date}, CC BY-IGO, disederhanakan.

## map.credit
Batas wilayah: {source}, {license}, disederhanakan.

## map.no_boundaries
Batas wilayah di sini belum tersedia, jadi hanya grid yang digambar.

## map.caption.location
Peta lokasi: {title}

## map.caption.thematic
Peta {area} menurut admin {level}

## undo.insert
Sisipkan peta lokasi

## undo.settings
Pengaturan peta lokasi

## undo.location
Peta lokasi

# Peta tematik: tabel dan jendela

## table.code
Kode

## table.name
Nama

## table.parent
Nama admin {n}

## table.area
Luas (km²)

## table.value
Nilai

## thematic.title
Sisipkan peta tematik

## thematic.country
Negara

## thematic.level
Tingkat

## thematic.area
Wilayah

## thematic.column
Kolom data

## thematic.level_item
Admin {n} ({count} unit)

## thematic.whole_country
Seluruh negara


## thematic.download_first
(unduh batas wilayah terlebih dahulu)
# Pengaturan peta tematik

## settings.symbology
Simbologi

## settings.column
Kolom data

## settings.divide
Dibagi dengan

## settings.per
Per

## settings.colour
Warna isian

## settings.scheme
Skema warna

## settings.method
Metode

## settings.classes
Jumlah kelas

## settings.limits
Batas kelas

## settings.middle
Nilai tengah

## settings.hue
Rona

## settings.palette
Gradasi warna

## settings.nodata
Unit tanpa data

## settings.background
Latar

## settings.labels
Label

## settings.label_size
Ukuran label

## settings.title
Judul

## settings.safe
Hanya gradasi yang aman bagi buta warna

## settings.reverse
Balik urutan warna

## settings.label_fit
Sembunyikan label yang tidak muat

## settings.scalebar
Skala batang

## settings.north
Arah utara

## settings.neighbours
Tampilkan wilayah tetangga

## settings.help.limits
Pisahkan dengan titik koma, misalnya 10; 50; 100

## settings.help.middle
Nilai di bawah dan di atasnya mendapat warna berbeda

## settings.help.title
Kosongkan agar judul otomatis mengikuti judul kolom

## settings.help.divide
Misalnya kolom luas untuk kepadatan, atau kolom jumlah penduduk yang Anda tambahkan untuk angka per penduduk

## settings.legend
Legenda dan jumlah unit

## settings.no_header
(kolom {n}, tanpa judul)

## settings.divide_none
Tidak ada

## settings.other_colour
Warna lain...

## settings.points
{n} pt

## settings.error.middle
Nilai tengah bukan angka.

## settings.error.limits
Batas kelas harus berupa angka, dipisahkan dengan titik koma.

## settings.error.limit_count
Masukkan 1 sampai {most} batas kelas.

## settings.note.no_ramp
Tidak ada gradasi yang cocok dengan filter ini, jadi semua ditampilkan.

## settings.note.no_numbers
Kolom ini tidak berisi angka. Untuk teks, pilih Nilai unik.

## settings.note.empty
Kolom ini kosong.

## settings.note.fewer_classes
Nilai yang sama tetap dalam satu kelas, jadi hanya ada {n} kelas.

## settings.note.single
Simbol tunggal tidak memiliki legenda.

## settings.note.counts
Nilai ini tampak seperti jumlah. Membagi dengan luas atau jumlah penduduk membuat unit yang berbeda ukuran dapat
dibandingkan dengan adil.

## settings.every_unit
semua unit

## symbology.single
Simbol tunggal

## symbology.unique
Nilai unik

## symbology.graduated
Bergradasi

## scheme.seq
Berurutan

## scheme.div
Divergen

## scheme.qual
Kualitatif

## method.natural
Jeda alami (Jenks)

## method.quantile
Kuantil (jumlah sama)

## method.equal
Interval sama

## method.manual
Manual

## method.headtail
Jeda kepala/ekor

## method.geometric
Interval geometris

## method.arithmetic
Deret aritmetika

## hue.all
Semua

## hue.single
Satu rona

## hue.multi
Banyak rona

## nodata.hatch
Arsiran

## nodata.grey
Abu-abu

## nodata.white
Putih

## fill.light_blue
Biru muda

## fill.blue
Biru

## fill.light_green
Hijau muda

## fill.sand
Krem pasir

## fill.grey
Abu-abu

## fill.white
Putih

## labels.none
Tidak ada

## labels.names
Nama

## labels.values
Nilai

## labels.both
Nama dan nilai

# Legenda di peta

## legend.all
Semua nilai

## legend.up_to
sampai {a}

## legend.range
{a} sampai {b}

## legend.over
di atas {a}

## legend.other
lainnya ({n})

## legend.no_data
tidak ada data

## legend.per
{header} per {unit}

## legend.per_many
{header} per {per} {unit}

# Geo Functions: Bahasa Indonesia

language: id
name: Bahasa Indonesia

Terjemahan dari en.md. Baris `## ` adalah nama teks: jangan diubah.

# Ekstensi

## extension.name
Geo Functions

## extension.description
Fungsi Calc untuk tempat di muka Bumi. Membaca dan menulis koordinat (GEO_PARSE, GEO_FORMAT, GEO_CHECK); jarak, arah
dan luas pada elipsoid WGS84 (GEO_DIST, GEO_BEARING, GEO_DEST, GEO_AREA, GEO_LENGTH, GEO_IN_POLY); sel grid
(GEO_CELL_AREA, GEO_DEG_LEN); UTM, Web Mercator, grid Transverse Mercator apa pun dan koordinat berpusat Bumi
(GEO_UTM, GEO_FROM_UTM, GEO_WEBMERC, GEO_FROM_WEBMERC, GEO_TM, GEO_FROM_TM, GEO_ECEF, GEO_FROM_ECEF); lintasan dan
kumpulan titik (GEO_ALONG, GEO_XTRACK, GEO_NEAREST, GEO_CENTROID, GEO_IN_BBOX); tile peta web, geohash, WKT dan
GeoJSON (GEO_TILE, GEO_FROM_TILE, GEO_GEOHASH, GEO_FROM_GEOHASH, GEO_WKT, GEO_GEOJSON); deklinasi magnetik menurut
World Magnetic Model (GEO_MAGDEC); matahari (SUN_RISE, SUN_SET, SUN_NOON, SUN_ELEV, SUN_AZIMUTH, SUN_DAYLENGTH,
SUN_RA, SUN_RSO, SUN_RS); dasarian (CAL_DEKAD); kelembapan, tekanan dan angin (fungsi MET_); evapotranspirasi acuan
menurut FAO-56 (CLIM_ET0, CLIM_ET0_HS); indeks kekeringan dan iklim (CLIM_SPI, CLIM_SPI_CLASS, CLIM_ANOM,
CLIM_ETCCDI); tren (CLIM_SEN, CLIM_MK); limpasan dan saluran (HYD_SCS, HYD_RATIONAL, HYD_TC, HYD_IDF, HYD_MANNING,
HYD_SECTION); frekuensi banjir (HYD_PLOTPOS, HYD_GUMBEL, HYD_LP3); serta skor model (HYD_NSE, HYD_KGE, HYD_PBIAS).
Dibuat untuk dipakai di mana saja di dunia; sedikit metode yang terikat pada satu wilayah menyebutkannya di
bantuannya.

# GEO_PARSE

## parse.description
Membaca koordinat yang ditulis sebagai teks, seperti 6°12'30"S, S 6 12 30 atau 6,2083 LS, dan menghasilkan derajat
desimal. Selatan dan barat bernilai negatif.

## parse.text
teks

## parse.text.description
Koordinat sebagai teks. Angka dikembalikan apa adanya.

## parse.which
jenis

## parse.which.description
Opsional. "lat" atau "lon" (juga "lintang" atau "bujur"): koordinat yang dihasilkan bila teks berisi pasangan, seperti
-6.2, 106.8. Tanpa huruf arah mata angin, pasangan dibaca sebagai lintang lebih dahulu.

# GEO_CHECK

## check.description
Memeriksa lintang dan bujur. Menghasilkan ok, atau masalah pertama yang ditemukan: empty (kosong), unreadable (tidak
terbaca), zero (0/0), swapped (tertukar), lat range (lintang di luar rentang), lon 0-360 (bujur ditulis 0 sampai 360),
lon range (bujur di luar rentang) atau same (lintang sama dengan bujur).

## check.lat
lintang

## check.lat.description
Lintang, berupa angka atau teks.

## check.lon
bujur

## check.lon.description
Bujur, berupa angka atau teks.

# GEO_FORMAT

## format.description
Menulis derajat desimal sebagai teks dengan huruf belahan bumi, seperti 6°12'30.0"S. GEO_PARSE dapat membacanya
kembali.

## format.value
nilai

## format.value.description
Koordinat dalam derajat desimal (selatan dan barat negatif), atau teks yang dapat dibaca GEO_PARSE.

## format.which
jenis

## format.which.description
"lat" atau "lon": huruf yang dipakai, N/S atau E/W.

## format.style
gaya

## format.style.description
Opsional. "dms" (derajat, menit, detik; bawaan), "dm" (derajat dan menit desimal) atau "d" (derajat desimal).

## format.decimals
desimal

## format.decimals.description
Opsional. Jumlah desimal pada angka terakhir: 1 untuk dms, 3 untuk dm dan 5 untuk d bila dikosongkan.

## format.letters
huruf

## format.letters.description
Opsional. "en" untuk N S E W (bawaan), "id" untuk LU LS BT BB.

# GEO_DIST

## dist.description
Jarak dalam meter antara dua titik, menurut lintasan terpendek pada elipsoid WGS84 (elipsoid GPS), teliti jauh di bawah
satu milimeter.

## dist.lat1
lintang1

## dist.lat1.description
Lintang titik pertama, dalam derajat desimal atau sebagai teks.

## dist.lon1
bujur1

## dist.lon1.description
Bujur titik pertama.

## dist.lat2
lintang2

## dist.lat2.description
Lintang titik kedua.

## dist.lon2
bujur2

## dist.lon2.description
Bujur titik kedua.

## dist.method
metode

## dist.method.description
Opsional. "ellipsoid" (bawaan) atau "sphere": rumus haversine pada bola berjari-jari 6371008,8 m, yang dapat berbeda
dari elipsoid hingga sekitar 0,6%.

# GEO_BEARING

## bearing.description
Arah lintasan terpendek dari titik pertama ke titik kedua, dalam derajat searah jarum jam dari utara sejati (0 sampai
360).

## bearing.lat1
lintang1

## bearing.lat1.description
Lintang titik pertama.

## bearing.lon1
bujur1

## bearing.lon1.description
Bujur titik pertama.

## bearing.lat2
lintang2

## bearing.lat2.description
Lintang titik kedua.

## bearing.lon2
bujur2

## bearing.lon2.description
Bujur titik kedua.

## bearing.arrival
tiba

## bearing.arrival.description
Opsional. TRUE untuk arah perjalanan saat tiba di titik kedua; FALSE atau dikosongkan untuk arah saat berangkat.
Keduanya berbeda karena lintasan terpendek melengkung di peta.

# GEO_DEST

## dest.description
Titik yang dicapai dengan menempuh suatu jarak dari titik awal ke arah tertentu, menurut lintasan terpendek.
Menghasilkan lintang dan bujur dalam dua sel (masukkan sebagai rumus larik), atau salah satunya dengan bagian.

## dest.lat
lintang

## dest.lat.description
Lintang titik awal.

## dest.lon
bujur

## dest.lon.description
Bujur titik awal.

## dest.azimuth
azimut

## dest.azimuth.description
Arah saat berangkat, dalam derajat searah jarum jam dari utara sejati.

## dest.distance
jarak

## dest.distance.description
Jarak yang ditempuh, dalam meter.

## dest.part
bagian

## dest.part.description
Opsional. "lat" atau "lon" untuk salah satunya; bila dikosongkan, keduanya.

# GEO_AREA

## area.description
Luas dalam meter persegi dari poligon yang melalui titik-titik secara berurutan, pada elipsoid WGS84. Poligon tertutup
dengan sendirinya. Bagi 10000 untuk hektare, 1000000 untuk km².

## area.lats
lintang

## area.lats.description
Lintang sudut-sudut poligon, rentang yang dibaca baris demi baris. Baris yang kedua selnya kosong dilewati.

## area.lons
bujur

## area.lons.description
Bujur sudut-sudut poligon, rentang berukuran sama.

# GEO_LENGTH

## length.description
Panjang dalam meter dari lintasan yang melalui titik-titik secara berurutan, menurut lintasan terpendek antara setiap
titik dan titik berikutnya.

## length.lats
lintang

## length.lats.description
Lintang titik-titik, rentang yang dibaca baris demi baris. Baris yang kedua selnya kosong dilewati.

## length.lons
bujur

## length.lons.description
Bujur titik-titik, rentang berukuran sama.

## length.cumulative
kumulatif

## length.cumulative.description
Opsional. TRUE untuk jarak yang sudah ditempuh sampai setiap titik, dalam rentang seukuran lintang (masukkan sebagai
rumus larik); FALSE atau dikosongkan untuk totalnya.

# GEO_IN_POLY

## inpoly.description
1 (TRUE) bila sebuah titik berada di dalam poligon, 0 (FALSE) bila di luar. Sisi poligon berupa garis lurus pada grid lintang/bujur, dan poligon
tidak boleh melintasi meridian 180°. Titik yang tepat di sisi dapat masuk atau tidak.

## inpoly.lat
lintang

## inpoly.lat.description
Lintang titik, atau rentang lintang.

## inpoly.lon
bujur

## inpoly.lon.description
Bujur titik, atau rentang bujur.

## inpoly.lats
lintang_poligon

## inpoly.lats.description
Lintang sudut-sudut poligon, berurutan.

## inpoly.lons
bujur_poligon

## inpoly.lons.description
Bujur sudut-sudut poligon, rentang berukuran sama.

# GEO_CELL_AREA

## cellarea.description
Luas dalam meter persegi dari sel grid yang dibatasi dua garis lintang dan dua garis bujur, tepat pada elipsoid
WGS84. Untuk membobot data grid seperti curah hujan atau suhu menurut luas.

## cellarea.lat
lintang

## cellarea.lat.description
Lintang pusat sel.

## cellarea.dlat
dlintang

## cellarea.dlat.description
Tinggi sel dalam derajat lintang, misalnya 0,25.

## cellarea.dlon
dbujur

## cellarea.dlon.description
Opsional. Lebar sel dalam derajat bujur; sama dengan dlintang bila dikosongkan.

# GEO_DEG_LEN

## deglen.description
Panjang dalam meter dari satu derajat lintang atau bujur pada lintang tertentu, pada elipsoid WGS84.

## deglen.lat
lintang

## deglen.lat.description
Lintangnya.

## deglen.axis
sumbu

## deglen.axis.description
Opsional. "lat" untuk satu derajat lintang (utara-selatan, bawaan) atau "lon" untuk satu derajat bujur (timur-barat).

# GEO_UTM

## utm.description
Koordinat UTM sebuah titik: zona, belahan (N atau S), easting dan northing dalam meter, pada WGS84. Menghasilkan
keempatnya dalam satu baris sel (masukkan sebagai rumus larik), atau salah satunya dengan bagian. UTM mencakup lintang
80°LS sampai 84°LU.

## utm.lat
lintang

## utm.lat.description
Lintang titik.

## utm.lon
bujur

## utm.lon.description
Bujur titik.

## utm.part
bagian

## utm.part.description
Opsional. "zone", "hemisphere", "easting" atau "northing" (juga "zona", "belahan"); bila dikosongkan, keempatnya.

## utm.zone
zona

## utm.zone.description
Opsional. Nomor zona 1 sampai 60, dipakai sebagai ganti zona titik itu sendiri, misalnya untuk lokasi yang melintasi
batas zona. Bila dikosongkan, zona mengikuti standar, dengan pengecualian untuk Norwegia dan Svalbard.

# GEO_FROM_UTM

## fromutm.description
Lintang dan bujur dari posisi UTM pada WGS84. Menghasilkan keduanya dalam dua sel (masukkan sebagai rumus larik), atau
salah satunya dengan bagian.

## fromutm.zone
zona

## fromutm.zone.description
Nomor zona, 1 sampai 60.

## fromutm.hemisphere
belahan

## fromutm.hemisphere.description
"N" atau "S" (juga utara/selatan, LU/LS). Bukan huruf pita lintang MGRS.

## fromutm.easting
easting

## fromutm.easting.description
Easting dalam meter.

## fromutm.northing
northing

## fromutm.northing.description
Northing dalam meter.

## fromutm.part
bagian

## fromutm.part.description
Opsional. "lat" atau "lon" untuk salah satunya; bila dikosongkan, keduanya.

# GEO_WEBMERC

## webmerc.description
Koordinat Web Mercator dalam meter (EPSG:3857), proyeksi peta daring dan tile peta. Menghasilkan x dan y dalam dua sel
(masukkan sebagai rumus larik), atau salah satunya dengan bagian. Tidak untuk kutub.

## webmerc.lat
lintang

## webmerc.lat.description
Lintang titik.

## webmerc.lon
bujur

## webmerc.lon.description
Bujur titik.

## webmerc.part
bagian

## webmerc.part.description
Opsional. "x" atau "y" untuk salah satunya; bila dikosongkan, keduanya.

# GEO_FROM_WEBMERC

## fromwebmerc.description
Lintang dan bujur dari posisi Web Mercator (EPSG:3857). Menghasilkan keduanya dalam dua sel (masukkan sebagai rumus
larik), atau salah satunya dengan bagian.

## fromwebmerc.x
x

## fromwebmerc.x.description
x dalam meter, ke timur dari meridian 0°.

## fromwebmerc.y
y

## fromwebmerc.y.description
y dalam meter, ke utara dari ekuator.

## fromwebmerc.part
bagian

## fromwebmerc.part.description
Opsional. "lat" atau "lon" untuk salah satunya; bila dikosongkan, keduanya.

# SUN_RISE

## sunrise.description
Jam matahari terbit pada suatu tanggal, sebagai jam dalam zona waktu yang diberikan (NOAA Solar Calculator, menurut
Meeus). Galat bila matahari tidak terbit hari itu. Format sel sebagai jam (HH:MM) agar terbaca.

## sunrise.lat
lintang

## sunrise.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## sunrise.lon
bujur

## sunrise.lon.description
Bujur dalam derajat desimal (barat negatif), atau sebagai teks.

## sunrise.date
tanggal

## sunrise.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## sunrise.tz
zona

## sunrise.tz.description
Opsional. Zona waktu dalam jam di timur UTC (WIB 7, WITA 8, WIT 9). Bila dikosongkan: UTC.

## sunrise.angle
sudut

## sunrise.angle.description
Opsional. Ketinggian matahari pada saat itu, derajat: -0,833 bila dikosongkan (tepi atas matahari di cakrawala, dengan
refraksi); -6 untuk senja sipil, -12 nautika, -18 astronomis.

# SUN_SET

## sunset.description
Jam matahari terbenam pada suatu tanggal, sebagai jam dalam zona waktu yang diberikan (NOAA Solar Calculator, menurut
Meeus). Galat bila matahari tidak terbenam hari itu. Format sel sebagai jam (HH:MM) agar terbaca.

## sunset.lat
lintang

## sunset.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## sunset.lon
bujur

## sunset.lon.description
Bujur dalam derajat desimal (barat negatif), atau sebagai teks.

## sunset.date
tanggal

## sunset.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## sunset.tz
zona

## sunset.tz.description
Opsional. Zona waktu dalam jam di timur UTC (WIB 7, WITA 8, WIT 9). Bila dikosongkan: UTC.

## sunset.angle
sudut

## sunset.angle.description
Opsional. Ketinggian matahari pada saat itu, derajat: -0,833 bila dikosongkan (tepi atas matahari di cakrawala, dengan
refraksi); -6 untuk senja sipil, -12 nautika, -18 astronomis.

# SUN_NOON

## sunnoon.description
Tengah hari matahari pada suatu tanggal: saat matahari paling tinggi, dalam zona waktu yang diberikan (NOAA). Format
sel sebagai jam (HH:MM) agar terbaca.

## sunnoon.lon
bujur

## sunnoon.lon.description
Bujur dalam derajat desimal (barat negatif), atau sebagai teks.

## sunnoon.date
tanggal

## sunnoon.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## sunnoon.tz
zona

## sunnoon.tz.description
Opsional. Zona waktu dalam jam di timur UTC (WIB 7, WITA 8, WIT 9). Bila dikosongkan: UTC.

# SUN_ELEV

## sunelev.description
Ketinggian matahari di atas cakrawala, derajat, pada tanggal dan jam setempat (NOAA). Negatif di bawah cakrawala.

## sunelev.lat
lintang

## sunelev.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## sunelev.lon
bujur

## sunelev.lon.description
Bujur dalam derajat desimal (barat negatif), atau sebagai teks.

## sunelev.datetime
waktu

## sunelev.datetime.description
Tanggal dan jam setempat, tanggal Calc dengan jamnya.

## sunelev.tz
zona

## sunelev.tz.description
Opsional. Zona waktu dalam jam di timur UTC (WIB 7, WITA 8, WIT 9). Bila dikosongkan: UTC.

## sunelev.refraction
refraksi

## sunelev.refraction.description
Opsional. TRUE atau dikosongkan: seperti terlihat, dengan refraksi atmosfer; FALSE: geometris.

# SUN_AZIMUTH

## sunazimuth.description
Arah matahari, derajat searah jarum jam dari utara sejati, pada tanggal dan jam setempat (NOAA).

## sunazimuth.lat
lintang

## sunazimuth.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## sunazimuth.lon
bujur

## sunazimuth.lon.description
Bujur dalam derajat desimal (barat negatif), atau sebagai teks.

## sunazimuth.datetime
waktu

## sunazimuth.datetime.description
Tanggal dan jam setempat, tanggal Calc dengan jamnya.

## sunazimuth.tz
zona

## sunazimuth.tz.description
Opsional. Zona waktu dalam jam di timur UTC (WIB 7, WITA 8, WIT 9). Bila dikosongkan: UTC.

# SUN_DAYLENGTH

## daylength.description
Lama penyinaran maksimum N suatu hari, jam (FAO-56 pers. 34), dari sudut jam terbenam tanpa refraksi, seperti dipakai
untuk radiasi dan ET0. Terbenam dikurangi terbit sedikit lebih panjang.

## daylength.lat
lintang

## daylength.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## daylength.date
tanggal

## daylength.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

# SUN_RA

## ra.description
Radiasi ekstraterestrial suatu hari, MJ m-2 hari-1 (FAO-56 pers. 21): sinar matahari di puncak atmosfer. Kalikan 0,408
untuk mm/hari penguapan.

## ra.lat
lintang

## ra.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## ra.date
tanggal

## ra.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

# SUN_RSO

## rso.description
Radiasi matahari langit cerah suatu hari, MJ m-2 hari-1 (FAO-56 pers. 37).

## rso.lat
lintang

## rso.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## rso.date
tanggal

## rso.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## rso.elevation
elevasi

## rso.elevation.description
Opsional. Ketinggian di atas permukaan laut, m; 0 bila dikosongkan.

# SUN_RS

## rs.description
Radiasi matahari suatu hari dari jam penyinarannya, MJ m-2 hari-1 (Angstrom, FAO-56 pers. 35).

## rs.lat
lintang

## rs.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## rs.date
tanggal

## rs.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## rs.sunshine
penyinaran

## rs.sunshine.description
Jam penyinaran matahari hari itu, seperti dari alat Campbell-Stokes.

## rs.as
as

## rs.as.description
Opsional. Koefisien Angstrom as, 0,25 bila dikosongkan (tanpa kalibrasi setempat).

## rs.bs
bs

## rs.bs.description
Opsional. Koefisien Angstrom bs, 0,50 bila dikosongkan.

# CAL_DEKAD

## dekad.description
Dasarian (periode sepuluh hari) suatu tanggal: tanggal 1-10, 11-20 dan 21 sampai akhir bulan. 1 sampai 36 dalam
setahun.

## dekad.date
tanggal

## dekad.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## dekad.of
dari

## dekad.of.description
Opsional. "year" (1 sampai 36, bawaan) atau "month" (1 sampai 3). Juga "tahun", "bulan".

# MET_ES

## es.description
Tekanan uap jenuh e°(T), kPa (FAO-56 pers. 11). Bila diisi titik embun, hasilnya tekanan uap aktual.

## es.t
suhu

## es.t.description
Suhu udara, °C.

# MET_EA

## ea.description
Tekanan uap aktual, kPa, dari suhu udara dan kelembapan relatif (FAO-56 pers. 11).

## ea.t
suhu

## ea.t.description
Suhu udara, °C.

## ea.rh
rh

## ea.rh.description
Kelembapan relatif, % (di atas 0, paling tinggi 100).

# MET_VPD

## vpd.description
Defisit tekanan uap, kPa: tekanan uap jenuh dikurangi aktual (FAO-56).

## vpd.t
suhu

## vpd.t.description
Suhu udara, °C.

## vpd.rh
rh

## vpd.rh.description
Kelembapan relatif, % (di atas 0, paling tinggi 100).

# MET_DEWPOINT

## dewpoint.description
Titik embun, °C, dari suhu udara dan kelembapan relatif (FAO-56 pers. 11 diselesaikan untuk suhu). MET_RH adalah
kebalikannya.

## dewpoint.t
suhu

## dewpoint.t.description
Suhu udara, °C.

## dewpoint.rh
rh

## dewpoint.rh.description
Kelembapan relatif, % (di atas 0, paling tinggi 100).

# MET_RH

## rh.description
Kelembapan relatif, %, dari suhu udara dan titik embun (FAO-56 pers. 11).

## rh.t
suhu

## rh.t.description
Suhu udara, °C.

## rh.td
titikembun

## rh.td.description
Titik embun, °C.

# MET_PRESSURE

## pressure.description
Tekanan atmosfer, kPa, pada suatu ketinggian, untuk atmosfer standar 20 °C (FAO-56 pers. 7).

## pressure.elevation
elevasi

## pressure.elevation.description
Ketinggian di atas permukaan laut, m (-500 sampai 9000).

# MET_PSYCHRO

## psychro.description
Konstanta psikrometrik, kPa °C-1, pada suatu tekanan atmosfer (FAO-56 pers. 8).

## psychro.pressure
tekanan

## psychro.pressure.description
Tekanan atmosfer, kPa (lihat MET_PRESSURE).

# MET_WIND2M

## wind2m.description
Kecepatan angin pada 2 m di atas tanah dari kecepatan yang diukur pada ketinggian lain, di atas rumput pendek (FAO-56
pers. 47).

## wind2m.speed
kecepatan

## wind2m.speed.description
Kecepatan angin pada ketinggian ukur, satuan apa saja (hasil dalam satuan yang sama).

## wind2m.height
tinggi

## wind2m.height.description
Tinggi alat ukur di atas tanah, m (misalnya 10).

# MET_WIND_UV

## winduv.description
Komponen ke timur (u) dan ke utara (v) dari angin, dari kecepatan dan arah datangnya. Dua sel (rumus larik), atau satu
dengan bagian.

## winduv.speed
kecepatan

## winduv.speed.description
Kecepatan angin, satuan apa saja.

## winduv.direction
arah

## winduv.direction.description
Arah datang angin, derajat searah jarum jam dari utara (angin utara 0).

## winduv.part
bagian

## winduv.part.description
Opsional. "u" atau "v" untuk salah satunya; bila dikosongkan, keduanya.

# MET_WIND_SD

## windsd.description
Kecepatan angin dan arah datangnya (derajat searah jarum jam dari utara) dari komponen u dan v. Dua sel (rumus larik),
atau satu dengan bagian.

## windsd.u
u

## windsd.u.description
Komponen ke timur.

## windsd.v
v

## windsd.v.description
Komponen ke utara.

## windsd.part
bagian

## windsd.part.description
Opsional. "speed" atau "direction" (juga "kecepatan" atau "arah") untuk salah satunya; bila dikosongkan, keduanya.

# MET_WIND_MEAN

## windmean.description
Rata-rata vektor angin: arah, kecepatan dan kestabilan. AVERAGE biasa dari 350° dan 10° memberi 180°; fungsi ini
memberi 0°.

## windmean.directions
arah

## windmean.directions.description
Arah datang angin, derajat, sebuah rentang.

## windmean.speeds
kecepatan

## windmean.speeds.description
Opsional. Kecepatannya, rentang berukuran sama. Bila dikosongkan, setiap angin sama bobotnya dan kecepatan berupa
panjang resultan rata-rata (0 sampai 1).

## windmean.part
bagian

## windmean.part.description
Opsional. "direction", "speed" atau "steadiness" (kecepatan rata-rata vektor dibagi kecepatan rata-rata, 0 sampai 1);
juga "arah", "kecepatan", "kestabilan". Bila dikosongkan, ketiganya dalam satu baris.

# CLIM_ET0

## et0.description
Evapotranspirasi acuan ET0 suatu hari, mm/hari, metode FAO Penman-Monteith (FAO-56 pers. 6, fluks panas tanah 0).
Kelembapan, angin atau radiasi yang tidak ada diperkirakan sesuai saran FAO-56; sel kosong dianggap tidak ada.

## et0.tmin
tmin

## et0.tmin.description
Suhu udara minimum harian pada 2 m, °C.

## et0.tmax
tmax

## et0.tmax.description
Suhu udara maksimum harian pada 2 m, °C.

## et0.lat
lintang

## et0.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## et0.elevation
elevasi

## et0.elevation.description
Ketinggian tempat di atas permukaan laut, m.

## et0.date
tanggal

## et0.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

## et0.rhmin
rhmin

## et0.rhmin.description
Opsional. Kelembapan relatif minimum harian, %. Dengan rhmax: FAO-56 pers. 17. Untuk RH rata-rata harian, isikan pada
keduanya.

## et0.rhmax
rhmax

## et0.rhmax.description
Opsional. Kelembapan relatif maksimum harian, %. Sendiri: pers. 18. Keduanya kosong: titik embun dianggap Tmin (pers.
48).

## et0.u2
u2

## et0.u2.description
Opsional. Kecepatan angin rata-rata pada 2 m, m/s (MET_WIND2M mengubah dari 10 m). Bila dikosongkan: 2 m/s. Di bawah
0,5 dihitung 0,5.

## et0.rs
rs

## et0.rs.description
Opsional. Radiasi matahari, MJ m-2 hari-1 (SUN_RS dari jam penyinaran). Bila dikosongkan: dari selisih suhu (pers.
50).

## et0.krs
krs

## et0.krs.description
Opsional. Hanya dipakai tanpa rs: 0,16 di pedalaman (bawaan), 0,19 di pesisir.

# CLIM_ET0_HS

## et0hs.description
Evapotranspirasi acuan suatu hari, mm/hari, metode Hargreaves (FAO-56 pers. 52), bila hanya ada data suhu. FAO-56
lebih menyarankan CLIM_ET0 dengan data yang diperkirakan.

## et0hs.tmin
tmin

## et0hs.tmin.description
Suhu udara minimum harian pada 2 m, °C.

## et0hs.tmax
tmax

## et0hs.tmax.description
Suhu udara maksimum harian pada 2 m, °C.

## et0hs.lat
lintang

## et0hs.lat.description
Lintang dalam derajat desimal (selatan negatif), atau sebagai teks.

## et0hs.date
tanggal

## et0hs.date.description
Harinya, tanggal Calc (atau teks yyyy-mm-dd).

# CLIM_SPI

## spi.description
Indeks Presipitasi Terstandar (SPI) tiap total dalam deret hujan bulanan (atau dasarian): distribusi gamma dicocokkan
per bulan kalender selama periode acuan, total nol dihitung terpisah, lalu diubah ke nilai normal baku (WMO-No. 1090).
Dibatasi -3,09 sampai 3,09. Kosong untuk skala - 1 nilai pertama dan bila ada total yang hilang; galat bila suatu
bulan punya kurang dari 4 total bukan nol. Dianjurkan periode acuan minimal 30 tahun, misalnya 1991-2020. Masukkan
pada kolom seukuran data.

## spi.precip
hujan

## spi.precip.description
Total hujan, mm, satu per bulan (atau dasarian), berurutan dan paling lama di awal. Sel kosong berarti bulan yang
hilang.

## spi.scale
skala

## spi.scale.description
Berapa bulan dijumlahkan: 1, 3, 6, 12, 24...

## spi.dates
tanggal

## spi.dates.description
Opsional. Tanggal tiap nilai, rentang berukuran sama: memberi bulan (atau dasarian) dan tahun tiap nilai.

## spi.from
dari

## spi.from.description
Opsional. Tahun pertama periode acuan, misalnya 1991; dianjurkan minimal 30 tahun. Perlu tanggal. Bila dikosongkan:
dari awal data.

## spi.to
sampai

## spi.to.description
Opsional. Tahun terakhir periode acuan, misalnya 2020. Bila dikosongkan: sampai akhir data.

## spi.peryear
per_tahun

## spi.peryear.description
Opsional. 12 untuk bulanan (bawaan) atau 36 untuk dasarian. Tanpa tanggal, kalender dihitung dari nilai pertama.

# CLIM_SPI_CLASS

## spiclass.description
Kelas nilai SPI atau SPEI, menurut WMO-No. 1090: 2,0 ke atas basah ekstrem, 1,5 sampai 1,99 sangat basah, 1,0 sampai
1,49 agak basah, -0,99 sampai 0,99 mendekati normal, -1,0 sampai -1,49 agak kering, -1,5 sampai -1,99 sangat kering,
-2,0 ke bawah kering ekstrem. Nama kelas dalam bahasa Indonesia adalah terjemahan ekstensi ini, bukan istilah resmi
BMKG.

## spiclass.index
indeks

## spiclass.index.description
Nilai SPI atau SPEI.

## spiclass.lang
bahasa

## spiclass.lang.description
Opsional. "en" untuk nama Inggris, "id" untuk Indonesia, atau "number" untuk -3 sampai 3. Bila dikosongkan: bahasa
LibreOffice (Indonesia atau Inggris).

# CLIM_ANOM

## anom.description
Anomali tiap nilai dari rata-rata bulan kalendernya selama periode acuan (atau dari rata-rata seluruh deret, tanpa
tanggal). Masukkan pada rentang seukuran data.

## anom.values
nilai

## anom.values.description
Nilainya, satu kolom atau baris urut waktu, paling lama di awal. Sel kosong dilewati.

## anom.dates
tanggal

## anom.dates.description
Opsional. Tanggal tiap nilai, rentang berukuran sama: memberi bulan (atau dasarian) dan tahun tiap nilai.

## anom.from
dari

## anom.from.description
Opsional. Tahun pertama periode acuan, misalnya 1991. Perlu tanggal. Bila dikosongkan: dari awal data.

## anom.to
sampai

## anom.to.description
Opsional. Tahun terakhir periode acuan, misalnya 2020. Bila dikosongkan: sampai akhir data.

## anom.how
cara

## anom.how.description
Opsional. "difference" (bawaan), "percent" dari rata-rata, atau "z": dibagi simpangan baku. Juga "selisih", "persen",
"baku".

## anom.peryear
per_tahun

## anom.peryear.description
Opsional. Dengan tanggal: 12 (bulanan, bawaan) atau 36 (dasarian). Tanpa tanggal: 1 (bawaan) atau jumlah nilai dalam
setahun, dihitung dari nilai pertama.

# CLIM_SEN

## sen.description
Tren Theil-Sen: median kemiringan antara setiap pasang nilai, dan intersep median(y) - kemiringan x median(t). Tidak
terpengaruh pencilan. Kemiringan per satuan waktu: berikan tahun untuk tren per tahun.

## sen.values
nilai

## sen.values.description
Nilainya, satu kolom atau baris urut waktu, paling lama di awal. Sel kosong dilewati.

## sen.times
waktu

## sen.times.description
Opsional. Waktu tiap nilai (tahun, atau tanggal Calc untuk kemiringan per hari). Bila dikosongkan: 1, 2, 3...

## sen.part
bagian

## sen.part.description
Opsional. "slope" atau "intercept"; juga "kemiringan" atau "intersep". Bila dikosongkan: semuanya dalam satu baris.

# CLIM_MK

## mk.description
Uji Mann-Kendall untuk tren monoton, dua sisi, dengan pendekatan normal dan koreksi nilai kembar (Gilbert 1987). p di
bawah 0,05: ada tren pada taraf 5%. Menganggap tidak ada autokorelasi. Untuk 10 nilai atau kurang, p hanya perkiraan
(Gilbert memberi tabel eksak).

## mk.values
nilai

## mk.values.description
Nilainya, satu kolom atau baris urut waktu, paling lama di awal. Sel kosong dilewati.

## mk.part
bagian

## mk.part.description
Opsional. "p" (nilai p dua sisi), "z" (dengan koreksi kontinuitas), "s" (statistik S) atau "tau" (tau-b Kendall). Bila
dikosongkan: keempatnya dalam satu baris.

# CLIM_ETCCDI

## etccdi.description
Indeks presipitasi ETCCDI atas total harian yang diberikan, biasanya satu tahun (atau satu bulan untuk Rx1day dan
Rx5day). Hari hujan bila 1 mm atau lebih. Sel kosong berarti hari yang hilang: dilewati, dan memutus rangkaian hari.

## etccdi.precip
hujan

## etccdi.precip.description
Hujan harian, mm, hari berurutan, paling lama di awal.

## etccdi.index
indeks

## etccdi.index.description
"rx1day", "rx5day" (total 1 hari, 5 hari terbesar), "sdii" (rata-rata pada hari hujan), "r10mm", "r20mm", "rnnmm"
(jumlah hari dengan paling sedikit 10, 20 atau nn mm), "cdd", "cwd" (rangkaian kering atau basah terpanjang) atau
"prcptot" (total pada hari hujan).

## etccdi.threshold
ambang

## etccdi.threshold.description
Opsional. Untuk rnnmm: nn, mm. Untuk yang lain menggantikan batas hari hujan 1 mm, sehingga bukan lagi definisi
ETCCDI.

# HYD_SCS

## scs.description
Metode regional (AS): bilangan kurva ditabelkan USDA NRCS untuk tanah dan tutupan lahan di AS; periksa terhadap data
setempat. Limpasan langsung suatu hujan, mm, dengan metode bilangan kurva (NEH 630 bab 10): S = 25400/CN - 254, Ia =
0,2 S, Q = (P - Ia)^2 / (P - Ia + S), dan 0 bila P paling tinggi Ia.

## scs.rain
hujan

## scs.rain.description
Hujan badai P, mm.

## scs.cn
cn

## scs.cn.description
Bilangan kurva, di atas 0 dan paling tinggi 100.

## scs.ia
ia

## scs.ia.description
Opsional. Rasio abstraksi awal Ia/S, 0,2 bila dikosongkan. NRCS: bilangan kurva yang dibuat dengan 0,2 tidak berlaku
untuk rasio lain.

# HYD_RATIONAL

## rational.description
Debit puncak, m3/dtk, dengan metode rasional: Q = C i A / 360 (TxDOT pers. 4-20). Untuk DAS kecil tanpa tampungan;
TxDOT membatasinya sekitar 80 ha. Ambil i untuk durasi sama dengan waktu konsentrasi.

## rational.c
c

## rational.c.description
Koefisien limpasan C, 0 sampai 1.

## rational.intensity
intensitas

## rational.intensity.description
Intensitas hujan i, mm/jam.

## rational.area
luas

## rational.area.description
Luas DAS A, ha (1 km2 = 100 ha).

# HYD_TC

## tc.description
Metode regional (AS): persamaan empiris yang dipakai Departemen Transportasi Texas untuk DAS di Texas; periksa
terhadap data setempat. Waktu konsentrasi, menit: Kirpich untuk aliran saluran, 0,0195 L^0,770 S^-0,385, atau Kerby
untuk aliran permukaan, 1,44 (L N)^0,467 S^-0,235 (TxDOT pers. 4-14, 4-15). Hanya dalam rentang Kerby-Kirpich TxDOT,
selain itu #NUM!: saluran utama 1 sampai 50 mil, kemiringan saluran utama paling tinggi 0,02, aliran permukaan paling
panjang 1.200 ft (366 m). Kemiringan di bawah 0,002 dihitung sebagai kemiringan + 0,0005, sesuai anjuran TxDOT. TxDOT
juga memberi luas DAS 0,65 sampai 390 km2, yang tidak dapat diperiksa fungsi ini.

## tc.length
panjang

## tc.length.description
Panjang aliran L, m. Untuk kirpich, saluran utama dikurangi bagian aliran permukaan: 1.244 m (1 mil dikurangi 1.200
ft) sampai 80.467 m (50 mil). Untuk kerby, paling panjang 366 m.

## tc.slope
kemiringan

## tc.slope.description
Kemiringan, m/m (tanpa satuan; 1% adalah 0,01). Untuk kirpich, kemiringan saluran utama dari batas DAS ke outlet,
paling tinggi 0,02. Di bawah 0,002 ditambah 0,0005; dari 0,002 sampai 0,003 TxDOT menyerahkan penyesuaian pada
pertimbangan pengguna, jadi tambahkan sendiri bila perlu.

## tc.method
metode

## tc.method.description
Opsional. "kirpich" (aliran saluran, bawaan) atau "kerby" (aliran permukaan).

## tc.retardance
hambatan

## tc.retardance.description
Untuk kerby: koefisien hambatan N, tepat salah satu dari 0,02 perkerasan; 0,10 tanah padat, halus dan terbuka; 0,20
rumput jarang, tanaman baris atau permukaan padat agak kasar; 0,40 padang rumput, rumput sedang; 0,60 hutan gugur;
0,80 rumput lebat, hutan konifer atau hutan gugur dengan serasah tebal (tabel TxDOT 4-5: jangan diinterpolasi).

# HYD_IDF

## idf.description
Intensitas hujan dari rumus pangkat intensitas-durasi-frekuensi, b / (t + d)^e (TxDOT pers. 4-21); dengan e = 1 bentuk
Talbot. Satuannya mengikuti satuan saat koefisien dicocokkan.

## idf.duration
durasi

## idf.duration.description
Durasi t, biasanya menit. Rentang menghasilkan rentang.

## idf.b
b

## idf.b.description
Koefisien b.

## idf.d
d

## idf.d.description
Opsional. Koefisien d, 0 bila dikosongkan.

## idf.e
e

## idf.e.description
Opsional. Pangkat e, 1 bila dikosongkan.

# HYD_MANNING

## manning.description
Aliran seragam dengan persamaan Manning dalam satuan SI: kecepatan v = (1/n) R^(2/3) S^(1/2) dengan R = luas /
keliling basah, dan debit Q = v A. HYD_SECTION memberi luas dan keliling basah suatu penampang.

## manning.n
n

## manning.n.description
Kekasaran Manning n dari lapisan saluran.

## manning.area
luas

## manning.area.description
Luas aliran A, m2.

## manning.perimeter
keliling

## manning.perimeter.description
Keliling basah, m.

## manning.slope
kemiringan

## manning.slope.description
Kemiringan, m/m (tanpa satuan; 1% adalah 0,01).

## manning.part
bagian

## manning.part.description
Opsional. "velocity" atau "discharge" (m/dtk, m3/dtk); juga "kecepatan" atau "debit". Bila dikosongkan: semuanya dalam
satu baris.

# HYD_SECTION

## section.description
Geometri aliran pada suatu kedalaman di penampang saluran: luas, keliling basah, jari-jari hidrolis dan lebar muka
air, m.

## section.shape
bentuk

## section.shape.description
"rectangle", "trapezoid", "triangle" atau "circle" (pipa); juga "persegi", "trapesium", "segitiga", "lingkaran".

## section.width
lebar

## section.width.description
Lebar dasar, m; diameter untuk lingkaran; diabaikan untuk segitiga.

## section.depth
kedalaman

## section.depth.description
Kedalaman aliran, m (paling tinggi diameter untuk lingkaran).

## section.side
talud

## section.side.description
Opsional. Kemiringan talud z, horizontal per 1 vertikal, untuk trapesium atau segitiga.

## section.part
bagian

## section.part.description
Opsional. "area", "perimeter", "radius" atau "top"; juga "luas", "keliling", "jari" atau "lebar". Bila dikosongkan:
semuanya dalam satu baris.

# HYD_PLOTPOS

## plotpos.description
Posisi plot tiap nilai: peringkat i dari yang terkecil di antara n, (i - a) / (n + 1 - 2a). Memberi peluang tidak
terlampaui, peluang terlampaui, dan kala ulang 1 / peluang terlampaui. Nilai sama mendapat peringkat berurutan.
Masukkan pada rentang seukuran data.

## plotpos.values
nilai

## plotpos.values.description
Nilainya, satu kolom atau baris urut waktu, paling lama di awal. Sel kosong dilewati.

## plotpos.method
metode

## plotpos.method.description
Opsional. "weibull" (a = 0, bawaan), "blom" (0,375), "cunnane" (0,4), "gringorten" (0,44) atau "hazen" (0,5).

## plotpos.part
bagian

## plotpos.part.description
Opsional. "p", "exceedance" atau "period"; juga "peluang", "pelampauan" atau "kala". Bila dikosongkan: semuanya dalam
satu baris.

# HYD_GUMBEL

## gumbel.description
Nilai dengan kala ulang tertentu dari distribusi Gumbel (nilai ekstrem tipe I) yang dicocokkan pada maksimum tahunan.

## gumbel.values
nilai

## gumbel.values.description
Maksimum tahunan (satu per tahun), misalnya debit puncak atau hujan harian maksimum. Sel kosong dilewati.

## gumbel.period
kala

## gumbel.period.description
Kala ulang dalam tahun, di atas 1 (misalnya 2, 10, 50, 100). Rentang menghasilkan rentang.

## gumbel.method
metode

## gumbel.method.description
Opsional. "moments" (bawaan: rata-rata dan simpangan baku sampel) atau "mle" (kemungkinan maksimum).

# HYD_LP3

## lp3.description
Nilai dengan kala ulang tertentu dari distribusi log-Pearson tipe III yang dicocokkan dengan momen logaritma basis 10.
Bukan prosedur lengkap Bulletin 17C AS: tanpa expected moments, uji pencilan rendah atau pembobotan skewness.

## lp3.values
nilai

## lp3.values.description
Maksimum tahunan (satu per tahun), misalnya debit puncak atau hujan harian maksimum. Sel kosong dilewati.

## lp3.period
kala

## lp3.period.description
Kala ulang dalam tahun, di atas 1 (misalnya 2, 10, 50, 100). Rentang menghasilkan rentang.

## lp3.skew
skewness

## lp3.skew.description
Opsional. Skewness logaritma pengganti skewness stasiun, misalnya skewness regional. Kosongkan argumen ini untuk
skewness stasiun: sel kosong dihitung 0.

# HYD_NSE

## nse.description
Efisiensi Nash-Sutcliffe suatu simulasi: 1 - jumlah((sim - obs)^2) / jumlah((obs - rata-rata)^2). 1 sempurna; 0 tidak
lebih baik dari rata-rata pengamatan.

## nse.observed
observasi

## nse.observed.description
Nilai pengamatan.

## nse.simulated
simulasi

## nse.simulated.description
Nilai simulasi, rentang berukuran sama. Pasangan dengan sel kosong dilewati.

# HYD_KGE

## kge.description
Efisiensi Kling-Gupta suatu simulasi (Gupta dkk. 2009): 1 - akar((r - 1)^2 + (rasio simpangan baku - 1)^2 + (rasio
rata-rata - 1)^2). 1 sempurna; rata-rata pengamatan sebagai model bernilai 1 - akar(2), sekitar -0,41.

## kge.observed
observasi

## kge.observed.description
Nilai pengamatan.

## kge.simulated
simulasi

## kge.simulated.description
Nilai simulasi, rentang berukuran sama. Pasangan dengan sel kosong dilewati.

# HYD_PBIAS

## pbias.description
Bias persen suatu simulasi, 100 jumlah(obs - sim) / jumlah(obs) (Moriasi dkk. 2007). Positif bila model terlalu
rendah, negatif bila terlalu tinggi.

## pbias.observed
observasi

## pbias.observed.description
Nilai pengamatan.

## pbias.simulated
simulasi

## pbias.simulated.description
Nilai simulasi, rentang berukuran sama. Pasangan dengan sel kosong dilewati.

# GEO_TM

## tm.description
Easting dan northing suatu titik, meter, pada grid Transverse Mercator apa pun di elipsoid WGS84: beri meridian
tengah, faktor skala, easting dan northing semu serta lintang asalnya. Deret Krüger orde 6 (Karney 2011), metode UTM.
Tidak dihitung lebih dari 60° dari meridian tengah. Untuk grid nasional pada datum lain, geser dulu koordinatnya ke
WGS84. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## tm.lat
lintang

## tm.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## tm.lon
bujur

## tm.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## tm.lon0
bujur0

## tm.lon0.description
Meridian tengah grid, derajat.

## tm.k0
k0

## tm.k0.description
Opsional. Faktor skala pada meridian tengah, misalnya 0,9996 untuk UTM atau 0,9999 untuk banyak grid nasional. Bila
dikosongkan: 1.

## tm.easting0
timur0

## tm.easting0.description
Opsional. Easting semu, meter, ditambahkan ke tiap easting (500000 pada UTM). Bila dikosongkan: 0.

## tm.northing0
utara0

## tm.northing0.description
Opsional. Northing semu, meter (10000000 di selatan ekuator pada UTM). Bila dikosongkan: 0.

## tm.lat0
lintang0

## tm.lat0.description
Opsional. Lintang asal, tempat northing sama dengan northing semu. Bila dikosongkan: ekuator.

## tm.part
bagian

## tm.part.description
Opsional. "easting" atau "northing" untuk salah satunya; juga "e" atau "n". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_FROM_TM

## fromtm.description
Lintang dan bujur, WGS84, dari easting dan northing pada grid Transverse Mercator: kebalikan GEO_TM, dengan argumen
grid yang sama. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## fromtm.easting
easting

## fromtm.easting.description
Easting, meter, atau rentang.

## fromtm.northing
northing

## fromtm.northing.description
Northing, meter, atau rentang berukuran sama.

## fromtm.lon0
bujur0

## fromtm.lon0.description
Meridian tengah grid, derajat.

## fromtm.k0
k0

## fromtm.k0.description
Opsional. Faktor skala pada meridian tengah, misalnya 0,9996 untuk UTM atau 0,9999 untuk banyak grid nasional. Bila
dikosongkan: 1.

## fromtm.easting0
timur0

## fromtm.easting0.description
Opsional. Easting semu, meter, ditambahkan ke tiap easting (500000 pada UTM). Bila dikosongkan: 0.

## fromtm.northing0
utara0

## fromtm.northing0.description
Opsional. Northing semu, meter (10000000 di selatan ekuator pada UTM). Bila dikosongkan: 0.

## fromtm.lat0
lintang0

## fromtm.lat0.description
Opsional. Lintang asal, tempat northing sama dengan northing semu. Bila dikosongkan: ekuator.

## fromtm.part
bagian

## fromtm.part.description
Opsional. "lat" atau "lon" untuk salah satunya; juga "lintang" atau "bujur". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_ECEF

## ecef.description
X, Y dan Z berpusat Bumi (ECEF) suatu titik, meter, pada WGS84: Z ke kutub utara, X ke bujur 0 di ekuator, Y ke 90°BT.
Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## ecef.lat
lintang

## ecef.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## ecef.lon
bujur

## ecef.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## ecef.height
tinggi

## ecef.height.description
Opsional. Tinggi di atas elipsoid, meter (bukan di atas muka laut). Bila dikosongkan: 0.

## ecef.part
bagian

## ecef.part.description
Opsional. "x", "y" atau "z" untuk salah satunya. Bila dikosongkan: semuanya dalam satu baris.

# GEO_FROM_ECEF

## fromecef.description
Lintang, bujur dan tinggi di atas elipsoid WGS84 dari X, Y, Z berpusat Bumi dalam meter: kebalikan GEO_ECEF. Satu
kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## fromecef.x
x

## fromecef.x.description
X, meter, atau rentang.

## fromecef.y
y

## fromecef.y.description
Y, meter, atau rentang berukuran sama.

## fromecef.z
z

## fromecef.z.description
Z, meter, atau rentang berukuran sama.

## fromecef.part
bagian

## fromecef.part.description
Opsional. "lat", "lon" atau "height" untuk salah satunya; juga "lintang", "bujur" atau "tinggi". Bila dikosongkan:
semuanya dalam satu baris.

# GEO_ALONG

## along.description
Titik pada pecahan tertentu sepanjang lintasan terpendek (geodesik) dari titik 1 ke titik 2, pada WGS84. 0,5 adalah
titik tengah. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## along.lat1
lintang1

## along.lat1.description
Lintang titik 1, awal garis.

## along.lon1
bujur1

## along.lon1.description
Bujur titik 1.

## along.lat2
lintang2

## along.lat2.description
Lintang titik 2, akhir garis.

## along.lon2
bujur2

## along.lon2.description
Bujur titik 2.

## along.fraction
pecahan

## along.fraction.description
Opsional. Seberapa jauh, 0 di titik 1 dan 1 di titik 2; di bawah 0 atau di atas 1 melewati ujungnya. Bila dikosongkan:
0,5. Sel kosong dihitung 0.

## along.part
bagian

## along.part.description
Opsional. "lat" atau "lon" untuk salah satunya; juga "lintang" atau "bujur". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_XTRACK

## xtrack.description
Jarak dalam meter dari suatu titik ke lintasan terpendek (geodesik) dari titik 1 ke titik 2, pada WGS84: positif bila
titik di kanan arah dari 1 ke 2, negatif di kiri. Untuk jarak dari jalan, sungai atau jalur terbang.

## xtrack.lat
lintang

## xtrack.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## xtrack.lon
bujur

## xtrack.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## xtrack.lat1
lintang1

## xtrack.lat1.description
Lintang titik 1, awal garis.

## xtrack.lon1
bujur1

## xtrack.lon1.description
Bujur titik 1.

## xtrack.lat2
lintang2

## xtrack.lat2.description
Lintang titik 2, akhir garis.

## xtrack.lon2
bujur2

## xtrack.lon2.description
Bujur titik 2.

## xtrack.segment
segmen

## xtrack.segment.description
Opsional. TRUE (bawaan): hanya bagian di antara kedua titik yang dihitung, sehingga di luar ujung jaraknya ke ujung
itu. FALSE: geodesik diteruskan melewati keduanya. Sel kosong dihitung FALSE.

# GEO_NEAREST

## nearest.description
Titik terdekat dari sekumpulan titik ke suatu titik, pada WGS84: posisinya dalam kumpulan (1 untuk yang pertama, baris
kosong tidak dihitung) dan jaraknya dalam meter. Bila seri, yang pertama dipilih. Pakai INDEX dengan posisi itu untuk
mengambil namanya. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## nearest.lat
lintang

## nearest.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## nearest.lon
bujur

## nearest.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## nearest.lats
lintang_titik

## nearest.lats.description
Lintang titik-titik, satu kolom atau baris. Baris yang kedua selnya kosong dilewati.

## nearest.lons
bujur_titik

## nearest.lons.description
Bujur titik-titik, rentang berukuran sama.

## nearest.part
bagian

## nearest.part.description
Opsional. "position" atau "distance" untuk salah satunya; juga "posisi" atau "jarak". Bila dikosongkan: semuanya dalam
satu baris.

# GEO_CENTROID

## centroid.description
Pusat sekumpulan titik: rata-rata posisi berpusat Buminya, berbobot bila bobot diberikan, lalu dikembalikan ke
permukaan. Berlaku melintasi meridian 180° dan dekat kutub. Pusat titik-titik, bukan titik berat luas poligon.

## centroid.lats
lintang

## centroid.lats.description
Lintang titik-titik, satu kolom atau baris. Baris yang kedua selnya kosong dilewati.

## centroid.lons
bujur

## centroid.lons.description
Bujur titik-titik, rentang berukuran sama.

## centroid.weights
bobot

## centroid.weights.description
Opsional. Bobot tiap titik (0 atau lebih), misalnya jumlah penduduknya; rentang berukuran sama. Bila dikosongkan:
sama.

## centroid.part
bagian

## centroid.part.description
Opsional. "lat" atau "lon" untuk salah satunya; juga "lintang" atau "bujur". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_IN_BBOX

## inbbox.description
1 (TRUE) bila titik di dalam kotak lintang-bujur, termasuk tepinya, selain itu 0. Kotak yang tepi baratnya lebih besar
dari tepi timurnya melintasi meridian 180° (RFC 7946 bagian 5.2), misalnya barat 175, timur -178.

## inbbox.lat
lintang

## inbbox.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## inbbox.lon
bujur

## inbbox.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## inbbox.south
selatan

## inbbox.south.description
Tepi selatan, lintang.

## inbbox.west
barat

## inbbox.west.description
Tepi barat, bujur.

## inbbox.north
utara

## inbbox.north.description
Tepi utara, lintang.

## inbbox.east
timur

## inbbox.east.description
Tepi timur, bujur.

# GEO_TILE

## tile.description
x dan y tile peta web yang memuat suatu titik pada tingkat zoom, menurut penomoran OpenStreetMap dan kebanyakan peta
daring (wiki OpenStreetMap, Slippy map tilenames). #NUM! di luar 85,0511° utara atau selatan, batas tile. Satu kolom
titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## tile.lat
lintang

## tile.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## tile.lon
bujur

## tile.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## tile.zoom
zoom

## tile.zoom.description
Tingkat zoom, bilangan bulat 0 (seluruh dunia dalam satu tile) sampai 30.

## tile.part
bagian

## tile.part.description
Opsional. "x" atau "y" untuk salah satunya. Bila dikosongkan: semuanya dalam satu baris.

# GEO_FROM_TILE

## fromtile.description
Lintang dan bujur sudut barat laut suatu tile peta web. Beri x + 0,5 dan y + 0,5 untuk pusatnya, x + 1 dan y + 1 untuk
sudut tenggaranya. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus larik).

## fromtile.x
x

## fromtile.x.description
x tile, dihitung dari 180°BB.

## fromtile.y
y

## fromtile.y.description
y tile, dihitung dari utara.

## fromtile.zoom
zoom

## fromtile.zoom.description
Tingkat zoom, 0 sampai 30.

## fromtile.part
bagian

## fromtile.part.description
Opsional. "lat" atau "lon" untuk salah satunya; juga "lintang" atau "bujur". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_GEOHASH

## geohash.description
Geohash suatu titik: teks pendek yang selnya memuat titik itu, seperti dibuat ST_GeoHash di PostGIS. Tiap huruf
mempersempit sel; titik yang berdekatan berbagi awalan yang sama.

## geohash.lat
lintang

## geohash.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## geohash.lon
bujur

## geohash.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## geohash.length
panjang

## geohash.length.description
Opsional. Jumlah huruf, 1 sampai 20. Bila dikosongkan: 12. 6 huruf memberi sel sekitar 1,2 km kali 0,6 km di ekuator,
9 sekitar 4,8 m kali 4,8 m.

# GEO_FROM_GEOHASH

## fromgeohash.description
Lintang dan bujur pusat sel suatu geohash. Satu kolom titik menghasilkan satu baris per titik (masukkan sebagai rumus
larik).

## fromgeohash.geohash
geohash

## fromgeohash.geohash.description
Geohash, huruf 0-9 dan b-z tanpa i, l dan o; huruf besar juga dibaca. Format geohash yang hanya angka sebagai teks,
agar 0 di depan tidak hilang.

## fromgeohash.part
bagian

## fromgeohash.part.description
Opsional. "lat" atau "lon" untuk salah satunya; juga "lintang" atau "bujur". Bila dikosongkan: semuanya dalam satu
baris.

# GEO_WKT

## wkt.description
Well-known text (OGC Simple Features) dari titik, beberapa titik, garis atau poligon dari rentang lintang dan bujur:
bujur lebih dulu, sesuai urutan x dan y standar itu. Untuk QGIS, PostGIS dan kebanyakan perangkat lunak SIG.

## wkt.lats
lintang

## wkt.lats.description
Lintang titik-titik, satu kolom atau baris. Baris yang kedua selnya kosong dilewati.

## wkt.lons
bujur

## wkt.lons.description
Bujur titik-titik, rentang berukuran sama.

## wkt.type
jenis

## wkt.type.description
Opsional. "point" (satu pasang sel), "multipoint", "linestring" (atau "line") atau "polygon"; juga "titik", "garis",
"poligon". Bila dikosongkan: titik untuk satu pasang, linestring untuk lebih. Poligon ditutup dan dibalik berlawanan
arah jarum jam secara otomatis.

## wkt.decimals
desimal

## wkt.decimals.description
Opsional. Jumlah desimal, 0 sampai 15. Bila dikosongkan: 6, sekitar 10 cm (RFC 7946 bagian 11.2). Nol di akhir
dibuang.

# GEO_GEOJSON

## geojson.description
Geometri GeoJSON (RFC 7946) dari titik, beberapa titik, garis atau poligon dari rentang lintang dan bujur: bujur lebih
dulu, sesuai ketentuan RFC 7946.

## geojson.lats
lintang

## geojson.lats.description
Lintang titik-titik, satu kolom atau baris. Baris yang kedua selnya kosong dilewati.

## geojson.lons
bujur

## geojson.lons.description
Bujur titik-titik, rentang berukuran sama.

## geojson.type
jenis

## geojson.type.description
Opsional. "point" (satu pasang sel), "multipoint", "linestring" (atau "line") atau "polygon"; juga "titik", "garis",
"poligon". Bila dikosongkan: titik untuk satu pasang, linestring untuk lebih. Poligon ditutup dan dibalik berlawanan
arah jarum jam secara otomatis.

## geojson.decimals
desimal

## geojson.decimals.description
Opsional. Jumlah desimal, 0 sampai 15. Bila dikosongkan: 6, sekitar 10 cm (RFC 7946 bagian 11.2). Nol di akhir
dibuang.

# GEO_MAGDEC

## magdec.description
Deklinasi magnetik di suatu titik pada suatu tanggal: sudut dari utara sejati ke arah jarum kompas, dalam derajat,
positif ke timur, negatif ke barat. Tambahkan ke arah kompas untuk mendapat arah sejati. Dari World Magnetic Model
WMM2025 (NOAA dan British Geological Survey), untuk tanggal 2025,0 sampai 2030,0 dan ketinggian 1 km di bawah elipsoid
sampai 850 km di atasnya; di luar itu #NUM!. Juga #NUM! di zona blackout sekitar kutub magnetik, tempat medan
horizontal pada elipsoid di bawah 2000 nT dan laporan WMM2025 menyebut galat deklinasi sampai 180 derajat. Elemen
"zone" menunjukkannya dan "error" memberi ketidakpastian deklinasi model. Model ini hanya memberi medan utama Bumi:
batuan setempat, baja dan badai magnetik dapat menggeser kompas lebih jauh.

## magdec.lat
lintang

## magdec.lat.description
Lintang titik, derajat (selatan negatif), atau rentang.

## magdec.lon
bujur

## magdec.lon.description
Bujur titik, derajat (barat negatif), atau rentang berukuran sama.

## magdec.date
tanggal

## magdec.date.description
Tanggalnya: tanggal Calc (atau teks seperti 2026-12-08), atau tahun desimal seperti 2026,5.

## magdec.height
tinggi

## magdec.height.description
Opsional. Tinggi di atas elipsoid WGS84, meter, dari -1000 sampai 850000. Bila dikosongkan: 0.

## magdec.element
elemen

## magdec.element.description
Opsional. "declination" (bawaan); "inclination" (inklinasi, derajat, positif ke bawah); "h", "x" (utara), "y" (timur),
"z" (bawah) atau "f" (total), medan dalam nT; "change", perubahan deklinasi per tahun dalam derajat per tahun; "zone",
"ok", "caution" (H di bawah 6000 nT) atau "blackout" (H di bawah 2000 nT); "error", ketidakpastian deklinasi dalam
derajat, akar(0,26^2 + (5417/H)^2) (laporan WMM2025, persamaan 43). Zona dan galat mengikuti H pada elipsoid. Juga
"deklinasi", "inklinasi", "perubahan", "zona", "galat".
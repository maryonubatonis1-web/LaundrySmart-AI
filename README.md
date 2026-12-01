# LaundrySmart AI — Web Management & Business Intelligence

> **"Kelola Transaksi Laundry Lebih Mudah, Analisis Lebih Cerdas dengan AI."**

LaundrySmart AI merupakan aplikasi web profesional berbasis SaaS untuk membantu pemilik dan pengelola usaha laundry dalam mengelola transaksi, memantau keuangan, melacak status pesanan, mengekspor laporan PDF resmi, serta memperoleh analisis rekomendasi strategis menggunakan kecerdasan buatan (Google Gemini API).

Aplikasi ini mengimplementasikan konsep utama **Algoritma dan Struktur Data**:
1. **Struktur Data**: `List[Dictionary]` sebagai representasi utama data transaksi dan pelanggan di memori.
2. **Penyimpanan Permanen**: File JSON dengan mekanisme *atomic write* dan *file locking* yang aman dari kerusakan data.
3. **Linear Search Manual**: Algoritma pencarian sekuensial (`algorithms/searching.py` & `core/algorithms.py`) untuk mencari ID, pelanggan, atau jenis layanan.
4. **Bubble Sort & Quick Sort Manual**: Algoritma pengurutan manual berdasarkan total biaya, berat laundry, atau tanggal dengan pencatatan perbandingan dan pertukaran data (*swaps*).
5. **Pengolahan & Visualisasi Data**: Pandas dan dua jenis visualisasi interaktif Plotly Express (grafik garis pendapatan/tren & grafik batang distribusi status pesanan).
6. **AI Analyst**: Google Gen AI SDK (`google-genai`) untuk interpretasi bisnis cerdas dan rekomendasi operasional dengan proteksi privasi serta fallback lokal.
7. **Laporan Dokumen**: FPDF2 untuk membuat file PDF laporan keuangan resmi yang siap diunduh (mendukung penyertaan ringkasan AI).

---

## 🧭 Navigasi & Struktur Halaman Utama

Aplikasi memiliki tujuh menu utama melalui sidebar minimalis:

### 1. Overview Dashboard
- Empat KPI untuk transaksi dalam rentang tanggal, pembayaran hari ini, pesanan diproses, dan pesanan siap diambil.
- **Grafik Garis** penerimaan pembayaran aktual selama tujuh hari terakhir berdasarkan riwayat pembayaran.
- **Grafik Batang** distribusi jumlah pesanan berdasarkan status pengerjaan (`Antre`, `Sedang Dicuci`, `Sedang Dikeringkan`, `Siap Diambil`, `Sudah Diambil`).
- Ringkasan status operasional dan lima transaksi terbaru.
- Tombol **Laundry baru** membuka halaman pendaftaran.

### 2. Pendaftaran Laundry
- Pilih pelanggan tersimpan atau masukkan pelanggan baru; alamat bersifat opsional.
- Pilih layanan dengan tarif katalog, masukkan berat dan estimasi selesai, lalu lihat total otomatis dan preview pesanan.
- Pembayaran awal opsional; transaksi baru disimpan bersama data pelanggan/transaksi JSON yang digunakan halaman lain.
- Expander **Kelola data pelanggan tersimpan** untuk mencari, mengedit, atau menghapus data pelanggan.

### 3. Manajemen Pembayaran
- KPI tagihan, pencarian Linear Search berdasarkan ID/nama, filter status/metode, pengurutan Bubble Sort, dan paginasi.
- Catat cicilan atau pelunasan; untuk tunai, kelebihan nominal dihitung sebagai kembalian dan hanya sisa tagihan yang dicatat.
- Detail transaksi dan riwayat pembayaran ditampilkan dari JSON aktual. QRIS/transfer harus diverifikasi manual karena belum terhubung ke penyedia pembayaran.

### 4. Manajemen Transaksi
- **Daftar transaksi**: Pencarian Linear Search (ID transaksi, nama pelanggan, atau jenis layanan), filter layanan/status/periode tanggal, pengurutan manual **Bubble Sort** (tanggal & total biaya), dan paginasi.
- **Detail dan status**: Tinjau detail transaksi dan ubah status pengerjaan; perubahan tersimpan pada data transaksi yang sama dengan riwayat status.
- **Pengelolaan data**: Edit/hapus transaksi serta impor/ekspor JSON tetap tersedia pada tab yang terpisah.
- **Impor & Ekspor JSON**:
  - *Ekspor*: Mengunduh seluruh database transaksi ke format file `.json`.
  - *Impor*: Mengunggah file `.json` dengan validasi struktur data ketat (menolak format tidak valid dengan pesan kesalahan informatif).

### 5. Algorithm Lab (Demonstrasi Akademis)
  - Dataset dapat menggunakan transaksi aktif atau 1.000 transaksi simulasi yang hanya dibuat di memori.
  - Membandingkan Linear Search ($O(n)$) dengan Binary Search ($O(log n)$); waktu Quick Sort untuk pengurutan awal Binary Search ditampilkan terpisah.
  - Membandingkan Bubble Sort ($O(n^2)$) dengan Quick Sort ($O(n log n)$ rata-rata, $O(n^2)$ terburuk).
  - Menampilkan jumlah perbandingan, pertukaran, waktu milidetik, dan hasil urutan; seluruh operasi memakai salinan data.

### 6. AI Analyst
  - Menggunakan statistik Pandas untuk transaksi, nilai pesanan, pembayaran diterima, tagihan, layanan, dan status.
  - Google Gen AI memakai model `gemini-2.5-flash` saat API key tersedia; analisis dan tanya jawab hanya mengirimkan agregat tanpa identitas pelanggan.
  - Jika key tidak tersedia atau API gagal, jawaban statistik lokal tetap tersedia dan sumber hasil ditandai sebagai fallback.
  - Omzet pesanan dan pembayaran aktual selalu ditampilkan sebagai metrik terpisah.

### 7. Laporan Usaha
- Filter periode laporan (Semua Periode, Hari Ini, 7 Hari Terakhir, 30 Hari Terakhir, Bulan Ini, Rentang Tanggal Kustom).
  - KPI membedakan nilai pesanan dari pembayaran yang benar-benar tercatat.
  - Dua visualisasi: **Grafik Garis** tren nilai pesanan vs pembayaran diterima, serta **Grafik Batang** distribusi status pesanan.
  - PDF berhalaman otomatis memuat header, periode, tanggal pembuatan, total, rekap harian, rincian transaksi, tagihan belum lunas, serta opsional ringkasan analisis AI.
  - Checkbox memilih rincian KPI, rekap harian, rincian transaksi, tagihan belum lunas, dan ringkasan AI sebelum mengunduh PDF.

---

## 🛠️ Persyaratan & Instalasi

### 1. Buka Folder Project
```powershell
cd "d:\projeck ARYOOOOO"
```

### 2. Buat dan Aktifkan Virtual Environment
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Pasang Library Dependensi
```powershell
pip install -r requirements.txt
```

### 4. Konfigurasi Environment (`.env`)
Salin template `.env.example` ke `.env`:
```text
GEMINI_API_KEY=masukkan_api_key_gemini_anda_di_sini
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=
```
*(Catatan: Jika API key belum diisi, AI Analyst menggunakan fallback statistik lokal berbasis aturan; hasil tersebut bukan respons dari Gemini.)*
Buat hash PBKDF2 untuk password administrator melalui perintah berikut dan salin hasilnya ke `ADMIN_PASSWORD_HASH`:
```powershell
python -c "from getpass import getpass; from core.auth import hash_password; print(hash_password(getpass('Password administrator: ')))"
```
Password mentah tidak disimpan. Login dinonaktifkan sampai `ADMIN_USERNAME` dan `ADMIN_PASSWORD_HASH` dikonfigurasi melalui `.env` atau Streamlit Secrets; tidak ada akun demonstrasi bawaan.

Fondasi Tahap 1 menggunakan `config.py`, `core/auth.py`, `core/data_manager.py`, dan `core/validators.py`. Data manager menjaga format transaksi yang telah digunakan aplikasi, menyimpan JSON secara atomik, mengunci perubahan bersamaan, dan menolak data rusak tanpa menimpanya.
Tarif inti mengikuti proposal terbaru: Cuci Kering Rp6.000/kg, Cuci dan Setrika Rp7.000/kg, dan Express Rp10.000/kg. Layanan tambahan dari versi proyek yang ada tetap dipertahankan agar data dan fitur lama tidak hilang.

---

## 🚀 Perintah Menjalankan Aplikasi

Jalankan perintah Streamlit berikut di terminal:
```powershell
streamlit run main.py
```
atau
```powershell
streamlit run app.py
```
Aplikasi akan terbuka otomatis di peramban web pada alamat `http://localhost:8501`.

---

## 🧪 Menjalankan Pengujian Unit & Integrasi

Jalankan pengujian dengan `pytest`:
```powershell
python -m pytest -q
```

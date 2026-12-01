from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
CUSTOMERS_FILE = DATA_DIR / "pelanggan.json"
TRANSACTIONS_FILE = DATA_DIR / "transaksi.json"
CONFIG_FILE = DATA_DIR / "konfigurasi.json"

# Status pengerjaan pesanan resmi
ORDER_STATUSES = [
    "Antre",
    "Sedang Dicuci",
    "Sedang Dikeringkan",
    "Siap Diambil",
    "Sudah Diambil"
]

# Status pembayaran sesuai spesifikasi revisi:
# Belum Dibayar, Dibayar Sebagian, Lunas
PAYMENT_STATUSES = [
    "Belum Dibayar",
    "Dibayar Sebagian",
    "Lunas"
]

PAYMENT_METHODS = ["Cash", "QRIS", "Transfer Bank"]

# Jenis layanan laundry beserta harga per kg default
SERVICE_CATALOG = {
    "Cuci Kering": 6000.0,
    "Cuci dan Setrika": 7000.0,
    "Setrika Saja": 5000.0,
    "Express (1 Hari)": 10000.0,
    "Sepatu": 25000.0,
    "Bed Cover / Selimut": 15000.0
}

SERVICE_TYPES = list(SERVICE_CATALOG.keys())

# Pastikan folder data tersedia
DATA_DIR.mkdir(parents=True, exist_ok=True)

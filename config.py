"""Application configuration shared by the existing project and core modules."""

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
# Keep the prior config.settings module importable during the staged migration.
__path__ = [str(ROOT_DIR / "config")]
DATA_DIR = ROOT_DIR / "data"
CUSTOMERS_FILE = DATA_DIR / "pelanggan.json"
TRANSACTIONS_FILE = DATA_DIR / "transaksi.json"
TRANSACTIONS_PATH = TRANSACTIONS_FILE

ORDER_STATUSES = [
    "Antre",
    "Sedang Dicuci",
    "Sedang Dikeringkan",
    "Siap Diambil",
    "Sudah Diambil",
]
PAYMENT_STATUSES = ["Belum Dibayar", "Dibayar Sebagian", "Lunas"]
PAYMENT_METHODS = ["Cash", "QRIS", "Transfer Bank"]
SERVICE_CATALOG = {
    "Cuci Kering": 6000.0,
    "Cuci dan Setrika": 7000.0,
    "Setrika Saja": 5000.0,
    "Express (1 Hari)": 10000.0,
    "Sepatu": 25000.0,
    "Bed Cover / Selimut": 15000.0,
}
SERVICE_TYPES = list(SERVICE_CATALOG)

DATA_DIR.mkdir(parents=True, exist_ok=True)

__all__ = [
    "CUSTOMERS_FILE",
    "DATA_DIR",
    "ORDER_STATUSES",
    "PAYMENT_METHODS",
    "PAYMENT_STATUSES",
    "ROOT_DIR",
    "SERVICE_CATALOG",
    "SERVICE_TYPES",
    "TRANSACTIONS_FILE",
    "TRANSACTIONS_PATH",
]

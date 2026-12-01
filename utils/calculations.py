import math
from datetime import date, datetime, timedelta
from typing import Any


def calculate_total(weight_kg: float, price_per_kg: float) -> float:
    """Menghitung total biaya = berat x harga per kg (dibulatkan 2 desimal)."""
    return round(float(weight_kg) * float(price_per_kg), 2)


def calculate_balance(total: float, paid: float) -> float:
    """Menghitung sisa pembayaran = max(0, total biaya - pembayaran diterima)."""
    return round(max(0.0, float(total) - float(paid)), 2)


def payment_status(total: float, paid: float) -> str:
    """
    Menghitung status pembayaran otomatis sesuai spesifikasi:
    - Belum Dibayar  : jika belum ada pembayaran (paid <= 0)
    - Lunas          : jika pembayaran mencukupi total biaya (paid >= total)
    - Dibayar Sebagian: jika sudah membayar sebagian (0 < paid < total)
    """
    t = float(total)
    p = float(paid)
    if p <= 0:
        return "Belum Dibayar"
    if p + 1e-6 >= t:
        return "Lunas"
    return "Dibayar Sebagian"


def normalize_payment_status(status: str) -> str:
    """Normalisasi status pembayaran lama atau variasi input ke standar resmi."""
    s = str(status).strip().lower()
    mapping = {
        "belum bayar": "Belum Dibayar",
        "belum dibayar": "Belum Dibayar",
        "dibayar sebagian": "Dibayar Sebagian",
        "belum lunas": "Dibayar Sebagian",
        "sebagian": "Dibayar Sebagian",
        "lunas": "Lunas",
        "paid": "Lunas",
        "unpaid": "Belum Dibayar",
    }
    return mapping.get(s, "Belum Dibayar")


def normalize_order_status(status: str) -> str:
    """Migrasikan status lama ke lima status pengerjaan resmi."""
    s = str(status).strip().lower()
    mapping = {
        "antre": "Antre",
        "diterima": "Antre",
        "antri": "Antre",
        "sedang dicuci": "Sedang Dicuci",
        "proses": "Sedang Dicuci",
        "diproses": "Sedang Dicuci",
        "dicuci": "Sedang Dicuci",
        "sedang dikeringkan": "Sedang Dikeringkan",
        "dikeringkan": "Sedang Dikeringkan",
        "disetrika": "Sedang Dikeringkan",
        "siap diambil": "Siap Diambil",
        "selesai": "Siap Diambil",
        "sudah diambil": "Sudah Diambil",
        "diambil": "Sudah Diambil",
    }
    return mapping.get(s, "Antre")


def payment_totals_by_day(
    transactions: list[dict[str, Any]],
    start_date: date,
    end_date: date,
) -> dict[date, float]:
    totals = {
        start_date + timedelta(days=offset): 0.0
        for offset in range(max(0, (end_date - start_date).days + 1))
    }
    for transaction in transactions:
        history = transaction.get("riwayat_pembayaran", [])
        if not isinstance(history, list):
            continue
        for payment in history:
            if not isinstance(payment, dict):
                continue
            try:
                payment_date = datetime.fromisoformat(
                    str(payment.get("waktu", ""))[:19]
                ).date()
                amount = float(payment.get("jumlah", 0))
            except (TypeError, ValueError):
                continue
            if math.isfinite(amount) and start_date <= payment_date <= end_date:
                totals[payment_date] = totals.get(payment_date, 0.0) + amount
    return totals

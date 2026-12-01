import math
import re
from datetime import date, datetime
from typing import Any

from config import SERVICE_TYPES


def validate_name(value: Any) -> bool:
    return isinstance(value, str) and 2 <= len(value.strip()) <= 100


def validate_whatsapp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    normalized = re.sub(r"[\s()-]", "", value)
    return bool(re.fullmatch(r"(?:\+62|62|0)8\d{8,11}", normalized))


def validate_weight(value: Any) -> bool:
    try:
        numeric_value = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(numeric_value) and numeric_value > 0


def validate_date(value: Any) -> bool:
    if isinstance(value, datetime):
        return True
    if isinstance(value, date):
        return True
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        date.fromisoformat(value.strip()[:10])
    except ValueError:
        return False
    return True


def validate_service(value: Any, services: list[str] | None = None) -> bool:
    allowed_services = SERVICE_TYPES if services is None else services
    return isinstance(value, str) and value in allowed_services


def validate_payment_amount(
    value: Any,
    maximum: float | None = None,
    allow_zero: bool = True,
) -> bool:
    try:
        amount = float(value)
    except (TypeError, ValueError):
        return False
    if not math.isfinite(amount) or amount < 0 or (not allow_zero and amount == 0):
        return False
    return maximum is None or amount <= maximum


def validate_transaction_data(
    customer_id: str,
    customer_name: str,
    service_type: str,
    weight: float,
    price_per_kg: float,
    paid: float = 0.0,
) -> tuple[bool, str]:
    if not customer_id or not str(customer_id).strip():
        return False, "Pelanggan harus dipilih atau diisi."
    if not validate_name(customer_name):
        return False, "Nama harus terdiri dari 2 sampai 100 karakter."
    if not validate_service(service_type):
        return False, "Jenis layanan tidak valid."
    if not validate_weight(weight):
        return False, "Berat laundry harus lebih besar dari nol."
    if not validate_payment_amount(price_per_kg):
        return False, "Harga per kilogram tidak boleh negatif."
    if not validate_payment_amount(paid):
        return False, "Jumlah pembayaran tidak boleh negatif."
    total = float(weight) * float(price_per_kg)
    if float(paid) > total:
        return False, "Pembayaran tidak boleh melebihi total biaya."
    return True, "Validasi berhasil."


def valid_name(value: Any) -> bool:
    return validate_name(value)


def valid_phone(value: Any) -> bool:
    return validate_whatsapp(value)


def valid_positive_number(value: Any) -> bool:
    return validate_weight(value)


def valid_nonnegative_number(value: Any) -> bool:
    return validate_payment_amount(value)


def parse_iso_date(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        try:
            return datetime.combine(date.fromisoformat(value), datetime.min.time())
        except ValueError:
            return None

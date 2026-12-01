import json
import errno
import math
import os
import tempfile
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from threading import RLock
from typing import Any, Callable, Generator

from config import (
    ORDER_STATUSES,
    PAYMENT_METHODS,
    PAYMENT_STATUSES,
    SERVICE_TYPES,
    TRANSACTIONS_PATH,
)
from core.validators import (
    validate_date,
    validate_name,
    validate_payment_amount,
    validate_service,
    validate_weight,
    validate_whatsapp,
)
from utils.calculations import calculate_balance


class DataCorruptionError(ValueError):
    """Raised when persisted transactions are malformed; the source file is preserved."""


_thread_locks: dict[str, RLock] = {}
_thread_locks_guard = RLock()


def _transaction_path(file_path: str | Path | None) -> Path:
    return Path(file_path) if file_path is not None else TRANSACTIONS_PATH


def _thread_lock(path: Path) -> RLock:
    key = str(path.resolve())
    with _thread_locks_guard:
        return _thread_locks.setdefault(key, RLock())


@contextmanager
def _locked(path: Path, timeout: float = 10.0) -> Generator[None, None, None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_suffix(path.suffix + ".lock")
    with _thread_lock(path):
        with lock_path.open("a+b") as lock_file:
            lock_file.seek(0, os.SEEK_END)
            if lock_file.tell() == 0:
                lock_file.write(b"\0")
                lock_file.flush()
            started = time.monotonic()
            locked = False
            while not locked:
                try:
                    if os.name == "nt":
                        import msvcrt

                        lock_file.seek(0)
                        msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
                except OSError as exc:
                    contention = exc.errno in (errno.EACCES, errno.EAGAIN) or getattr(
                        exc, "winerror", None
                    ) in (33, 36)
                    if not contention:
                        raise
                    if time.monotonic() - started >= timeout:
                        raise TimeoutError(
                            f"Gagal memperoleh kunci transaksi: {path}"
                        ) from exc
                    time.sleep(0.05)
            try:
                yield
            finally:
                if os.name == "nt":
                    import msvcrt

                    lock_file.seek(0)
                    msvcrt.locking(lock_file.fileno(), msvcrt.LK_UNLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _read_unlocked(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        _write_unlocked(path, [])
        return []
    try:
        with path.open("r", encoding="utf-8") as file:
            transactions = json.load(file)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise DataCorruptionError(
            f"File transaksi rusak dan tidak diubah: {path}"
        ) from exc
    except OSError as exc:
        raise OSError(f"Gagal membaca file transaksi: {path}") from exc
    if not isinstance(transactions, list):
        raise DataCorruptionError(
            f"Format transaksi harus berupa List; file tidak diubah: {path}"
        )
    try:
        _validate_transactions(transactions)
    except ValueError as exc:
        raise DataCorruptionError(
            f"Struktur data transaksi tidak valid dan file tidak diubah: {path}"
        ) from exc
    return transactions


def _write_unlocked(path: Path, transactions: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as file:
            temp_path = file.name
            json.dump(transactions, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        for attempt in range(6):
            try:
                os.replace(temp_path, path)
                break
            except PermissionError:
                if attempt == 5:
                    raise
                time.sleep(0.02 * (attempt + 1))
    except OSError as exc:
        raise OSError(f"Gagal menyimpan file transaksi: {path}") from exc
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except OSError:
                pass


def _validate_transaction(transaction: Any) -> None:
    if not isinstance(transaction, dict):
        raise ValueError("Setiap transaksi harus berupa Dictionary.")
    required_fields = (
        "id",
        "nama_pelanggan",
        "tanggal_transaksi",
        "jenis_layanan",
        "berat_cucian",
        "harga_per_kg",
        "total_biaya",
        "jumlah_pembayaran",
        "sisa_pembayaran",
    )
    missing = [field for field in required_fields if field not in transaction]
    if missing:
        raise ValueError(f"Field transaksi wajib tidak tersedia: {', '.join(missing)}.")
    if not isinstance(transaction["id"], str) or not transaction["id"].strip():
        raise ValueError("ID transaksi harus berupa teks yang tidak kosong.")
    if isinstance(transaction["berat_cucian"], bool) or not isinstance(
        transaction["berat_cucian"], (int, float)
    ):
        raise ValueError("Berat transaksi harus disimpan sebagai angka.")
    if not validate_name(transaction["nama_pelanggan"]):
        raise ValueError("Nama pelanggan harus terdiri dari 2 sampai 100 karakter.")
    if not validate_service(transaction["jenis_layanan"], SERVICE_TYPES):
        raise ValueError("Jenis layanan transaksi tidak dikenal.")
    if not validate_weight(transaction["berat_cucian"]):
        raise ValueError("Berat transaksi harus berupa angka lebih besar dari nol.")

    price = transaction["harga_per_kg"]
    total = transaction["total_biaya"]
    paid = transaction["jumlah_pembayaran"]
    balance = transaction["sisa_pembayaran"]
    for field, value in (
        ("harga_per_kg", price),
        ("total_biaya", total),
        ("jumlah_pembayaran", paid),
        ("sisa_pembayaran", balance),
    ):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{field} harus disimpan sebagai angka.")
    if not validate_payment_amount(price):
        raise ValueError("Harga per kg tidak boleh negatif.")
    if not validate_payment_amount(total):
        raise ValueError("Total biaya tidak boleh negatif.")
    if not validate_payment_amount(paid, maximum=float(total)):
        raise ValueError("Jumlah pembayaran tidak valid atau melebihi total biaya.")
    if not validate_payment_amount(balance):
        raise ValueError("Sisa pembayaran tidak boleh negatif.")
    expected_total = round(float(transaction["berat_cucian"]) * float(price), 2)
    if not math.isclose(float(total), expected_total, abs_tol=0.01):
        raise ValueError("Total biaya harus sama dengan berat dikali harga per kg.")
    expected_balance = calculate_balance(float(total), float(paid))
    if not math.isclose(float(balance), expected_balance, abs_tol=0.01):
        raise ValueError("Sisa pembayaran tidak sesuai dengan total dan pembayaran.")
    expected_status = (
        "Belum Dibayar"
        if float(paid) <= 0
        else "Lunas"
        if float(paid) + 1e-6 >= float(total)
        else "Dibayar Sebagian"
    )
    if (
        transaction.get("status_pembayaran") is not None
        and transaction["status_pembayaran"] != expected_status
    ):
        raise ValueError("Status pembayaran tidak sesuai dengan nominal transaksi.")
    phone = transaction.get("nomor_telepon")
    if phone not in (None, "", "-") and not validate_whatsapp(phone):
        raise ValueError("Nomor WhatsApp transaksi tidak valid.")
    transaction_date = transaction.get("tanggal_transaksi")
    if not validate_date(transaction_date):
        raise ValueError("Tanggal transaksi tidak valid.")
    estimated_date = transaction.get("estimasi_selesai")
    if estimated_date is not None and not validate_date(estimated_date):
        raise ValueError("Tanggal estimasi selesai tidak valid.")
    order_status = transaction.get("status_pesanan")
    if order_status is not None and order_status not in ORDER_STATUSES:
        raise ValueError("Status pesanan tidak valid.")
    payment_status = transaction.get("status_pembayaran")
    if payment_status is not None and payment_status not in PAYMENT_STATUSES:
        raise ValueError("Status pembayaran tidak valid.")
    method = transaction.get("metode_pembayaran")
    if method not in (None, "") and method not in PAYMENT_METHODS:
        raise ValueError("Metode pembayaran tidak valid.")


def _validate_transactions(transactions: list[Any]) -> None:
    seen_ids: set[str] = set()
    for transaction in transactions:
        _validate_transaction(transaction)
        transaction_id = transaction["id"]
        if transaction_id in seen_ids:
            raise ValueError(f"ID transaksi duplikat: {transaction_id}")
        seen_ids.add(transaction_id)


def load_transactions(
    file_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    path = _transaction_path(file_path)
    with _locked(path):
        return _read_unlocked(path)


def save_transactions(
    transactions: list[dict[str, Any]],
    file_path: str | Path | None = None,
) -> None:
    if not isinstance(transactions, list):
        raise ValueError("Data transaksi harus berupa List.")
    _validate_transactions(transactions)
    path = _transaction_path(file_path)
    with _locked(path):
        _read_unlocked(path)
        _write_unlocked(path, transactions)


def generate_transaction_id(
    transactions: list[dict[str, Any]] | None = None,
    file_path: str | Path | None = None,
) -> str:
    existing = transactions if transactions is not None else load_transactions(file_path)
    existing_ids = {str(item.get("id", "")) for item in existing}
    date_prefix = datetime.now().strftime("%m%d")
    prefix = f"LS-{date_prefix}-"
    sequence = max(
        (
            int(transaction_id[len(prefix):])
            for transaction_id in existing_ids
            if transaction_id.startswith(prefix)
            and transaction_id[len(prefix):].isdigit()
        ),
        default=0,
    )
    return f"{prefix}{sequence + 1:03d}"


def add_transaction(
    transaction: dict[str, Any],
    file_path: str | Path | None = None,
    *,
    regenerate_id_on_conflict: bool = False,
) -> dict[str, Any]:
    _validate_transaction(transaction)
    path = _transaction_path(file_path)
    with _locked(path):
        transactions = _read_unlocked(path)
        saved = dict(transaction)
        if any(item["id"] == saved["id"] for item in transactions):
            if not regenerate_id_on_conflict:
                raise ValueError(f"ID transaksi sudah digunakan: {saved['id']}")
            saved["id"] = generate_transaction_id(transactions)
            _validate_transaction(saved)
        if any(item["id"] == saved["id"] for item in transactions):
            raise ValueError(f"ID transaksi sudah digunakan: {saved['id']}")
        transactions.append(saved)
        _write_unlocked(path, transactions)
        return saved


def merge_transactions(
    new_transactions: list[dict[str, Any]],
    file_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    if not isinstance(new_transactions, list):
        raise ValueError("Data transaksi harus berupa List.")
    for transaction in new_transactions:
        _validate_transaction(transaction)

    path = _transaction_path(file_path)
    with _locked(path):
        transactions = _read_unlocked(path)
        existing_ids = {item["id"] for item in transactions}
        added = []
        for transaction in new_transactions:
            saved = dict(transaction)
            if saved["id"] in existing_ids:
                saved["id"] = generate_transaction_id(transactions)
            if saved["id"] in existing_ids:
                raise ValueError(f"ID transaksi sudah digunakan: {saved['id']}")
            existing_ids.add(saved["id"])
            transactions.append(saved)
            added.append(saved)
        _write_unlocked(path, transactions)
        return added


def update_transaction(
    transaction_id: str,
    updates: dict[str, Any],
    file_path: str | Path | None = None,
) -> dict[str, Any]:
    if not isinstance(updates, dict) or "id" in updates:
        raise ValueError("Pembaruan harus berupa Dictionary tanpa perubahan ID.")
    path = _transaction_path(file_path)
    with _locked(path):
        transactions = _read_unlocked(path)
        for index, transaction in enumerate(transactions):
            if transaction["id"] == transaction_id:
                updated = {**transaction, **updates}
                _validate_transaction(updated)
                transactions[index] = updated
                _write_unlocked(path, transactions)
                return dict(updated)
    raise KeyError(f"Transaksi tidak ditemukan: {transaction_id}")


def mutate_transaction(
    transaction_id: str,
    mutator: Callable[[dict[str, Any]], dict[str, Any]],
    file_path: str | Path | None = None,
) -> dict[str, Any]:
    if not callable(mutator):
        raise TypeError("Mutator transaksi harus berupa fungsi.")
    path = _transaction_path(file_path)
    with _locked(path):
        transactions = _read_unlocked(path)
        for index, transaction in enumerate(transactions):
            if transaction["id"] != transaction_id:
                continue
            updated = mutator(dict(transaction))
            if not isinstance(updated, dict) or updated.get("id") != transaction_id:
                raise ValueError("Mutasi tidak boleh menghapus atau mengubah ID transaksi.")
            _validate_transaction(updated)
            transactions[index] = updated
            _write_unlocked(path, transactions)
            return dict(updated)
    raise KeyError(f"Transaksi tidak ditemukan: {transaction_id}")


def delete_transaction(
    transaction_id: str,
    file_path: str | Path | None = None,
) -> bool:
    path = _transaction_path(file_path)
    with _locked(path):
        transactions = _read_unlocked(path)
        remaining = [item for item in transactions if item["id"] != transaction_id]
        if len(remaining) == len(transactions):
            return False
        _write_unlocked(path, remaining)
        return True


def get_transaction_by_id(
    transaction_id: str,
    file_path: str | Path | None = None,
) -> dict[str, Any] | None:
    transactions = load_transactions(file_path)
    return next(
        (dict(item) for item in transactions if item["id"] == transaction_id),
        None,
    )

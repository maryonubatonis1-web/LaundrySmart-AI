from datetime import datetime
from typing import Any, Callable

from config import PAYMENT_METHODS, TRANSACTIONS_FILE
from core.data_manager import load_transactions, mutate_transaction
from utils.calculations import calculate_balance, payment_status
from utils.validators import valid_nonnegative_number


class PaymentService:
    def __init__(self):
        self.file = TRANSACTIONS_FILE

    def get_all(self) -> list[dict]:
        return load_transactions(self.file)

    def record(
        self,
        transaction_id: str,
        payment: float,
        payment_method: str = "Cash",
    ) -> tuple[bool, str]:
        if not valid_nonnegative_number(payment):
            return False, "Jumlah pembayaran tidak boleh negatif."
        if payment <= 0:
            return False, "Jumlah pembayaran harus lebih dari nol."
        if payment_method not in PAYMENT_METHODS:
            return False, "Metode pembayaran tidak valid."

        def add_payment(transaction: dict) -> dict:
            total = float(transaction["total_biaya"])
            paid = float(transaction["jumlah_pembayaran"]) + float(payment)
            if paid > total + 1e-9:
                raise ValueError("Pembayaran tidak boleh melebihi sisa tagihan.")
            transaction["jumlah_pembayaran"] = round(paid, 2)
            transaction["sisa_pembayaran"] = calculate_balance(total, paid)
            transaction["status_pembayaran"] = payment_status(total, paid)
            transaction["metode_pembayaran"] = payment_method
            history = transaction.setdefault("riwayat_pembayaran", [])
            history.append({
                "jumlah": round(float(payment), 2),
                "metode": payment_method,
                "waktu": datetime.now().isoformat(timespec="seconds"),
            })
            return transaction

        return self._mutate(transaction_id, add_payment, "Pembayaran berhasil dicatat.")

    def set_payment_method(
        self,
        transaction_id: str,
        payment_method: str,
    ) -> tuple[bool, str]:
        if payment_method not in PAYMENT_METHODS:
            return False, "Metode pembayaran tidak valid."

        def update_method(transaction: dict) -> dict:
            if float(transaction.get("jumlah_pembayaran", 0)) <= 0:
                raise ValueError("Belum ada pembayaran untuk diberi metode.")
            transaction["metode_pembayaran"] = payment_method
            return transaction

        return self._mutate(
            transaction_id,
            update_method,
            "Metode pembayaran berhasil disimpan.",
        )

    def set_paid_amount(
        self,
        transaction_id: str,
        paid_amount: float,
    ) -> tuple[bool, str]:
        if not valid_nonnegative_number(paid_amount):
            return False, "Jumlah pembayaran tidak boleh negatif."

        def update_amount(transaction: dict) -> dict:
            total = float(transaction["total_biaya"])
            if paid_amount > total + 1e-9:
                raise ValueError("Pembayaran tidak boleh melebihi total biaya.")
            transaction["jumlah_pembayaran"] = round(float(paid_amount), 2)
            transaction["sisa_pembayaran"] = calculate_balance(total, paid_amount)
            transaction["status_pembayaran"] = payment_status(total, paid_amount)
            return transaction

        return self._mutate(
            transaction_id,
            update_amount,
            "Jumlah pembayaran berhasil diperbarui.",
        )

    def _mutate(
        self,
        transaction_id: str,
        mutator: Callable[[dict[str, Any]], dict[str, Any]],
        success_message: str,
    ) -> tuple[bool, str]:
        try:
            mutate_transaction(transaction_id, mutator, self.file)
        except KeyError:
            return False, "Transaksi tidak ditemukan."
        except ValueError as exc:
            return False, str(exc)
        return True, success_message

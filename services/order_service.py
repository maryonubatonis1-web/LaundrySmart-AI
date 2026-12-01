from datetime import datetime
from typing import Any

from config import ORDER_STATUSES, TRANSACTIONS_FILE
from core.data_manager import load_transactions, mutate_transaction


class OrderService:
    def __init__(self):
        self.file = TRANSACTIONS_FILE

    def get_all(self) -> list[dict]:
        return load_transactions(self.file)

    def change_status(self, transaction_id: str, status: str) -> tuple[bool, str]:
        if status not in ORDER_STATUSES:
            return False, "Status pesanan tidak valid."
        changed = False

        def update_status(transaction: dict[str, Any]) -> dict[str, Any]:
            nonlocal changed
            if transaction["status_pesanan"] == status:
                return transaction
            changed = True
            transaction["status_pesanan"] = status
            history = transaction.setdefault("riwayat_status", [])
            history.append({
                "status": status,
                "waktu": datetime.now().isoformat(timespec="seconds"),
            })
            return transaction

        try:
            mutate_transaction(transaction_id, update_status, self.file)
        except KeyError:
            return False, "Transaksi tidak ditemukan."
        except ValueError as exc:
            return False, str(exc)
        message = (
            "Status pesanan berhasil diperbarui."
            if changed
            else "Status pesanan sudah menggunakan status tersebut."
        )
        return True, message

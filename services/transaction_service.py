import json
from datetime import datetime
from uuid import uuid4

from config import TRANSACTIONS_FILE, PAYMENT_METHODS
from core.data_manager import (
    add_transaction as persist_transaction,
    delete_transaction as remove_transaction,
    generate_transaction_id,
    load_transactions,
    merge_transactions,
    mutate_transaction,
    save_transactions,
)
from utils.calculations import (
    calculate_total,
    calculate_balance,
    payment_status,
    normalize_order_status
)
from utils.validators import valid_positive_number, valid_nonnegative_number


class TransactionService:
    def __init__(self):
        self.file = TRANSACTIONS_FILE

    def get_all(self) -> list[dict]:
        return load_transactions(self.file)

    def get_by_id(self, transaction_id: str) -> dict | None:
        """Mengambil satu data transaksi berdasarkan ID."""
        return next((item for item in self.get_all() if item.get("id") == transaction_id), None)

    def add(
        self,
        customer_name: str,
        service_type: str,
        weight: float,
        price_per_kg: float,
        paid_amount: float = 0.0,
        order_status: str = "Antre",
        phone: str = "-",
        note: str = "",
        custom_date: str | None = None,
        customer_id: str | None = None,
        payment_method: str = "Cash",
        address: str = "",
        estimated_date: str | None = None,
    ) -> tuple[dict | None, str]:
        """Menambahkan transaksi baru dengan validasi ketat dan penomoran unik otomatis."""
        if not customer_name or not customer_name.strip():
            return None, "Nama pelanggan wajib diisi."
        if not valid_positive_number(weight):
            return None, "Berat laundry harus lebih dari nol (berat > 0)."
        if not valid_nonnegative_number(price_per_kg):
            return None, "Harga per kilogram tidak boleh negatif."
        if not valid_nonnegative_number(paid_amount):
            return None, "Pembayaran diterima tidak boleh negatif."
        if paid_amount > 0 and payment_method not in PAYMENT_METHODS:
            return None, "Metode pembayaran tidak valid."
        if paid_amount == 0 and payment_method not in ("", *PAYMENT_METHODS):
            return None, "Metode pembayaran tidak valid."

        total = calculate_total(weight, price_per_kg)
        if paid_amount > total + 1e-6:
            return None, f"Pembayaran diterima (Rp {paid_amount:,.0f}) tidak boleh melebihi total biaya (Rp {total:,.0f})."

        status_order = normalize_order_status(order_status)
        status_pay = payment_status(total, paid_amount)
        balance = calculate_balance(total, paid_amount)
        now_iso = custom_date if custom_date else datetime.now().isoformat(timespec="seconds")

        tx_id = generate_transaction_id(self.get_all())

        transaction = {
            "id": tx_id,
            "customer_id": customer_id,
            "nama_pelanggan": customer_name.strip(),
            "nomor_telepon": phone.strip() if phone else "-",
            "alamat": address.strip(),
            "tanggal_transaksi": now_iso,
            "estimasi_selesai": estimated_date,
            "jenis_layanan": service_type.strip(),
            "berat_cucian": round(float(weight), 2),
            "harga_per_kg": round(float(price_per_kg), 2),
            "total_biaya": total,
            "jumlah_pembayaran": round(float(paid_amount), 2),
            "sisa_pembayaran": balance,
            "status_pembayaran": status_pay,
            "status_pesanan": status_order,
            "metode_pembayaran": payment_method if paid_amount > 0 else "",
            "riwayat_pembayaran": ([{
                "jumlah": round(float(paid_amount), 2),
                "metode": payment_method,
                "waktu": now_iso,
            }] if paid_amount > 0 else []),
            "catatan": note.strip() if note else "",
            "riwayat_status": [{
                "status": status_order,
                "waktu": now_iso,
            }],
        }

        try:
            transaction = persist_transaction(
                transaction,
                self.file,
                regenerate_id_on_conflict=True,
            )
        except ValueError as exc:
            return None, str(exc)
        return transaction, "Transaksi berhasil disimpan ke database."

    def update(
        self,
        transaction_id: str,
        customer_name: str,
        service_type: str,
        weight: float,
        price_per_kg: float,
        paid_amount: float,
        order_status: str,
        phone: str = "-",
        note: str = "",
    ) -> tuple[bool, str]:
        """Memperbarui transaksi yang sudah ada."""
        if not customer_name or not customer_name.strip():
            return False, "Nama pelanggan tidak boleh kosong."
        if not valid_positive_number(weight):
            return False, "Berat cucian harus lebih dari nol."
        if not valid_nonnegative_number(price_per_kg):
            return False, "Harga per kilogram tidak boleh negatif."
        if not valid_nonnegative_number(paid_amount):
            return False, "Pembayaran diterima tidak boleh negatif."

        total = calculate_total(weight, price_per_kg)
        if paid_amount > total + 1e-6:
            return False, f"Pembayaran tidak boleh melebihi total biaya ({total})."

        def update_fields(target: dict) -> dict:
            old_order_status = target.get("status_pesanan")
            target["nama_pelanggan"] = customer_name.strip()
            target["nomor_telepon"] = phone.strip()
            target["jenis_layanan"] = service_type.strip()
            target["berat_cucian"] = round(float(weight), 2)
            target["harga_per_kg"] = round(float(price_per_kg), 2)
            target["total_biaya"] = total
            target["jumlah_pembayaran"] = round(float(paid_amount), 2)
            target["sisa_pembayaran"] = calculate_balance(total, paid_amount)
            target["status_pembayaran"] = payment_status(total, paid_amount)
            target["catatan"] = note.strip()
            normalized_status = normalize_order_status(order_status)
            target["status_pesanan"] = normalized_status
            if normalized_status != old_order_status:
                history = target.setdefault("riwayat_status", [])
                history.append({
                    "status": normalized_status,
                    "waktu": datetime.now().isoformat(timespec="seconds"),
                })
            return target

        try:
            mutate_transaction(transaction_id, update_fields, self.file)
        except KeyError:
            return False, f"Transaksi dengan ID {transaction_id} tidak ditemukan."
        except ValueError as exc:
            return False, str(exc)
        return True, "Data transaksi berhasil diperbarui."

    def delete(self, transaction_id: str) -> tuple[bool, str]:
        """Menghapus transaksi berdasarkan ID."""
        try:
            deleted = remove_transaction(transaction_id, self.file)
        except ValueError as exc:
            return False, str(exc)
        if not deleted:
            return False, f"Transaksi {transaction_id} tidak ditemukan."
        return True, f"Transaksi {transaction_id} berhasil dihapus permanen."

    def validate_imported_data(self, raw_data: any) -> tuple[bool, str, list[dict]]:
        """
        Validasi struktur data file JSON impor.
        Menolak jika format tidak valid atau field wajib tidak lengkap.
        """
        if not isinstance(raw_data, list):
            return False, "Format file JSON tidak valid. Data utama harus berupa List transaksi.", []

        if not raw_data:
            return False, "File JSON kosong atau tidak memuat transaksi.", []

        validated_items = []
        for idx, item in enumerate(raw_data):
            if not isinstance(item, dict):
                return False, f"Elemen ke-{idx+1} bukan merupakan Dictionary transaksi yang valid.", []

            # Periksa field wajib
            cust = item.get("nama_pelanggan") or item.get("customer")
            if not cust:
                return False, f"Elemen ke-{idx+1} tidak memiliki nama pelanggan ('nama_pelanggan' atau 'customer').", []

            weight = item.get("berat_cucian") if "berat_cucian" in item else item.get("weight")
            if weight is None or not valid_positive_number(weight):
                return False, f"Elemen ke-{idx+1} ('{cust}') memiliki berat laundry tidak valid (harus > 0).", []

            price = item.get("harga_per_kg") if "harga_per_kg" in item else item.get("price_per_kg", 8000.0)
            if not valid_nonnegative_number(price):
                return False, f"Elemen ke-{idx+1} ('{cust}') memiliki harga per kg tidak valid.", []

            # Standarisasi item
            tx_id = item.get("id") or f"TRX-IMP-{uuid4().hex[:6].upper()}"
            weight_val = round(float(weight), 2)
            price_val = round(float(price), 2)
            total_val = calculate_total(weight_val, price_val)
            paid_val = round(float(item.get("jumlah_pembayaran") if "jumlah_pembayaran" in item else item.get("payment_received", 0.0)), 2)
            if paid_val > total_val + 1e-6:
                return False, f"Elemen ke-{idx+1} ('{cust}') memiliki jumlah pembayaran melebihi total biaya.", []
            payment_method = item.get("metode_pembayaran") or ""
            if payment_method and payment_method not in PAYMENT_METHODS:
                return False, f"Elemen ke-{idx+1} ('{cust}') memiliki metode pembayaran tidak valid.", []
            raw_payment_history = item.get("riwayat_pembayaran", [])
            if not isinstance(raw_payment_history, list):
                return False, f"Elemen ke-{idx+1} ('{cust}') memiliki riwayat pembayaran tidak valid.", []
            payment_history = []
            for entry in raw_payment_history:
                if not isinstance(entry, dict):
                    return False, f"Elemen ke-{idx+1} ('{cust}') memiliki catatan pembayaran tidak valid.", []
                entry_amount = entry.get("jumlah")
                entry_method = entry.get("metode")
                if (
                    not valid_positive_number(entry_amount)
                    or entry_method not in PAYMENT_METHODS
                ):
                    return False, f"Elemen ke-{idx+1} ('{cust}') memiliki catatan pembayaran tidak valid.", []
                payment_history.append({
                    "jumlah": round(float(entry_amount), 2),
                    "metode": entry_method,
                    "waktu": str(entry.get("waktu", "")),
                })

            validated_items.append({
                "id": tx_id,
                "nama_pelanggan": str(cust).strip(),
                "nomor_telepon": str(item.get("nomor_telepon", "-")),
                "tanggal_transaksi": str(item.get("tanggal_transaksi") or item.get("date") or datetime.now().isoformat(timespec="seconds")),
                "jenis_layanan": str(item.get("jenis_layanan") or item.get("service") or "Cuci Kering"),
                "berat_cucian": weight_val,
                "harga_per_kg": price_val,
                "total_biaya": total_val,
                "jumlah_pembayaran": paid_val,
                "sisa_pembayaran": calculate_balance(total_val, paid_val),
                "status_pembayaran": payment_status(total_val, paid_val),
                "metode_pembayaran": payment_method,
                "riwayat_pembayaran": payment_history,
                "status_pesanan": normalize_order_status(item.get("status_pesanan") or item.get("order_status") or "Antre"),
                "catatan": str(item.get("catatan", "")),
                "riwayat_status": item.get("riwayat_status", [])
            })

        return True, f"Validasi berhasil. {len(validated_items)} transaksi siap diimpor.", validated_items

    def import_transactions(self, items: list[dict], replace: bool = False) -> tuple[int, str]:
        """Mengimpor transaksi yang telah tervalidasi ke dalam penyimpanan JSON."""
        if replace:
            save_transactions(items, self.file)
            return len(items), f"Berhasil mengganti seluruh database dengan {len(items)} transaksi baru."

        added = len(merge_transactions(items, self.file))
        return added, f"Berhasil menambahkan {added} transaksi baru ke database."

    def export_transactions_json(self) -> str:
        """Mengekspor seluruh data transaksi ke dalam format teks JSON terstruktur."""
        items = self.get_all()
        return json.dumps(items, indent=2, ensure_ascii=False)

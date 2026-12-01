from datetime import datetime
from uuid import uuid4

from config import CUSTOMERS_FILE
from utils.storage import read_json, atomic_write_json
from utils.validators import valid_name, valid_phone


class CustomerService:
    def __init__(self):
        self.file = CUSTOMERS_FILE

    def get_all(self) -> list[dict]:
        return read_json(self.file, [])

    def get_by_id(self, customer_id: str) -> dict | None:
        return next((item for item in self.get_all() if item["id"] == customer_id), None)

    def add(self, name: str, phone: str, address: str) -> tuple[dict | None, str]:
        name, phone, address = name.strip(), phone.strip(), address.strip()
        if not valid_name(name):
            return None, "Nama harus terdiri dari 2 sampai 100 karakter."
        if not valid_phone(phone):
            return None, "Nomor telepon tidak valid. Gunakan format Indonesia yang diawali 08 atau +62."
        if address and len(address) < 3:
            return None, "Alamat minimal 3 karakter."
        customers = self.get_all()
        customer = {
            "id": f"PL-{uuid4().hex[:8].upper()}",
            "nama": name,
            "nomor_telepon": phone,
            "alamat": address,
            "tanggal_pendaftaran": datetime.now().isoformat(timespec="seconds"),
        }
        customers.append(customer)
        atomic_write_json(self.file, customers)
        return customer, "Pelanggan berhasil ditambahkan."

    def update(self, customer_id: str, name: str, phone: str, address: str) -> tuple[bool, str]:
        if not valid_name(name):
            return False, "Nama harus terdiri dari 2 sampai 100 karakter."
        if not valid_phone(phone):
            return False, "Nomor telepon tidak valid."
        if address.strip() and len(address.strip()) < 3:
            return False, "Alamat minimal 3 karakter."
        customers = self.get_all()
        for customer in customers:
            if customer["id"] == customer_id:
                customer["nama"] = name.strip()
                customer["nomor_telepon"] = phone.strip()
                customer["alamat"] = address.strip()
                atomic_write_json(self.file, customers)
                return True, "Pelanggan berhasil diperbarui."
        return False, "Pelanggan tidak ditemukan."

    def delete(self, customer_id: str) -> tuple[bool, str]:
        customers = self.get_all()
        remaining = [item for item in customers if item["id"] != customer_id]
        if len(remaining) == len(customers):
            return False, "Pelanggan tidak ditemukan."
        atomic_write_json(self.file, remaining)
        return True, "Pelanggan berhasil dihapus."

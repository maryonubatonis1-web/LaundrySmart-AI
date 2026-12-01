from datetime import date, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from algorithms.searching import linear_search
from components.header import page_header
from config import PAYMENT_METHODS, SERVICE_CATALOG
from core.algorithms import bubble_sort
from core.validators import (
    validate_date,
    validate_name,
    validate_payment_amount,
    validate_service,
    validate_weight,
    validate_whatsapp,
)
from services.customer_service import CustomerService
from services.transaction_service import TransactionService
from utils.formatters import format_date, format_rupiah, format_weight


def _reset_registration_fields() -> None:
    for key in list(st.session_state.keys()):
        if key.startswith("registration_field_"):
            del st.session_state[key]
    st.session_state.pop("registration_customer_mode", None)
    st.session_state.pop("registration_existing_customer", None)


def _customer_label(customer: dict[str, Any]) -> str:
    return f"{customer.get('nama', 'Tanpa nama')} · {customer.get('nomor_telepon', '-')}"


def render() -> None:
    page_header(
        "Pendaftaran Laundry",
        "Catat pesanan baru dan simpan langsung ke data transaksi.",
    )
    customer_service = CustomerService()
    customers = customer_service.get_all()

    customer_column, laundry_column = st.columns(2)
    with customer_column:
        st.subheader("Data pelanggan")
        customer_mode = st.radio(
            "Pelanggan",
            ("Pelanggan lama", "Pelanggan baru"),
            horizontal=True,
            key="registration_customer_mode",
        )
        selected_customer = None
        if customer_mode == "Pelanggan lama":
            if customers:
                customers_by_id = {item["id"]: item for item in customers}
                selected_customer_id = st.selectbox(
                    "Pilih pelanggan",
                    list(customers_by_id),
                    format_func=lambda customer_id: _customer_label(
                        customers_by_id[customer_id]
                    ),
                    key="registration_existing_customer",
                )
                selected_customer = customers_by_id[selected_customer_id]
                customer_name = selected_customer.get("nama", "")
                phone = selected_customer.get("nomor_telepon", "")
                address = selected_customer.get("alamat", "")
                st.text_input("Nomor WhatsApp", value=phone, disabled=True)
                st.text_input("Alamat (opsional)", value=address, disabled=True)
            else:
                st.info("Belum ada pelanggan tersimpan. Pilih Pelanggan baru untuk mendaftar.")
                customer_name = ""
                phone = ""
                address = ""
        else:
            customer_name = st.text_input(
                "Nama pelanggan",
                key="registration_field_customer_name",
                placeholder="Nama lengkap",
            )
            phone = st.text_input(
                "Nomor WhatsApp",
                key="registration_field_phone",
                placeholder="08xxxxxxxxxx",
            )
            address = st.text_area(
                "Alamat (opsional)",
                key="registration_field_address",
                placeholder="Alamat pelanggan",
            )

    with laundry_column:
        st.subheader("Detail cucian")
        service_type = st.selectbox(
            "Layanan",
            list(SERVICE_CATALOG),
            key="registration_field_service",
        )
        price_per_kg = SERVICE_CATALOG[service_type]
        st.text_input(
            "Tarif",
            value=f"{format_rupiah(price_per_kg)} / kg",
            disabled=True,
        )
        weight = st.number_input(
            "Berat (kg)",
            min_value=0.0,
            step=0.5,
            format="%.2f",
            key="registration_field_weight",
        )
        estimated_date = st.date_input(
            "Estimasi selesai",
            value=date.today() + timedelta(days=1),
            key="registration_field_estimated_date",
        )
        note = st.text_area(
            "Catatan (opsional)",
            key="registration_field_note",
            placeholder="Instruksi khusus untuk pesanan",
        )

    total = round(float(weight) * price_per_kg, 2)
    st.subheader("Pembayaran awal")
    payment_column, method_column = st.columns(2)
    with payment_column:
        paid_amount = st.number_input(
            "Nominal diterima",
            min_value=0.0,
            max_value=float(total),
            step=1000.0,
            value=0.0,
            key="registration_field_paid_amount",
        )
    with method_column:
        payment_method = st.selectbox(
            "Metode pembayaran",
            ("Pilih metode", *PAYMENT_METHODS),
            key="registration_field_payment_method",
            disabled=paid_amount <= 0,
        )
    payment_verified = True
    if paid_amount > 0 and payment_method == "QRIS":
        st.warning(
            "QRIS belum terhubung ke penyedia pembayaran. Verifikasi dana masuk secara manual."
        )
        payment_verified = st.checkbox(
            "Saya sudah memastikan pembayaran QRIS benar-benar diterima",
            key=f"registration_verify_qris_{paid_amount:.2f}",
        )
    elif paid_amount > 0 and payment_method == "Transfer Bank":
        st.warning(
            "Transfer bank belum terhubung ke rekening. Verifikasi dana masuk secara manual."
        )
        payment_verified = st.checkbox(
            "Saya sudah memastikan transfer masuk ke rekening merchant",
            key=f"registration_verify_transfer_{paid_amount:.2f}",
        )

    with st.container(border=True):
        st.markdown("**Preview pesanan**")
        preview_columns = st.columns(4)
        preview_columns[0].metric("Pelanggan", customer_name or "—")
        preview_columns[1].metric("Berat", format_weight(weight))
        preview_columns[2].metric("Total", format_rupiah(total))
        preview_columns[3].metric("Estimasi", format_date(estimated_date))
        st.caption(
            f"{service_type} · {format_rupiah(price_per_kg)} per kg · "
            f"Sisa tagihan {format_rupiah(max(total - float(paid_amount), 0))}"
        )

    submit_column, reset_column = st.columns([1, 1])
    with submit_column:
        submitted = st.button(
            "Simpan pesanan",
            type="primary",
            disabled=not payment_verified,
            key="registration_submit",
        )
    with reset_column:
        st.button(
            "Reset",
            key="registration_reset",
            on_click=_reset_registration_fields,
        )

    if submitted:
        errors = []
        if not validate_name(customer_name):
            errors.append("Nama harus terdiri dari 2 sampai 100 karakter.")
        if not validate_whatsapp(phone):
            errors.append("Nomor WhatsApp tidak valid. Gunakan format Indonesia, misalnya 08xxxxxxxxxx.")
        if not validate_service(service_type):
            errors.append("Jenis layanan tidak valid.")
        if not validate_weight(weight):
            errors.append("Berat laundry harus lebih besar dari nol.")
        if not validate_date(estimated_date):
            errors.append("Tanggal estimasi selesai tidak valid.")
        if not validate_payment_amount(paid_amount, maximum=total):
            errors.append("Nominal pembayaran tidak valid.")
        if paid_amount > 0 and payment_method not in PAYMENT_METHODS:
            errors.append("Pilih metode pembayaran untuk pembayaran awal.")

        if errors:
            for error in errors:
                st.error(error)
        else:
            customer_id = selected_customer.get("id") if selected_customer else None
            if customer_mode == "Pelanggan baru":
                try:
                    customer, message = customer_service.add(customer_name, phone, address)
                except (OSError, ValueError) as exc:
                    st.error(f"Gagal menyimpan data pelanggan: {exc}")
                    customer = None
                    customer_id = None
                else:
                    if customer is None:
                        st.error(message)
                    else:
                        customer_id = customer["id"]
            if customer_mode != "Pelanggan baru" or customer_id is not None:
                transaction, message = TransactionService().add(
                    customer_name=customer_name,
                    service_type=service_type,
                    weight=weight,
                    price_per_kg=price_per_kg,
                    paid_amount=paid_amount,
                    phone=phone,
                    note=note,
                    customer_id=customer_id,
                    payment_method=payment_method if paid_amount > 0 else "",
                    address=address,
                    estimated_date=estimated_date.isoformat(),
                )
                if transaction is None:
                    st.error(message)
                else:
                    st.success(f"{message} ID pesanan: {transaction['id']}.")
                    st.session_state["pending_navigation"] = "Manajemen Transaksi"
                    st.rerun()

    _render_customer_management(customer_service, customers)


def _render_customer_management(
    customer_service: CustomerService,
    customers: list[dict[str, Any]],
) -> None:
    st.divider()
    with st.expander("Kelola data pelanggan tersimpan", expanded=False):
        if not customers:
            st.info("Belum ada data pelanggan tersimpan.")
            return

        search_query = st.text_input(
            "Cari pelanggan (ID atau nama)",
            key="registration_manage_customer_search",
            placeholder="Ketik ID atau nama pelanggan...",
        )
        filtered = (
            linear_search(customers, search_query.strip(), ["id", "nama"])
            if search_query and search_query.strip()
            else list(customers)
        )
        filtered = bubble_sort(filtered, "nama")["items"]
        if not filtered:
            st.info("Tidak ada pelanggan yang cocok dengan pencarian.")
            return

        frame = pd.DataFrame(
            [
                {
                    "ID": item.get("id", "-"),
                    "Nama": item.get("nama", "-"),
                    "Nomor WhatsApp": item.get("nomor_telepon", "-"),
                    "Alamat": item.get("alamat") or "-",
                    "Tanggal Daftar": format_date(item.get("tanggal_pendaftaran", "")),
                }
                for item in filtered
            ]
        )
        st.dataframe(
            frame,
            width="stretch",
            hide_index=True,
            key="registration_customers_table",
        )

        customers_by_id = {item["id"]: item for item in filtered}
        target_id = st.selectbox(
            "Pilih pelanggan untuk diubah atau dihapus",
            list(customers_by_id),
            format_func=lambda cid: f"{cid} · {customers_by_id[cid].get('nama', '-')}",
            key="registration_manage_customer_select",
        )
        selected = customers_by_id[target_id]
        col_edit, col_del = st.columns(2)
        with col_edit:
            with st.form(f"registration_edit_customer_{target_id}"):
                edit_name = st.text_input("Nama pelanggan", value=selected.get("nama", ""))
                edit_phone = st.text_input("Nomor WhatsApp", value=selected.get("nomor_telepon", ""))
                edit_address = st.text_area("Alamat (opsional)", value=selected.get("alamat", ""))
                save_customer = st.form_submit_button("Simpan perubahan pelanggan")
            if save_customer:
                ok, msg = customer_service.update(target_id, edit_name, edit_phone, edit_address)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
        with col_del:
            st.warning("Penghapusan data pelanggan bersifat permanen.")
            confirm_del = st.checkbox(
                f"Saya yakin menghapus {selected.get('nama', target_id)}",
                key=f"registration_confirm_del_{target_id}",
            )
            if st.button(
                "Hapus pelanggan",
                disabled=not confirm_del,
                key=f"registration_delete_customer_{target_id}",
            ):
                ok, msg = customer_service.delete(target_id)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

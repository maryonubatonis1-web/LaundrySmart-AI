import pandas as pd
import streamlit as st

from algorithms.searching import linear_search
from algorithms.sorting import bubble_sort
from components.header import page_header
from config import PAYMENT_METHODS, SERVICE_CATALOG, SERVICE_TYPES, ORDER_STATUSES
from services.customer_service import CustomerService
from services.payment_service import PaymentService
from services.transaction_service import TransactionService
from utils.calculations import calculate_balance, calculate_total, payment_status
from utils.formatters import format_rupiah

PAYMENT_METHOD_PLACEHOLDER = "Pilih metode pembayaran"


def render():
    page_header("Pendaftaran Laundry", "Daftarkan pelanggan, catat layanan, dan pilih metode pembayaran")
    customer_service = CustomerService()
    transaction_service = TransactionService()
    payment_service = PaymentService()
    customers = customer_service.get_all()

    tab_register, tab_payments, tab_manage = st.tabs([
        "Pendaftaran Laundry",
        "Pembayaran",
        "Data Pelanggan",
    ])

    with tab_register:
        customer_options = ["Pelanggan baru"] + [item["id"] for item in customers]
        customer_choice = st.selectbox(
            "Pilih pelanggan",
            customer_options,
            format_func=lambda value: (
                value if value == "Pelanggan baru"
                else next((f"{item['nama']} — {item['nomor_telepon']}" for item in customers if item["id"] == value), value)
            ),
            key="laundry_customer_choice",
        )

        if customer_choice == "Pelanggan baru":
            name = st.text_input("Nama pelanggan*", key="laundry_new_name")
            phone = st.text_input("Nomor telepon*", placeholder="08xxxxxxxxxx", key="laundry_new_phone")
            address = st.text_input("Alamat*", key="laundry_new_address")
            customer_id = None
        else:
            selected_customer = customer_service.get_by_id(customer_choice)
            if not selected_customer:
                st.error("Data pelanggan tidak ditemukan. Muat ulang halaman dan pilih kembali.")
                return
            name = selected_customer["nama"]
            phone = selected_customer["nomor_telepon"]
            address = selected_customer.get("alamat", "")
            customer_id = selected_customer["id"]
            st.info(f"Pelanggan terpilih: **{name}** · {phone}")

        col_service, col_weight = st.columns(2)
        with col_service:
            service_type = st.selectbox("Jenis layanan", SERVICE_TYPES, key="laundry_service_type")
        with col_weight:
            weight = st.number_input(
                "Berat laundry (kg)",
                min_value=0.1,
                value=1.0,
                step=0.5,
                format="%.1f",
                key="laundry_weight",
            )

        default_price = int(SERVICE_CATALOG.get(service_type, 7000))
        price_per_kg = st.number_input(
            "Harga per kg (Rp)",
            min_value=0,
            value=default_price,
            step=1000,
            format="%d",
            key=f"laundry_price_{service_type}",
        )
        total = calculate_total(weight, price_per_kg)
        st.metric("Total biaya (berat × harga/kg)", format_rupiah(total))

        col_paid, col_method = st.columns(2)
        with col_paid:
            paid_amount = st.number_input(
                "Jumlah pembayaran diterima (Rp)",
                min_value=0,
                value=int(total),
                step=1000,
                format="%d",
                key=f"laundry_paid_{customer_choice}_{int(total)}",
            )
        with col_method:
            payment_method = st.selectbox(
                "Metode pembayaran",
                [PAYMENT_METHOD_PLACEHOLDER] + PAYMENT_METHODS,
                key="laundry_payment_method",
            )

        payment_verified = _show_payment_instructions(
            payment_method,
            f"register_payment_verified_{customer_choice}_{int(total)}_{int(paid_amount)}_{payment_method}",
            paid_amount,
        )

        order_status = st.selectbox("Status pengerjaan", ORDER_STATUSES, key="laundry_order_status")
        st.caption(
            f"Sisa pembayaran: **{format_rupiah(calculate_balance(total, paid_amount))}** · "
            f"Status: **{payment_status(total, paid_amount)}**"
        )

        if st.button(
            "Simpan Pendaftaran Laundry",
            type="primary",
            use_container_width=True,
            disabled=not payment_verified,
        ):
            if paid_amount > total:
                st.error("Jumlah pembayaran tidak boleh melebihi total biaya.")
            else:
                if customer_id is None:
                    customer, message = customer_service.add(name, phone, address)
                    if not customer:
                        st.error(message)
                        return
                    customer_id = customer["id"]
                    phone = customer["nomor_telepon"]

                transaction, message = transaction_service.add(
                    customer_name=name,
                    service_type=service_type,
                    weight=weight,
                    price_per_kg=price_per_kg,
                    paid_amount=paid_amount,
                    order_status=order_status,
                    phone=phone,
                    customer_id=customer_id,
                    payment_method=(payment_method if paid_amount > 0 else ""),
                )
                if transaction:
                    st.success(f"{message} ID transaksi: **{transaction['id']}**")
                else:
                    st.error(message)

    with tab_payments:
        _render_payment_manager(transaction_service, payment_service)

    with tab_manage:
        customers = customer_service.get_all()
        search = st.text_input("Cari berdasarkan ID atau nama", key="customer_search")
        filtered = linear_search(customers, search, ["id", "nama"])
        sort_choice = st.selectbox(
            "Urutkan",
            ["Nama (A-Z)", "Nama (Z-A)", "Tanggal terdaftar terbaru"],
            key="customer_sort",
        )
        descending = sort_choice != "Nama (A-Z)"
        sort_key = "tanggal_pendaftaran" if "Tanggal" in sort_choice else "nama"
        filtered = bubble_sort(filtered, sort_key, descending=descending)

        if not filtered:
            st.info("Belum ada pelanggan yang cocok.")
        else:
            frame = pd.DataFrame([
                {
                    "ID": item["id"],
                    "Nama": item["nama"],
                    "Nomor Telepon": item["nomor_telepon"],
                    "Alamat": item["alamat"],
                    "Tanggal Daftar": item["tanggal_pendaftaran"][:10],
                }
                for item in filtered
            ])
            st.dataframe(frame, use_container_width=True, hide_index=True)

            customer_id = st.selectbox(
                "Pilih pelanggan untuk dikelola",
                [item["id"] for item in filtered],
                format_func=lambda value: next(
                    f"{item['id']} - {item['nama']}" for item in filtered if item["id"] == value
                ),
                key="customer_manage_choice",
            )
            selected = customer_service.get_by_id(customer_id)
            if selected:
                col_edit, col_delete = st.columns(2)
                with col_edit:
                    with st.form("edit_customer"):
                        new_name = st.text_input("Nama", value=selected["nama"])
                        new_phone = st.text_input("Nomor telepon", value=selected["nomor_telepon"])
                        new_address = st.text_area("Alamat", value=selected["alamat"])
                        edit_submit = st.form_submit_button("Simpan Perubahan")
                    if edit_submit:
                        success, message = customer_service.update(
                            customer_id, new_name, new_phone, new_address
                        )
                        st.success(message) if success else st.error(message)
                with col_delete:
                    st.warning("Penghapusan pelanggan bersifat permanen.")
                    confirm = st.checkbox("Saya yakin ingin menghapus pelanggan ini")
                    if st.button("Hapus Pelanggan", disabled=not confirm):
                        success, message = customer_service.delete(customer_id)
                        st.success(message) if success else st.error(message)


def _show_payment_instructions(method: str, confirmation_key: str, paid_amount: float = 0) -> bool:
    if paid_amount <= 0:
        return True
    if method not in PAYMENT_METHODS:
        return False
    if method == "QRIS":
        st.warning(
            "**QRIS DEMO** — QRIS merchant belum disediakan, jadi belum ada kode yang bisa dipindai. "
            "Verifikasi pembayaran secara manual sebelum mencatatnya sebagai diterima."
        )
        return st.checkbox(
            "Saya sudah memastikan pembayaran QRIS benar-benar diterima",
            key=confirmation_key,
        )
    elif method == "Transfer Bank":
        st.warning(
            "**Rekening belum dikonfigurasi** — aplikasi belum menampilkan rekening tujuan. "
            "Verifikasi dana pada rekening merchant Anda sendiri sebelum mencatat pembayaran."
        )
        return st.checkbox(
            "Saya sudah memastikan transfer masuk ke rekening merchant",
            key=confirmation_key,
        )
    return True


def render_payments() -> None:
    page_header("Manajemen Pembayaran", "Lihat transaksi, pilih metode, dan catat pembayaran")
    _render_payment_manager(TransactionService(), PaymentService())


def _render_payment_manager(
    transaction_service: TransactionService,
    payment_service: PaymentService,
) -> None:
    transactions = transaction_service.get_all()
    if not transactions:
        st.info("Belum ada transaksi untuk ditampilkan.")
        return

    selected_id = st.selectbox(
        "Pilih transaksi untuk melihat pembayaran",
        [item["id"] for item in transactions],
        format_func=lambda value: next(
            (
                f"{item['id']} — {item['nama_pelanggan']} — {item['status_pembayaran']}"
                for item in transactions if item["id"] == value
            ),
            value,
        ),
        key="laundry_payment_transaction",
    )
    transaction = transaction_service.get_by_id(selected_id)
    if not transaction:
        st.error("Transaksi tidak ditemukan.")
        return

    col_total, col_paid, col_balance = st.columns(3)
    col_total.metric("Total biaya", format_rupiah(transaction["total_biaya"]))
    col_paid.metric("Sudah dibayar", format_rupiah(transaction["jumlah_pembayaran"]))
    col_balance.metric("Sisa pembayaran", format_rupiah(transaction["sisa_pembayaran"]))
    st.caption(f"Status pembayaran: **{transaction['status_pembayaran']}**")
    current_method = transaction.get("metode_pembayaran")
    st.caption(f"Metode pembayaran: **{current_method or 'Belum dicatat'}**")

    if float(transaction.get("jumlah_pembayaran", 0)) > 0 and not current_method:
        old_method = st.selectbox(
            "Pilih metode untuk pembayaran yang sudah tercatat",
            [PAYMENT_METHOD_PLACEHOLDER] + PAYMENT_METHODS,
            key=f"legacy_payment_method_{selected_id}",
        )
        if st.button(
            "Simpan Metode Pembayaran",
            disabled=old_method == PAYMENT_METHOD_PLACEHOLDER,
        ):
            success, message = payment_service.set_payment_method(selected_id, old_method)
            st.success(message) if success else st.error(message)

    if float(transaction["sisa_pembayaran"]) > 0:
        col_amount, col_method = st.columns(2)
        with col_amount:
            amount = st.number_input(
                "Pembayaran baru (Rp)",
                min_value=0,
                max_value=int(round(float(transaction["sisa_pembayaran"]))),
                value=int(round(float(transaction["sisa_pembayaran"]))),
                step=1000,
                format="%d",
                key=f"laundry_extra_payment_{selected_id}_{int(transaction['sisa_pembayaran'])}",
            )
        with col_method:
            method = st.selectbox(
                "Metode pembayaran",
                [PAYMENT_METHOD_PLACEHOLDER] + PAYMENT_METHODS,
                key="laundry_extra_method",
            )
        payment_verified = _show_payment_instructions(
            method,
            f"extra_payment_verified_{selected_id}_{int(transaction['sisa_pembayaran'])}_{amount}_{method}",
            amount,
        )

        if st.button("Catat Pembayaran", type="primary", disabled=not payment_verified):
            if amount <= 0:
                st.error("Jumlah pembayaran harus lebih dari nol.")
            else:
                success, message = payment_service.record(selected_id, amount, method)
                st.success(message) if success else st.error(message)
    else:
        st.success("Tagihan transaksi ini sudah lunas.")

    history = transaction.get("riwayat_pembayaran", [])
    if history:
        st.subheader("Riwayat pembayaran")
        st.dataframe(pd.DataFrame([
            {
                "Waktu": item.get("waktu", "-"),
                "Jumlah": format_rupiah(item.get("jumlah", 0)),
                "Metode": item.get("metode", "-"),
            }
            for item in reversed(history)
        ]), use_container_width=True, hide_index=True)
    elif float(transaction.get("jumlah_pembayaran", 0)) > 0 and current_method:
        st.info("Metode pembayaran sudah tersimpan. Waktu pembayaran tidak tercatat pada data lama.")
    elif float(transaction.get("jumlah_pembayaran", 0)) > 0:
        st.info("Nominal pembayaran sudah tersimpan. Pilih metode di atas untuk melengkapi data transaksi lama.")

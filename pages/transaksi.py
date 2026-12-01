import json
from datetime import date, datetime, timedelta
import pandas as pd
import streamlit as st

from algorithms.searching import linear_search
from components.header import page_header
from config import SERVICE_TYPES, ORDER_STATUSES, PAYMENT_STATUSES
from core.algorithms import bubble_sort
from services.order_service import OrderService
from services.transaction_service import TransactionService
from utils.formatters import format_date, format_rupiah


PAGE_SIZE = 10


def _transaction_day(item: dict) -> date | None:
    try:
        return datetime.fromisoformat(
            str(item.get("tanggal_transaksi", ""))[:19]
        ).date()
    except (TypeError, ValueError):
        return None


def render():
    page_header(
        "Manajemen Transaksi",
        "Cari, filter, tinjau detail, dan perbarui status pengerjaan pesanan.",
    )

    tx_service = TransactionService()

    tab_list, tab_edit, tab_delete, tab_io = st.tabs([
        "📋 Daftar & Pencarian",
        "✏️ Edit Transaksi",
        "🗑️ Hapus Transaksi",
        "📁 Impor & Ekspor JSON"
    ])

    # =========================================================================
    # TAB 1: DAFTAR, PENCARIAN (LINEAR SEARCH), & FILTER
    # =========================================================================
    with tab_list:
        transactions = tx_service.get_all()

        col_search, col_serv, col_order, col_pay, col_period = st.columns(
            [2.4, 1.5, 1.5, 1.5, 1.7]
        )
        with col_search:
            search_query = st.text_input("🔍 Cari ID, Pelanggan, atau Layanan", placeholder="Ketik ID, nama pelanggan, atau layanan...", key="tx_search_input")
        with col_serv:
            filter_service = st.selectbox("Filter Layanan", ["Semua Layanan"] + SERVICE_TYPES, key="tx_filter_serv")
        with col_order:
            filter_order = st.selectbox("Filter Status Pesanan", ["Semua Status"] + ORDER_STATUSES, key="tx_filter_ord")
        with col_pay:
            filter_payment = st.selectbox("Filter Status Bayar", ["Semua Status"] + PAYMENT_STATUSES, key="tx_filter_pay")
        with col_period:
            period = st.selectbox(
                "Periode tanggal",
                ["Semua Periode", "Hari Ini", "7 Hari Terakhir", "30 Hari Terakhir", "Pilih Rentang"],
                key="tx_filter_period",
            )

        # Proses Pencarian menggunakan Linear Search (ID, Nama Pelanggan, atau Jenis Layanan)
        filtered = transactions
        if search_query and search_query.strip():
            filtered = linear_search(
                transactions,
                search_query.strip(),
                ["id", "nama_pelanggan", "jenis_layanan"],
            )

        # Proses Filter
        if filter_service != "Semua Layanan":
            filtered = [x for x in filtered if x.get("jenis_layanan") == filter_service]
        if filter_order != "Semua Status":
            filtered = [x for x in filtered if x.get("status_pesanan") == filter_order]
        if filter_payment != "Semua Status":
            filtered = [x for x in filtered if x.get("status_pembayaran") == filter_payment]

        today = date.today()
        if period == "Hari Ini":
            filtered = [
                item for item in filtered
                if _transaction_day(item) == today
            ]
        elif period == "7 Hari Terakhir":
            filtered = [
                item for item in filtered
                if (day := _transaction_day(item)) is not None
                and today - timedelta(days=6) <= day <= today
            ]
        elif period == "30 Hari Terakhir":
            filtered = [
                item for item in filtered
                if (day := _transaction_day(item)) is not None
                and today - timedelta(days=29) <= day <= today
            ]
        elif period == "Pilih Rentang":
            date_range = st.date_input(
                "Rentang tanggal transaksi",
                value=(today - timedelta(days=30), today),
                key="tx_custom_date_range",
            )
            if isinstance(date_range, tuple) and len(date_range) == 2:
                start_date, end_date = date_range
                if isinstance(start_date, date) and isinstance(end_date, date):
                    if start_date > end_date:
                        start_date, end_date = end_date, start_date
                    filtered = [
                        item for item in filtered
                        if (day := _transaction_day(item)) is not None
                        and start_date <= day <= end_date
                    ]

        sort_col, info_col = st.columns([1.8, 2.2], vertical_alignment="center")
        with sort_col:
            sort_option = st.selectbox(
                "Urutkan transaksi (Bubble Sort)",
                (
                    "Tanggal terbaru",
                    "Tanggal terlama",
                    "Total biaya tertinggi",
                    "Total biaya terendah",
                ),
                key="tx_sort_option",
            )
        sort_map = {
            "Tanggal terbaru": ("tanggal_transaksi", True),
            "Tanggal terlama": ("tanggal_transaksi", False),
            "Total biaya tertinggi": ("total_biaya", True),
            "Total biaya terendah": ("total_biaya", False),
        }
        sort_key, sort_descending = sort_map[sort_option]

        if not filtered:
            with info_col:
                st.caption(f"Menampilkan **0** dari total **{len(transactions)}** transaksi tersimpan.")
            st.info("Tidak ada transaksi yang cocok dengan kriteria pencarian dan filter di atas.")
        else:
            sort_result = bubble_sort(filtered, sort_key, descending=sort_descending)
            filtered = sort_result["items"]
            with info_col:
                st.caption(
                    f"Menampilkan **{len(filtered)}** dari **{len(transactions)}** transaksi · "
                    f"Bubble Sort: {sort_result['comparisons']:,} perbandingan, "
                    f"{sort_result['swaps']:,} pertukaran ({sort_result['elapsed_ms']:.3f} ms)."
                )
            page_count = max(1, (len(filtered) + PAGE_SIZE - 1) // PAGE_SIZE)
            current_page = min(
                max(int(st.session_state.get("transactions_page", 1)), 1),
                page_count,
            )
            st.session_state["transactions_page"] = current_page
            start_index = (current_page - 1) * PAGE_SIZE
            page_transactions = filtered[start_index : start_index + PAGE_SIZE]
            table_rows = [
                {
                    "ID Transaksi": item.get("id", "-"),
                    "Pelanggan": item.get("nama_pelanggan", "-"),
                    "Jenis Layanan": item.get("jenis_layanan", "-"),
                    "Berat (kg)": f"{float(item.get('berat_cucian', 0)):.1f}",
                    "Total Biaya": format_rupiah(item.get("total_biaya", 0)),
                    "Tanggal": format_date(item.get("tanggal_transaksi", "")),
                    "Metode Pembayaran": item.get("metode_pembayaran") or "-",
                    "Status Pembayaran": item.get("status_pembayaran", "-"),
                    "Status Pesanan": item.get("status_pesanan", "-"),
                    "Aksi / Catatan": item.get("catatan") or "-",
                }
                for item in page_transactions
            ]
            df_display = pd.DataFrame(table_rows)
            st.dataframe(
                df_display,
                width="stretch",
                hide_index=True,
                key="transactions_table",
            )
            previous_col, page_col, next_col = st.columns([1, 2, 1])
            with previous_col:
                if st.button(
                    "Sebelumnya",
                    disabled=current_page <= 1,
                    key="transactions_previous_page",
                ):
                    st.session_state["transactions_page"] = current_page - 1
                    st.rerun()
            with page_col:
                st.caption(f"Halaman {current_page} dari {page_count}")
            with next_col:
                if st.button(
                    "Berikutnya",
                    disabled=current_page >= page_count,
                    key="transactions_next_page",
                ):
                    st.session_state["transactions_page"] = current_page + 1
                    st.rerun()

            st.subheader("Detail transaksi")
            transactions_by_id = {item["id"]: item for item in filtered}
            detail_id = st.selectbox(
                "Pilih transaksi untuk melihat detail",
                list(transactions_by_id),
                format_func=lambda transaction_id: (
                    f"{transaction_id} · "
                    f"{transactions_by_id[transaction_id].get('nama_pelanggan', '-')}"
                ),
                key="transaction_detail_item",
            )
            detail_item = transactions_by_id[detail_id]
            if detail_item:
                detail_columns = st.columns(4)
                detail_columns[0].metric("Pelanggan", detail_item.get("nama_pelanggan", "—"))
                detail_columns[1].metric("Layanan", detail_item.get("jenis_layanan", "—"))
                detail_columns[2].metric("Total", format_rupiah(detail_item.get("total_biaya", 0)))
                detail_columns[3].metric("Status", detail_item.get("status_pesanan", "—"))
                status_column, action_column = st.columns([2, 1])
                with status_column:
                    selected_status = st.selectbox(
                        "Ubah status laundry",
                        ORDER_STATUSES,
                        index=(
                            ORDER_STATUSES.index(detail_item["status_pesanan"])
                            if detail_item.get("status_pesanan") in ORDER_STATUSES
                            else 0
                        ),
                        key=f"transaction_status_{detail_item.get('id', 'unknown')}",
                    )
                with action_column:
                    st.write("")
                    if st.button(
                        "Simpan status",
                        key=f"transaction_save_status_{detail_item.get('id', 'unknown')}",
                    ):
                        success, message = OrderService().change_status(
                            detail_item["id"],
                            selected_status,
                        )
                        st.success(message) if success else st.error(message)
                        if success:
                            st.rerun()

    # =========================================================================
    # TAB 2: EDIT TRANSAKSI
    # =========================================================================
    with tab_edit:
        st.subheader("Edit & Perbarui Data Transaksi")
        all_tx = tx_service.get_all()

        if not all_tx:
            st.info("Belum ada data transaksi yang dapat diedit.")
        else:
            tx_options = {f"{x['id']} — {x['nama_pelanggan']} ({x['jenis_layanan']}, {format_rupiah(x['total_biaya'])})": x['id'] for x in all_tx}
            selected_tx_label = st.selectbox("Pilih Transaksi yang Akan Diedit", list(tx_options.keys()), key="edit_picker")
            selected_id = tx_options[selected_tx_label]
            target_tx = tx_service.get_by_id(selected_id)

            if target_tx:
                with st.form("edit_tx_form"):
                    col_e1, col_e2 = st.columns(2)
                    with col_e1:
                        e_name = st.text_input("Nama Pelanggan*", value=target_tx.get("nama_pelanggan", ""))
                        e_phone = st.text_input("Nomor Telepon", value=target_tx.get("nomor_telepon", "-"))
                        e_serv_idx = SERVICE_TYPES.index(target_tx["jenis_layanan"]) if target_tx.get("jenis_layanan") in SERVICE_TYPES else 0
                        e_serv = st.selectbox("Jenis Layanan", SERVICE_TYPES, index=e_serv_idx)
                        e_weight = st.number_input("Berat Laundry (kg)*", min_value=0.1, value=float(target_tx.get("berat_cucian", 1.0)), step=0.5, format="%.2f")

                    with col_e2:
                        e_price = st.number_input(
                            "Harga per kg (Rp)*",
                            min_value=0,
                            value=int(round(float(target_tx.get("harga_per_kg", 8000)))),
                            step=1000,
                            format="%d",
                        )
                        e_ord_idx = ORDER_STATUSES.index(target_tx["status_pesanan"]) if target_tx.get("status_pesanan") in ORDER_STATUSES else 0
                        e_ord = st.selectbox("Status Pesanan*", ORDER_STATUSES, index=e_ord_idx)
                        e_note = st.text_area("Catatan Tambahan", value=target_tx.get("catatan", ""))

                    save_edit_btn = st.form_submit_button("💾 Simpan Perubahan Transaksi", type="primary")

                if save_edit_btn:
                    ok, msg = tx_service.update(
                        transaction_id=selected_id,
                        customer_name=e_name,
                        service_type=e_serv,
                        weight=e_weight,
                        price_per_kg=e_price,
                        paid_amount=float(target_tx.get("jumlah_pembayaran", 0.0)),
                        order_status=e_ord,
                        phone=e_phone,
                        note=e_note
                    )
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

    # =========================================================================
    # TAB 3: HAPUS TRANSAKSI
    # =========================================================================
    with tab_delete:
        st.subheader("Hapus Transaksi Permanen")
        st.warning("⚠️ Perhatian: Penghapusan data transaksi bersifat permanen dan akan menghapus catatan dari penyimpanan file JSON.")

        all_tx = tx_service.get_all()
        if not all_tx:
            st.info("Belum ada data transaksi yang dapat dihapus.")
        else:
            del_options = {f"{x['id']} — {x['nama_pelanggan']} ({format_rupiah(x['total_biaya'])})": x['id'] for x in all_tx}
            selected_del_label = st.selectbox("Pilih Transaksi yang Ingin Dihapus", list(del_options.keys()), key="del_picker")
            del_id = del_options[selected_del_label]
            item_to_delete = tx_service.get_by_id(del_id)

            if item_to_delete:
                st.write(f"- ID Transaksi: **{item_to_delete['id']}**")
                st.write(f"- Pelanggan: **{item_to_delete['nama_pelanggan']}**")
                st.write(f"- Total Biaya: **{format_rupiah(item_to_delete['total_biaya'])}**")
                st.write(f"- Status Pesanan: **{item_to_delete['status_pesanan']}**")

                confirm_delete = st.checkbox(f"Saya mengonfirmasi untuk menghapus transaksi {item_to_delete['id']} secara permanen", key="chk_confirm_del")
                if st.button("🗑️ Hapus Transaksi Sekarang", type="primary", disabled=not confirm_delete):
                    ok, msg = tx_service.delete(del_id)
                    if ok:
                        st.success(f"✅ {msg}")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

    # =========================================================================
    # TAB 4: IMPOR DAN EKSPOR JSON
    # =========================================================================
    with tab_io:
        st.subheader("Impor & Ekspor Data Transaksi (JSON)")

        col_io1, col_io2 = st.columns(2)

        # Bagian Ekspor
        with col_io1:
            st.markdown("#### 📤 Ekspor Data Transaksi")
            st.write("Unduh seluruh data transaksi yang tersimpan saat ini ke dalam file berformat JSON.")
            json_export_str = tx_service.export_transactions_json()
            st.download_button(
                label="⬇️ Unduh Data Transaksi (.json)",
                data=json_export_str,
                file_name=f"LaundrySmart_Transaksi_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                mime="application/json",
                use_container_width=True
            )

        # Bagian Impor
        with col_io2:
            st.markdown("#### 📥 Impor Data Transaksi")
            st.write("Unggah file JSON berisi List transaksi. Sistem akan memvalidasi struktur data sebelum disimpan.")
            uploaded_file = st.file_uploader("Pilih File JSON untuk Diimpor", type=["json"], key="json_importer")

            if uploaded_file is not None:
                try:
                    raw_content = json.load(uploaded_file)
                    is_valid, val_msg, valid_items = tx_service.validate_imported_data(raw_content)

                    if not is_valid:
                        st.error(f"❌ Validasi Impor Gagal: {val_msg}")
                    else:
                        st.success(f"✅ {val_msg}")
                        st.caption(f"Siap mengimpor {len(valid_items)} data transaksi.")

                        import_mode = st.radio("Metode Impor", ["Tambahkan ke data yang sudah ada (Merge)", "Ganti seluruh data saat ini (Replace)"], horizontal=True)
                        is_replace = (import_mode.startswith("Ganti"))

                        if st.button("🚀 Jalankan Proses Impor Data", type="primary"):
                            count, msg = tx_service.import_transactions(valid_items, replace=is_replace)
                            st.success(f"✅ {msg}")
                            st.rerun()
                except Exception as exc:
                    st.error(f"❌ File tidak dapat dibaca sebagai format JSON yang valid: {exc}")

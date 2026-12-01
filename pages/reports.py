from datetime import datetime, date, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st

from services.customer_service import CustomerService
from services.report_service import ReportService
from services.transaction_service import TransactionService
from utils.formatters import format_rupiah


def render():
    st.markdown(
        """
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem 1.5rem; margin-bottom: 1.5rem; box-shadow: 0 1px 3px rgba(15,23,42,0.05);">
            <div style="font-size: 0.78rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em;">
                LaundrySmart AI &nbsp;&gt;&nbsp; <span style="color: #2563eb;">Reports</span>
            </div>
            <div style="font-size: 1.65rem; font-weight: 800; color: #0f172a; margin-top: 0.2rem; letter-spacing: -0.02em;">
                Laporan Usaha &amp; Ekspor PDF
            </div>
            <div style="color: #64748b; font-size: 0.9rem; margin-top: 0.25rem;">
                Filter laporan berkala, tinjau rekonsiliasi keuangan, analisis tren pendapatan, dan cetak dokumen resmi berformat PDF.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    all_tx = TransactionService().get_all()
    all_cust = CustomerService().get_all()

    # 1. Filter Periode Laporan
    col_p1, col_p2, col_p3 = st.columns([2.5, 1.8, 1.8])
    with col_p1:
        selected_period = st.selectbox(
            "Pilih Periode Laporan",
            ["Semua Periode", "Hari Ini", "7 Hari Terakhir", "30 Hari Terakhir", "Bulan Ini", "Rentang Tanggal Kustom"],
            index=0,
            key="rep_period_picker"
        )

    start_date = None
    end_date = None
    if selected_period == "Rentang Tanggal Kustom":
        with col_p2:
            start_date = st.date_input("Tanggal Awal", value=None, key="rep_start_date")
        with col_p3:
            end_date = st.date_input("Tanggal Akhir", value=None, key="rep_end_date")
        period_label = f"{start_date or 'Awal'} s/d {end_date or 'Sekarang'}"
    else:
        period_label = selected_period
        with col_p2:
            st.info(f"📅 Periode Aktif: **{selected_period}**")

    # Filter Transaksi Berdasarkan Periode
    filtered_tx = _filter_report_transactions(all_tx, selected_period, start_date, end_date)

    # 2. Ringkasan: Jumlah Transaksi, Total Pendapatan, Total Pembayaran Diterima, Sisa Pembayaran
    tot_tx = len(filtered_tx)
    tot_revenue = sum(float(x.get("total_biaya", 0)) for x in filtered_tx)
    tot_paid = sum(float(x.get("jumlah_pembayaran", 0)) for x in filtered_tx)
    tot_unpaid = sum(float(x.get("sisa_pembayaran", 0)) for x in filtered_tx)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Jumlah Transaksi", f"{tot_tx} Pesanan", f"Periode: {period_label}")
    with c2:
        st.metric("Total Pendapatan", format_rupiah(tot_revenue), "Omset kotor")
    with c3:
        st.metric("Total Pembayaran Diterima", format_rupiah(tot_paid), "Penerimaan kas")
    with c4:
        st.metric("Sisa Pembayaran", format_rupiah(tot_unpaid), "Piutang belum lunas")

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    if not filtered_tx:
        st.info(f"Belum ada data transaksi pada periode '{period_label}'.")
        return

    # 3. Grafik Perkembangan Pendapatan & Grafik Status Pesanan
    st.markdown("#### 📈 Visualisasi Kinerja Finansial & Operasional")
    col_chart_a, col_chart_b = st.columns(2)

    with col_chart_a:
        # Grafik Garis Perkembangan Pendapatan
        daily_totals = {}
        for x in filtered_tx:
            d_str = str(x.get("tanggal_transaksi", ""))[:10]
            if d_str:
                daily_totals[d_str] = daily_totals.get(d_str, 0.0) + float(x.get("total_biaya", 0))
        df_line = pd.DataFrame({
            "Tanggal": list(daily_totals.keys()),
            "Pendapatan": list(daily_totals.values())
        }).sort_values("Tanggal")

        fig_line = px.line(
            df_line,
            x="Tanggal",
            y="Pendapatan",
            title="Grafik Perkembangan Pendapatan",
            markers=True,
            color_discrete_sequence=["#2563eb"]
        )
        fig_line.update_layout(
            plot_bgcolor="#ffffff",
            paper_bgcolor="#ffffff",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            yaxis=dict(tickprefix="Rp ")
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with col_chart_b:
        # Grafik Batang Status Pesanan resmi
        statuses = ["Antre", "Sedang Dicuci", "Sedang Dikeringkan", "Siap Diambil", "Sudah Diambil"]
        st_counts = {st_name: sum(1 for item in filtered_tx if item.get("status_pesanan") == st_name) for st_name in statuses}
        df_bar = pd.DataFrame({
            "Status Pesanan": list(st_counts.keys()),
            "Jumlah": list(st_counts.values())
        })

        fig_bar = px.bar(
            df_bar,
            x="Status Pesanan",
            y="Jumlah",
            title="Grafik Status Pesanan",
            text="Jumlah",
            color="Status Pesanan",
            color_discrete_map={
                "Antre": "#f59e0b",
                "Sedang Dicuci": "#0284c7",
                "Sedang Dikeringkan": "#6366f1",
                "Siap Diambil": "#16a34a",
                "Sudah Diambil": "#64748b",
            }
        )
        fig_bar.update_layout(
            plot_bgcolor="#ffffff",
            paper_bgcolor="#ffffff",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20),
            showlegend=False
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # 4. Tabel Transaksi Sesuai Periode
    st.markdown(f"#### 📋 Tabel Transaksi Periode: {period_label}")
    table_rows = []
    for x in filtered_tx:
        table_rows.append({
            "ID Transaksi": x.get("id"),
            "Pelanggan": x.get("nama_pelanggan"),
            "Tanggal": str(x.get("tanggal_transaksi", ""))[:10],
            "Layanan": x.get("jenis_layanan"),
            "Berat (kg)": f"{float(x.get('berat_cucian', 0)):.1f}",
            "Total Biaya": format_rupiah(x.get("total_biaya", 0)),
            "Pembayaran Diterima": format_rupiah(x.get("jumlah_pembayaran", 0)),
            "Sisa Pembayaran": format_rupiah(x.get("sisa_pembayaran", 0)),
            "Status Bayar": x.get("status_pembayaran"),
            "Status Pesanan": x.get("status_pesanan")
        })
    st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # 5. Tombol Export PDF
    st.markdown("#### 📄 Ekspor Laporan Resmi (PDF)")
    st.write("Cetak dokumen PDF berstandar akuntansi yang mencakup ringkasan statistik, rekap status pesanan, dan tabel transaksi.")

    # Cek apakah ada ringkasan AI yang tersimpan di session_state
    ai_cached = st.session_state.get("ai_analysis_result")
    ai_summary_text = None
    if ai_cached and "sections" in ai_cached:
        sec = ai_cached["sections"]
        ai_summary_text = (
            f"Ringkasan Kondisi: {sec.get('Ringkasan Kondisi Usaha', '-')}\n"
            f"Rekomendasi Utama: {sec.get('Rekomendasi Operasional & Strategi Bisnis', '-')}"
        )

    col_btn_pdf, _ = st.columns([2.5, 3.5])
    with col_btn_pdf:
        if st.button("🖨️ Export PDF", type="primary", use_container_width=True):
            try:
                pdf_bytes = ReportService().build_pdf(
                    customers=all_cust,
                    transactions=filtered_tx,
                    period_label=period_label,
                    ai_summary=ai_summary_text
                )
                file_name_clean = f"LaundrySmart_AI_Laporan_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
                st.download_button(
                    label="⬇️ Unduh Dokumen PDF",
                    data=pdf_bytes,
                    file_name=file_name_clean,
                    mime="application/pdf",
                    use_container_width=True
                )
                st.success("✅ File PDF berhasil dibuat dan siap diunduh.")
            except Exception as exc:
                st.error(f"❌ Gagal membuat dokumen PDF: {exc}")


def _filter_report_transactions(transactions: list[dict], preset: str, start_d, end_d) -> list[dict]:
    if not transactions:
        return []

    now = datetime.now()
    today_start = datetime(now.year, now.month, now.day)
    res = []

    for item in transactions:
        t_raw = str(item.get("tanggal_transaksi", ""))
        if not t_raw:
            continue
        try:
            t_dt = datetime.fromisoformat(t_raw[:19])
        except Exception:
            continue

        if preset == "Semua Periode":
            res.append(item)
        elif preset == "Hari Ini":
            if t_dt >= today_start:
                res.append(item)
        elif preset == "7 Hari Terakhir":
            if t_dt >= (now - timedelta(days=7)):
                res.append(item)
        elif preset == "30 Hari Terakhir":
            if t_dt >= (now - timedelta(days=30)):
                res.append(item)
        elif preset == "Bulan Ini":
            if t_dt.year == now.year and t_dt.month == now.month:
                res.append(item)
        elif preset == "Rentang Tanggal Kustom":
            d_str = t_raw[:10]
            if start_d and d_str < start_d.isoformat():
                continue
            if end_d and d_str > end_d.isoformat():
                continue
            res.append(item)

    return res

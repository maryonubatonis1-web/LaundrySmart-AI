from datetime import datetime, timedelta
import pandas as pd
import plotly.express as px
import streamlit as st

from config import ORDER_STATUSES
from services.transaction_service import TransactionService
from utils.formatters import format_rupiah


def render():
    transactions = TransactionService().get_all()

    # =========================================================================
    # A. HEADER RESMI SESUAI SPESIFIKASI:
    # Nama LaundrySmart AI, Breadcrumb, Info Outlet, Info Pengguna, Periode Tanggal
    # =========================================================================
    st.markdown(
        """
        <div style="background: #ffffff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 1.15rem 1.5rem; margin-bottom: 1.5rem; box-shadow: 0 1px 3px rgba(15,23,42,0.05);">
            <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 0.75rem;">
                <div>
                    <div style="font-size: 0.78rem; font-weight: 700; color: #64748b; text-transform: uppercase; letter-spacing: 0.05em;">
                        LaundrySmart AI &nbsp;&gt;&nbsp; <span style="color: #2563eb;">Overview / Dashboard</span>
                    </div>
                    <div style="font-size: 1.65rem; font-weight: 800; color: #0f172a; margin-top: 0.2rem; letter-spacing: -0.02em;">
                        Ringkasan Operasional Laundry
                    </div>
                </div>
                <div style="display: flex; gap: 1.25rem; align-items: center; font-size: 0.85rem; color: #475569;">
                    <div style="background: #f1f5f9; padding: 0.4rem 0.85rem; border-radius: 8px; border: 1px solid #e2e8f0;">
                        🏪 <b>Outlet:</b> Outlet Utama - Yogyakarta
                    </div>
                    <div style="background: #eff6ff; padding: 0.4rem 0.85rem; border-radius: 8px; border: 1px solid #bfdbfe; color: #1e40af;">
                        👤 <b>Pengguna:</b> Admin Operasional
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Filter Periode Tanggal
    col_filter, col_caption = st.columns([2.8, 4.2], vertical_alignment="center")
    with col_filter:
        period_option = st.selectbox(
            "Pilihan Periode Tanggal Analisis",
            ["Semua Periode", "Hari Ini", "7 Hari Terakhir", "30 Hari Terakhir", "Bulan Ini"],
            index=0,
            key="overview_period_select"
        )
    with col_caption:
        st.caption(f"📅 Menampilkan data aktual berdasarkan filter periode: **{period_option}**")

    # Filter data berdasarkan periode
    filtered_tx = _filter_by_period(transactions, period_option)

    # =========================================================================
    # B. LIMA (5) KARTU RINGKASAN WAJIB
    # 1. Total transaksi
    # 2. Total pendapatan
    # 3. Total berat laundry (kg)
    # 4. Rata-rata nilai transaksi (aman dari zero division)
    # 5. Pesanan aktif
    # =========================================================================
    total_tx = len(filtered_tx)
    total_revenue = sum(float(item.get("total_biaya", 0)) for item in filtered_tx)
    total_weight = sum(float(item.get("berat_cucian", 0)) for item in filtered_tx)
    avg_order_value = (total_revenue / total_tx) if total_tx > 0 else 0.0
    pending_orders = sum(1 for item in filtered_tx if item.get("status_pesanan") != "Sudah Diambil")
    total_unpaid = sum(float(item.get("sisa_pembayaran", 0)) for item in filtered_tx)

    kpi1, kpi2, kpi3, kpi4, kpi5, kpi6 = st.columns(6)
    with kpi1:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label"><span>Total Transaksi</span><span>🧾</span></div>
                <div class="metric-value">{total_tx:,}</div>
                <div class="metric-delta" style="color: #64748b;">Pesanan tercatat</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kpi2:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label"><span>Total Pendapatan</span><span>💰</span></div>
                <div class="metric-value" style="font-size: 1.35rem;">{format_rupiah(total_revenue)}</div>
                <div class="metric-delta" style="color: #16a34a;">Arus omset riil</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kpi3:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label"><span>Total Berat</span><span>⚖️</span></div>
                <div class="metric-value">{total_weight:,.1f} <span style="font-size: 0.9rem; font-weight: 600; color: #64748b;">kg</span></div>
                <div class="metric-delta" style="color: #0284c7;">Beban cucian</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kpi4:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label"><span>Rata-rata Nilai</span><span>📊</span></div>
                <div class="metric-value" style="font-size: 1.35rem;">{format_rupiah(avg_order_value)}</div>
                <div class="metric-delta" style="color: #64748b;">Per transaksi</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kpi5:
        badge_color = "#dc2626" if pending_orders > 0 else "#16a34a"
        st.markdown(
            f"""
            <div class="metric-box" style="border-left: 4px solid {badge_color};">
                <div class="metric-label"><span>Pesanan Aktif</span><span>⏳</span></div>
                <div class="metric-value" style="color: {badge_color};">{pending_orders:,}</div>
                <div class="metric-delta" style="color: {badge_color};">Belum Sudah Diambil</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with kpi6:
        st.markdown(
            f"""
            <div class="metric-box">
                <div class="metric-label"><span>Sisa Pembayaran</span><span>💳</span></div>
                <div class="metric-value" style="font-size: 1.35rem;">{format_rupiah(total_unpaid)}</div>
                <div class="metric-delta" style="color: #dc2626;">Tagihan belum lunas</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    if not filtered_tx:
        st.markdown(
            f"""
            <div class="saas-card" style="text-align: center; padding: 2.5rem 1rem; color: #64748b;">
                <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📭</div>
                <div style="font-size: 1.15rem; font-weight: 700; color: #0f172a;">Belum Ada Transaksi pada Periode "{period_option}"</div>
                <p style="font-size: 0.9rem; margin-top: 0.25rem;">
                    Silakan tambahkan transaksi baru pada menu <b>Transaksi</b> atau pilih periode tanggal lain.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        return

    # =========================================================================
    # C. GRAFIK WAJIB:
    # 1. Grafik garis untuk perkembangan pendapatan berdasarkan waktu
    # 2. Grafik batang untuk jumlah pesanan berdasarkan status
    # =========================================================================
    col_chart1, col_chart2 = st.columns([1.1, 0.9])
    with col_chart1:
        _render_revenue_line_chart(filtered_tx)
    with col_chart2:
        _render_order_status_bar_chart(filtered_tx)

    st.markdown("<div style='height: 1.25rem;'></div>", unsafe_allow_html=True)

    # =========================================================================
    # D. TRANSAKSI TERBARU:
    # ID transaksi, Nama pelanggan, Jenis layanan, Berat laundry, Total biaya, Status pesanan
    # =========================================================================
    st.markdown(
        """
        <div style="font-size: 1.1rem; font-weight: 700; color: #0f172a; margin-bottom: 0.6rem; display: flex; align-items: center; gap: 0.5rem;">
            <span>🕒 Daftar Transaksi Terbaru</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    recent_transactions = sorted(filtered_tx, key=lambda x: str(x.get("tanggal_transaksi", "")), reverse=True)[:5]
    recent_data = []
    for item in recent_transactions:
        recent_data.append({
            "ID Transaksi": item.get("id", "-"),
            "Nama Pelanggan": item.get("nama_pelanggan", "-"),
            "Jenis Layanan": item.get("jenis_layanan", "-"),
            "Berat Laundry": f"{float(item.get('berat_cucian', 0)):.1f} kg",
            "Total Biaya": format_rupiah(item.get("total_biaya", 0)),
            "Status Pesanan": item.get("status_pesanan", "-"),
        })

    df_recent = pd.DataFrame(recent_data)
    st.dataframe(df_recent, use_container_width=True, hide_index=True)


def _filter_by_period(transactions: list[dict], period: str) -> list[dict]:
    if period == "Semua Periode" or not transactions:
        return transactions

    now = datetime.now()
    today_start = datetime(now.year, now.month, now.day)
    res = []

    for item in transactions:
        t_raw = item.get("tanggal_transaksi")
        if not t_raw:
            continue
        try:
            t_dt = datetime.fromisoformat(str(t_raw)[:19])
        except Exception:
            continue

        if period == "Hari Ini":
            if t_dt >= today_start:
                res.append(item)
        elif period == "7 Hari Terakhir":
            if t_dt >= (now - timedelta(days=7)):
                res.append(item)
        elif period == "30 Hari Terakhir":
            if t_dt >= (now - timedelta(days=30)):
                res.append(item)
        elif period == "Bulan Ini":
            if t_dt.year == now.year and t_dt.month == now.month:
                res.append(item)

    return res


def _render_revenue_line_chart(transactions: list[dict]):
    daily_rev = {}
    for item in transactions:
        d_str = str(item.get("tanggal_transaksi", ""))[:10]
        if d_str:
            daily_rev[d_str] = daily_rev.get(d_str, 0.0) + float(item.get("total_biaya", 0))

    df = pd.DataFrame({
        "Tanggal": list(daily_rev.keys()),
        "Pendapatan": list(daily_rev.values())
    }).sort_values("Tanggal")

    fig = px.line(
        df,
        x="Tanggal",
        y="Pendapatan",
        title="Perkembangan Pendapatan Berdasarkan Waktu",
        markers=True,
        color_discrete_sequence=["#2563eb"],
    )
    fig.update_layout(
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=45, b=20),
        height=320,
        xaxis=dict(showgrid=True, gridcolor="#f1f5f9"),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9", tickprefix="Rp "),
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_order_status_bar_chart(transactions: list[dict]):
    statuses = ["Antre", "Sedang Dicuci", "Sedang Dikeringkan", "Siap Diambil", "Sudah Diambil"]
    counts = {st_name: sum(1 for item in transactions if item.get("status_pesanan") == st_name) for st_name in statuses}

    df = pd.DataFrame({
        "Status Pesanan": list(counts.keys()),
        "Jumlah Pesanan": list(counts.values())
    })

    fig = px.bar(
        df,
        x="Status Pesanan",
        y="Jumlah Pesanan",
        title="Jumlah Pesanan Berdasarkan Status",
        text="Jumlah Pesanan",
        color="Status Pesanan",
        color_discrete_map={
            "Antre": "#f59e0b",
            "Sedang Dicuci": "#0284c7",
            "Sedang Dikeringkan": "#6366f1",
            "Siap Diambil": "#16a34a",
            "Sudah Diambil": "#64748b",
        }
    )
    fig.update_layout(
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        margin=dict(l=20, r=20, t=45, b=20),
        height=320,
        showlegend=False,
        xaxis=dict(showgrid=False),
        yaxis=dict(showgrid=True, gridcolor="#f1f5f9"),
        font=dict(family="Plus Jakarta Sans, sans-serif"),
    )
    st.plotly_chart(fig, use_container_width=True)

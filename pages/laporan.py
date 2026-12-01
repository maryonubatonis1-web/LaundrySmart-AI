from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

from components.header import page_header
from config import ORDER_STATUSES
from core.analytics import filter_transactions_by_period, summarize_transactions
from services.pdf_generator import PDFGenerator
from services.transaction_service import TransactionService
from utils.formatters import format_date, format_rupiah


PERIOD_OPTIONS = (
    "Semua Periode",
    "Hari Ini",
    "7 Hari Terakhir",
    "30 Hari Terakhir",
    "Bulan Ini",
    "Rentang Tanggal Kustom",
)


def _period_dates(
    period: str,
    custom_dates: tuple[date, date] | None,
) -> tuple[date | None, date | None]:
    today = date.today()
    if period == "Hari Ini":
        return today, today
    if period == "7 Hari Terakhir":
        return today - timedelta(days=6), today
    if period == "30 Hari Terakhir":
        return today - timedelta(days=29), today
    if period == "Bulan Ini":
        return today.replace(day=1), today
    if period == "Rentang Tanggal Kustom" and custom_dates:
        start, end = custom_dates
        return (end, start) if start > end else (start, end)
    return None, None


def render() -> None:
    page_header(
        "Laporan Usaha",
        "Tinjau statistik sesuai periode dan unduh laporan PDF berpaginasi.",
    )
    transactions = TransactionService().get_all()
    period_column, date_column = st.columns([1, 2])
    with period_column:
        period = st.selectbox(
            "Periode laporan",
            PERIOD_OPTIONS,
            key="report_period",
        )
    custom_dates = None
    if period == "Rentang Tanggal Kustom":
        with date_column:
            selected_dates = st.date_input(
                "Rentang tanggal transaksi",
                value=(date.today() - timedelta(days=29), date.today()),
                key="report_custom_dates",
            )
        if isinstance(selected_dates, tuple) and len(selected_dates) == 2:
            start, end = selected_dates
            if isinstance(start, date) and isinstance(end, date):
                custom_dates = (start, end)
        if custom_dates is None:
            st.info("Pilih tanggal awal dan akhir untuk menyiapkan laporan periode kustom.")
            return

    start_date, end_date = _period_dates(period, custom_dates)
    if start_date is not None and end_date is not None:
        filtered = filter_transactions_by_period(
            transactions,
            "Rentang Tanggal Kustom",
            start_date,
            end_date,
        )
        period_label = f"{start_date:%d-%m-%Y} s.d. {end_date:%d-%m-%Y}"
    else:
        filtered = filter_transactions_by_period(transactions, period)
        period_label = period

    analytics = summarize_transactions(transactions, start_date, end_date)
    st.caption(
        f"Periode aktif: {period_label}. Omzet pesanan dan pembayaran diterima "
        "dihitung terpisah berdasarkan tanggal masing-masing."
    )

    kpi_columns = st.columns(4)
    kpi_columns[0].metric(
        "Jumlah transaksi",
        f"{analytics['total_transactions']:,}",
    )
    kpi_columns[1].metric(
        "Nilai pesanan",
        format_rupiah(analytics["total_order_value"]),
    )
    kpi_columns[2].metric(
        "Pembayaran diterima",
        format_rupiah(analytics["payments_received"]),
    )
    kpi_columns[3].metric(
        "Sisa tagihan",
        format_rupiah(analytics["outstanding_balance"]),
    )

    if analytics["daily_payments_received"] or analytics["daily_order_value"]:
        with st.expander("Rekap harian"):
            order_values = {
                row["date"]: row["amount"]
                for row in analytics["daily_order_value"]
            }
            payments = {
                row["date"]: row["amount"]
                for row in analytics["daily_payments_received"]
            }
            days = list(set(order_values) | set(payments))
            days.sort()
            daily_frame = pd.DataFrame(
                [
                    {
                        "Tanggal": day,
                        "Nilai pesanan": format_rupiah(order_values.get(day, 0)),
                        "Pembayaran diterima": format_rupiah(payments.get(day, 0)),
                    }
                    for day in days
                ]
            )
            st.dataframe(
                daily_frame,
                width="stretch",
                hide_index=True,
                key="report_daily_table",
            )

    st.subheader("Visualisasi keuangan & operasional")
    chart_col_1, chart_col_2 = st.columns(2)
    with chart_col_1:
        order_values = {
            row["date"]: float(row["amount"])
            for row in analytics["daily_order_value"]
        }
        payments = {
            row["date"]: float(row["amount"])
            for row in analytics["daily_payments_received"]
        }
        days = sorted(set(order_values) | set(payments))
        if days:
            trend_rows = [
                {"Tanggal": day, "Kategori": "Nilai pesanan", "Nominal": order_values.get(day, 0.0)}
                for day in days
            ] + [
                {"Tanggal": day, "Kategori": "Pembayaran diterima", "Nominal": payments.get(day, 0.0)}
                for day in days
            ]
            fig_line = px.line(
                pd.DataFrame(trend_rows),
                x="Tanggal",
                y="Nominal",
                color="Kategori",
                markers=True,
                title="Tren nilai pesanan vs pembayaran diterima",
                color_discrete_map={
                    "Nilai pesanan": "#2563EB",
                    "Pembayaran diterima": "#16A34A",
                },
            )
            fig_line.update_layout(
                plot_bgcolor="#FFFFFF",
                paper_bgcolor="#FFFFFF",
                height=300,
                margin={"l": 10, "r": 10, "t": 40, "b": 10},
                yaxis={"tickprefix": "Rp", "gridcolor": "#E5E7EB"},
                legend={"orientation": "h", "y": -0.25},
            )
            st.plotly_chart(fig_line, width="stretch", key="report_trend_chart")
        else:
            st.info("Belum ada data harian untuk grafik tren pada periode terpilih.")

    with chart_col_2:
        status_df = pd.DataFrame(
            [
                {
                    "Status": status,
                    "Jumlah": sum(1 for item in filtered if item.get("status_pesanan") == status),
                }
                for status in ORDER_STATUSES
            ]
        )
        fig_bar = px.bar(
            status_df,
            x="Status",
            y="Jumlah",
            text="Jumlah",
            color="Status",
            title="Jumlah pesanan berdasarkan status",
        )
        fig_bar.update_traces(textposition="outside", cliponaxis=False)
        fig_bar.update_layout(
            showlegend=False,
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=300,
            margin={"l": 10, "r": 10, "t": 40, "b": 10},
            xaxis={"title": ""},
            yaxis={"gridcolor": "#E5E7EB", "dtick": 1},
        )
        if not filtered:
            fig_bar.update_yaxes(range=[0, 2])
        st.plotly_chart(fig_bar, width="stretch", key="report_status_chart")

    st.subheader("Pilihan isi PDF")
    option_columns = st.columns(5)
    include = {
        "kpis": option_columns[0].checkbox(
            "Rincian KPI",
            value=True,
            key="report_include_kpis",
        ),
        "daily": option_columns[1].checkbox(
            "Rekap harian",
            value=True,
            key="report_include_daily",
        ),
        "transactions": option_columns[2].checkbox(
            "Rincian transaksi",
            value=True,
            key="report_include_transactions",
        ),
        "unpaid": option_columns[3].checkbox(
            "Tagihan belum lunas",
            value=True,
            key="report_include_unpaid",
        ),
    }
    include_ai = option_columns[4].checkbox(
        "Ringkasan AI",
        value=True,
        key="report_include_ai",
    )
    ai_summary_text: str | None = None
    ai_cached: dict[str, Any] | None = st.session_state.get("ai_analysis_result")
    if include_ai and isinstance(ai_cached, dict) and isinstance(ai_cached.get("sections"), dict):
        sections = ai_cached["sections"]
        ai_summary_text = (
            f"Ringkasan Kondisi Usaha: {sections.get('Ringkasan Kondisi Usaha', '-')}\n\n"
            f"Rekomendasi Operasional: {sections.get('Rekomendasi Operasional & Strategi Bisnis', '-')}"
        )
    elif include_ai:
        st.caption("Ringkasan AI belum tersedia di sesi ini (jalankan di menu AI Analyst jika ingin menyertakannya).")

    if include["transactions"] and filtered:
        st.subheader("Pratinjau transaksi")
        preview = pd.DataFrame(
            [
                {
                    "ID": item.get("id", "-"),
                    "Pelanggan": item.get("nama_pelanggan", "-"),
                    "Tanggal": format_date(item.get("tanggal_transaksi", "")),
                    "Nilai pesanan": format_rupiah(item.get("total_biaya", 0)),
                    "Dibayar": format_rupiah(item.get("jumlah_pembayaran", 0)),
                    "Sisa": format_rupiah(item.get("sisa_pembayaran", 0)),
                }
                for item in filtered
            ]
        )
        st.dataframe(
            preview,
            width="stretch",
            hide_index=True,
            key="report_transaction_preview",
        )
    if not filtered:
        st.info("Tidak ada transaksi yang dibuat pada periode terpilih.")

    pdf_bytes = PDFGenerator().generate_report(
        transactions=filtered,
        analytics=analytics,
        period_label=period_label,
        include=include,
        ai_summary=ai_summary_text,
    )
    file_name = f"LaundrySmart_AI_Laporan_{datetime.now():%Y%m%d_%H%M}.pdf"
    st.download_button(
        "Unduh laporan PDF",
        data=pdf_bytes,
        file_name=file_name,
        mime="application/pdf",
        type="primary",
        width="stretch",
        key="report_download_pdf",
    )

import json
from datetime import date, timedelta
from typing import Any

import pandas as pd
import streamlit as st

from components.header import page_header
from core.analytics import summarize_transactions
from services.ai_service import AIService, SECTION_KEYS
from services.transaction_service import TransactionService
from utils.formatters import format_rupiah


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
    custom_dates: tuple[date, date] | None = None,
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


def _show_result(result: dict[str, Any]) -> None:
    if result.get("is_fallback"):
        st.info(f"Sumber hasil: **{result.get('provider', 'Fallback lokal')}**.")
    else:
        st.success(f"Sumber hasil: **{result.get('provider', 'Google Gemini')}**.")
    if result.get("message"):
        st.caption(result["message"])
    if result.get("error"):
        st.caption(result["error"])


def render() -> None:
    page_header(
        "AI Analyst",
        "Ringkasan usaha, analisis operasional, dan tanya jawab berdasarkan statistik agregat.",
    )
    transactions = TransactionService().get_all()
    period_column, custom_column = st.columns([1, 2])
    with period_column:
        period = st.selectbox(
            "Periode analisis",
            PERIOD_OPTIONS,
            key="ai_analysis_period",
        )
    custom_dates = None
    if period == "Rentang Tanggal Kustom":
        with custom_column:
            dates = st.date_input(
                "Rentang tanggal transaksi",
                value=(date.today() - timedelta(days=29), date.today()),
                key="ai_custom_date_range",
            )
        if isinstance(dates, tuple) and len(dates) == 2:
            first, last = dates
            if isinstance(first, date) and isinstance(last, date):
                custom_dates = (first, last)
        if custom_dates is None:
            st.info("Pilih tanggal awal dan akhir untuk menjalankan analisis periode kustom.")
            return

    start_date, end_date = _period_dates(period, custom_dates)
    metrics = summarize_transactions(transactions, start_date, end_date)
    period_label = (
        f"{start_date:%d-%m-%Y} s.d. {end_date:%d-%m-%Y}"
        if start_date and end_date
        else period
    )
    st.caption(
        f"Periode: {period_label}. Nilai pesanan dan pembayaran diterima "
        "ditampilkan terpisah."
    )

    metric_columns = st.columns(4)
    metric_columns[0].metric("Jumlah transaksi", f"{metrics['total_transactions']:,}")
    metric_columns[1].metric(
        "Nilai pesanan",
        format_rupiah(metrics["total_order_value"]),
    )
    metric_columns[2].metric(
        "Pembayaran diterima",
        format_rupiah(metrics["payments_received"]),
    )
    metric_columns[3].metric(
        "Sisa tagihan",
        format_rupiah(metrics["outstanding_balance"]),
    )
    st.caption(
        f"Berat: {metrics['total_weight_kg']:,.1f} kg · "
        f"Rata-rata nilai pesanan: {format_rupiah(metrics['average_order_value'])}"
    )
    if metrics["unattributed_payment_amount"] > 0:
        st.info(
            f"{format_rupiah(metrics['unattributed_payment_amount'])} dari pembayaran "
            "lama tidak memiliki riwayat tanggal rinci; angka tersebut tidak "
            "dialokasikan ke periode harian."
        )

    daily_payments = pd.DataFrame(metrics["daily_payments_received"])
    if not daily_payments.empty:
        daily_payments = daily_payments.rename(
            columns={"date": "Tanggal", "amount": "Pembayaran diterima"}
        )
        daily_payments["Pembayaran diterima"] = daily_payments[
            "Pembayaran diterima"
        ].map(format_rupiah)
        with st.expander("Pembayaran aktual per hari"):
            st.dataframe(
                daily_payments,
                width="stretch",
                hide_index=True,
                key="ai_daily_payments",
            )

    service = AIService()
    if service.has_api_key():
        st.caption("GEMINI_API_KEY terdeteksi; analisis dijalankan hanya saat diminta.")
    else:
        st.caption("API Key belum disetel; analisis dan tanya jawab tetap tersedia melalui fallback lokal.")

    summary_signature = json.dumps(metrics, sort_keys=True, default=str)
    if st.button(
        "Buat analisis usaha",
        type="primary",
        key="ai_run_analysis",
    ):
        with st.spinner("Menganalisis statistik agregat..."):
            st.session_state["ai_analysis_result"] = service.analyze(metrics)
            st.session_state["ai_analysis_signature"] = summary_signature

    analysis = st.session_state.get("ai_analysis_result")
    if (
        analysis
        and st.session_state.get("ai_analysis_signature") == summary_signature
    ):
        st.subheader("Analisis usaha")
        _show_result(analysis)
        for section in SECTION_KEYS:
            with st.expander(section, expanded=section == SECTION_KEYS[0]):
                st.markdown(analysis["sections"].get(section, "Belum ada hasil."))
    elif analysis:
        st.caption("Hasil sebelumnya berasal dari periode/data lain. Jalankan analisis kembali.")

    st.divider()
    st.subheader("Tanya jawab data usaha")
    with st.form("ai_question_form"):
        question = st.text_area(
            "Pertanyaan",
            max_chars=1000,
            placeholder="Contoh: Berapa pembayaran yang benar-benar diterima pada periode ini?",
            key="ai_question",
        )
        ask_submitted = st.form_submit_button("Tanyakan")
    if ask_submitted:
        try:
            private_values = [
                str(transaction.get(field, ""))
                for transaction in transactions
                for field in ("nama_pelanggan", "nomor_telepon", "alamat")
                if transaction.get(field)
            ]
            answer = service.ask_question(
                question,
                metrics,
                private_values=private_values,
            )
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.session_state["ai_question_result"] = answer
            st.session_state["ai_question_signature"] = summary_signature

    question_result = st.session_state.get("ai_question_result")
    if (
        question_result
        and st.session_state.get("ai_question_signature") == summary_signature
    ):
        _show_result(question_result)
        st.markdown(question_result["answer"])

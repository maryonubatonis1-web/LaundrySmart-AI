"""Pandas-based transaction and cash-flow analytics."""

from datetime import date, timedelta
from typing import Any

import pandas as pd


def _number(value: Any) -> float:
    parsed = pd.to_numeric(value, errors="coerce")
    if pd.isna(parsed):
        return 0.0
    return float(parsed)


def _series_records(series: pd.Series) -> list[dict[str, Any]]:
    return [
        {"date": str(day), "amount": float(amount)}
        for day, amount in series.items()
    ]


def summarize_transactions(
    transactions: list[dict[str, Any]],
    start_date: date | None = None,
    end_date: date | None = None,
) -> dict[str, Any]:
    transaction_rows = []
    payment_rows = []
    payment_amount_without_history = 0.0

    for transaction in transactions:
        transaction_date = pd.to_datetime(
            transaction.get("tanggal_transaksi"),
            errors="coerce",
        )
        history = transaction.get("riwayat_pembayaran", [])
        if not isinstance(history, list):
            history = []
        historical_total = 0.0
        for payment in history:
            if not isinstance(payment, dict):
                continue
            amount = _number(payment.get("jumlah"))
            payment_date = pd.to_datetime(payment.get("waktu"), errors="coerce")
            historical_total += amount
            if not pd.isna(payment_date):
                payment_rows.append(
                    {"payment_date": payment_date.normalize(), "amount": amount}
                )

        paid = _number(transaction.get("jumlah_pembayaran"))
        payment_amount_without_history += max(paid - historical_total, 0.0)
        transaction_rows.append(
            {
                "transaction_date": transaction_date,
                "service": str(transaction.get("jenis_layanan") or "Tidak diketahui"),
                "weight": _number(transaction.get("berat_cucian")),
                "order_value": _number(transaction.get("total_biaya")),
                "paid": paid,
                "balance": _number(transaction.get("sisa_pembayaran")),
                "order_status": str(transaction.get("status_pesanan") or "Tidak diketahui"),
                "payment_status": str(
                    transaction.get("status_pembayaran") or "Tidak diketahui"
                ),
            }
        )

    columns = [
        "transaction_date",
        "service",
        "weight",
        "order_value",
        "paid",
        "balance",
        "order_status",
        "payment_status",
    ]
    frame = pd.DataFrame(transaction_rows, columns=columns)
    if not frame.empty and (start_date is not None or end_date is not None):
        frame["transaction_day"] = frame["transaction_date"].dt.date
        if start_date is not None:
            frame = frame[frame["transaction_day"] >= start_date]
        if end_date is not None:
            frame = frame[frame["transaction_day"] <= end_date]

    payments = pd.DataFrame(payment_rows, columns=["payment_date", "amount"])
    if not payments.empty and (start_date is not None or end_date is not None):
        payments["payment_day"] = payments["payment_date"].dt.date
        if start_date is not None:
            payments = payments[payments["payment_day"] >= start_date]
        if end_date is not None:
            payments = payments[payments["payment_day"] <= end_date]

    if start_date is None and end_date is None:
        payments_received = float(frame["paid"].sum()) if not frame.empty else 0.0
    else:
        payments_received = float(payments["amount"].sum()) if not payments.empty else 0.0

    if frame.empty:
        daily_order_value = pd.Series(dtype="float64")
        service_counts: dict[str, int] = {}
        order_status_counts: dict[str, int] = {}
        payment_status_counts: dict[str, int] = {}
        total_order_value = 0.0
        outstanding_balance = 0.0
        total_weight = 0.0
    else:
        dated_transactions = frame[frame["transaction_date"].notna()].copy()
        dated_transactions["day"] = dated_transactions["transaction_date"].dt.date
        daily_order_value = (
            dated_transactions.groupby("day")["order_value"].sum()
            if not dated_transactions.empty
            else pd.Series(dtype="float64")
        )
        service_counts = {
            str(name): int(count)
            for name, count in frame["service"].value_counts().items()
        }
        order_status_counts = {
            str(name): int(count)
            for name, count in frame["order_status"].value_counts().items()
        }
        payment_status_counts = {
            str(name): int(count)
            for name, count in frame["payment_status"].value_counts().items()
        }
        total_order_value = float(frame["order_value"].sum())
        outstanding_balance = float(frame["balance"].sum())
        total_weight = float(frame["weight"].sum())

    if payments.empty:
        daily_payments = pd.Series(dtype="float64")
    else:
        payments["day"] = payments["payment_date"].dt.date
        daily_payments = payments.groupby("day")["amount"].sum()

    return {
        "period": {
            "start": start_date.isoformat() if start_date else None,
            "end": end_date.isoformat() if end_date else None,
        },
        "total_transactions": int(len(frame)),
        "total_order_value": total_order_value,
        "payments_received": payments_received,
        "outstanding_balance": outstanding_balance,
        "total_weight_kg": total_weight,
        "average_order_value": (
            total_order_value / len(frame) if len(frame) else 0.0
        ),
        "service_counts": service_counts,
        "order_status_counts": order_status_counts,
        "payment_status_counts": payment_status_counts,
        "daily_order_value": _series_records(daily_order_value),
        "daily_payments_received": _series_records(daily_payments),
        "unattributed_payment_amount": payment_amount_without_history,
    }


def filter_transactions_by_period(
    transactions: list[dict[str, Any]],
    period: str,
    start_date: date | None = None,
    end_date: date | None = None,
    today: date | None = None,
) -> list[dict[str, Any]]:
    current_day = today or date.today()
    if period == "Semua Periode":
        return list(transactions)
    if period == "Hari Ini":
        start_date = end_date = current_day
    elif period == "7 Hari Terakhir":
        start_date, end_date = current_day - timedelta(days=6), current_day
    elif period == "30 Hari Terakhir":
        start_date, end_date = current_day - timedelta(days=29), current_day
    elif period == "Bulan Ini":
        start_date = current_day.replace(day=1)
        end_date = current_day
    elif period != "Rentang Tanggal Kustom":
        raise ValueError(f"Periode laporan tidak dikenal: {period}")

    if start_date is not None and end_date is not None and start_date > end_date:
        start_date, end_date = end_date, start_date

    filtered = []
    for transaction in transactions:
        transaction_date = pd.to_datetime(
            transaction.get("tanggal_transaksi"),
            errors="coerce",
        )
        if pd.isna(transaction_date):
            continue
        transaction_day = transaction_date.date()
        if start_date is not None and transaction_day < start_date:
            continue
        if end_date is not None and transaction_day > end_date:
            continue
        filtered.append(transaction)
    return filtered

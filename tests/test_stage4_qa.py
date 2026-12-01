from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.analytics import filter_transactions_by_period, summarize_transactions
from core.data_manager import (
    generate_transaction_id,
    load_transactions,
    save_transactions,
)
from services.pdf_generator import PDFGenerator
from services.payment_service import PaymentService
from services.transaction_service import TransactionService
from streamlit.testing.v1 import AppTest
from utils.calculations import payment_totals_by_day


def test_authenticated_navigation_renders_each_feature_page():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "main.py"),
        default_timeout=30,
    )
    app.session_state["logged_in"] = True
    app.session_state["username"] = "QA"

    pages = (
        "Overview Dashboard",
        "Pendaftaran Laundry",
        "Manajemen Pembayaran",
        "Manajemen Transaksi",
        "Algorithm Lab",
        "AI Analyst",
        "Laporan Usaha",
    )
    for page in pages:
        app.session_state["pending_navigation"] = page
        app.run()
        assert [title.value for title in app.title] == [page]
        assert not app.exception


def _transaction(transaction_id: str, index: int) -> dict:
    return {
        "id": transaction_id,
        "nama_pelanggan": f"Pelanggan QA {index:04d}",
        "nomor_telepon": "-",
        "tanggal_transaksi": "2026-11-26T10:00:00",
        "jenis_layanan": "Cuci Kering",
        "berat_cucian": 1.0,
        "harga_per_kg": 6000.0,
        "total_biaya": 6000.0,
        "jumlah_pembayaran": 0.0,
        "sisa_pembayaran": 6000.0,
        "status_pembayaran": "Belum Dibayar",
        "status_pesanan": "Antre",
        "metode_pembayaran": "",
        "riwayat_pembayaran": [],
        "riwayat_status": [{"status": "Antre", "waktu": "2026-11-26T10:00:00"}],
    }


def test_one_thousand_transactions_round_trip_in_temporary_json():
    with TemporaryDirectory() as directory:
        path = Path(directory) / "transaksi.json"
        transactions = [
            _transaction(f"QA-{index:04d}", index)
            for index in range(1000)
        ]

        save_transactions(transactions, path)
        reloaded = load_transactions(path)

        assert len(reloaded) == 1000
        assert len({item["id"] for item in reloaded}) == 1000
        assert reloaded == transactions
        assert generate_transaction_id(reloaded) not in {
            item["id"] for item in reloaded
        }


def test_concurrent_adds_and_imports_preserve_every_transaction():
    with TemporaryDirectory() as directory:
        add_path = Path(directory) / "concurrent-adds.json"

        def add_one(index: int):
            service = TransactionService()
            with patch.object(service, "file", add_path):
                return service.add(
                    customer_name=f"Pelanggan Tambah {index:03d}",
                    service_type="Cuci Kering",
                    weight=1,
                    price_per_kg=6000,
                )[0]

        with ThreadPoolExecutor(max_workers=16) as pool:
            added = list(pool.map(add_one, range(24)))

        assert all(item is not None for item in added)
        persisted_adds = load_transactions(add_path)
        assert len(persisted_adds) == 24
        assert len({item["id"] for item in persisted_adds}) == 24

        import_path = Path(directory) / "concurrent-imports.json"

        def import_one(index: int):
            service = TransactionService()
            with patch.object(service, "file", import_path):
                return service.import_transactions(
                    [_transaction(f"QA-IMP-{index:03d}", index)]
                )[0]

        with ThreadPoolExecutor(max_workers=16) as pool:
            imported_counts = list(pool.map(import_one, range(24)))

        persisted_imports = load_transactions(import_path)
        assert imported_counts == [1] * 24
        assert len(persisted_imports) == 24
        assert len({item["id"] for item in persisted_imports}) == 24


def test_partial_and_full_payments_match_dashboard_and_report_cash_dates():
    today = date.today()
    with TemporaryDirectory() as directory:
        path = Path(directory) / "transaksi.json"
        transactions = TransactionService()
        payments = PaymentService()
        with (
            patch.object(transactions, "file", path),
            patch.object(payments, "file", path),
        ):
            transaction, message = transactions.add(
                customer_name="Pelanggan QA Keuangan",
                service_type="Cuci dan Setrika",
                weight=3,
                price_per_kg=7000,
                custom_date=(today - timedelta(days=1)).isoformat(),
            )
            assert transaction is not None, message
            transaction_id = transaction["id"]

            success, message = payments.record(transaction_id, 10000, "Cash")
            assert success, message
            partial = transactions.get_by_id(transaction_id)
            assert partial["jumlah_pembayaran"] == 10000
            assert partial["sisa_pembayaran"] == 11000
            assert partial["status_pembayaran"] == "Dibayar Sebagian"

            success, message = payments.record(transaction_id, 11000, "Cash")
            assert success, message
            settled = transactions.get_by_id(transaction_id)
            assert settled["total_biaya"] == 21000
            assert settled["jumlah_pembayaran"] == 21000
            assert settled["sisa_pembayaran"] == 0
            assert settled["status_pembayaran"] == "Lunas"
            assert sum(item["jumlah"] for item in settled["riwayat_pembayaran"]) == 21000

            success, _ = payments.record(transaction_id, 1, "Cash")
            assert not success
            assert len(transactions.get_by_id(transaction_id)["riwayat_pembayaran"]) == 2

            reloaded = TransactionService()
            with patch.object(reloaded, "file", path):
                persisted = reloaded.get_all()

        period_transactions = filter_transactions_by_period(
            persisted,
            "Rentang Tanggal Kustom",
            today,
            today,
        )
        report_metrics = summarize_transactions(persisted, today, today)
        assert period_transactions == []
        assert report_metrics["total_transactions"] == 0
        assert report_metrics["payments_received"] == 21000
        assert payment_totals_by_day(persisted, today, today)[today] == 21000
        assert report_metrics["daily_payments_received"] == [
            {"date": today.isoformat(), "amount": 21000.0}
        ]

        pdf = PDFGenerator().generate_report(
            transactions=period_transactions,
            analytics=report_metrics,
            period_label=today.strftime("%d-%m-%Y"),
        )
        assert pdf.startswith(b"%PDF-")
        assert b"%%EOF" in pdf

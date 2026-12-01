"""Compatibility facade for the current PDF report generator."""

from typing import Any

from core.analytics import summarize_transactions
from services.pdf_generator import PDFGenerator


class ReportService:
    def build_pdf(
        self,
        customers: list[dict[str, Any]],
        transactions: list[dict[str, Any]],
        period_label: str = "Semua Periode",
        ai_summary: str | None = None,
    ) -> bytes:
        del customers
        analytics = summarize_transactions(transactions)
        return PDFGenerator().generate_report(
            transactions=transactions,
            analytics=analytics,
            period_label=period_label,
            ai_summary=ai_summary,
        )

"""Paginated PDF report generation for LaundrySmart AI."""

from datetime import datetime
from typing import Any

from fpdf import FPDF
from fpdf.enums import XPos, YPos

from utils.formatters import format_date, format_rupiah, format_weight


PAGE_WIDTH = 190
LINE_HEIGHT = 4.2
CELL_PADDING = 1.2


def _clean_text(value: Any) -> str:
    text = str(value if value is not None else "")
    replacements = {
        "—": "-",
        "–": "-",
        "“": '"',
        "”": '"',
        "’": "'",
        "‘": "'",
        "•": "-",
        "…": "...",
        "×": "x",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


class _LaundryPDF(FPDF):
    def __init__(self, period_label: str):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.period_label = _clean_text(period_label)
        self.set_margins(10, 25, 10)
        self.set_auto_page_break(auto=True, margin=18)

    def header(self) -> None:
        self.set_fill_color(255, 255, 255)
        self.rect(0, 0, 210, 22, "F")
        self.set_xy(10, 5)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(31, 41, 55)
        self.cell(82, 7, "LaundrySmart AI", new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(107, 114, 128)
        self.multi_cell(
            108,
            4,
            f"Laporan usaha | Periode: {self.period_label}",
            align="R",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        self.set_draw_color(229, 231, 235)
        self.line(10, 22, 200, 22)
        self.set_y(26)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(107, 114, 128)
        self.cell(
            PAGE_WIDTH / 2,
            6,
            "LaundrySmart AI - Laporan keuangan dan operasional",
            new_x=XPos.RIGHT,
            new_y=YPos.TOP,
        )
        self.cell(
            PAGE_WIDTH / 2,
            6,
            f"Halaman {self.page_no()}/{{nb}}",
            align="R",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )


class PDFGenerator:
    def generate_report(
        self,
        transactions: list[dict[str, Any]],
        analytics: dict[str, Any],
        period_label: str,
        include: dict[str, bool] | None = None,
        ai_summary: str | None = None,
    ) -> bytes:
        options = {
            "kpis": True,
            "daily": True,
            "transactions": True,
            "unpaid": True,
        }
        if include:
            options.update(include)

        pdf = _LaundryPDF(period_label)
        pdf.alias_nb_pages()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 13)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(0, 8, "Laporan Keuangan dan Operasional", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(107, 114, 128)
        pdf.cell(
            0,
            6,
            f"Tanggal dibuat: {datetime.now().strftime('%d-%m-%Y %H:%M')}",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(3)

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(31, 41, 55)
        pdf.cell(
            0,
            6,
            (
                f"Total nilai pesanan: "
                f"{format_rupiah(analytics.get('total_order_value', 0))} "
                f"| Transaksi: {int(analytics.get('total_transactions', 0)):,}"
            ),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(2)

        if options["kpis"]:
            self._section_title(pdf, "Ringkasan KPI")
            self._draw_table(
                pdf,
                ["Indikator", "Nilai", "Keterangan"],
                [
                    ["Jumlah transaksi", f"{analytics.get('total_transactions', 0):,}", "Pada periode terpilih"],
                    ["Nilai pesanan", format_rupiah(analytics.get("total_order_value", 0)), "Omzet pesanan"],
                    ["Pembayaran diterima", format_rupiah(analytics.get("payments_received", 0)), "Kas tercatat"],
                    ["Sisa tagihan", format_rupiah(analytics.get("outstanding_balance", 0)), "Saldo saat ini"],
                    ["Berat cucian", format_weight(analytics.get("total_weight_kg", 0)), "Berat transaksi"],
                ],
                [65, 55, 70],
            )
            pdf.ln(4)

        if options["daily"]:
            self._section_title(pdf, "Rekap Harian")
            daily_rows = self._daily_rows(analytics)
            if daily_rows:
                self._draw_table(
                    pdf,
                    ["Tanggal", "Nilai pesanan", "Pembayaran diterima"],
                    daily_rows,
                    [40, 75, 75],
                )
            else:
                self._body_text(pdf, "Tidak ada data harian pada periode ini.")
            pdf.ln(4)

        if options["transactions"]:
            self._section_title(pdf, "Rincian Transaksi")
            transaction_rows = [
                [
                    item.get("id", "-"),
                    item.get("nama_pelanggan", "-"),
                    format_date(item.get("tanggal_transaksi", "")),
                    item.get("jenis_layanan", "-"),
                    format_weight(item.get("berat_cucian", 0)),
                    format_rupiah(item.get("total_biaya", 0)),
                    format_rupiah(item.get("jumlah_pembayaran", 0)),
                    format_rupiah(item.get("sisa_pembayaran", 0)),
                    item.get("status_pesanan", "-"),
                ]
                for item in transactions
            ]
            self._draw_table(
                pdf,
                [
                    "ID",
                    "Pelanggan",
                    "Tanggal",
                    "Layanan",
                    "Berat",
                    "Nilai pesanan",
                    "Dibayar",
                    "Sisa",
                    "Status",
                ],
                transaction_rows,
                [20, 30, 18, 30, 15, 23, 19, 19, 16],
                font_size=6.5,
            )
            if not transaction_rows:
                self._body_text(pdf, "Tidak ada transaksi pada periode yang dipilih.")
            pdf.ln(4)

        if options["unpaid"]:
            self._section_title(pdf, "Tagihan Belum Lunas")
            unpaid_rows = [
                [
                    item.get("id", "-"),
                    item.get("nama_pelanggan", "-"),
                    format_date(item.get("tanggal_transaksi", "")),
                    format_rupiah(item.get("total_biaya", 0)),
                    format_rupiah(item.get("sisa_pembayaran", 0)),
                    item.get("status_pembayaran", "-"),
                ]
                for item in transactions
                if float(item.get("sisa_pembayaran", 0)) > 0
            ]
            if unpaid_rows:
                self._draw_table(
                    pdf,
                    ["ID", "Pelanggan", "Tanggal", "Total", "Sisa tagihan", "Status"],
                    unpaid_rows,
                    [25, 48, 25, 30, 34, 28],
                    font_size=7,
                )
            else:
                self._body_text(pdf, "Tidak ada tagihan belum lunas pada periode ini.")

        if ai_summary and ai_summary.strip():
            self._section_title(pdf, "Ringkasan Analisis")
            self._body_text(pdf, ai_summary)

        return bytes(pdf.output())

    @staticmethod
    def _section_title(pdf: _LaundryPDF, title: str) -> None:
        if pdf.get_y() > pdf.page_break_trigger - 14:
            pdf.add_page()
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(37, 99, 235)
        pdf.cell(0, 7, _clean_text(title), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(31, 41, 55)

    @staticmethod
    def _body_text(pdf: _LaundryPDF, text: str) -> None:
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(75, 85, 99)
        pdf.multi_cell(
            PAGE_WIDTH,
            5,
            _clean_text(text),
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )

    @staticmethod
    def _daily_rows(analytics: dict[str, Any]) -> list[list[str]]:
        order_values = {
            row["date"]: float(row["amount"])
            for row in analytics.get("daily_order_value", [])
        }
        payments = {
            row["date"]: float(row["amount"])
            for row in analytics.get("daily_payments_received", [])
        }
        days = list(set(order_values) | set(payments))
        days.sort()
        return [
            [
                day,
                format_rupiah(order_values.get(day, 0)),
                format_rupiah(payments.get(day, 0)),
            ]
            for day in days
        ]

    @classmethod
    def _draw_table(
        cls,
        pdf: _LaundryPDF,
        headers: list[str],
        rows: list[list[Any]],
        widths: list[float],
        font_size: float = 7.5,
    ) -> None:
        if len(headers) != len(widths) or any(len(row) != len(widths) for row in rows):
            raise ValueError("Jumlah kolom tabel tidak konsisten.")
        if abs(sum(widths) - PAGE_WIDTH) > 0.01:
            raise ValueError("Lebar kolom tabel harus sama dengan lebar halaman.")

        def draw_header() -> None:
            cells = [_clean_text(header) for header in headers]
            cls._draw_row(pdf, cells, widths, font_size, header=True)

        pdf.set_font("Helvetica", "", font_size)
        draw_header()
        for index, row in enumerate(rows):
            cells = [_clean_text(value) for value in row]
            line_counts = [
                len(cls._wrap_text(pdf, cell, width - 2 * CELL_PADDING))
                for cell, width in zip(cells, widths)
            ]
            row_height = max(line_counts, default=1) * LINE_HEIGHT + 2 * CELL_PADDING
            if pdf.get_y() + row_height > pdf.page_break_trigger:
                pdf.add_page()
                draw_header()
            cls._draw_row(
                pdf,
                cells,
                widths,
                font_size,
                header=False,
                fill=index % 2 == 1,
                row_height=row_height,
            )

    @classmethod
    def _draw_row(
        cls,
        pdf: _LaundryPDF,
        cells: list[str],
        widths: list[float],
        font_size: float,
        header: bool,
        fill: bool = False,
        row_height: float | None = None,
    ) -> None:
        pdf.set_font("Helvetica", "B" if header else "", font_size)
        y = pdf.get_y()
        x = pdf.l_margin
        if header:
            row_height = max(
                8,
                max(
                    (
                        len(cls._wrap_text(pdf, text, width - 2 * CELL_PADDING))
                        * LINE_HEIGHT
                        + 2 * CELL_PADDING
                        for text, width in zip(cells, widths)
                    ),
                    default=8,
                ),
            )
        elif row_height is None:
            row_height = LINE_HEIGHT + 2 * CELL_PADDING

        for text, width in zip(cells, widths):
            if header:
                pdf.set_fill_color(37, 99, 235)
                pdf.set_text_color(255, 255, 255)
            else:
                if fill:
                    pdf.set_fill_color(249, 250, 251)
                else:
                    pdf.set_fill_color(255, 255, 255)
                pdf.set_text_color(31, 41, 55)
            pdf.rect(x, y, width, row_height, "DF")
            wrapped = cls._wrap_text(pdf, text, width - 2 * CELL_PADDING)
            pdf.set_xy(x + CELL_PADDING, y + CELL_PADDING)
            pdf.multi_cell(
                width - 2 * CELL_PADDING,
                LINE_HEIGHT,
                "\n".join(wrapped),
                border=0,
                new_x=XPos.RIGHT,
                new_y=YPos.TOP,
            )
            x += width
        pdf.set_y(y + row_height)
        pdf.set_x(pdf.l_margin)
        pdf.set_text_color(31, 41, 55)

    @staticmethod
    def _wrap_text(pdf: _LaundryPDF, text: str, max_width: float) -> list[str]:
        if not text:
            return [""]
        lines: list[str] = []
        current = ""
        for word in text.split():
            candidate = f"{current} {word}".strip()
            if pdf.get_string_width(candidate) <= max_width:
                current = candidate
                continue
            if current:
                lines.append(current)
            if pdf.get_string_width(word) <= max_width:
                current = word
                continue
            fragment = ""
            for character in word:
                if pdf.get_string_width(fragment + character) > max_width and fragment:
                    lines.append(fragment)
                    fragment = character
                else:
                    fragment += character
            current = fragment
        if current:
            lines.append(current)
        return lines or [""]

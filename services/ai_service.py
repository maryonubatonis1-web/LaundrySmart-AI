"""Privacy-safe Gemini analysis with a deterministic local fallback."""

import os
import re
from collections.abc import Iterable
from typing import Any

import streamlit as st


SECTION_KEYS = (
    "Ringkasan Kondisi Usaha",
    "Analisis Pendapatan & Efektivitas Kas",
    "Analisis Layanan Populer",
    "Analisis Pembayaran",
    "Analisis Status Pesanan di Workshop",
    "Rekomendasi Operasional & Strategi Bisnis",
)


class AIService:
    def __init__(self, api_key: str | None = None, model: str = "gemini-2.5-flash"):
        self.api_key = self._load_api_key() if api_key is None else self._normalize_key(api_key)
        self.model = model

    @staticmethod
    def _normalize_key(key: str) -> str:
        normalized = str(key).strip()
        if normalized.casefold() in {"isi_api_key_gemini", "your_gemini_api_key"}:
            return ""
        return normalized

    @staticmethod
    def _load_api_key() -> str:
        key = os.getenv("GEMINI_API_KEY", "").strip()
        if key:
            return AIService._normalize_key(key)
        try:
            return AIService._normalize_key(
                str(st.secrets.get("GEMINI_API_KEY", ""))
            )
        except (OSError, KeyError, RuntimeError):
            return ""
        except Exception as exc:
            if "Secret" in type(exc).__name__:
                return ""
            raise

    def has_api_key(self) -> bool:
        return bool(self.api_key)

    @staticmethod
    def _safe_summary(summary: dict[str, Any]) -> dict[str, Any]:
        """Pick aggregate fields only; names, phone numbers, and addresses never pass through."""
        return {
            "jumlah_transaksi": summary.get(
                "total_transactions", summary.get("total_transaksi", 0)
            ),
            "nilai_pesanan_rupiah": summary.get(
                "total_order_value",
                summary.get("total_pendapatan", summary.get("total_revenue", 0)),
            ),
            "pembayaran_diterima_rupiah": summary.get(
                "payments_received", summary.get("total_dibayar", 0)
            ),
            "sisa_tagihan_rupiah": summary.get(
                "outstanding_balance", summary.get("total_sisa", 0)
            ),
            "rata_rata_nilai_pesanan": summary.get(
                "average_order_value", summary.get("rata_rata_transaksi", 0)
            ),
            "berat_cucian_kg": summary.get(
                "total_weight_kg", summary.get("total_berat", 0)
            ),
            "layanan": summary.get(
                "service_counts", summary.get("layanan_populer", {})
            ),
            "status_pesanan": summary.get(
                "order_status_counts", summary.get("status_pesanan", {})
            ),
            "status_pembayaran": summary.get(
                "payment_status_counts", summary.get("status_pembayaran", {})
            ),
            "nilai_pesanan_harian": summary.get("daily_order_value", []),
            "pembayaran_harian": summary.get("daily_payments_received", []),
            "pembayaran_tanpa_riwayat_rinci": summary.get(
                "unattributed_payment_amount", 0
            ),
        }

    def analyze(self, summary_metrics: dict[str, Any]) -> dict[str, Any]:
        safe_summary = self._safe_summary(summary_metrics)
        if not self.has_api_key():
            return self._fallback_result(
                safe_summary,
                "API Key Gemini tidak tersedia; analisis dibuat dari statistik lokal.",
            )
        try:
            return self._call_gemini_api(safe_summary)
        except Exception as exc:
            error_label = self._error_label(exc)
            result = self._fallback_result(
                safe_summary,
                f"Gemini gagal merespons ({error_label}); statistik lokal digunakan.",
            )
            result["error"] = f"Gemini gagal merespons ({error_label})."
            return result

    def ask_question(
        self,
        question: str,
        summary_metrics: dict[str, Any],
        private_values: Iterable[str] = (),
    ) -> dict[str, Any]:
        normalized_question = question.strip()
        if not normalized_question:
            raise ValueError("Pertanyaan tidak boleh kosong.")
        if len(normalized_question) > 1000:
            raise ValueError("Pertanyaan maksimal 1.000 karakter.")

        safe_summary = self._safe_summary(summary_metrics)
        if not self.has_api_key():
            return {
                "ok": True,
                "is_fallback": True,
                "provider": "Statistik lokal (offline)",
                "answer": self._answer_locally(normalized_question, safe_summary),
            }
        if self._contains_private_data(normalized_question, private_values):
            return {
                "ok": True,
                "is_fallback": True,
                "provider": "Dibatasi privasi (lokal)",
                "answer": (
                    "Pertanyaan ini memuat informasi pribadi pelanggan, sehingga tidak "
                    "dikirim ke Gemini. Ajukan pertanyaan dalam bentuk agregat usaha."
                ),
            }
        prompt = (
            "Jawab pertanyaan pemilik usaha laundry dalam Bahasa Indonesia. "
            "Gunakan hanya angka agregat yang diberikan, bedakan nilai pesanan "
            "dengan uang yang benar-benar diterima, dan jangan mengarang nilai. "
            "Tidak ada data identitas pelanggan.\n\n"
            f"DATA AGREGAT:\n{safe_summary}\n\n"
            f"PERTANYAAN:\n{normalized_question}"
        )
        try:
            answer = self._generate_content(prompt)
            return {
                "ok": True,
                "is_fallback": False,
                "provider": f"Google Gemini ({self.model})",
                "answer": answer,
            }
        except Exception as exc:
            error_label = self._error_label(exc)
            return {
                "ok": True,
                "is_fallback": True,
                "provider": "Statistik lokal (fallback offline)",
                "answer": self._answer_locally(normalized_question, safe_summary),
                "message": (
                    f"Gemini gagal merespons ({error_label}); "
                    "jawaban dibuat dari statistik lokal."
                ),
            }

    @staticmethod
    def _error_label(error: Exception) -> str:
        status = re.search(
            r"\b(401|403|404|408|429|500|502|503|504)\b",
            str(error),
        )
        return f"HTTP {status.group(1)}" if status else type(error).__name__

    @staticmethod
    def _contains_private_data(
        question: str,
        private_values: Iterable[str],
    ) -> bool:
        normalized = question.casefold()
        for value in private_values:
            private_value = str(value).strip()
            if len(private_value) >= 2 and re.search(
                rf"(?<!\w){re.escape(private_value.casefold())}(?!\w)",
                normalized,
            ):
                return True
        compact = re.sub(r"[\s()-]", "", question)
        return bool(re.search(r"(?:\+62|62|0)8\d{8,11}", compact))

    def _generate_content(self, prompt: str) -> str:
        from google import genai

        client = genai.Client(api_key=self.api_key)
        response = client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Respons Gemini kosong.")
        return text.strip()

    def _call_gemini_api(self, summary: dict[str, Any]) -> dict[str, Any]:
        text = self._generate_content(self._analysis_prompt(summary))
        return {
            "ok": True,
            "is_fallback": False,
            "provider": f"Google Gemini ({self.model})",
            "sections": self._parse_sections(text),
            "raw_text": text,
        }

    @staticmethod
    def _analysis_prompt(summary: dict[str, Any]) -> str:
        return f"""
Anda adalah analis operasional usaha laundry. Analisis hanya angka agregat berikut.
Nilai pesanan adalah omzet pesanan; pembayaran diterima adalah arus kas yang
tercatat pada riwayat pembayaran. Jangan mencampurkan kedua nilai tersebut.
Jangan menyimpulkan identitas pelanggan, jangan mengarang angka, dan berikan
rekomendasi praktis yang sebanding dengan ukuran data.

DATA AGREGAT:
{summary}

Tulis tepat enam bagian dengan judul berikut:
### 1. Ringkasan Kondisi Usaha
### 2. Analisis Pendapatan & Efektivitas Kas
### 3. Analisis Layanan Populer
### 4. Analisis Pembayaran
### 5. Analisis Status Pesanan di Workshop
### 6. Rekomendasi Operasional & Strategi Bisnis
Gunakan Bahasa Indonesia yang jelas dan profesional.
""".strip()

    @staticmethod
    def _parse_sections(text: str) -> dict[str, str]:
        sections = {key: "" for key in SECTION_KEYS}
        current_key = SECTION_KEYS[0]
        normalized_titles = {
            re.sub(r"\s+", " ", key.casefold()): key
            for key in SECTION_KEYS
        }
        for line in text.splitlines():
            heading = re.match(r"^\s*#{1,6}\s*(?:\d+[.)]?\s*)?(.*?)\s*#*\s*$", line)
            if heading:
                title = re.sub(r"[*_]", "", heading.group(1)).strip().casefold()
                for normalized, key in normalized_titles.items():
                    if title == normalized or title.startswith(normalized):
                        current_key = key
                        break
                continue
            sections[current_key] = (
                f"{sections[current_key]}\n{line}".strip()
            )
        for key in sections:
            if not sections[key]:
                sections[key] = "Tidak ada rincian tambahan untuk bagian ini."
        return sections

    def _fallback_result(
        self,
        summary: dict[str, Any],
        message: str,
    ) -> dict[str, Any]:
        return {
            "ok": True,
            "is_fallback": True,
            "provider": "Rule-Based Analyst (Pandas fallback)",
            "sections": self._rule_based_sections(summary),
            "message": message,
        }

    @staticmethod
    def _rule_based_sections(summary: dict[str, Any]) -> dict[str, str]:
        count = int(summary.get("jumlah_transaksi", 0) or 0)
        order_value = float(summary.get("nilai_pesanan_rupiah", 0) or 0)
        received = float(summary.get("pembayaran_diterima_rupiah", 0) or 0)
        balance = float(summary.get("sisa_tagihan_rupiah", 0) or 0)
        weight = float(summary.get("berat_cucian_kg", 0) or 0)
        services = summary.get("layanan", {})
        order_status = summary.get("status_pesanan", {})
        payment_status = summary.get("status_pembayaran", {})
        top_service = max(services, key=services.get) if services else "Belum tersedia"
        collection_rate = received / order_value * 100 if order_value else 0
        active_orders = sum(
            amount for status, amount in order_status.items()
            if status != "Sudah Diambil"
        )
        return {
            "Ringkasan Kondisi Usaha": (
                f"Terdapat {count:,} transaksi dengan total berat {weight:,.1f} kg. "
                f"Nilai pesanan tercatat {order_value:,.0f} rupiah dan "
                f"{active_orders:,} pesanan belum diambil."
            ),
            "Analisis Pendapatan & Efektivitas Kas": (
                f"Nilai pesanan sebesar {order_value:,.0f} rupiah berbeda dari "
                f"pembayaran yang tercatat sebesar {received:,.0f} rupiah. "
                f"Rasio penerimaan terhadap nilai pesanan saat ini {collection_rate:.1f}%."
            ),
            "Analisis Layanan Populer": (
                f"Layanan dengan jumlah transaksi terbanyak adalah {top_service}. "
                "Gunakan jumlah transaksi sebagai indikator minat, bukan ukuran margin."
            ),
            "Analisis Pembayaran": (
                f"Sisa tagihan saat ini {balance:,.0f} rupiah. "
                f"Distribusi status pembayaran: {payment_status or 'belum tersedia'}. "
                f"Pembayaran tanpa riwayat rinci: "
                f"{float(summary.get('pembayaran_tanpa_riwayat_rinci', 0) or 0):,.0f} rupiah."
            ),
            "Analisis Status Pesanan di Workshop": (
                f"Distribusi status laundry: {order_status or 'belum tersedia'}. "
                "Periksa status yang menumpuk dan cocokkan dengan kapasitas pengerjaan."
            ),
            "Rekomendasi Operasional & Strategi Bisnis": (
                "Tinjau tagihan yang belum lunas, pantau pesanan berstatus Siap Diambil, "
                "dan bandingkan pembayaran aktual dengan nilai pesanan sebelum "
                "mengambil keputusan biaya atau promosi."
            ),
        }

    @staticmethod
    def _answer_locally(question: str, summary: dict[str, Any]) -> str:
        query = question.casefold()
        if any(word in query for word in ("bayar", "kas", "pembayaran", "diterima")):
            return (
                f"Pembayaran diterima yang tercatat: "
                f"{float(summary.get('pembayaran_diterima_rupiah', 0) or 0):,.0f} rupiah. "
                f"Sisa tagihan saat ini: "
                f"{float(summary.get('sisa_tagihan_rupiah', 0) or 0):,.0f} rupiah. "
                "Angka pembayaran dapat lebih rendah daripada nilai pesanan."
            )
        if any(word in query for word in ("layanan", "servis", "populer")):
            services = summary.get("layanan", {})
            top = max(services, key=services.get) if services else "Belum ada data"
            return f"Layanan dengan transaksi terbanyak saat ini: {top}."
        if any(word in query for word in ("status", "antre", "cuci", "siap diambil")):
            return f"Distribusi status laundry: {summary.get('status_pesanan', {})}."
        if any(word in query for word in ("tagihan", "piutang", "sisa")):
            return (
                f"Sisa tagihan yang tercatat: "
                f"{float(summary.get('sisa_tagihan_rupiah', 0) or 0):,.0f} rupiah."
            )
        return (
            f"Ringkasan lokal: {int(summary.get('jumlah_transaksi', 0) or 0)} transaksi, "
            f"nilai pesanan {float(summary.get('nilai_pesanan_rupiah', 0) or 0):,.0f} rupiah, "
            f"pembayaran diterima "
            f"{float(summary.get('pembayaran_diterima_rupiah', 0) or 0):,.0f} rupiah, "
            f"dan sisa tagihan "
            f"{float(summary.get('sisa_tagihan_rupiah', 0) or 0):,.0f} rupiah."
        )

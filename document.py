"""Заполнение HTML-шаблона, генерация PDF и именование файлов."""

from __future__ import annotations

import base64
import html
import os
import subprocess
import sys
from pathlib import Path

from parser import ActData, date_text, number_in_words, transliterate


def unique_pdf_path(output: Path, data: ActData) -> Path:
    amount = str(data.money.rubles) + (f"-{data.money.kopecks:02d}" if data.money.kopecks else "")
    base = f"act_{transliterate(data.customer_lastname)}_{data.document_date:%Y-%m-%d}_{amount}"
    index = 1
    while True:
        suffix = "" if index == 1 else f"_{index}"
        pdf_path = output / f"{base}{suffix}.pdf"
        if not pdf_path.exists(): return pdf_path
        index += 1


def render_html(template: Path, signature: Path, data: ActData) -> str:
    if not template.exists(): raise FileNotFoundError(f"Не найден HTML-шаблон: {template}")
    if not signature.exists(): raise FileNotFoundError(f"Не найдено изображение подписи: {signature}")
    content = template.read_text(encoding="utf-8")
    signature_uri = "data:image/png;base64," + base64.b64encode(signature.read_bytes()).decode("ascii")
    amount = f"{data.money.rubles},{data.money.kopecks:02d}" if data.money.kopecks else str(data.money.rubles)
    values = {
        "{{ act_number }}": data.act_number,
        "{{ document_date }}": date_text(data.document_date),
        "{{ service_period }}": data.service_month,
        "{{ service_year }}": str(data.service_year),
        "{{ amount }}": amount,
        "{{ amount_words }}": number_in_words(data.money.rubles),
        "{{ kopecks }}": f"{data.money.kopecks:02d}",
        "{{ signature_data_uri }}": signature_uri,
    }
    for token, value in values.items(): content = content.replace(token, html.escape(value, quote=True))
    leftovers = [token for token in values if token in content]
    if leftovers: raise RuntimeError("Не заполнены поля HTML: " + ", ".join(leftovers))
    return content


def create_pdf(html_content: str, pdf_path: Path, base_url: Path) -> None:
    if sys.platform == "darwin":
        os.environ.setdefault("DYLD_FALLBACK_LIBRARY_PATH", "/usr/local/lib:/opt/homebrew/lib")
    cache_dir = base_url / ".cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("XDG_CACHE_HOME", str(cache_dir))
    try: from weasyprint import HTML
    except ImportError as exc: raise RuntimeError("WeasyPrint не установлен. Выполните: pip install -r requirements.txt") from exc
    try: HTML(string=html_content, base_url=str(base_url)).write_pdf(str(pdf_path))
    except Exception as exc: raise RuntimeError(f"Не удалось создать PDF: {exc}") from exc
    if not pdf_path.exists() or not pdf_path.stat().st_size: raise RuntimeError("WeasyPrint не создал PDF-файл.")


def open_pdf(path: Path) -> str | None:
    try:
        if sys.platform == "darwin": subprocess.Popen(["open", str(path)])
        elif os.name == "nt": os.startfile(path)  # type: ignore[attr-defined]
        else: subprocess.Popen(["xdg-open", str(path)])
    except Exception as exc: return f"PDF создан, но его не удалось открыть автоматически: {exc}"
    return None

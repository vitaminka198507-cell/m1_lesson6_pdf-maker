#!/usr/bin/env python3
"""Терминальная точка входа генератора актов."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from pathlib import Path

from document import create_pdf, open_pdf, render_html, unique_pdf_path
from parser import ActData, Money, month_info, parse_money, parse_request


ROOT = Path(__file__).resolve().parent


def collect_data(text: str) -> ActData:
    parsed = parse_request(text)
    number = parsed["act_number"] or input("Номер акта: ").strip()
    while not number: number = input("Номер акта не может быть пустым. Введите номер: ").strip()
    surname = "Иванов"
    month, year = parsed["service_month"], parsed["service_year"]
    while not month:
        answer = input("Месяц и год услуг (например, июль 2026): ").strip()
        parts = answer.split(); info = month_info(parts[0]) if parts else None
        if info: month, year = info[1], int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else dt.date.today().year
        else: print("Не удалось распознать месяц.")
    money = parsed["money"]
    while money is None:
        money = parse_money("сумма " + input("Сумма в рублях: ").strip() + " рублей")
        if money is None: print("Не удалось распознать сумму. Например: 10000,50 или десять тысяч.")
    return ActData(number, surname, parsed["document_date"], month, year, money)


def main(argv=None) -> int:
    cli = argparse.ArgumentParser(description="Создание акта оказанных услуг в HTML и PDF")
    cli.add_argument("request", nargs="*", help="запрос на русском языке")
    cli.add_argument("--no-open", action="store_true", help="не открывать готовый PDF")
    args = cli.parse_args(argv)
    request = " ".join(args.request).strip() or input("Опишите нужный акт: ").strip()
    try:
        data = collect_data(request)
        output = ROOT / "output"; output.mkdir(parents=True, exist_ok=True)
        pdf_path = unique_pdf_path(output, data)
        html_content = render_html(ROOT / "templates/act_template.html", ROOT / "signature.png", data)
        create_pdf(html_content, pdf_path, ROOT)
        print(f"PDF:  {pdf_path}")
        if not args.no_open and (warning := open_pdf(pdf_path)): print("Предупреждение: " + warning)
        return 0
    except (ValueError, FileNotFoundError, OSError, RuntimeError) as exc:
        print(f"Ошибка: {exc}", file=sys.stderr); return 1


if __name__ == "__main__": raise SystemExit(main())

"""Локальный разбор русскоязычного запроса без API и LLM."""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


MONTHS = {
    "январ": (1, "январь", "января"), "феврал": (2, "февраль", "февраля"),
    "март": (3, "март", "марта"), "апрел": (4, "апрель", "апреля"),
    "ма": (5, "май", "мая"), "июн": (6, "июнь", "июня"),
    "июл": (7, "июль", "июля"), "август": (8, "август", "августа"),
    "сентябр": (9, "сентябрь", "сентября"), "октябр": (10, "октябрь", "октября"),
    "ноябр": (11, "ноябрь", "ноября"), "декабр": (12, "декабрь", "декабря"),
}

SMALL = {"ноль": 0, "один": 1, "одна": 1, "два": 2, "две": 2, "три": 3,
         "четыре": 4, "пять": 5, "шесть": 6, "семь": 7, "восемь": 8, "девять": 9,
         "десять": 10, "одиннадцать": 11, "двенадцать": 12, "тринадцать": 13,
         "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16,
         "семнадцать": 17, "восемнадцать": 18, "девятнадцать": 19,
         "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50,
         "шестьдесят": 60, "семьдесят": 70, "восемьдесят": 80, "девяносто": 90,
         "сто": 100, "двести": 200, "триста": 300, "четыреста": 400,
         "пятьсот": 500, "шестьсот": 600, "семьсот": 700, "восемьсот": 800, "девятьсот": 900}


@dataclass(frozen=True)
class Money:
    rubles: int
    kopecks: int = 0


@dataclass(frozen=True)
class ActData:
    act_number: str
    customer_lastname: str
    document_date: dt.date
    service_month: str
    service_year: int
    money: Money


def month_info(word: str):
    word = word.lower().replace("ё", "е")
    return next((value for stem, value in MONTHS.items() if word.startswith(stem)), None)


def words_to_number(text: str) -> int | None:
    tokens = re.findall(r"[а-яё]+", text.lower())
    if not tokens or not any(token in SMALL or token.startswith(("тысяч", "миллион")) for token in tokens):
        return None
    total = current = 0
    for token in tokens:
        if token in SMALL:
            current += SMALL[token]
        elif token.startswith("тысяч"):
            total += max(current, 1) * 1_000; current = 0
        elif token.startswith("миллион"):
            total += max(current, 1) * 1_000_000; current = 0
    return total + current


def parse_money(text: str) -> Money | None:
    numeric = re.search(r"(?:на\s+сумму|сумма)\s+([\d\s]+(?:[.,]\d{1,2})?)\s*(тыс(?:\.|яч[аиу]?)?|тысяч|млн(?:\.|ов|а)?)?", text, re.I)
    if not numeric:
        numeric = re.search(r"([\d\s]+(?:[.,]\d{1,2})?)\s*(тыс(?:\.|яч[аиу]?)?|тысяч|млн(?:\.|ов|а)?)?\s*(?:руб|₽)", text, re.I)
    if numeric:
        raw = re.sub(r"\s+", "", numeric.group(1)).replace(",", ".")
        try: value = Decimal(raw)
        except InvalidOperation: value = Decimal(-1)
        suffix = (numeric.group(2) or "").lower()
        if suffix.startswith("тыс"): value *= 1_000
        elif suffix.startswith("млн"): value *= 1_000_000
        if value > 0:
            rubles = int(value)
            kopecks = int((value - rubles) * 100)
            return Money(rubles, kopecks)
    phrase = re.search(r"(?:на\s+сумму\s+)?((?:[а-яё]+\s+){0,10}[а-яё]+)\s+руб", text, re.I)
    if phrase:
        value = words_to_number(phrase.group(1))
        if value: return Money(value)
    return None


def parse_date(text: str, today: dt.date) -> dt.date:
    if re.search(r"сегодня|сегодняшн", text, re.I): return today
    match = re.search(r"(?:от|дат[аой]?)\s+(\d{1,2})[./-](\d{1,2})[./-](20\d{2})", text, re.I)
    if match: return dt.date(int(match.group(3)), int(match.group(2)), int(match.group(1)))
    match = re.search(r"(?:от|дат[аой]?)\s+(\d{1,2})\s+([а-яё]+)\s+(20\d{2})", text, re.I)
    if match and (month := month_info(match.group(2))):
        return dt.date(int(match.group(3)), month[0], int(match.group(1)))
    return today


def parse_request(text: str, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    number_match = re.search(r"(?:акт|номер\s+акта)\s*(?:№|N|номер)?\s*([\w./-]+)", text, re.I)
    number = number_match.group(1) if number_match else None
    if number and number.lower() in {"для", "за", "от", "на"}: number = None
    surname_match = re.search(r"(?:для\s+|заказчик\s+)([А-ЯЁ][а-яё-]+)", text, re.I)
    period_match = re.search(r"\bза\s+([а-яё]+)(?:\s+(20\d{2}))?", text, re.I)
    period = month_info(period_match.group(1)) if period_match else None
    return {
        "act_number": number,
        "customer_lastname": surname_match.group(1) if surname_match else None,
        "document_date": parse_date(text, today),
        "service_month": period[1] if period else None,
        "service_year": int(period_match.group(2)) if period and period_match.group(2) else today.year,
        "money": parse_money(text),
    }


ONES = ["", "один", "два", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять"]
ONES_F = ["", "одна", "две", "три", "четыре", "пять", "шесть", "семь", "восемь", "девять"]
TEENS = ["десять", "одиннадцать", "двенадцать", "тринадцать", "четырнадцать", "пятнадцать", "шестнадцать", "семнадцать", "восемнадцать", "девятнадцать"]
TENS = ["", "", "двадцать", "тридцать", "сорок", "пятьдесят", "шестьдесят", "семьдесят", "восемьдесят", "девяносто"]
HUNDREDS = ["", "сто", "двести", "триста", "четыреста", "пятьсот", "шестьсот", "семьсот", "восемьсот", "девятьсот"]


def _triplet(n: int, feminine=False):
    result = [HUNDREDS[n // 100]]; rest = n % 100
    if 10 <= rest <= 19: result.append(TEENS[rest - 10])
    else: result += [TENS[rest // 10], (ONES_F if feminine else ONES)[rest % 10]]
    return [x for x in result if x]


def _form(n: int, forms):
    if 11 <= n % 100 <= 19: return forms[2]
    return forms[0] if n % 10 == 1 else forms[1] if 2 <= n % 10 <= 4 else forms[2]


def number_in_words(n: int) -> str:
    if not 0 <= n <= 999_999_999: raise ValueError("Поддерживаются суммы до 999 999 999 рублей.")
    if n == 0: return "ноль"
    result = []
    millions, thousands, units = n // 1_000_000, n // 1_000 % 1_000, n % 1_000
    if millions: result += _triplet(millions) + [_form(millions, ("миллион", "миллиона", "миллионов"))]
    if thousands: result += _triplet(thousands, True) + [_form(thousands, ("тысяча", "тысячи", "тысяч"))]
    if units: result += _triplet(units)
    return " ".join(result)


def date_text(value: dt.date) -> str:
    month = next(v for v in MONTHS.values() if v[0] == value.month)
    return f"{value.day} {month[2]} {value.year} г."


def transliterate(value: str) -> str:
    table = {"а":"a","б":"b","в":"v","г":"g","д":"d","е":"e","ё":"e","ж":"zh","з":"z","и":"i","й":"i","к":"k","л":"l","м":"m","н":"n","о":"o","п":"p","р":"r","с":"s","т":"t","у":"u","ф":"f","х":"kh","ц":"ts","ч":"ch","ш":"sh","щ":"shch","ъ":"","ы":"y","ь":"","э":"e","ю":"yu","я":"ya"}
    return re.sub(r"[^a-z]", "", "".join(table.get(ch, ch) for ch in value.lower())) or "customer"

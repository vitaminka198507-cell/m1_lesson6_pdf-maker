import datetime as dt
import unittest
from parser import number_in_words, parse_request, transliterate

class ParserTests(unittest.TestCase):
    def test_full_request_words(self):
        today = dt.date(2026, 8, 3)
        data = parse_request("Нужен акт № 10 для Иванова за июль 2026 года от сегодняшнего числа на сумму десять тысяч рублей", today)
        self.assertEqual(data["act_number"], "10"); self.assertEqual(data["customer_lastname"], "Иванова")
        self.assertEqual(data["service_month"], "июль"); self.assertEqual(data["money"].rubles, 10000)
        self.assertEqual(data["document_date"], today)
    def test_numeric_kopecks(self):
        self.assertEqual(parse_request("сумма 10000,50 рублей")["money"].kopecks, 50)
    def test_words_and_transliteration(self):
        self.assertEqual(number_in_words(28800), "двадцать восемь тысяч восемьсот")
        self.assertEqual(transliterate("Соловьёв"), "solovev")

if __name__ == "__main__": unittest.main()

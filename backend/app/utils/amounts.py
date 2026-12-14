"""Calculate in decimal; keep existing numeric MongoDB and JSON fields."""
from decimal import Decimal, ROUND_HALF_UP


def decimal_value(value):
    return Decimal(str(value or 0))


def money(value):
    return float(decimal_value(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _number_words(value: int) -> str:
    ones = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
    tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

    def under_thousand(number: int) -> str:
        parts = []
        if number >= 100:
            parts.append(f"{ones[number // 100]} hundred")
            number %= 100
        if number >= 20:
            parts.append(tens[number // 10])
            number %= 10
        if number:
            parts.append(ones[number])
        return " ".join(parts)

    number = max(0, int(round(value)))
    if number == 0:
        return "zero"
    parts = []
    for divisor, label in [(10000000, "crore"), (100000, "lakh"), (1000, "thousand")]:
        if number >= divisor:
            parts.append(f"{under_thousand(number // divisor)} {label}")
            number %= divisor
    if number:
        parts.append(under_thousand(number))
    return " ".join(parts)


def calc_profit(invoice: float, collected: float, expense: float, material: float):
    # Collected amount is the paid portion of the invoice, not extra income.
    total_income = decimal_value(invoice)
    profit = total_income - decimal_value(expense) - decimal_value(material)
    pct = (profit / total_income * 100) if total_income > 0 else 0.0
    return money(profit), money(pct)

"""
skills/currency.py

Interprets currency conversion requests ("convert 100 usd to eur",
"100 dollars to euros", "exchange rate 50 gbp to jpy") and delegates
the rate lookup and math to CurrencyService. No HTTP or API logic
lives here, per the FRIDAY layering principle.
"""

from __future__ import annotations

import re
from typing import Optional

from friday.skills.base import BaseSkill
from friday.services.currency_service import CurrencyService


_CONVERT_PATTERN = re.compile(
    r"^(?:convert\s+)?(?:exchange(?:\s+rate)?\s+)?"
    r"(\d+(?:\.\d+)?)\s+([a-zA-Z\s]+?)\s+(?:to|into|in)\s+([a-zA-Z\s]+?)[\.\?!]?$",
    re.IGNORECASE,
)


CURRENCY_CODES = {
    "usd": "USD", "dollar": "USD", "dollars": "USD",
    "eur": "EUR", "euro": "EUR", "euros": "EUR",
    "inr": "INR", "rupee": "INR", "rupees": "INR",
    "gbp": "GBP", "pound": "GBP", "pounds": "GBP", "sterling": "GBP",
    "jpy": "JPY", "yen": "JPY",
    "cny": "CNY", "yuan": "CNY", "rmb": "CNY",
    "aud": "AUD", "cad": "CAD",
    "chf": "CHF", "franc": "CHF", "francs": "CHF",
    "sgd": "SGD",
    "aed": "AED",
    "sar": "SAR",
    "krw": "KRW", "won": "KRW",
    "rub": "RUB", "ruble": "RUB", "rubles": "RUB",
    "brl": "BRL", "real": "BRL",
    "mxn": "MXN", "peso": "MXN", "pesos": "MXN",
    "zar": "ZAR", "rand": "ZAR",
    "nzd": "NZD",
    "hkd": "HKD",
    "sek": "SEK",
    "nok": "NOK",
    "dkk": "DKK",
    "thb": "THB", "baht": "THB",
    "myr": "MYR", "ringgit": "MYR",
    "idr": "IDR", "rupiah": "IDR",
    "php": "PHP",
    "try": "TRY", "lira": "TRY",
    "pln": "PLN", "zloty": "PLN",
}


def _resolve_currency(name: str) -> Optional[str]:

    name = name.strip().lower()

    if name in CURRENCY_CODES:
        return CURRENCY_CODES[name]

    stripped = name.replace(" ", "")

    if len(stripped) == 3 and stripped.isalpha():
        return stripped.upper()

    return None


class CurrencySkill(BaseSkill):

    def __init__(self, currency_service: Optional[CurrencyService] = None):

        self.currency_service = currency_service or CurrencyService()

    @property
    def name(self):
        return "currency"

    def execute(self, prompt: str) -> str:

        match = _CONVERT_PATTERN.match(prompt.strip())

        if not match:
            return "I didn't catch that — try 'convert 100 usd to eur'."

        amount = float(match.group(1))

        from_code = _resolve_currency(match.group(2))
        to_code = _resolve_currency(match.group(3))

        if from_code is None:
            return (
                f"I don't recognize "
                f"'{match.group(2).strip()}' as a currency yet."
            )

        if to_code is None:
            return (
                f"I don't recognize "
                f"'{match.group(3).strip()}' as a currency yet."
            )

        success, result = self.currency_service.convert(
            amount,
            from_code,
            to_code,
        )

        if not success:
            return result

        return f"{amount:g} {from_code} = {result} {to_code}"
    
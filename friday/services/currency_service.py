"""
services/currency_service.py

Thin wrapper around the free Frankfurter exchange-rate API
(https://frankfurter.dev). No API key, no signup, no rate limit -
tracks daily ECB reference rates for 30+ currencies. Same "free, open,
no-config API" pattern as the Weather skill's Open-Meteo integration.

Contains no conversation or intent-parsing logic - that belongs to
skills/currency.py.
"""

from __future__ import annotations

import requests


class CurrencyService:
    BASE_URL = "https://api.frankfurter.dev/v1/latest"

    def convert(self, amount: float, from_code: str, to_code: str) -> tuple[bool, str]:
        """
        Convert `amount` from from_code to to_code (ISO 4217 codes, e.g.
        "USD", "EUR"). Returns (success, converted_amount_or_error_message).
        On success the amount is returned as a plain string (e.g. "92.10"),
        formatted for display but not phrased into a sentence - that's the
        skill's job.
        """
        from_code, to_code = from_code.upper(), to_code.upper()

        if from_code == to_code:
            return True, f"{amount:g}"

        try:
            response = requests.get(
                self.BASE_URL, params={"from": from_code, "to": to_code}, timeout=10
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as exc:
            return False, f"Currency service unreachable: {exc}"
        except ValueError:
            return False, "Currency service returned an unreadable response."

        rate = data.get("rates", {}).get(to_code)
        if rate is None:
            return False, f"No exchange rate available for {from_code} to {to_code}."

        converted = amount * rate
        return True, f"{converted:.2f}"
    
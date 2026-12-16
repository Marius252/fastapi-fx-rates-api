"""Thin client for the free Frankfurter exchange-rate API (https://frankfurter.dev)."""
import os

import httpx

BASE_URL = os.getenv("FX_API_URL", "https://api.frankfurter.dev/v1")


class RateProviderError(Exception):
    """Raised when the external rate provider fails or returns bad data."""


def fetch_latest(base: str, targets: list[str]) -> dict:
    """Return {'date': 'YYYY-MM-DD', 'rates': {'USD': 1.08, ...}} for one base currency."""
    params = {"base": base, "symbols": ",".join(targets)}
    try:
        response = httpx.get(f"{BASE_URL}/latest", params=params, timeout=10.0)
        response.raise_for_status()
        data = response.json()
    except (httpx.HTTPError, ValueError) as exc:
        raise RateProviderError(f"Could not fetch rates: {exc}") from exc

    if "rates" not in data or "date" not in data:
        raise RateProviderError("Unexpected response from the rate provider")
    return data

import math


def default_price_curve_eur_per_kwh(horizon_hours: int = 24) -> list[float]:
    """A realistic day-ahead-style price curve: cheap overnight and midday
    (high solar / low demand), expensive in the morning and evening peaks.
    """
    prices = []
    for h in range(horizon_hours):
        hour = h % 24
        base = 0.22
        morning_peak = 0.12 * math.exp(-((hour - 8) ** 2) / 4.0)
        evening_peak = 0.20 * math.exp(-((hour - 19) ** 2) / 3.0)
        midday_dip = -0.10 * math.exp(-((hour - 13) ** 2) / 8.0)
        night_dip = -0.07 * math.exp(-((hour - 3) ** 2) / 10.0)
        price = max(0.05, base + morning_peak + evening_peak + midday_dip + night_dip)
        prices.append(round(price, 4))
    return prices


def solar_forecast_kw(peak_power_kw: float, horizon_hours: int = 24, start_hour: int = 0) -> list[float]:
    """Deterministic solar forecast (no weather noise) using the same bell
    curve shape the simulator's actual generation follows.
    """
    forecast = []
    for h in range(horizon_hours):
        hour = (start_hour + h) % 24
        daylight = max(0.0, math.sin(math.pi * (hour - 6.0) / 14.0))
        forecast.append(round(peak_power_kw * daylight * 0.85, 3))
    return forecast


def load_forecast_kw(base_load_kw: float, horizon_hours: int = 24, start_hour: int = 0) -> list[float]:
    """Deterministic household load forecast with morning/evening bumps."""
    forecast = []
    for h in range(horizon_hours):
        hour = (start_hour + h) % 24
        morning = math.exp(-((hour - 7.5) ** 2) / 2.0)
        evening = math.exp(-((hour - 19.5) ** 2) / 3.0)
        forecast.append(round(base_load_kw * (1.0 + 0.8 * morning + 1.3 * evening), 3))
    return forecast

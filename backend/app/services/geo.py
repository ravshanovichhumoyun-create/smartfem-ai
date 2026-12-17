"""Dala koordinatasi: tuman markazi atrofida doimiy (har safar bir xil) tasodifiy nuqta."""
import random

SPREAD_DEG = 0.05  # ~5 km


def field_point(field_id: int, lat: float, lon: float) -> tuple[float, float]:
    """Dala id sidan hisoblanadi: qayta chaqirilsa nuqta o'zgarmaydi."""
    rng = random.Random(field_id)
    return round(lat + rng.uniform(-SPREAD_DEG, SPREAD_DEG), 5), round(lon + rng.uniform(-SPREAD_DEG, SPREAD_DEG), 5)

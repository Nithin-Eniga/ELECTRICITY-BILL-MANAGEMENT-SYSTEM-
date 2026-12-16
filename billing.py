"""Billing calculation."""
from .config import (FIXED_CHARGE, SLABS, SURCHARGE_RATE, SURCHARGE_THRESHOLD)


def calculate_charges(units):
    """Return breakdown dict for the given units using SLABS and extra charges."""
    remaining, energy = units, 0.0
    for size, rate in SLABS:
        take = remaining if size is None else min(remaining, size)
        energy += take * rate
        remaining -= take
        if remaining <= 0:
            break
    surcharge = energy * SURCHARGE_RATE if units > SURCHARGE_THRESHOLD else 0.0
    total = energy + FIXED_CHARGE + surcharge
    return {"energy": round(energy, 2), "fixed": FIXED_CHARGE,
            "surcharge": round(surcharge, 2), "total": round(total, 2)}

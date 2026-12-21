"""Classify completed flight records for historical deadline analysis."""

from math import isfinite


def met_deadline(
    buffer_minutes: float,
    arrival_delay: float | None,
    *,
    cancelled: bool = False,
    diverted: bool = False,
    reached_destination: bool | None = None,
    diverted_arrival_delay: float | None = None,
) -> bool | None:
    """Return True for a hit, False for a miss and None for an unknown outcome."""
    if not isfinite(buffer_minutes):
        raise ValueError("The arrival buffer must be finite")
    if cancelled:
        return False
    if diverted:
        if reached_destination is not True:
            return False if reached_destination is False else None
        # BTS records the final delay for a diversion in DivArrDelay.
        arrival_delay = diverted_arrival_delay

    if arrival_delay is None or not isfinite(arrival_delay):
        return None
    return arrival_delay <= buffer_minutes

"""Original candidate product metric engine; no network or sales inference."""
from decimal import Decimal, InvalidOperation


def assess(records):
    """Summarize distinct sourced observations without conflating metrics."""
    allowed = {"sales", "reviews", "rank", "usage", "price"}
    groups = {}
    seen = set()
    for row in records:
        metric = row["metric"]
        source = row["source"].strip()
        date = row["observed_on"]
        if metric not in allowed or not source or not date:
            raise ValueError("invalid evidence")
        key = (source, date, metric, row.get("subject", ""))
        if key in seen:
            raise ValueError("duplicate observation")
        seen.add(key)
        value = row.get("value")
        if value is not None:
            try:
                value = Decimal(str(value))
            except InvalidOperation as exc:
                raise ValueError("invalid metric") from exc
            if not value.is_finite() or value < 0:
                raise ValueError("invalid metric")
        group = groups.setdefault(metric, {"known": 0, "unknown": 0})
        group["unknown" if value is None else "known"] += 1
    return {"metrics": groups, "demand_verified": False, "sales_forecast": None}

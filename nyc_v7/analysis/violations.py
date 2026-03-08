"""
analysis/violations.py
----------------------
Flags truck route violations using the link_name field.

A road is truck-restricted if its name contains parkway/expressway keywords.
A violation = truck-restricted road with very low speed (congested),
suggesting heavy vehicle use slowing things down.
"""

import pandas as pd

TRUCK_RESTRICTED_KEYWORDS = [
    "PARKWAY", "PKWY", "PKW",
    "EXPRESSWAY", "EXPWY",
    "TURNPIKE",
    "THRUWAY",
]


def flag_violations(agg: pd.DataFrame) -> pd.DataFrame:
    """
    Add no_truck and violation boolean columns.

    Args:
        agg: segment DataFrame with speed + centrality

    Returns:
        Same DataFrame with: no_truck, violation columns added
    """
    print("  [4/5] Flagging truck route violations ...")

    agg["no_truck"]  = agg["link_name"].apply(_is_truck_restricted)

    # Violation: truck-restricted road AND speed below 25th percentile
    speed_25         = agg["avg_speed"].quantile(0.25)
    agg["violation"] = agg["no_truck"] & (agg["avg_speed"] < speed_25)

    print(f"      ⚠️  {agg['violation'].sum()} violations "
          f"(truck-restricted roads below {speed_25:.1f} mph)")

    return agg


def _is_truck_restricted(link_name: str) -> bool:
    name = str(link_name).upper()
    return any(kw in name for kw in TRUCK_RESTRICTED_KEYWORDS)

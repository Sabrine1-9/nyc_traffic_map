"""
analysis/density.py
-------------------
Computes traffic density per road segment.

Formula:
    density = num_readings / travel_time_minutes

    → A road with many readings and short travel time = HIGH density
      (lots of cars packed into a small space)
    → Normalized 0.0–1.0 across all segments

Also computes density_class:
    high   → top 33%
    medium → middle 33%
    low    → bottom 33%
"""

import pandas as pd


def compute_density(agg: pd.DataFrame) -> pd.DataFrame:
    """
    Add traffic density score to each segment.

    Args:
        agg: aggregated segment DataFrame (needs num_readings, travel_time)

    Returns:
        Same DataFrame with: density, density_class columns added
    """
    print("  Computing traffic density ...")

    # Avoid division by zero
    travel_safe = agg["travel_time"].replace(0, float("nan"))

    # Raw density = readings per second of travel time
    raw_density = agg["num_readings"] / travel_safe

    # Normalize 0–1
    d_min = raw_density.min()
    d_max = raw_density.max()
    agg["density"] = (raw_density - d_min) / (d_max - d_min)
    agg["density"] = agg["density"].fillna(0)

    # Classify into thirds
    low_thresh  = agg["density"].quantile(0.33)
    high_thresh = agg["density"].quantile(0.66)

    def _classify(d):
        if d >= high_thresh: return "high"
        elif d >= low_thresh: return "medium"
        return "low"

    agg["density_class"] = agg["density"].apply(_classify)

    high   = (agg["density_class"] == "high").sum()
    medium = (agg["density_class"] == "medium").sum()
    low    = (agg["density_class"] == "low").sum()
    print(f"      🔴 High density  : {high}")
    print(f"      🟡 Medium density: {medium}")
    print(f"      🟢 Low density   : {low}")

    return agg

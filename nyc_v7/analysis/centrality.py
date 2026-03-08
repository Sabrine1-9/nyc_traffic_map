"""
analysis/centrality.py
----------------------
Computes centrality and assigns speed color codes.

Since this dataset has REAL speed values (mph), we use them directly
instead of estimating from volume.

Centrality:
    centrality = 1 - (avg_speed / max_speed)
    → Slow roads (low speed) score HIGH centrality = more congested = more important

Color coding (standard traffic convention):
    red    → speed < 15 mph  (heavily congested)
    orange → 15-35 mph       (moderate)
    green  → > 35 mph        (free flow)
"""

import pandas as pd


def compute_centrality(agg: pd.DataFrame) -> pd.DataFrame:
    """
    Add centrality and color columns using real speed data.

    Args:
        agg: aggregated segment DataFrame

    Returns:
        Same DataFrame with: centrality, color columns added
    """
    print("  [3/5] Computing centrality from real speed data ...")

    max_speed      = agg["avg_speed"].max()
    agg["centrality"] = 1 - (agg["avg_speed"] / max_speed)
    agg["color"]      = agg["avg_speed"].apply(_speed_to_color)

    red    = (agg["color"] == "red").sum()
    orange = (agg["color"] == "orange").sum()
    green  = (agg["color"] == "green").sum()
    print(f"      🔴 Congested (<15 mph) : {red:,}")
    print(f"      🟠 Moderate (15-35 mph): {orange:,}")
    print(f"      🟢 Free flow (>35 mph) : {green:,}")

    return agg


def _speed_to_color(speed: float) -> str:
    if speed < 15:
        return "red"
    elif speed < 35:
        return "orange"
    return "green"

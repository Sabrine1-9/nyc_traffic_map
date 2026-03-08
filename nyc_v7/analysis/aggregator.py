"""
analysis/aggregator.py
----------------------
Aggregates the DOT speed data by link_id (road segment).

Each link_id may appear multiple times (different timestamps).
We average the speed and keep the geometry + metadata.
"""

import pandas as pd


def aggregate_segments(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate rows into one entry per road segment.

    Args:
        df: cleaned DataFrame from loader.py

    Returns:
        DataFrame with one row per unique link_id
    """
    print("  [2/5] Aggregating by road segment ...")

    agg = (
        df.groupby(["link_id", "link_name", "borough", "link_points"])
          .agg(
              avg_speed   =("speed",       "mean"),
              min_speed   =("speed",       "min"),
              max_speed   =("speed",       "max"),
              travel_time =("travel_time", "mean"),
              num_readings=("speed",       "count"),
          )
          .reset_index()
    )

    print(f"      {len(agg):,} unique segments across {df['borough'].nunique()} boroughs")
    return agg

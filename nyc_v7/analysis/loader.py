"""
analysis/loader.py
------------------
Loads and cleans the DOT Traffic Speeds NBE dataset.

Expected columns: id, speed, travel_time, status, data_as_of,
                  link_id, link_points, borough, link_name
"""

import pandas as pd


def load_traffic_data(filepath: str) -> pd.DataFrame:
    """
    Load the DOT Traffic Speeds CSV and return a clean DataFrame.

    Args:
        filepath: path to nyc_traffic_data.csv

    Returns:
        Cleaned DataFrame ready for aggregation
    """
    print(f"  [1/5] Loading data from '{filepath}' ...")

    df = pd.read_csv(filepath)
    df.columns = [c.strip() for c in df.columns]

    # status == -101 means the sensor had no reading — drop those rows
    df = df[df["status"] != -101].copy()

    # Ensure speed is numeric
    df["speed"] = pd.to_numeric(df["speed"], errors="coerce")
    df = df.dropna(subset=["speed", "link_points"])

    print(f"      Loaded {len(df):,} valid rows · "
          f"{df['link_id'].nunique():,} unique segments · "
          f"{df['borough'].nunique()} boroughs")

    return df

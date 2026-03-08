"""
mapping/geocoder.py
-------------------
Parses the real GPS coordinates directly from the link_points column.

No API calls needed — the DOT dataset already contains the full
polyline for every road segment in the format:
    "lat1,lng1 lat2,lng2 lat3,lng3 ..."

We extract:
    lat/lng   → midpoint of the polyline (for bubble markers)
    lat1/lng1 → first point  (segment start)
    lat2/lng2 → last point   (segment end)
"""

import pandas as pd


def geocode_segments(agg: pd.DataFrame) -> pd.DataFrame:
    """
    Parse link_points into usable lat/lng coordinate columns.

    Args:
        agg: aggregated segment DataFrame (must have 'link_points' column)

    Returns:
        Same DataFrame with: lat, lng, lat1, lng1, lat2, lng2 columns added
    """
    print("  [4/5] Parsing GPS coordinates from link_points ...")

    coords = agg["link_points"].apply(_parse_link_points)
    agg    = pd.concat([agg, coords], axis=1)

    failed = agg["lat"].isna().sum()
    print(f"      ✅ Parsed {len(agg) - failed:,} segments with real coordinates")
    if failed:
        print(f"      ⚠️  {failed} segments could not be parsed (dropped)")

    agg = agg.dropna(subset=["lat", "lng"])
    return agg


def _parse_link_points(link_points: str) -> pd.Series:
    """
    Parse a link_points string like:
        '40.748,-73.985 40.749,-73.984 40.750,-73.983'
    into lat, lng (midpoint), lat1, lng1 (start), lat2, lng2 (end).

    Bad/corrupted coordinates (outside NYC bounding box) are discarded.
    NYC bounding box: lat 40.4–41.0, lng -74.3 – -73.6
    """
    NYC_LAT_MIN, NYC_LAT_MAX =  40.4,  41.0
    NYC_LNG_MIN, NYC_LNG_MAX = -74.3, -73.6

    try:
        pairs  = [p.strip().split(",") for p in link_points.strip().split(" ") if p.strip()]
        all_pts = [(float(p[0]), float(p[1])) for p in pairs if len(p) == 2]

        # Keep only valid NYC coordinates
        points = [
            (lat, lng) for lat, lng in all_pts
            if NYC_LAT_MIN <= lat <= NYC_LAT_MAX
            and NYC_LNG_MIN <= lng <= NYC_LNG_MAX
        ]

        if len(points) < 2:
            raise ValueError("not enough valid points after filtering")

        lats = [p[0] for p in points]
        lngs = [p[1] for p in points]

        return pd.Series({
            "lat":  sum(lats) / len(lats),   # midpoint
            "lng":  sum(lngs) / len(lngs),
            "lat1": lats[0],                  # start
            "lng1": lngs[0],
            "lat2": lats[-1],                 # end
            "lng2": lngs[-1],
        })
    except Exception:
        return pd.Series({"lat": None, "lng": None,
                          "lat1": None, "lng1": None,
                          "lat2": None, "lng2": None})

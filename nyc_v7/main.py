"""
NYC Traffic Map — Main Entry Point
====================================
Run this to generate the interactive map.

    python main.py

Output:  output/nyc_traffic_map.html
"""

from analysis.loader      import load_traffic_data
from analysis.aggregator  import aggregate_segments
from analysis.centrality  import compute_centrality
from analysis.violations  import flag_violations
from analysis.density     import compute_density
from analysis.spectral    import compute_spectral_centrality
from mapping.geocoder     import geocode_segments
from mapping.map_builder  import build_map


def main():
    print("\n🗺  NYC Traffic Map Generator")
    print("=" * 40)

    df  = load_traffic_data("data/nyc_traffic_data.csv")  # Step 1
    agg = aggregate_segments(df)                           # Step 2
    agg = compute_centrality(agg)                          # Step 3
    agg = flag_violations(agg)                             # Step 4
    agg = geocode_segments(agg)                            # Step 5
    agg = compute_density(agg)                             # Step 6 — NEW
    agg = compute_spectral_centrality(agg)                 # Step 7 — NEW

    build_map(agg, output_path="output/nyc_traffic_map.html")

    print("\n✅  Done! Open  output/nyc_traffic_map.html  in your browser.")
    print("=" * 40 + "\n")


if __name__ == "__main__":
    main()

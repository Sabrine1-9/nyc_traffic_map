"""
mapping/map_builder.py
----------------------
Builds the Folium interactive map.

Layers:
    1. Speed Lines     — road polylines colored by actual speed
    2. Unified Circles — ONE circle per segment encoding all 3 metrics:
                           SIZE   = Traffic Density
                           FILL   = Centrality (congestion level)
                           BORDER = Spectral Centrality (graph importance)
    3. Truck Violations — warning markers
    4. Heatmap
"""

import os
import folium
from folium.plugins import HeatMap
import pandas as pd

MAP_CENTER      = [40.730, -73.935]
MAP_ZOOM        = 11
MAP_TILE        = "CartoDB dark_matter"
MAX_SPEED_LINES = 1000


def build_map(agg: pd.DataFrame, output_path: str = "output/nyc_traffic_map.html") -> None:
    print("  Building interactive map ...")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    m = folium.Map(location=MAP_CENTER, zoom_start=MAP_ZOOM, tiles=MAP_TILE)

    _add_speed_lines(m, agg)
    _add_unified_circles(m, agg)
    _add_violation_markers(m, agg)
    _add_heatmap(m, agg)
    _add_legend(m)

    folium.LayerControl(collapsed=False).add_to(m)
    m.save(output_path)
    print(f"\n      Map saved → {os.path.abspath(output_path)}")
    _print_summary(agg)


# ── Layer 1: Speed Lines ──────────────────────────────────────────────────────
def _add_speed_lines(m, agg):
    layer = folium.FeatureGroup(name="🚦 Speed  (Red=Slow · Green=Fast)", show=True)
    for _, row in agg.nlargest(MAX_SPEED_LINES, "centrality").iterrows():
        color  = "yellow" if row["violation"] else row["color"]
        weight = 5        if row["violation"] else 3
        folium.PolyLine(
            [[row["lat1"], row["lng1"]], [row["lat2"], row["lng2"]]],
            color=color, weight=weight, opacity=0.85,
            tooltip=folium.Tooltip(
                f"<b>{row['link_name']}</b><br>"
                f"Borough: {row['borough']}<br>"
                f"Speed: {row['avg_speed']:.1f} mph"
                + ("<br>⚠️ TRUCK VIOLATION" if row["violation"] else "")
            ),
        ).add_to(layer)
    layer.add_to(m)


# ── Layer 2: Unified Circles ──────────────────────────────────────────────────
def _add_unified_circles(m, agg):
    """
    One circle per segment encodes all three metrics at once:

      SIZE   → Traffic Density
               radius = 5 + density * 25  (range 5–30 px)
               Bigger = more vehicles per unit travel time

      FILL COLOR → Centrality (how congested / how important by volume)
               Red    = highly congested  (centrality > 0.66)
               Orange = moderate          (centrality 0.33–0.66)
               Green  = free flowing      (centrality < 0.33)

      BORDER → Spectral Centrality (structural bridge importance in road graph)
               Thickness = 1 + spectral * 7  (range 1–8 px)
               Color     = interpolated #444444 (dark grey) → #ffffff (white)
               Thick bright border = critical bridge node in the network
    """
    layer = folium.FeatureGroup(
        name="⚫ Segments  (Size=Density · Fill=Centrality · Border=Spectral)",
        show=True
    )

    for _, row in agg.iterrows():
        density    = float(row["density"])
        centrality = float(row["centrality"])
        spectral   = float(row["spectral_centrality"])

        # SIZE — density
        radius = 5 + density * 25

        # FILL COLOR — centrality level
        if centrality > 0.66:
            fill_color = "#ff3333"   # red — congested
        elif centrality > 0.33:
            fill_color = "#ff9900"   # orange — moderate
        else:
            fill_color = "#33cc66"   # green — free flow

        # BORDER — spectral centrality
        border_width = 1 + spectral * 7
        grey = int(0x44 + (0xff - 0x44) * spectral)   # #444 → #fff
        border_color = f"#{grey:02x}{grey:02x}{grey:02x}"

        # Progress bar helper for tooltip
        def _bar(val, n=10):
            filled = round(val * n)
            return "█" * filled + "░" * (n - filled)

        tooltip_html = (
            f"<b style='font-size:13px'>{row['link_name']}</b><br>"
            f"Borough: {row['borough']}<br>"
            f"Speed: {row['avg_speed']:.1f} mph<br><br>"
            f"<b>Density</b>            {_bar(density)} {density:.2f}<br>"
            f"<b>Centrality</b>         {_bar(centrality)} {centrality:.2f}<br>"
            f"<b>Spectral centrality</b> {_bar(spectral)} {spectral:.2f}<br><br>"
            f"<i>Size=Density · Fill=Centrality · Border=Spectral</i>"
        )

        folium.CircleMarker(
            location=[row["lat"], row["lng"]],
            radius=radius,
            color=border_color,
            weight=border_width,
            fill=True,
            fill_color=fill_color,
            fill_opacity=0.80,
            tooltip=folium.Tooltip(tooltip_html),
        ).add_to(layer)

    layer.add_to(m)


# ── Layer 3: Truck Violations ─────────────────────────────────────────────────
def _add_violation_markers(m, agg):
    layer = folium.FeatureGroup(name="⚠️ Truck Route Violations", show=False)
    for _, row in agg[agg["violation"]].iterrows():
        folium.Marker(
            location=[row["lat"], row["lng"]],
            icon=folium.Icon(color="red", icon="exclamation-sign", prefix="glyphicon"),
            tooltip=folium.Tooltip(
                f"⚠️ TRUCK VIOLATION<br>"
                f"<b>{row['link_name']}</b><br>"
                f"Speed: {row['avg_speed']:.1f} mph"
            ),
        ).add_to(layer)
    layer.add_to(m)


# ── Layer 4: Heatmap ──────────────────────────────────────────────────────────
def _add_heatmap(m, agg):
    layer     = folium.FeatureGroup(name="🌡️ Congestion Heatmap", show=False)
    heat_data = [[r.lat, r.lng, r.centrality] for r in agg.itertuples()]
    HeatMap(heat_data, radius=18, blur=12, max_zoom=13).add_to(layer)
    layer.add_to(m)


# ── Legend ────────────────────────────────────────────────────────────────────
def _add_legend(m):
    legend = """
    <div style="position:fixed;bottom:30px;left:30px;z-index:1000;
                background:rgba(15,15,25,0.95);border:1px solid #555;
                border-radius:10px;padding:16px 20px;color:#eee;
                font-family:monospace;font-size:12px;
                box-shadow:0 3px 10px rgba(0,0,0,0.7);max-width:280px">
      <b style="font-size:14px;color:white">🗺 NYC Traffic Map</b><br><br>

      <b>🚦 Speed Lines</b><br>
      🟢 &gt;35 mph &nbsp;— Free flow<br>
      🟠 15–35 mph — Moderate<br>
      🔴 &lt;15 mph &nbsp;— Congested<br>
      🟡 Truck route violation<br><br>

      <b>⚫ Unified Segment Circles</b><br>
      <table style="border-collapse:collapse;margin-top:4px">
        <tr>
          <td style="padding:2px 6px 2px 0;color:#aaa">SIZE</td>
          <td>= Traffic <b>Density</b><br>
              <span style="font-size:10px">bigger → more vehicles / travel time</span></td>
        </tr>
        <tr>
          <td style="padding:2px 6px 2px 0;color:#aaa">FILL</td>
          <td>= Volume <b>Centrality</b><br>
              <span style="color:#ff3333">⬤</span> High &nbsp;
              <span style="color:#ff9900">⬤</span> Med &nbsp;
              <span style="color:#33cc66">⬤</span> Low</td>
        </tr>
        <tr>
          <td style="padding:2px 6px 2px 0;color:#aaa">BORDER</td>
          <td>= <b>Spectral</b> Centrality<br>
              <span style="font-size:10px">thick white = critical bridge node</span></td>
        </tr>
      </table><br>

      <i style="color:#aaa">Toggle layers → top right corner<br>
      Click any circle for full metrics</i>
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend))


# ── Summary ───────────────────────────────────────────────────────────────────
def _print_summary(agg):
    print(f"\n      📊 Summary")
    print(f"         Segments        : {len(agg):,}")
    print(f"         Truck violations: {agg['violation'].sum()}")
    print(f"         High density    : {(agg['density_class'] == 'high').sum()}")
    top_sc = agg.loc[agg["spectral_centrality"].idxmax(), "link_name"]
    print(f"         Top spectral    : {top_sc}")

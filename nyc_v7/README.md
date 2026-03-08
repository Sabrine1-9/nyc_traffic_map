# NYC Traffic Map — Class Project

## Project Structure

```
nyc_traffic_project/
│
├── main.py                  ← Run this to generate the map
├── requirements.txt         ← Python dependencies
├── README.md
│
├── data/
│   └── traffic.csv          ← Put your CSV file here
│
├── analysis/                ← Data processing pipeline
│   ├── loader.py            ← Loads and cleans the CSV
│   ├── aggregator.py        ← Groups rows by road segment
│   ├── centrality.py        ← Computes centrality + speed scores
│   └── violations.py        ← Flags truck route violations
│
├── mapping/                 ← Map rendering
│   ├── geocoder.py          ← Converts road names → lat/lng
│   └── map_builder.py       ← Builds and saves the Folium map
│
└── output/
    └── nyc_traffic_map.html ← Generated map (open in browser)
```

---

## Setup

1. Open the `nyc_traffic_project/` folder in **VS Code**
2. Copy your `traffic.csv` into the `data/` folder
3. Open the terminal (`Ctrl + backtick`) and install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python main.py
```

Then open `output/nyc_traffic_map.html` in any browser.

---

## What Each File Does

| File | Responsibility |
|------|---------------|
| `main.py` | Orchestrates all steps end-to-end |
| `analysis/loader.py` | Reads CSV, renames columns, calculates daily totals |
| `analysis/aggregator.py` | Groups multiple daily readings per segment into one row |
| `analysis/centrality.py` | Scores each segment's importance (0–1), estimates speed, assigns color |
| `analysis/violations.py` | Marks parkways/expressways with unusually high volume as violations |
| `mapping/geocoder.py` | Maps road names to NYC lat/lng coordinates |
| `mapping/map_builder.py` | Builds 4 toggleable layers and saves the HTML map |

## Map Layers (toggle top-right)

| Layer | What it shows |
|-------|--------------|
| 🚦 Speed Lines | Road segment colored by estimated speed |
| 🔵 Centrality | Bubble size = road importance |
| ⚠️ Violations | High-volume truck-restricted roads |
| 🌡️ Heatmap | Overall traffic density |

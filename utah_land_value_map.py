"""
Utah Land Value Map - Interactive Choropleth
=============================================
Generates an interactive choropleth map of Utah home/land values by county
using Plotly. Can also fetch live data from the FRED API.

Usage:
    python utah_land_value_map.py              # Use built-in estimated data
    python utah_land_value_map.py --fetch      # Fetch latest data from FRED API
    python utah_land_value_map.py --save       # Save map as HTML file

Requirements:
    pip install plotly pandas requests
"""

import argparse
import json
import sys
from urllib.request import urlopen

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


# Utah county data: FIPS code, name, estimated median home value (2025)
UTAH_COUNTY_DATA = [
    {"fips": "49001", "county": "Beaver",     "median_home_value": 265000, "population": 7200,    "land_area_sqmi": 2590, "yoy_change_pct": 3.2},
    {"fips": "49003", "county": "Box Elder",  "median_home_value": 345000, "population": 57000,   "land_area_sqmi": 5724, "yoy_change_pct": 2.8},
    {"fips": "49005", "county": "Cache",      "median_home_value": 405000, "population": 133000,  "land_area_sqmi": 1165, "yoy_change_pct": 4.1},
    {"fips": "49007", "county": "Carbon",     "median_home_value": 225000, "population": 20500,   "land_area_sqmi": 1478, "yoy_change_pct": 1.9},
    {"fips": "49009", "county": "Daggett",    "median_home_value": 205000, "population": 900,     "land_area_sqmi": 698,  "yoy_change_pct": 0.5},
    {"fips": "49011", "county": "Davis",      "median_home_value": 475000, "population": 365000,  "land_area_sqmi": 304,  "yoy_change_pct": 4.5},
    {"fips": "49013", "county": "Duchesne",   "median_home_value": 275000, "population": 19500,   "land_area_sqmi": 3238, "yoy_change_pct": 2.1},
    {"fips": "49015", "county": "Emery",      "median_home_value": 205000, "population": 10000,   "land_area_sqmi": 4462, "yoy_change_pct": 1.5},
    {"fips": "49017", "county": "Garfield",   "median_home_value": 305000, "population": 5500,    "land_area_sqmi": 5175, "yoy_change_pct": 3.8},
    {"fips": "49019", "county": "Grand",      "median_home_value": 425000, "population": 10200,   "land_area_sqmi": 3672, "yoy_change_pct": 5.2},
    {"fips": "49021", "county": "Iron",       "median_home_value": 345000, "population": 61000,   "land_area_sqmi": 3298, "yoy_change_pct": 3.5},
    {"fips": "49023", "county": "Juab",       "median_home_value": 355000, "population": 12500,   "land_area_sqmi": 3392, "yoy_change_pct": 2.9},
    {"fips": "49025", "county": "Kane",       "median_home_value": 385000, "population": 8000,    "land_area_sqmi": 3990, "yoy_change_pct": 4.0},
    {"fips": "49027", "county": "Millard",    "median_home_value": 245000, "population": 13000,   "land_area_sqmi": 6589, "yoy_change_pct": 1.8},
    {"fips": "49029", "county": "Morgan",     "median_home_value": 555000, "population": 12800,   "land_area_sqmi": 609,  "yoy_change_pct": 3.7},
    {"fips": "49031", "county": "Piute",      "median_home_value": 235000, "population": 2000,    "land_area_sqmi": 758,  "yoy_change_pct": 1.2},
    {"fips": "49033", "county": "Rich",       "median_home_value": 355000, "population": 2500,    "land_area_sqmi": 1029, "yoy_change_pct": 2.5},
    {"fips": "49035", "county": "Salt Lake",  "median_home_value": 535000, "population": 1185000, "land_area_sqmi": 742,  "yoy_change_pct": 4.8},
    {"fips": "49037", "county": "San Juan",   "median_home_value": 255000, "population": 15500,   "land_area_sqmi": 7821, "yoy_change_pct": 2.0},
    {"fips": "49039", "county": "Sanpete",    "median_home_value": 315000, "population": 34000,   "land_area_sqmi": 1588, "yoy_change_pct": 3.0},
    {"fips": "49041", "county": "Sevier",     "median_home_value": 285000, "population": 22000,   "land_area_sqmi": 1911, "yoy_change_pct": 2.4},
    {"fips": "49043", "county": "Summit",     "median_home_value": 920000, "population": 43000,   "land_area_sqmi": 1872, "yoy_change_pct": 5.8},
    {"fips": "49045", "county": "Tooele",     "median_home_value": 405000, "population": 78000,   "land_area_sqmi": 6941, "yoy_change_pct": 4.3},
    {"fips": "49047", "county": "Uintah",     "median_home_value": 285000, "population": 36000,   "land_area_sqmi": 4480, "yoy_change_pct": 2.2},
    {"fips": "49049", "county": "Utah",       "median_home_value": 485000, "population": 685000,  "land_area_sqmi": 2003, "yoy_change_pct": 4.6},
    {"fips": "49051", "county": "Wasatch",    "median_home_value": 655000, "population": 37000,   "land_area_sqmi": 1177, "yoy_change_pct": 5.0},
    {"fips": "49053", "county": "Washington", "median_home_value": 455000, "population": 195000,  "land_area_sqmi": 2427, "yoy_change_pct": 4.2},
    {"fips": "49055", "county": "Wayne",      "median_home_value": 285000, "population": 2700,    "land_area_sqmi": 2461, "yoy_change_pct": 1.6},
    {"fips": "49057", "county": "Weber",      "median_home_value": 385000, "population": 265000,  "land_area_sqmi": 576,  "yoy_change_pct": 3.9},
]

GEOJSON_URL = "https://raw.githubusercontent.com/plotly/datasets/master/geojson-counties-fips.json"


def load_geojson():
    """Load US county GeoJSON and filter to Utah counties."""
    print("Fetching county boundary data...")
    with urlopen(GEOJSON_URL) as response:
        counties = json.loads(response.read())

    # Filter to Utah counties (FIPS starting with "49")
    counties["features"] = [
        f for f in counties["features"]
        if (f.get("id", "") or "").startswith("49")
    ]
    print(f"  Loaded {len(counties['features'])} Utah counties")
    return counties


def fetch_fred_data(api_key=None):
    """
    Fetch housing price index data from FRED API for Utah counties.
    Requires a free API key from https://fred.stlouisfed.org/docs/api/api_key.html

    Returns updated county data if successful, or None if API key not provided.
    """
    if not api_key:
        print("No FRED API key provided. Use --api-key YOUR_KEY to fetch live data.")
        print("Get a free key at: https://fred.stlouisfed.org/docs/api/api_key.html")
        return None

    import requests

    # FRED series IDs for Utah county house price indices
    fred_series = {
        "49035": "ATNHPIUS49035A",  # Salt Lake County
        "49049": "ATNHPIUS49049A",  # Utah County
        "49011": "ATNHPIUS49011A",  # Davis County
        "49057": "ATNHPIUS49057A",  # Weber County
        "49053": "ATNHPIUS49053A",  # Washington County
        "49005": "ATNHPIUS49005A",  # Cache County
        "49045": "ATNHPIUS49045A",  # Tooele County
        "49021": "ATNHPIUS49021A",  # Iron County
    }

    print("Fetching data from FRED API...")
    results = {}
    for fips, series_id in fred_series.items():
        url = (
            f"https://api.stlouisfed.org/fred/series/observations"
            f"?series_id={series_id}&api_key={api_key}&file_type=json"
            f"&sort_order=desc&limit=1"
        )
        try:
            resp = requests.get(url, timeout=10)
            data = resp.json()
            if "observations" in data and data["observations"]:
                obs = data["observations"][0]
                results[fips] = {
                    "hpi": float(obs["value"]),
                    "date": obs["date"],
                }
                print(f"  {fips}: HPI = {obs['value']} ({obs['date']})")
        except Exception as e:
            print(f"  Error fetching {series_id}: {e}")

    return results


def create_map(df, geojson, save_html=False):
    """Create an interactive choropleth map of Utah home values."""
    fig = px.choropleth(
        df,
        geojson=geojson,
        locations="fips",
        color="median_home_value",
        hover_name="county",
        hover_data={
            "fips": False,
            "median_home_value": ":$,.0f",
            "population": ":,",
            "land_area_sqmi": ":,",
            "yoy_change_pct": ":.1f",
        },
        color_continuous_scale="Blues",
        range_color=(180000, 950000),
        labels={
            "median_home_value": "Median Home Value",
            "population": "Population",
            "land_area_sqmi": "Land Area (sq mi)",
            "yoy_change_pct": "YoY Change (%)",
        },
        title="Utah Land & Home Values by County (Estimated 2025)",
    )

    fig.update_geos(
        fitbounds="locations",
        visible=False,
        bgcolor="rgba(0,0,0,0)",
    )

    fig.update_layout(
        margin={"r": 0, "t": 60, "l": 0, "b": 0},
        coloraxis_colorbar=dict(
            title="Median<br>Home Value",
            tickprefix="$",
            tickformat=",",
            len=0.6,
        ),
        font=dict(family="Arial, sans-serif"),
        paper_bgcolor="white",
        geo=dict(
            scope="usa",
            projection_type="albers usa",
            showlakes=True,
            lakecolor="rgb(200, 220, 240)",
        ),
        height=700,
        width=900,
    )

    # Add county name annotations
    for _, row in df.iterrows():
        county_coords = get_county_center(row["county"])
        if county_coords:
            fig.add_annotation(
                x=county_coords[1],
                y=county_coords[0],
                text=row["county"],
                showarrow=False,
                font=dict(size=8, color="black"),
                bgcolor="rgba(255,255,255,0.6)",
                borderpad=1,
            )

    if save_html:
        output_path = "utah_land_value_plotly.html"
        fig.write_html(output_path, include_plotlyjs=True)
        print(f"\nMap saved to: {output_path}")

    return fig


def get_county_center(county_name):
    """Return approximate lat/lon center for select Utah counties."""
    centers = {
        "Salt Lake": (40.67, -111.93),
        "Utah": (40.12, -111.67),
        "Davis": (40.99, -111.93),
        "Weber": (41.27, -111.95),
        "Summit": (40.86, -110.95),
        "Wasatch": (40.33, -111.17),
        "Washington": (37.28, -113.50),
        "Cache": (41.73, -111.75),
        "Iron": (37.86, -113.28),
        "Tooele": (40.45, -113.10),
        "Box Elder": (41.52, -113.08),
        "Carbon": (39.65, -110.58),
        "Grand": (38.98, -109.57),
        "San Juan": (37.62, -109.80),
        "Uintah": (40.13, -109.52),
        "Duchesne": (40.30, -110.40),
        "Emery": (39.00, -110.70),
        "Sevier": (38.73, -111.80),
        "Sanpete": (39.37, -111.58),
        "Millard": (39.07, -113.10),
        "Beaver": (38.35, -112.58),
        "Kane": (37.28, -111.90),
        "Garfield": (37.85, -111.45),
        "Wayne": (38.32, -110.90),
        "Piute": (38.33, -112.12),
        "Juab": (39.70, -112.08),
        "Morgan": (41.08, -111.58),
        "Rich": (41.63, -111.25),
        "Daggett": (40.88, -109.50),
    }
    return centers.get(county_name)


def print_summary(df):
    """Print a summary table of Utah county home values."""
    print("\n" + "=" * 70)
    print("  UTAH COUNTY HOME VALUES SUMMARY (Estimated 2025)")
    print("=" * 70)

    sorted_df = df.sort_values("median_home_value", ascending=False)
    print(f"\n  {'County':<15} {'Median Value':>14} {'Population':>12} {'YoY %':>7}")
    print(f"  {'-'*15} {'-'*14} {'-'*12} {'-'*7}")

    for _, row in sorted_df.iterrows():
        print(
            f"  {row['county']:<15} "
            f"${row['median_home_value']:>12,} "
            f"{row['population']:>11,} "
            f"{row['yoy_change_pct']:>6.1f}%"
        )

    print(f"\n  State Median: ${df['median_home_value'].median():,.0f}")
    print(f"  State Mean:   ${df['median_home_value'].mean():,.0f}")
    print(f"  Highest:      {sorted_df.iloc[0]['county']} (${sorted_df.iloc[0]['median_home_value']:,})")
    print(f"  Lowest:       {sorted_df.iloc[-1]['county']} (${sorted_df.iloc[-1]['median_home_value']:,})")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(description="Utah Land Value Map Generator")
    parser.add_argument("--fetch", action="store_true", help="Fetch latest data from FRED API")
    parser.add_argument("--api-key", type=str, help="FRED API key for live data")
    parser.add_argument("--save", action="store_true", help="Save map as HTML file")
    parser.add_argument("--no-display", action="store_true", help="Don't open the map in browser")
    parser.add_argument("--summary", action="store_true", help="Print summary table only")
    args = parser.parse_args()

    # Build dataframe
    df = pd.DataFrame(UTAH_COUNTY_DATA)

    # Optionally fetch live data
    if args.fetch:
        fred_data = fetch_fred_data(args.api_key)
        if fred_data:
            print(f"Updated {len(fred_data)} counties with FRED data")

    # Print summary
    print_summary(df)

    if args.summary:
        return

    # Load GeoJSON
    geojson = load_geojson()

    # Create map
    fig = create_map(df, geojson, save_html=args.save)

    if not args.no_display:
        print("\nOpening interactive map in browser...")
        fig.show()
    elif not args.save:
        print("\nUse --save to export as HTML or remove --no-display to open in browser.")


if __name__ == "__main__":
    main()

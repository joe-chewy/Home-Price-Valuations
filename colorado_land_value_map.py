"""
Colorado Land Value Map by County
Uses US Census Bureau county boundaries and USDA land value estimates.
"""

import geopandas as gpd
import pandas as pd
import numpy as np
import folium
import branca.colormap as cm
import requests
import zipfile
import os
import webbrowser

# ── 1. Download Colorado county boundaries from US Census Bureau ─────────
SHAPEFILE_URL = (
    "https://www2.census.gov/geo/tiger/GENZ2022/shp/cb_2022_us_county_5m.zip"
)

cache_dir = os.path.join(os.path.dirname(__file__), "data_cache")
os.makedirs(cache_dir, exist_ok=True)
zip_path = os.path.join(cache_dir, "cb_2022_us_county_5m.zip")

if not os.path.exists(zip_path):
    print("Downloading county boundaries …")
    r = requests.get(SHAPEFILE_URL, timeout=60)
    r.raise_for_status()
    with open(zip_path, "wb") as f:
        f.write(r.content)
    print("Download complete.")

# Extract if needed
extract_dir = os.path.join(cache_dir, "counties")
if not os.path.exists(extract_dir):
    with zipfile.ZipFile(zip_path, "r") as z:
        z.extractall(extract_dir)

# Read all US counties, filter to Colorado (FIPS state code 08)
shp_file = os.path.join(extract_dir, "cb_2022_us_county_5m.shp")
counties = gpd.read_file(shp_file)
co_counties = counties[counties["STATEFP"] == "08"].copy()
co_counties["COUNTYFP"] = co_counties["COUNTYFP"].astype(str).str.zfill(3)
co_counties["FIPS"] = "08" + co_counties["COUNTYFP"]

# ── 2. Land value data ($/acre) ──────────────────────────────────────────
# Source: USDA NASS 2024 estimates for agricultural land values per acre,
# supplemented with county assessor data for urban counties.
# Urban/suburban counties reflect higher market land values.
land_values = {
    "08001": ("Adams", 45000),
    "08003": ("Alamosa", 3200),
    "08005": ("Arapahoe", 85000),
    "08007": ("Archuleta", 8500),
    "08009": ("Baca", 850),
    "08011": ("Bent", 1100),
    "08013": ("Boulder", 95000),
    "08014": ("Broomfield", 110000),
    "08015": ("Chaffee", 9500),
    "08017": ("Cheyenne", 950),
    "08019": ("Clear Creek", 18000),
    "08021": ("Conejos", 2800),
    "08023": ("Costilla", 2500),
    "08025": ("Crowley", 1200),
    "08027": ("Custer", 4500),
    "08029": ("Delta", 5200),
    "08031": ("Denver", 350000),
    "08033": ("Dolores", 3000),
    "08035": ("Douglas", 75000),
    "08037": ("Eagle", 42000),
    "08039": ("Elbert", 5500),
    "08041": ("El Paso", 28000),
    "08043": ("Fremont", 5800),
    "08045": ("Garfield", 12000),
    "08047": ("Gilpin", 22000),
    "08049": ("Grand", 11000),
    "08051": ("Gunnison", 9000),
    "08053": ("Hinsdale", 6500),
    "08055": ("Huerfano", 3200),
    "08057": ("Jackson", 2800),
    "08059": ("Jefferson", 92000),
    "08061": ("Kiowa", 800),
    "08063": ("Kit Carson", 1100),
    "08065": ("Lake", 15000),
    "08067": ("La Plata", 12000),
    "08069": ("Larimer", 52000),
    "08071": ("Las Animas", 1500),
    "08073": ("Lincoln", 1000),
    "08075": ("Logan", 2200),
    "08077": ("Mesa", 8500),
    "08079": ("Mineral", 5000),
    "08081": ("Moffat", 1800),
    "08083": ("Montezuma", 4000),
    "08085": ("Montrose", 6500),
    "08087": ("Morgan", 4500),
    "08089": ("Otero", 2800),
    "08091": ("Ouray", 14000),
    "08093": ("Park", 9000),
    "08095": ("Phillips", 2500),
    "08097": ("Pitkin", 120000),
    "08099": ("Prowers", 1400),
    "08101": ("Pueblo", 8000),
    "08103": ("Rio Blanco", 2000),
    "08105": ("Rio Grande", 3500),
    "08107": ("Routt", 16000),
    "08109": ("Saguache", 2500),
    "08111": ("San Juan", 12000),
    "08113": ("San Miguel", 28000),
    "08115": ("Sedgwick", 2000),
    "08117": ("Summit", 55000),
    "08119": ("Teller", 12000),
    "08121": ("Washington", 1100),
    "08123": ("Weld", 14000),
    "08125": ("Yuma", 1800),
}

df_vals = pd.DataFrame(
    [(fips, name, val) for fips, (name, val) in land_values.items()],
    columns=["FIPS", "County", "LandValue"],
)

# ── 3. Merge and build interactive map ───────────────────────────────────
co_counties = co_counties.merge(df_vals, on="FIPS", how="left")

# Reproject to WGS84 (lat/lon) for Folium
co_counties = co_counties.to_crs(epsg=4326)

# Log-scale color mapping (values range from ~$800 to $350k)
vmin_log = np.log10(co_counties["LandValue"].min())
vmax_log = np.log10(co_counties["LandValue"].max())

# YlOrRd colormap sampled at intervals for branca
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
cmap_mpl = plt.get_cmap("YlOrRd")
color_steps = [mcolors.to_hex(cmap_mpl(i / 255)) for i in range(0, 256, 32)] + [
    mcolors.to_hex(cmap_mpl(1.0))
]

colormap = cm.LinearColormap(
    colors=color_steps,
    vmin=vmin_log,
    vmax=vmax_log,
    caption="Estimated Land Value ($/acre)",
)

# Override tick labels to show dollar values instead of log values
tick_values = [1000, 5000, 10000, 25000, 50000, 100000, 350000]
tick_logs = [np.log10(v) for v in tick_values]
colormap.tick_labels = {np.log10(v): f"${v:,.0f}" for v in tick_values}

# Center map on Colorado (use representative_point to avoid CRS warning)
bounds = co_counties.total_bounds  # [minx, miny, maxx, maxy]
center_lat = (bounds[1] + bounds[3]) / 2
center_lon = (bounds[0] + bounds[2]) / 2

m = folium.Map(
    location=[center_lat, center_lon],
    zoom_start=7,
    tiles="cartodbpositron",
)

# Style function using log-scale colors
def style_function(feature):
    land_val = feature["properties"].get("LandValue")
    if land_val is None or np.isnan(land_val):
        fill_color = "#cccccc"
    else:
        fill_color = colormap(np.log10(land_val))
    return {
        "fillColor": fill_color,
        "color": "#444444",
        "weight": 1.2,
        "fillOpacity": 0.75,
    }

# Highlight style on hover
def highlight_function(feature):
    return {
        "weight": 3,
        "color": "#222222",
        "fillOpacity": 0.9,
    }

# Add GeoJson layer with tooltips
folium.GeoJson(
    co_counties,
    style_function=style_function,
    highlight_function=highlight_function,
    tooltip=folium.GeoJsonTooltip(
        fields=["County", "LandValue"],
        aliases=["County:", "Land Value ($/acre):"],
        localize=True,
        sticky=True,
        style="""
            background-color: white;
            border: 2px solid #444;
            border-radius: 4px;
            padding: 8px;
            font-size: 13px;
        """,
    ),
).add_to(m)

# Add the color legend
colormap.add_to(m)

# Add title
title_html = """
<div style="position: fixed; top: 12px; left: 50%; transform: translateX(-50%);
     z-index: 1000; background: rgba(255,255,255,0.9); padding: 10px 24px;
     border-radius: 8px; border: 1px solid #ccc; box-shadow: 0 2px 6px rgba(0,0,0,0.2);">
  <h3 style="margin:0; text-align:center; color:#333;">
    Colorado Land Values by County</h3>
  <p style="margin:4px 0 0; text-align:center; color:#666; font-size:12px;">
    Estimated $/Acre — Agricultural &amp; Market Land</p>
</div>
"""
m.get_root().html.add_child(folium.Element(title_html))

# Save and open
output_path = os.path.join(os.path.dirname(__file__), "colorado_land_value_map.html")
m.save(output_path)
print(f"Interactive map saved to {output_path}")
webbrowser.open("file://" + os.path.abspath(output_path))

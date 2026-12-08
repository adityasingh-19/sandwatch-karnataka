"""Central settings for SandWatch. Edit SITE and DATES for your demo river."""
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUT_DIR = ROOT / "outputs"
DATA_DIR.mkdir(exist_ok=True)
OUT_DIR.mkdir(exist_ok=True)

# Karnataka lies in UTM zone 43N. All imagery is resampled to this grid.
UTM_EPSG = 32643

# bbox = (min_lon, min_lat, max_lon, max_lat)  ~5 x 5 km
# THIS IS A STARTING GUESS near Bantwal on the Netravati river.
# Replace it with the box YOU draw in Google Earth around your mining site.
SITE = {
    "name": "Netravati river near Bantwal",
    "river": "Netravati",
    "district": "Dakshina Kannada",
    "bbox": (75.00, 12.87, 75.05, 12.92),
}

# Compare the SAME season in two years (dry season) to avoid monsoon false alarms.
DATES = {
    "before": ("2025-02-01", "2025-03-15"),
    "after": ("2026-02-01", "2026-03-15"),
}

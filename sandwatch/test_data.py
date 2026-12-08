"""Step 2 check: download BEFORE/AFTER imagery for the demo site and save PNG previews."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from config import DATES, OUT_DIR, SITE
from src.data import fetch_sentinel1, fetch_sentinel2, rgb_preview

bbox = SITE["bbox"]
print("Site:", SITE["name"], bbox)

for label in ("before", "after"):
    start, end = DATES[label]
    s2 = fetch_sentinel2(bbox, start, end)
    nan_pct = 100 * np.isnan(s2.array).mean()
    print(f"{label}: S2 shape={s2.array.shape}, empty pixels={nan_pct:.1f}%")
    plt.imsave(OUT_DIR / f"{label}_rgb.png", rgb_preview(s2))

    s1 = fetch_sentinel1(bbox, start, end)
    vv_db = 10 * np.log10(s1.band("VV"))
    print(f"{label}: S1 shape={s1.array.shape}")
    plt.imsave(OUT_DIR / f"{label}_vv.png", vv_db, cmap="gray",
               vmin=np.nanpercentile(vv_db, 2), vmax=np.nanpercentile(vv_db, 98))

print("Done. Open the PNG files in the outputs/ folder and check they show your river.")

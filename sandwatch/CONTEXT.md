# SandWatch – Karnataka
Goal: detect likely illegal sand mining on Karnataka rivers using Sentinel-1 (radar) + Sentinel-2 (optical); output hotspots + PDF evidence report for district mining officials.
Demo site/dates: see config.py
Stack: Python, Streamlit, pystac-client, planetary-computer, stackstac, rasterio, geopandas, scikit-learn, folium, reportlab
Workflow: Claude (chat) writes full files -> pasted into Antigravity -> commit/push to GitHub.

## Files
config.py          settings (site bbox, dates)
src/data.py        fetch_sentinel2(), fetch_sentinel1(), rgb_preview(), caches to data/
test_data.py       downloads before/after and saves PNG previews to outputs/

## Status
[x] Step 1: skeleton + data pipeline written (needs testing)
[ ] Step 2: change detection (src/detect.py)
[ ] Step 3: classifier (src/model.py)
[ ] Step 4: Streamlit app (app.py)
[ ] Step 5: PDF report (src/report.py)
[ ] Step 6: demo caching + README

## Known bugs
(none yet)

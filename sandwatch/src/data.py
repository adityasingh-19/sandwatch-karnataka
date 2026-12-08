"""Download and cache Sentinel-2 (optical) and Sentinel-1 (radar) composites
from the Microsoft Planetary Computer. Everything is cached to data/*.tif."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import planetary_computer
import pystac_client
import rasterio
import stackstac
from rasterio.transform import from_origin

from config import DATA_DIR, UTM_EPSG

STAC_URL = "https://planetarycomputer.microsoft.com/api/stac/v1"
S2_BANDS = ["B02", "B03", "B04", "B08", "B11"]  # blue, green, red, NIR, SWIR1
S2_BAD_SCL = [0, 1, 3, 8, 9, 10, 11]  # nodata, saturated, shadow, cloud, cirrus, snow
RES = 10  # metres


class NoDataError(RuntimeError):
    """Raised when no satellite scenes match the search."""


@dataclass
class Composite:
    array: np.ndarray          # shape (bands, H, W), float32, NaN = no data
    transform: rasterio.Affine
    crs: str
    bands: list[str]

    def band(self, name: str) -> np.ndarray:
        return self.array[self.bands.index(name)]


# ---------- helpers ----------
def _catalog() -> pystac_client.Client:
    return pystac_client.Client.open(STAC_URL, modifier=planetary_computer.sign_inplace)


def _cache_path(kind: str, bbox, start: str, end: str) -> Path:
    key = hashlib.md5(f"{kind}{bbox}{start}{end}".encode()).hexdigest()[:8]
    return DATA_DIR / f"{kind}_{start}_{end}_{key}.tif"


def _save(comp: Composite, path: Path) -> None:
    n, h, w = comp.array.shape
    with rasterio.open(
        path, "w", driver="GTiff", height=h, width=w, count=n, dtype="float32",
        crs=comp.crs, transform=comp.transform, nodata=np.nan, compress="deflate",
    ) as dst:
        dst.write(comp.array.astype("float32"))
        for i, name in enumerate(comp.bands, start=1):
            dst.set_band_description(i, name)


def _load(path: Path) -> Composite:
    with rasterio.open(path) as src:
        return Composite(
            array=src.read().astype("float32"),
            transform=src.transform,
            crs=src.crs.to_string(),
            bands=list(src.descriptions),
        )


def _stack(items, assets, bbox):
    return stackstac.stack(
        items, assets=assets, bounds_latlon=bbox, epsg=UTM_EPSG,
        resolution=RES, dtype="float32", fill_value=np.nan, chunksize=1024,
    )


def _to_composite(da, bands: list[str]) -> Composite:
    x, y = da.x.values, da.y.values
    transform = from_origin(float(x[0]) - RES / 2, float(y[0]) + RES / 2, RES, RES)
    return Composite(da.values.astype("float32"), transform, f"EPSG:{UTM_EPSG}", bands)


# ---------- public API ----------
def fetch_sentinel2(bbox, start: str, end: str, max_cloud: int = 20) -> Composite:
    """Cloud-masked median composite of B02,B03,B04,B08,B11 as reflectance 0..1."""
    path = _cache_path("s2", bbox, start, end)
    if path.exists():
        return _load(path)

    items = _catalog().search(
        collections=["sentinel-2-l2a"], bbox=bbox, datetime=f"{start}/{end}",
        query={"eo:cloud_cover": {"lt": max_cloud}},
    ).item_collection()
    if len(items) == 0:
        raise NoDataError(f"No Sentinel-2 scenes for {start}..{end} with <{max_cloud}% cloud. "
                          "Widen the date range or raise max_cloud.")
    print(f"[S2] {len(items)} scenes found for {start}..{end}")

    da = _stack(items, S2_BANDS + ["SCL"], bbox)
    bad = da.sel(band="SCL").isin(S2_BAD_SCL)
    refl = da.sel(band=S2_BANDS).where(~bad)
    comp = refl.median(dim="time", skipna=True).compute()

    arr = comp.values
    # Safety: if values are raw digital numbers, convert to reflectance
    # (processing baseline >= 4.00 has a +1000 offset).
    if np.nanmax(arr) > 5:
        arr = (arr - 1000.0) / 10000.0
    comp.values = np.clip(arr, 0, 1)

    result = _to_composite(comp, S2_BANDS)
    _save(result, path)
    return result


def fetch_sentinel1(bbox, start: str, end: str) -> Composite:
    """Median Sentinel-1 RTC backscatter (linear power) for VV and VH."""
    path = _cache_path("s1", bbox, start, end)
    if path.exists():
        return _load(path)

    items = _catalog().search(
        collections=["sentinel-1-rtc"], bbox=bbox, datetime=f"{start}/{end}",
    ).item_collection()
    if len(items) == 0:
        raise NoDataError(f"No Sentinel-1 scenes for {start}..{end}.")
    print(f"[S1] {len(items)} scenes found for {start}..{end}")

    da = _stack(items, ["vv", "vh"], bbox)
    comp = da.median(dim="time", skipna=True).compute()
    arr = comp.values
    arr[arr <= 0] = np.nan
    comp.values = arr

    result = _to_composite(comp, ["VV", "VH"])
    _save(result, path)
    return result


def rgb_preview(comp: Composite) -> np.ndarray:
    """Natural-colour uint8 image (H,W,3) with a percentile stretch for display."""
    rgb = np.stack([comp.band("B04"), comp.band("B03"), comp.band("B02")], axis=-1)
    lo, hi = np.nanpercentile(rgb, 2), np.nanpercentile(rgb, 98)
    rgb = np.clip((rgb - lo) / (hi - lo + 1e-9), 0, 1)
    return (np.nan_to_num(rgb) * 255).astype("uint8")

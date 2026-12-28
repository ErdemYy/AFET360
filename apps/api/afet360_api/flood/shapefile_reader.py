"""Zero-dependency streaming ESRI Shapefile (.shp + .dbf) reader with ZIP safety guards."""

from __future__ import annotations

import io
import struct
import zipfile
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import Any

from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, shape  # type: ignore[import-untyped]

MAX_UNCOMPRESSED_ZIP_BYTES = 1_500_000_000  # 1.5 GB hard guard against zip bombs
BBox = tuple[float, float, float, float]


def _bboxes_intersect(a: BBox, b: BBox) -> bool:
    return not (a[2] < b[0] or a[0] > b[2] or a[3] < b[1] or a[1] > b[3])


def _validate_zip_members(zf: zipfile.ZipFile) -> None:
    total_size = 0
    for info in zf.infolist():
        name = info.filename
        posix = PurePosixPath(name)
        if posix.is_absolute() or ".." in posix.parts or name.startswith(("/", "\\")):
            raise ValueError(f"Unsafe ZIP member path detected: {name}")
        total_size += info.file_size
        if total_size > MAX_UNCOMPRESSED_ZIP_BYTES:
            raise ValueError(
                f"ZIP uncompressed size {total_size} exceeds safety cap {MAX_UNCOMPRESSED_ZIP_BYTES}"
            )


def _iter_dbf_records(
    dbf_stream: io.BufferedReader | io.BytesIO,
) -> Iterator[dict[str, Any]]:
    header = dbf_stream.read(32)
    if len(header) < 32:
        return
    num_records, header_len, record_len = struct.unpack("<IHH", header[4:12])
    num_fields = (header_len - 33) // 32
    fields: list[tuple[str, str, int, int]] = []
    for _ in range(num_fields):
        desc = dbf_stream.read(32)
        name = desc[:11].split(b"\x00", 1)[0].decode("utf-8", errors="replace").strip()
        ftype = chr(desc[11])
        flen = desc[16]
        fdec = desc[17]
        fields.append((name, ftype, flen, fdec))
    # Skip terminator & any padding up to header_len
    consumed = 32 + num_fields * 32
    if header_len > consumed:
        dbf_stream.read(header_len - consumed)

    for _ in range(num_records):
        raw = dbf_stream.read(record_len)
        if len(raw) < record_len:
            break
        if raw[0:1] == b"*":
            yield {"__deleted__": True}
            continue
        pos = 1
        row: dict[str, Any] = {}
        for name, ftype, flen, fdec in fields:
            val_bytes = raw[pos : pos + flen]
            pos += flen
            text = val_bytes.decode("utf-8", errors="replace").strip()
            if ftype in ("N", "F"):
                if not text or text == "*":
                    row[name] = None
                elif fdec == 0:
                    try:
                        row[name] = int(text)
                    except ValueError:
                        row[name] = float(text)
                else:
                    row[name] = float(text)
            elif ftype == "L":
                row[name] = text.upper() in ("T", "Y", "1")
            else:
                row[name] = text
        yield row


def _ring_is_cw(coords: list[tuple[float, float]]) -> bool:
    area = 0.0
    for i in range(len(coords) - 1):
        x1, y1 = coords[i]
        x2, y2 = coords[i + 1]
        area += (x2 - x1) * (y2 + y1)
    return area > 0.0


def _parse_poly_geometry(
    shape_type: int, payload: bytes
) -> Polygon | MultiPolygon | LineString | MultiLineString | None:
    if shape_type == 0:
        return None
    if shape_type not in (3, 5, 13, 15, 23, 25):
        return None
    num_parts, num_points = struct.unpack_from("<ii", payload, 36)
    if num_parts <= 0 or num_points <= 0:
        return None
    parts = list(struct.unpack_from(f"<{num_parts}i", payload, 44))
    pts_offset = 44 + 4 * num_parts
    coords = list(
        struct.iter_unpack("<dd", payload[pts_offset : pts_offset + 16 * num_points])
    )
    part_rings: list[list[tuple[float, float]]] = []
    for i, start in enumerate(parts):
        end = parts[i + 1] if i + 1 < num_parts else num_points
        ring = coords[start:end]
        if len(ring) >= 2:
            part_rings.append(ring)

    if shape_type in (3, 13, 23):  # PolyLine
        lines = [LineString(r) for r in part_rings if len(r) >= 2]
        if not lines:
            return None
        return lines[0] if len(lines) == 1 else MultiLineString(lines)

    # Polygon (5, 15, 25): CW rings are exteriors, CCW rings are holes
    exteriors: list[list[tuple[float, float]]] = []
    holes: list[list[tuple[float, float]]] = []
    for ring in part_rings:
        if len(ring) < 4:
            continue
        if ring[0] != ring[-1]:
            ring = [*ring, ring[0]]
        if _ring_is_cw(ring) or not exteriors:
            exteriors.append(ring)
        else:
            holes.append(ring)
    if not exteriors:
        return None
    if len(exteriors) == 1:
        return Polygon(exteriors[0], holes)
    polys: list[Polygon] = []
    for ext in exteriors:
        ext_poly = Polygon(ext)
        ext_holes = [
            h for h in holes if ext_poly.contains(Polygon(h).representative_point())
        ]
        polys.append(Polygon(ext, ext_holes))
    return MultiPolygon(polys)


def iter_shapefile_zip(
    zip_path: Path,
    *,
    bbox_filter: BBox | None = None,
    member_prefix: str | None = None,
) -> Iterator[tuple[dict[str, Any], Any]]:
    """Stream (attributes, shapely_geometry) from a zipped ESRI Shapefile with bbox pre-filtering."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        _validate_zip_members(zf)
        shp_names = [n for n in zf.namelist() if n.lower().endswith(".shp")]
        if member_prefix:
            shp_names = [n for n in shp_names if member_prefix in n]
        if not shp_names:
            raise ValueError(f"No .shp found in {zip_path.name}")
        shp_name = shp_names[0]
        dbf_name = shp_name[:-4] + ".dbf"
        if dbf_name not in zf.namelist():
            raise ValueError(f"Missing companion .dbf for {shp_name}")

        with zf.open(shp_name, "r") as shp_f, zf.open(dbf_name, "r") as dbf_f:
            file_header = shp_f.read(100)
            if len(file_header) < 100:
                return
            dbf_iter = _iter_dbf_records(dbf_f)  # type: ignore[arg-type]
            for attrs in dbf_iter:
                rec_hdr = shp_f.read(8)
                if len(rec_hdr) < 8:
                    break
                _rec_num, content_words = struct.unpack(">ii", rec_hdr)
                payload = shp_f.read(content_words * 2)
                if attrs.get("__deleted__") or len(payload) < 4:
                    continue
                (shape_type,) = struct.unpack_from("<i", payload, 0)
                if shape_type == 0:
                    continue
                if bbox_filter is not None and len(payload) >= 36:
                    rec_bbox: BBox = struct.unpack_from("<dddd", payload, 4)
                    if not _bboxes_intersect(rec_bbox, bbox_filter):
                        continue
                geom = _parse_poly_geometry(shape_type, payload)
                if geom is not None:
                    yield attrs, geom


def load_geojson_features(path: Path) -> list[tuple[dict[str, Any], Any]]:
    """Load GeoJSON FeatureCollection as (properties, shapely_geometry) pairs."""
    import json

    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[tuple[dict[str, Any], Any]] = []
    for feat in raw.get("features", []):
        geom_obj = feat.get("geometry")
        if not geom_obj:
            continue
        out.append((feat.get("properties") or {}, shape(geom_obj)))
    return out

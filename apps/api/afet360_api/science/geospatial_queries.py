"""Shared PostGIS expressions for bounded research grid operations."""

ASSOCIATION_VERSION = 2

FULL_SQUARE = """
ST_MakeEnvelope(g.origin_x_m+c."column"*g.cell_size_m,
    g.origin_y_m+c."row"*g.cell_size_m,
    g.origin_x_m+(c."column"+1)*g.cell_size_m,
    g.origin_y_m+(c."row"+1)*g.cell_size_m, g.projected_srid)
"""

# Sub-micrometre snapping stabilizes forward/inverse round trips at grid lines.
# AOI membership remains an exact cover in the stored source CRS.
POINT_ASSIGNMENT = """
CROSS JOIN LATERAL (
    SELECT ST_Covers(r.geometry, p.location) AS inside,
           ST_Transform(p.location, g.projected_srid) AS projected
) location
CROSS JOIN LATERAL (
    SELECT floor((round(ST_X(location.projected)::numeric, 6)-g.origin_x_m)/g.cell_size_m) AS col,
           floor((round(ST_Y(location.projected)::numeric, 6)-g.origin_y_m)/g.cell_size_m) AS row
) owner
LEFT JOIN LATERAL (
    SELECT c.id
    FROM science.spatial_cells c JOIN science.grid_cell_metrics m ON m.cell_id=c.id
    WHERE location.inside AND c.grid_id=g.id
      AND c."column" BETWEEN owner.col-1 AND owner.col+1
      AND c."row" BETWEEN owner.row-1 AND owner.row+1
      AND ((c."column"=owner.col AND c."row"=owner.row
            AND ST_DWithin(m.clipped, location.projected, 0.000001))
           OR ST_Covers(c.geometry, p.location)
           OR ST_DWithin(m.clipped, location.projected, 0.000001))
    ORDER BY (c."column"=owner.col AND c."row"=owner.row) DESC, c."row", c."column"
    LIMIT 1
) assigned ON true
"""

ASSIGNMENT_STATUS = """
CASE WHEN NOT location.inside THEN 'OUTSIDE_AOI'
     WHEN assigned.id IS NULL THEN 'BOUNDARY_TIE' ELSE 'ASSIGNED' END
"""


def geojson(geometry: str) -> str:
    """Render trusted SQL expressions as right-hand-rule, two-dimensional RFC 7946 geometry."""
    return f"ST_AsGeoJSON(ST_ForcePolygonCCW({geometry}), 15, 0)::jsonb"

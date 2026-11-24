"""Run version, geospatial and role checks as the application identity."""
import json

import psycopg
from sqlalchemy.engine import make_url

from afet360_api.config import get_settings


def main() -> None:
    url = make_url(get_settings().database_url.get_secret_value())
    with psycopg.connect(
        host=url.host, port=url.port, dbname=url.database, user=url.username,
        password=url.password, connect_timeout=3, options="-c statement_timeout=3000",
    ) as connection, connection.cursor() as cursor:
        cursor.execute("""
            SELECT 1, current_setting('server_version'), PostGIS_Full_Version(),
                current_setting('server_encoding'), current_setting('TimeZone'),
                ST_SRID(ST_SetSRID(ST_MakePoint(28.36, 37.22), 4326)),
                ST_AsText(ST_SetSRID(ST_MakePoint(28.36, 37.22), 4326)),
                ST_Distance(ST_GeomFromText('POINT(0 0)',4326), ST_GeomFromText('POINT(1 0)',4326)),
                ST_Distance(ST_GeogFromText('SRID=4326;POINT(0 0)'), ST_GeogFromText('SRID=4326;POINT(1 0)')),
                (SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname=current_user),
                has_schema_privilege(current_user, 'public', 'CREATE')
        """)
        row = cursor.fetchone()
        assert row is not None
        one, postgres, postgis, encoding, zone, srid, point, degrees, metres, elevated, create = row
        assert one == 1 and postgres.startswith("17.") and 'POSTGIS="3.6.' in postgis
        assert (encoding, zone, srid, point, degrees) == ("UTF8", "UTC", 4326, "POINT(28.36 37.22)", 1.0)
        assert 111_300 < metres < 111_340 and not elevated and not create
        print(json.dumps({
            "select_1": one, "postgres": postgres, "postgis": postgis, "encoding": encoding,
            "timezone": zone, "srid": srid, "point": point, "geometry_degrees": degrees,
            "geography_metres": metres, "app_elevated": elevated, "app_public_create": create,
        }))


if __name__ == "__main__":
    main()

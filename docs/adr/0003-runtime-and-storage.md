# ADR 0003 — Python, coğrafi depolama ve Windows

**Durum** Önerildi.

Python 3.12 x64 hedefi, proje venv ve lock. Bu bilgisayarda Python 3.14.10 tespit edildi. PyPI uyumluluk taramasında Rasterio 1.4.4, Shapely 2.1.2, PyProj 3.7.2, NumPy 2.4.2, SciPy 1.17.0, scikit-learn 1.8.0, PyArrow 23.0.1, Pandas 3.0.1 ve psycopg-binary 3.3.3 için Windows x64 cp312 veya uyumlu ABI tekerleği görüldü. FastAPI 0.135.1, Pydantic 2.12.5, GeoPandas 1.1.2, Xarray 2026.2.0 ve Alembic 1.18.4 saf Python dağıtımı sunuyor. Pydantic Core 2.41.5 ve Pyogrio 0.12.1 Windows x64 cp312 tekerlekleri de doğrulandı. SciPy ve Rasterio NumPy sürüm aralıkları örnek NumPy 2.4.2 ile örtüşüyor. Bunlar metadata örnekleri. Phase 1 editör/UI/API çözümlemesi ve Phase 3 native import/IO smoke kurulum uyumunun kapısıdır.

PostgreSQL 17 ve PostGIS 3.6 aday sürüm hattı. Geometri ve küçük metaveri DB'de, büyük raster, sahne ve model çıktıları ayrı yerel disk kökünde. Parquet tabular deney, GeoParquet vektör analiz, COG uzamsal ve range okunabilir raster içindir. S3 uyumlu depo çok kullanıcı, uzaktan artifact veya yaşam döngüsü gereksiniminde. Ham veri ve model blob'u DB'ye konmaz.

Rasterio, Shapely, PyProj, GeoPandas, NumPy ve Xarray araçları görevlerine göre seçilir. Gerekli GDAL driver, GDAL/PROJ veri dizini, geotiff sürücüsü ve CRS dönüşümü bilinen fixture ile doğrulanır. Rasterio wheel'leri her opsiyonel GDAL driver ve harici ortam kombinasyonunu kapsamaz. GDAL Python binding Phase 3'te zorunlu değil. System GDAL ile rastgele PATH karıştırılmaz. Gerekirse WSL2/Linux reproducible image veya ayrı conda-forge ortamı değerlendirilir.

Docker Compose hedefi ve native PostGIS seçeneği [altyapı ADR'sinde](0005-operations-and-tests.md). [PostGIS image](https://github.com/postgis/docker-postgis) · [Rasterio wheel metadata](https://pypi.org/project/rasterio/1.4.4/#files) · [Rasterio kurulum](https://rasterio.readthedocs.io/en/stable/installation.html) · [GeoParquet](https://geoparquet.org/) · [COG](https://docs.ogc.org/is/21-026/21-026.html)

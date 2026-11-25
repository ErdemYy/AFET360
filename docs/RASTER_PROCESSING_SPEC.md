# Raster işleme ve COG teknik şartnamesi

`afet360_api.terrain.processing` modülü ham paftalardan deterministik bilimsel topografya katmanları üretir:

1. **Mosaic (`build_mosaic`):** CRS uyumluluğu doğrulanmış 6 ham pafta `rasterio.merge.merge` ile birleştirilir (`10.800 × 7.200`, `EPSG:4326`, `float32`, `NoData = -9999.0`). Eksik boşluklar otomatik doldurulmaz.
2. **Metrik yeniden projeksiyon (`reproject_to_metric_grid`):** Phase 3A çalışma CRS'i **`EPSG:32635`** (UTM 35N) üzerinde `30,0 m` piksel boyutuna ve piksel katlarına hizalı deterministik origin'e (`floor(minx/30)*30`, `ceil(maxy/30)*30`) **bilinear** resampling ile aktarılır. Yatay projeksiyon dikey datum dönüşümü değildir; `VERTICAL_DATUM=EGM2008` metadata etiketi korunur.
3. **Kenar tamponu (Halo):** Türev çekirdeklerinin AOI sınırında yapay uçurum üretmemesi için yeniden projeksiyon AOI etrafında `4` piksel (`120 m`) tamponla yapılır; türevler tamponlu raster üzerinde `512 × 512` pencereler ve 1 piksellik halo ile hesaplanır.
4. **AOI maskeleme (`apply_aoi_mask`):** Türevler hesaplandıktan sonra onaylı Muğla AOI v1 (`EPSG:32635`) geometrisi **`PIXEL_CENTER_IN_CLIPPED`** (`all_touched=False`) kuralıyla uygulanır. Doğrulanmış kara/deniz maskesi olmadığından çıktılar `land-only` olarak etiketlenmez; kıyı/denizdeki geçerli `0 m` değerleri NoData ile karıştırılmaz.
5. **COG üretimi ve doğrulama (`write_cog`, `validate_cog`):**
   - GDAL `COG` sürücüsü, `256 × 256` iç bloklama, kayıpsız `DEFLATE` sıkıştırma (`PREDICTOR=YES` float katmanlarda), `AUTO` overview piramitleri (`[2, 4, 8, 16, 32]`).
   - Overview resampling: Elevation, Slope ve Hillshade için `AVERAGE`; **Aspect için `NEAREST`** (dairesel açılarda doğrusal ortalama yapılmaz).
   - `validate_cog` yalnızca `.tif` uzantısına bakmaz; `GTiff` sürücüsü, iç bloklama, sıkıştırma, `IMAGE_STRUCTURE.LAYOUT=COG`, overview varlığı, CRS ve sonluluk (`isfinite`) kontrolü yapar.
6. **Deterministik kimlik:** Konteyner bayt hash'i (`file_sha256`) ile bilimsel dizi + transform + CRS + NoData hash'i (`content_sha256`) ayrı saklanır. Muğla çevrimdışı tekrar üretiminde 4 COG'un hem `file_sha256` hem `content_sha256` değerleri birebir eşleşmiştir.

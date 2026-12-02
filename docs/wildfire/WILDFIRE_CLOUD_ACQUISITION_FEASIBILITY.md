# AFET360 — Bulut Veri Edinimi Fizibilitesi ve Bilimsel Transfer Optimizasyonu

## 1. Sorun Tanımı

Muğla AOI v1 (`229` primary 10 km / `813` sensitivity 5 km hücre) için kalan gerçek Phase 4A veri edinimi tahmini **`1.421,63 GiB`** (~`1,39 TiB`) ham uydu/NWP transferi gerektirmektedir (bunun `1.397,69 GiB` bölümü 8.193 VIIRS granül çiftidir). Ev/kişisel internet bağlantısında bu hacim hem çok yavaştır hem de uzun süreli yerel kesintilere açıktır. Oysa ham VIIRS HDF5/NetCDF dosyaları işlendikten sonra Muğla AOI v1 için üretilen kalıcı bilimsel çıktı yalnızca **kilobayt/megabayt** düzeyindedir (ör. `14` çift `2,396 GiB -> 109,94 KiB`).

## 2. Bilimsel Kapsamdan Ödün Vermeden Transfer Optimizasyonu Araştırması

| Yöntem | Güncel Resmî Durum | AFET360 VIIRS (`VJ114IMG`/`VNP14IMG`/`VJ103IMG`) ve `VNP13A1` İçin Etki |
| --- | --- | --- |
| **NASA Earthdata Cloud Direct S3 (`us-west-2`)** | Resmî olarak yalnızca **AWS `us-west-2` (Oregon)** bölgesindeki hesaplama ortamlarından geçerlidir. LAADS (`data.laadsdaac.earthdatacloud.nasa.gov/s3credentials`) ve LP DAAC (`data.lpdaac.earthdatacloud.nasa.gov/s3credentials`) ayrı 1 saatlik geçici STS kimlikleri üretir (`earthaccess` destekli). | AWS `us-west-2` dışında (ev PC, Colab, Kaggle) **doğrudan `s3://` erişimi çalışmaz**; HTTPS akışı zorunludur. `us-west-2` üzerinde çalışan veri-yakın (data-proximate) ortamda ise egress maliyeti sıfıra yakın ve yüksek bant genişliği potansiyeli vardır (gerçek hız pilotla ölçülmelidir). |
| **NASA Harmony Spatial/Variable Subsetting** | Önceki Phase 4A-R2 denetiminde 7/7 VIIRS ürününde `spatial_subsetting=false` olduğu doğrudan doğrulanmıştır. | Bu sonuç sorgulanmadan değiştirilmez: VIIRS swath fire mask + geolocation ürünleri için Harmony sunucu tarafı mekânsal kesme **mevcut değildir**. |
| **HTTP Range / HDF5 Chunk Erişimi** | HDF5 sıkıştırma ve iç dizin yapısı (swath geolocation + fire mask katmanları) ürün bazında değişir; tüm gerekli katmanların (lat/lon, fire mask, bow-tie, QA) kısmi Range okumayla bilimsel doğrulukla çözülebildiği **henüz kanıtlanmamıştır**. | Kanıtlanmadan transfer tasarrufu iddiasında bulunulmaz; güvenli varsayılan, bulut geçici diskine tam granül indirip doğruladıktan sonra anında silen streaming mimarisidir. |
| **FIRMS Hotspot Noktalarının Coverage Yerine Kullanılması** | **KESİNLİKLE YASAKTIR.** | FIRMS yalnızca pozitif tespit noktalarıdır; açık gökyüzü gözlem fırsatı (clear-sky coverage mask) yerine konulamaz. |
| **Bulutta İşleyip Küçük İşlenmiş Paket (Bundle) İndirme** | **Kanıtlanmış en yüksek pratik kazanç.** | Yerel bilgisayara indirilecek hacim `~1,4 TiB` yerine birkaç yüz MiB düzeyine iner; bilimsel kalite (`229/813` grid, `EPSG:32635`, `24/48/72h`) birebir korunur. |

## 3. Bilimsel Eşdeğerlik ve Sınırlar

- Bulut ortamının yerel bilgisayardan daha hızlı olduğu **ölçülmeden** kesin hız veya `1,4 TiB` bitiş süresi garanti edilmez.
- Gerçek throughput, RAM, geçici disk ve Earthdata doğrulama davranışı önce kullanıcı onaylı **küçük gerçek pilot** (`3–5` çift, `<= 1 GiB`, `<= 15 dk`) ile ölçülecektir.

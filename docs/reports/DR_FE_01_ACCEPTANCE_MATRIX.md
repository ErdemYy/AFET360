# DR-FE-01 · Kabul matrisi

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`.

| Rota | Sunulan kapsam | Sınır |
|---|---|---|
| /drought | Gösterge kayıt sayıları, kapsam ve model durumu | Dolu gerçek seri yok |
| /drought/atlas | İl dizini, havza ve grid seçimi, alan dağılımı | İl poligonu yok, havza listesi 503, grid boş |
| /drought/meteorological | SPI V2, anomali, kalite, epizot | Şiddet uç noktasında sürüm filtresi yok |
| /drought/evapotranspiration | ET₀, PEV, su dengesi, SPI ve SPEI | Aylık yaklaşım |
| /drought/soil-moisture | L1–L4, kök bölgesi ve SSMI | Saha ölçümü değil |
| /drought/vegetation | MODIS ürünleri, NDVI, EVI, VCI, TCI ve VHI | Beş pilot bölge |
| /drought/hydrological | SRI, akış, kar ve JRC | Debi ve baraj hacmi çıkarılamaz |
| /drought/compound | İkili ve üçlü durum, uyum ve duyarlılık | Olasılık yorumu yapılamaz |
| /drought/flash-drought | Pentad, pilot, EDDI ve SESR | Günlük edinim doğrulanmadı |
| /drought/impacts | Kaynak, tarım, su ve ekonomi | Ulusal tahıl serisi nedensellik sağlamaz |
| /drought/forecasts | Ayrı deney kimlikleri ve doğrulama ölçütleri | SEAS5.1 edinilmedi, kalibrasyon kapalı |
| /drought/readiness | Katalog, edinim, sürüm, kalite ve strict-as-of | assets varsayılan sorgusu 503 |

Gerçek boş DB, statik katalog, erişim kesintisi ve yeniden deneme test edildi. Dolu SPI ve sağlayıcı kuyruğu yalnız Playwright fixture ile sınandı. PARTIAL, AUTH_REQUIRED, REQUEST_NOT_SUBMITTED, STALE_DATA ve SUPERSEDED_REVISION durumlarının ayrı uçtan uca senaryoları NOT_RUN. Gerçek dolu havza, grid, tahmin ve tarım serileriyle bilimsel karşılaştırma NOT_RUN.

Görsel kabul tablodaki 12 rotanın tamamını kapsar. Teknik sınırlamalar açık kalır. Başka faz başlatılmadı. Graphify `NOT_RUN`.

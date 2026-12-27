# Deprem atlası katman sözleşmesi

| Katman | Gerçek girdi | Anlam |
| --- | --- | --- |
| Araştırma kapsamı | /aois WGS84 sınırları | Araştırma kutusu |
| Olaylar | /canonical-events, snapshot ve uzlaştırma çalıştırması | Gerçek episantr. Daire boyutu büyüklük. |
| Renk modu | Derinlik, oluşum zamanı, büyüklük veya tercih edilen kaynak | Her modun ayrı lejantı var. Bilinmeyen büyüklük için kalın çeper. |
| Görsel küme | Kümelendirilmiş MapLibre GeoJSON source | Yüklenen olayların görüntüleme grubu ve kapsamı |
| Faylar | /faults/datasets ve /faults/geojson AOI bbox | GEM GAF-DB, CC BY-SA 4.0, gerçek yüzey geometrisi |
| Altlık | OpenFreeMap, OpenStreetMap, OpenMapTiles | Onaylı Ana Harita stilleri ve nötr kesinti görünümü |
| Arazi | Mevcut Terrarium manifesti ve tile yolu | Kesişen DISPLAY_READY varlığında 3B, yüzeye izdüşen episantr |

Fay bbox filtresi veri seti ve araştırma kapsamına uygulanır. Olay rotası viewport bbox, filtreli toplam veya histogram sağlamaz. İzole EQ-7R arşivi arazi için NOT_GENERATED döndürüyor. Bu ortamda 3B kapalıdır. Yeni bilimsel veri edinimi yapılmadı.

[MapLibre katmanları](../../apps/web/app/earthquake/atlas/atlas-map.tsx) · [Veri şemaları](../../apps/web/lib/earthquake-atlas.ts)

# AFET360 — TSUNAMI-1 Boğaz ve Yakın Kıyı Çözünürlük Yeterliliği Raporu (`TSUNAMI_1_NEARSHORE_RESOLUTION_REPORT.md`)

**Motor:** `apps/api/afet360_api/tsunami/raster_qa.py` (`evaluate_nearshore_strait_adequacy`)  
**Kriter:** Dar bir kanalın hidrodinamik olarak geometrik çözülebilmesi için en dar kesitte en az `10` enine grid hücresi gerekir; liman, dalgakıran ve kıyı su basması için `< 10 m` çok-ışınlı batimetri ve çıplak arazi LiDAR DTM zorunludur.

## 1. Geometrik Yeterlilik Değerlendirmesi

| Özellik / Geçit | En Dar Genişlik (m) | Etkin Grid Aralığı (m) | Enine Yaklaşık Hücre | Yeterlilik Statüsü | Liman / Su Basması Hazır mı? |
| --- | --- | --- | --- | --- | --- |
| İstanbul Boğazı — GEBCO 15s | `700 m` | `349,0 m` | `2,01` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |
| İstanbul Boğazı — EMODnet 2024 | `700 m` | `87,0 m` | `8,05` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |
| Çanakkale Boğazı — GEBCO 15s | `1.200 m` | `354,0 m` | `3,39` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |
| Çanakkale Boğazı — EMODnet 2024 | `1.200 m` | `89,0 m` | `13,48` | `GEOMETRICALLY_RESOLVED_CHANNEL_ONLY` | `false` |
| İzmir İç Körfez / Liman — GEBCO 15s | `500 m` | `364,0 m` | `1,37` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |
| İzmir İç Körfez / Liman — EMODnet 2024 | `500 m` | `91,0 m` | `5,49` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |
| Sığacık / Bodrum Marina Girişi — EMODnet 2024 | `150 m` | `93,0 m` | `1,61` | **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** | `false` |

Sonuç: GEBCO ve EMODnet derin havza/kıta sahanlığı taraması için uygundur; İstanbul Boğazı, limanlar, marinalar ve kıyı su basması modellemesi için **`INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`** statüsü geçerlidir.

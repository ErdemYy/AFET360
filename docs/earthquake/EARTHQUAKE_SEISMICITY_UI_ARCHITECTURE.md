# Sismisite Laboratuvarı

`/earthquake/seismicity` aynı araştırma üst çubuğunu, gezinmeyi ve tema tercihlerini kullanır. İlk çalışma seçenekleri `analytics/runs` üzerinden gelir. Seçili veri kesiti URL ile, çalışma kimliği hem seçiciyle hem kaynak paneliyle görünür. Seçim değiştiğinde önceki bileşen ağacı kaldırılır ve istekleri iptal edilir. Run kimliği, snapshot, AOI ve gerektiğinde büyüklük ailesi yanıtla karşılaştırılır.

| Alan | Salt okunur uç ve kapsam |
| --- | --- |
| Büyüklük–frekans | `analytics/magnitude-frequency`, seçili run. Pozitif sayılar logaritmik eksende. |
| Gutenberg–Richter | `analytics/gutenberg-richter`, seçili run. Aki–Utsu ve kayıtlı %95 güven aralıkları. Tinti–Mulargia, alan gerçek API yanıtında varsa gösterilir. |
| Mc karşılaştırması | `analytics/completeness`, seçili run. Edinim tabanı, tahmin, etkin eşik, sansür, geçerlilik ve belirsizlik ayrı. |
| Mekânsal Mc | `analytics/completeness/spatial`, seçili run. Kalıcı hücre sınırlarından WGS84 poligonları. |
| Zamansal Mc | `analytics/completeness/temporal`, aynı snapshot, AOI ve büyüklük ailesi. Kayıtlı dönemler, kesintisiz seri varsayımı olmadan gösterilir. |
| Derinlik, oran ve süre | `analytics/depth-distribution`, `analytics/seismicity-rate`, `analytics/inter-event-time`. Seçili run. |

Koşullu Gutenberg–Richter çizgisi `N(M≥m) = 10^(a_cumulative − b×m)` ifadesini kullanır. Çizgi kayıtlı Aki–Utsu parametreleriyle, kayıtlı Mc eşiği üstünde ve gözlenen MFD dilimleri arasında çizilir. Bölgesel tehlike, geleceğe dönük olay oranı ve tahmin üretmez. %95 olay ve blok bootstrap aralıkları ayrı gösterilir. EQ-H2 kısmi destektedir.

Sismisite oranı kayıtlı yıllık dönem maruziyetiyle gösterilir. Artçı dizileri örneklemdedir. Sabit, eksik ve sabitleme niteliği bilinmeyen derinlik sayıları ayrıdır. ISC bülten gecikmesi 2023–2026 kapsamını etkiler. Koordinat, zaman, lisans ve yöntem kaynağı kayıtlı provenans alanlarıyla izlenir.

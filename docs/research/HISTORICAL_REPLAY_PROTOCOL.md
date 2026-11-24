# Historical Replay protokolü

| Kip | Girdi seçimi | Çıktı |
| --- | --- | --- |
| Retrospective Research Mode | Sürümlü reanalysis, doğrulanmış post-event ürün ve gözlem açıklayıcı kovaryat olabilir | Tanımlayıcı olay anlatımı ve geçmiş veriye uyum. Operasyonel skor için kullanılmaz. |
| Forecast-Time Evaluation Mode | İhraç anı için as-of proof, run/version, yalnız önceki model eğitimi ve önceden kilitli eşik | Gerçek koşu arşivine dayalı karşı-olgusal replay. Daha önce gerçekten yayınlanmış ledger girdisi ayrı gösterilir. |

Olay seçimi, bölge ve issue time UTC kilitlenir. Live API son sürümü arşivin yerine kullanılmaz. Kaynak proof eksikse no replay/INSUFFICIENT_DATA. İleriye dönük kanıt kaydına yazma yetkisi yok. Sonraki olgun etiket sistemi yalnız okuyucu ve versioned overlay'dir.

Zaman çizelgesi her zaman ihraç, ilk uygun alarm, gözlem edinimi, yayın/gecikme, model/version, kapsama ve belirsizlik verir. Lead-time, ilk geçerli uyarıdan ilk VIIRS edinimine göre. Küme bazlı tekilleştirme ile yanlış alarm/kaçırma, bilinmeyen etiket sayısı ayrı. Aynı olay için alarm tekrarları alarm yükünde raporlanır. [As-of seçim](FORECAST_TIME_INTEGRITY.md) · [İleriye dönük doğrulama](PROSPECTIVE_VALIDATION.md)

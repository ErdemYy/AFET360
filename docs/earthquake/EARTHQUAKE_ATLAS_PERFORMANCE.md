# Deprem atlası performans yaklaşımı

MapLibre worker ve GPU katmanları olayları, fayları ve gösterim kümelerini çizer. DOM olay listesi artımlı açılır. API filtre değişiminde yaklaşık 280 ms beklenir. Her ek sayfa kullanıcı eylemiyle tek çağrı yapar. Snapshot, filtre ve seçim değişimleri önceki istekleri iptal eder. Görsel durumun ayırt edilmesi için sorgu ve uzlaştırma kimlikleri kontrol edilir.

Sorgu başına tarayıcıda 1.500 olay, istek başına 100 olay ve AOI için en çok 500 fay geometrisi bulunur. Paginasyon sınırı bilimsel tamlık anlamına gelmez. Arka planda olay yenileme döngüsü yoktur.

Ölçüm, çalışma ortamı ve kullanılan harita altlığıyla birlikte raporlanır. Yerel makinede gözlenen süreler saha performansı veya FPS garantisi oluşturmaz.

[Performans ve QA](../reports/EQ_8B_REPORT.md) · [Sayfalama testi](../../apps/web/e2e/earthquake-atlas.spec.ts)

# Belirsizlik, kalibrasyon ve tahminden kaçınma

Olay olasılığı, tanımlı hücre ve ufukta gözlenebilir yeni kümenin olasılığıdır. Model güveni, kalite skoru, ensemble dağılımı ve OOD skoru ayrı alanlarda. FWI bir tehlike endeksi olarak kalır. FWI'ye train/validation ile uydurulan dönüşüm, karşılaştırma için ayrı referans olasılığıdır.

- H2/H3 için ham skor, sigmoid/Platt ve yeterli bağımsız pozitif olduğunda isotonic kıyaslanır. Split, skor dönüşümü, uyum ve kesim sabitlenir. Reliability, Brier, log loss, ECE bin sayısı ve örnek sayıları ve blok bootstrap CI gösterilir. İzotonik basamakların nadir sınıfta aşırı uyumu kontrol edilir.
- Ölçüm/girdi belirsizliği veri kapsama, ürün varyasyonu ve eksiklik senaryosuyla. Model belirsizliği eğitim-sezon blok bootstrap, birden çok seed/ensemblenin anlaşmazlığıyla. OOD için alan uygunluğu, robust eğitim özellik uzaklığı/quantile taşması; model dışındaki fayda tahmin ve kapsama ile ölçülür.
- Kural tabanlı zorunlu kaçınma: eksik kritik NWP/run kanıtı, stale veri, coverage/doğrulama kalite kapısı veya görünmeyen koordinat yönünden destek yetersizliği. Etiket gözlem kapsaması, ihraç anında yalnız öngörülebilir uydu geçiş fırsatıyla kullanılabilir. Gelecekteki gerçekleşmiş bulut maskesi giriş olamaz.
- H3 sıralı kaçınma skoru için uncertainty/OOD kalibrasyon veri setinde. Uygulanabilirlik adayı olarak kapsam tabanı %80 ve risk değişimi önceden belirlenebilir. Aynı eşik ve aynı kabul edilen örneklerde FAR/FPR, kaçırılan olay ve sınıf bazlı tahmin kapsamı kıyaslanır. Tüm hedef evrenindeki uyarısız olay payı ayrıca, böylece zor örnekleri atmak başarıyı yapay iyileştirmez.
- Conformal yalnız değiştirilebilirlik veya savunulabilir, ölçülmüş covariate-shift ağırlıkları gibi koşullarda. Mekân/zaman bağımlılığında block/group yöntemi ve ampirik kapsama hesaplanır. Teorik kapsam garantisi yeni bölge veya iklim rejimine taşınmaz.

Tahmin ekranına gelecekte `PREDICTED / ABSTAINED / INSUFFICIENT_DATA`, gerekçe, model sürümü ve horizon eklenecek. [Kalibrasyon](https://proceedings.mlr.press/v70/guo17a.html) · [Selective classification](https://arxiv.org/abs/1705.08500)

# ADR 0011 — Sel ve Taşkın Modülü Ulusal Hidrolojik Mimarisi

- **Durum:** Önerildi (Phase FL-0 — Kullanıcı kabulü beklenir)
- **Tarih:** 12 Aralık 2026
- **Kapsam:** AFET360 Modül 03 (`afet360_api.flood`)

## Bağlam

AFET360 Sel ve Taşkın Modülü Türkiye'nin 81 ilini kapsayacak biçimde tasarlanmaktadır. Ancak taşkın fiziği idari il sınırlarını değil topoğrafik su bölümü çizgilerini ve memba-mansap drenaj ağını izler.

## Karar

1. Sel modülünün birincil mekânsal omurgası **hidrolojik hiyerarşi** olacaktır:
   `Türkiye → Nehir Havzası (SYGM 25 Havza) → Alt Havza (HydroBASINS L7–L8) → Su Toplama Alanı (L9–L12) → Akarsu Kolu (HydroRIVERS / MERIT Hydro) → Analiz Alanı`.
2. 81 il ve ilçe sınırları yalnız filtreleme, raporlama ve maruziyet toplulaştırma için çapraz ilişkisel (`crosswalk`) katman olarak tutulur.
3. Sınır aşan havzalar (`Meriç–Ergene`, `Asi`, `Fırat–Dicle`, `Çoruh`, `Aras`) `transboundary_dependency` bayrağıyla, baraj regülasyonlu havzalar `regulated_basin` bayrağıyla açıkça etiketlenir.
4. Mimari ulusal ölçekte kurulurken ilk gerçek veri doğrulaması 4 tamamlayıcı bilimsel pilot havzada (Batı Karadeniz/Ezine-Bartın, Meriç–Ergene, Batı Akdeniz/Antalya-Muğla, Doğu Karadeniz/Seyhan) yürütülür.

## Sonuçlar

- Model doğrulamasında havza-bazlı blok bölünme (leave-basin-out) doğal olarak uygulanabilir.
- SYGM 25 havza ↔ HydroBASINS topolojik eşlemesi FL-1'de deterministik bir geçiş tablosu gerektirir.

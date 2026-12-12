# AFET360 — Sel ve Taşkın Modülü Vizyonu (Modül 03)

**Sürüm:** 1.0 (Phase FL-0 Temel Belgesi)  
**Tarih:** 12 Aralık 2026  
**Durum:** `READY_FOR_REVIEW` (FL-0 tasarım ve araştırma temeli; FL-1 onayı beklenmektedir)  
**Bağlı Platform:** AFET360 Ulusal Çoklu Afet Bilimsel Araştırma Platformu  
**Sorumlu Modül:** `03 — Flood and Inundation` (`afet360_api.flood`)

---

## 1. Platform İçindeki Konum ve Amaç

AFET360 uzun vadede Türkiye'nin 81 ilini kapsayan on bağımsız bilimsel afet araştırma modülünü (01 Orman Yangını, 02 Deprem, **03 Sel ve Taşkın**, 04 Heyelan, 05 Kuraklık, 06 Şiddetli Hava ve Fırtına, 07 Çığ, 08 Tsunami, 09 Sıcak Hava Dalgası, 10 Don ve Aşırı Soğuk) ortak bir modüler monolit, ortak köken (provenance) ve ortak bilimsel doğrulama ilkeleri altında birleştirmeyi hedefler.

**Modül 03 (Sel ve Taşkın)** bir demo ya da tek seferlik pano değildir; AFET360 platformunun kalıcı, tekrarlanabilir, akademik ve mühendislik standartlarında bir **Türkiye Ulusal Sel ve Taşkın İstihbarat ve Bilimsel Araştırma Modülü**dür.

### Temel Hedefler
1. **Hidrolojik Temelli Ulusal Mimari:** Türkiye'nin 81 ilini ve Tarım ve Orman Bakanlığı Su Yönetimi Genel Müdürlüğü'nün (SYGM) resmî **25 nehir havzasını** kapsayan, yönetsel sınırlarla hidrolojik sınırları (havza → alt havza → su toplama alanı → akarsu kolu → analiz alanı) birlikte yöneten ulusal veri ve analiz omurgası kurmak.
2. **Bilimsel Ayrışma ve Dürüstlük:** Tarihsel gözlem, mevcut gözlem, mekânsal duyarlılık (susceptibility), geriye dönük yeniden yapılandırma (retrospective reanalysis), model öngörüsü, olasılıksal öngörü, varsayımsal hidrolik simülasyon ve resmî kamu uyarısı kavramlarını veri sözleşmesi, API ve arayüz katmanlarında kesin biçimde ayırmak.
3. **Verimli ve Sürdürülebilir Veri Mühendisliği:** Muğla orman yangını VIIRS ediniminde yaşanan terabayt ölçekli gereksiz transfer maliyetlerini tekrarlamadan; STAC, Cloud Optimized GeoTIFF (COG), HTTP byte-range, sunucu taraflı alt kümeleme (subsetting) ve ön-işlenmiş resmî ürünler (Copernicus GFM, GloFAS, MERIT Hydro) önceliğiyle çalışmak.
4. **Tekrarlanabilir Bilimsel Araştırma:** Tüm veri kaynakları, sürümler, etiket kuralları, mekânsal-zamansal çapraz doğrulama protokolleri ve belirsizlik ölçümleri deterministik manifestlerle izlenebilir olmak.

---

## 2. Mevcut Modüllerin Korunması ve İzolasyon

- **Orman Yangını (Muğla 2021–2025 tez kapsamı):** Mevcut `AFET360` çalışma ağacındaki WF-4A yerel arşivi, Google Colab üzerinde kullanıcı yönetiminde süren VIIRS edinimi, PR #6, PR #8 ve PR #9 hiçbir şekilde değiştirilmez, kesintiye uğratılmaz veya birleştirilmez.
- **Deprem (EQ-9):** `AFET360-Earthquake` çalışma ağacındaki dondurulmuş ve belgelenmiş sınırlamalarla kabul edilmiş modül (PR #7) korunur.
- **Diğer 7 Afet Modülü:** Heyelan, kuraklık, fırtına, çığ, tsunami (kıyı taşkınından ayrı tutulur), sıcak hava dalgası ve don modülleri bu fazda başlatılmaz.

---

## 3. Faz FL-0 Kesin Sınırı

| FL-0 Kapsamında (Teslim Edilen) | FL-0 Kapsamı Dışında (Yasak) |
| --- | --- |
| İzole worktree (`AFET360-Flood`, `antigravity/flood-fl0-foundation`) | Ulusal toplu veri indirme |
| Depo ve entegrasyon denetimi | Gerçek makine öğrenmesi model eğitimi |
| 51 doğrulanmış kaynakla bilimsel literatür taraması | Operasyonel taşkın uyarısı/tahmini yayımı |
| Taşkın tehlike taksonomisi ve fizibilite sınıflandırması | Tam ölçekli 2B hidrodinamik simülasyon |
| Sınırlı metadata/API erişim probları (29 uç nokta, `122,07 KiB`) | Desteksiz taşkın olasılığı veya derinliği üretimi |
| Makine-okunur ve insan-okunur veri kaynak sicili | Tam frontend ekran uygulaması (Codex FL-9'da) |
| Ulusal coğrafi mimari, pilot havza seçimi ve veri edinim bütçesi | Mevcut yangın/deprem modüllerinde refactoring |
| Hipotezler, model araştırması, etiket/doğrulama/belirsizlik çerçevesi | `main` dalına birleştirme (merge) |
| Backend, PostGIS, API taslağı, Codex frontend handoff, güvenlik & ADR'ler | Kamusal dağıtım (public deployment) |

---

## 4. Kalıcı Ajan Görev Paylaşımı

`AGENTS.md` ve `.agents/rules/afet360-workflow.md` uyarınca:
- **Antigravity:** Bilimsel araştırma, veri mühendisliği, FastAPI backend, PostgreSQL/PostGIS şeması, bilimsel algoritmalar, test, güvenlik ve API sözleşmeleri.
- **Codex:** Profesyonel UI/UX tasarımı, etkileşimli MapLibre haritaları, bilimsel görselleştirme, frontend entegrasyonu, erişilebilirlik ve görsel kabul (FL-9 aşamasında, FL-0'da başlatılmaz).

---

## 5. İlgili Temel Belgeler

- [Ulusal Coğrafi Kapsam](FLOOD_NATIONAL_GEOGRAPHIC_SCOPE.md)
- [Taşkın Tehlike Taksonomisi](FLOOD_HAZARD_TAXONOMY.md)
- [Bilimsel Literatür Taraması](FLOOD_SCIENTIFIC_LITERATURE_REVIEW.md) · [Doğrulanmış Kaynaklar](FLOOD_VERIFIED_REFERENCES.md)
- [Veri Kaynak Sicili](FLOOD_DATA_SOURCE_REGISTRY.md) · [Erişim Fizibilitesi](FLOOD_DATA_ACCESS_FEASIBILITY.md)
- [Uygulama Yol Haritası](FLOOD_IMPLEMENTATION_ROADMAP.md)
- [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [Zaman Semantiği](../TEMPORAL_SEMANTICS.md)

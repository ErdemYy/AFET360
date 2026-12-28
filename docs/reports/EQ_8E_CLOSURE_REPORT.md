# EQ-8E kapanış incelemesi

Kullanıcı Yer Hareketi Araştırmaları ve Bilimsel Kaynak Merkezi’nin görsel teslimini kabul etti. Görsel durum **VISUAL_ACCEPTED**. Teknik ve bilimsel durum **REVIEW_REQUIRED**. [44 maddelik kabul matrisi](EQ_8E_ACCEPTANCE_MATRIX.md)

| Açık başlık | Doğrulanmış sınır |
| --- | --- |
| EQ-8D teknik kapanışı | Güncel holdout ve EQ-8C kalıcı analizleri eksik. |
| EQ-8C geri yükleme | Tam EQ-4/EQ-5 payload’ları ve dört veri bağımlı Edge testi açık. |
| GMM senaryoları | Güncel kalıcı EQ-7R senaryo sayısı sıfır. Eski arşivdeki kimlikler ve parametrik uzaklık alanı güncel sözleşmeyle uyuşmuyor. |
| ESHM20 ve sayısal eğriler | Bir metadata kaydı ve iki PGA referans aşılma tanımı mevcut. TLS zinciri erişimi engelliyor. Sayısal eğri ve mekânsal raster bulunmuyor. |
| Belirsizlik | P16/P84 ve sigma geçerli senaryo girdilerine bağlı. Tarayıcıda grafik davranışı fixture ile doğrulandı. |

Windows Full 19/19 ve Edge EQ-8E 7/7 sonuçları önceki teslim raporunda kayıtlı. Başlangıç referansı `7351115ddf7d533512ec96374b6a141cb16505eb` için Quality CI başarılı. Backend geliştirmeleri ayrı Antigravity onayı bekliyor. [EQ-8E teslimi](EQ_8E_REPORT.md) · [GitHub kalite koşusu](https://github.com/ErdemYy/AFET360/actions/runs/46934935978)

> **EQ-BE1 Teknik Kurtarma Güncellemesi (3 Aralık 2026):** `3` EQ-7R ASB14 GMM senaryosu (`2` örnekleyici + `1` fail-closed) ve `1` ESHM20 dataset + `2` PGA aşılma tanımı kalıcı DB'ye aktarıldı (`hazard_records` SHA-256 EQ-7R ile birebir). EFEHR `BLOCKED_TLS_CHAIN` ve sayısal ESHM20 eğri/raster sınırı EQ-BE3 kapsamında korunur. [GMM Raporu](../earthquake/EARTHQUAKE_GMM_RECOVERY_REPORT.md)

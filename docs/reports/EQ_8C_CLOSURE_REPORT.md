# EQ-8C nihai kapanışı

2 Aralık 2026 · **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS**.

Kullanıcı Sismisite ve Mekânsal Kümelendirme ekranlarının görsel teslimini onayladı. Mevcut teknik kapsamı ve matristeki açık sınırlamaları ayrıca kabul etti.

İnceleme referansı `e00a3e96e56a6d3baf8ab78d4362f4c38bb1c5f8` üzerinde Review CI başarılı. PR #7 açık ve taslak durumda. Önceki yerel doğrulama Windows Full 19/19, Pytest 262/262, Vitest 21/21, platform Playwright 3/3 ve deprem Playwright 13/13 (8 canlı, 5 ağ fixture) sonuçlarını kaydetti. Gitleaks 0 bulgu, bağımlılık denetimi PASS. Backend freeze kaynakları korundu. [Review CI](https://github.com/ErdemYy/AFET360/actions/runs/46886256530) · [Yerel teslim ve kanıtlar](EQ_8C_REPORT.md)

Tinti–Mulargia, çok pencereli zamansal Mc, bilimsel üye ve gürültü geometrileri, küme derinliği ve fay ayrıntıları, yaklaşık HDBSCAN ve ikinci fay null modeli açık kalır. Erişilebilirlik ve performans maddeleri kısmi kapsamda kabul edildi. Fiziksel cihaz, ekran okuyucu, bağımsız WCAG veya yayın performansı testi yapılmadı. [Kabul matrisi](EQ_8C_ACCEPTANCE_MATRIX.md) · [Backend devri](../earthquake/EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md)

Bağımsız bilimsel yeniden doğrulama bu kapanışta yapılmadı. Kullanıcı EQ-8D başlangıcını onayladı.

> **EQ-BE1 Teknik Kurtarma Güncellemesi (3 Aralık 2026):** Kalıcı Docker volume (`afet360_eq_runtime_pgdata`) ve EQ-4/EQ-5 tam kayıtları geri yüklendi; önceden engelli 4 EQ-8C canlı Edge testi mevcut frontend ile **4/4 PASS** (birleşik Edge **28/28 PASS**) verdi. P1 uzantıları (Tinti–Mulargia, çok pencereli zamansal Mc, yaklaşık HDBSCAN, üye geometrileri, ikinci null model) EQ-BE2 kapsamındadır. [EQ-BE1 Raporu](EQ_BE1_REPORT.md)

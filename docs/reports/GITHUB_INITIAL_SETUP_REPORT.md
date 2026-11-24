# AFET360 GitHub ilk kurulum raporu

**24 Kasım 2026 · Europe/Istanbul**

GitHub CLI oturumunun sahibi **ErdemYy** olarak doğrulandı. Önceki lookup HTTP 404 döndürdü. **[ErdemYy/AFET360](https://github.com/ErdemYy/AFET360)** boş ve **PRIVATE** oluşturuldu. Son REST doğrulaması `private=true`, `visibility=private`. Tanımlanan 15 konu eklendi. GitHub Pages kapalı. Yerel Git kimliği ve commit geçmişi korundu.

| Alan | Sonuç |
| --- | --- |
| Git / GitHub CLI | 2.56.1.windows.1 / 2.105.0 |
| Varsayılan dal ayarı | `main` |
| İlk push öncesi uzak dal sayısı | 0 |
| Yerel origin | `https://github.com/ErdemYy/AFET360.git` |
| İlk push öncesi Phase 1 checkpoint | `6f81bb3a5c5d450646a00ab67371023186591f4f` |
| İlk push öncesi GitHub Actions | NOT_RUN, GitHub API’de 0 run |

## Gönderim güvenliği

Git geçmişindeki beş commit ve 252 benzersiz blob tarandı. Kabul edilen main ağacı 193 dosya. En büyük blob 148.195 bayt, `pnpm-lock.yaml`. 50 MiB uyarı ve 100 MiB üst sınırını aşan blob yok. Git LFS gereksinimi gözlenmedi. [GitHub dosya boyutu politikası](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

Gitleaks 8.30.0 ve yerel credential eşitliği kontrolü, tüm erişilebilir geçmişi ve Git görünür çalışma ağacını taradı. Doğrulanmış credential bulgusu **0**. 67 eşleşme, gerçek kaynak dosyalarına karşı doğrulanmış SHA-256 manifest kayıtlarıydı. Çalışma ağacındaki bir test URL’si de yanlış eşleşti. Fixture açıkça programatik URL üretimine dönüştürüldü ve beş allowlist testi geçti. Tarihsel blob denetiminde yasaklı uzantı/yol ve kullanıcıya özgü Windows home yolu eşleşmesi yoktu. Gerçek environment, credential, DB yedeği, cache, model ve Graphify çıktıları scope dışında.

**İlk push engelinin çözümü.** Kullanıcı zararsız teknik envanterin yalnız bu private depoda paylaşılmasına izin verdi. [Phase 0 raporunun 11. satırı](PHASE_0_REPORT.md) beş commit’te aynı blob olarak bulunuyor. Genel OS, Docker/WSL ve bileşen sürümleri ile CPU, GPU, bellek ve tanımlayıcı taşımayan genel disk kapasitesi, geliştirme ortamı teknik bilgisi olarak sınıflandırıldı. Kişisel cihaz/ağ tanımlayıcısı, hassas yerel yol, kişisel belge, parola, API anahtarı, erişim belirteci, private key ve üçüncü taraf credential kategorilerinde doğrulanmış bulgu sıfır. Dört yerel ağ değeri adayı, bağlama ve loopback davranışını sınayan sentetik fixture’larda. Önceki Git geçmişi korunuyor.

Phase 2A teknik kabulü kapandı. Yerel gizli dosya, ham veri, DB yedeği, model ve graf çıktıları push kapsamı dışında. [Phase 2A kabulü](PHASE_2A_ACCEPTANCE.md) · [Kabul kanıtı](../qa/phase-2a/acceptance-verification.json)

## Graphify ve uzak güvenlik

Proje Graphify skill’i ve teknik çalışma kılavuzu kabul edilen geçmişte. Üretilebilir `GRAPH_REPORT.md`, `graph.json`, `graph.html`, manifestler ve cache `graphify-out/` altında yok sayılır. Dört ana çıktı gerçek yerel credential ve kullanıcı home yolu desenleri açısından tarandı, eşleşme görülmedi. README ekinden sonra yalnız yerel incremental yenileme yapıldı. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

Actions etkin. Repo varsayılan workflow yetkisi salt okunur ve workflow’ların PR onay yetkisi kapalı. Yerel workflow action SHA ile sabit ve `contents: read`. Secret scanning ve Dependabot alerts endpoint’leri HTTP 404 döndürdü. Plan özelliği, izin veya etkinlik durumu bu yanıttan ayrı ayrı doğrulanamadı. Push protection ve branch protection uygulanmadı. Otomatik merge, otomatik yükseltme, ücretli runner veya deployment açılmadı. Lisans eklenmedi.

## İlk push ve CI

| Alan | Doğrulanmış sonuç |
| --- | --- |
| İlk push | **SUCCESS**. Normal main push ile boş private repository’nin ilk dalı oluşturuldu. |
| Phase 2A checkpoint | `e744b8a56503fa496d3e181e7b26a6e93dc336cb` |
| Son yerel ve uzak main | `e744b8a56503fa496d3e181e7b26a6e93dc336cb`. GitHub REST, yerel main ve origin/main eşleşti. |
| Uzak Git ağacı | 212 dosya ve tree hash’i yerelle eşleşti. Workflow, readiness modülü, kabul belgesi ve QA nesneleri ayrıca doğrulandı. |
| README | Blob eşleşti ve GitHub HTML görünümünde Phase 2A kabulü ile canlı veri toplamanın kapalı olduğu doğrulandı. CI rozeti eklenmedi. |
| Son görünürlük | **PRIVATE**, varsayılan dal main. |
| Tetiklenen ilk workflow | **SUCCESS**. quality SUCCESS. [GitHub Actions](https://github.com/ErdemYy/AFET360/actions/runs/45448640273) |

Redaksiyonlu CI çıktısında 19 PASS, 0 FAIL, 0 BLOCKED ve 0 NOT_RUN görüldü.

Uzak çalıştırma ilk denemede başarılı oldu. CI uyumluluk değişikliği gerekmedi.

İlk gönderimin geçmiş taraması 6 commit ve 296 benzersiz blob kapsadı. Gitleaks doğrulanmış bulgu sayısı sıfır. Son taramada beş özel ağ değeri adayı, loopback ve izin verilmeyen adresleri sınayan fixture’larda doğrulandı. Git boyut uyarısı ve üst sınırı aşan nesne yok. Phase 1 checkpoint’i yeni commit’in doğrudan ebeveyni. Push öncesinde önceki 19 QA dosyası byte düzeyinde karşılaştırıldı.

Graphify güncellenip son kabul checkpoint’iyle ilişkilendirildi. 130 izinli kaynak ve hash doğrulandı. Graf 943 düğüm ve 2.334 ilişki içeriyor. Çıktı taramasında bilinen yerel sır veya kişisel dosya yolu eşleşmesi görülmedi. SQL parser eksik olduğundan ilgili DDL ilişkilerinin mevcut yerel statik çıkarımı kullanıldı. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

İlk push’tan sonra oluşan bu rapor güncellemesi ve ayrı doğrulama JSON’u yerel çalışma ağacında saklandı. [Yeni GitHub kanıtı](../qa/phase-2a/github-first-push-verification.json) · [Önceki GitHub kanıtı](../qa/phase-2a/github-initial-verification.json)

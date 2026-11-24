# AFET360 GitHub ilk kurulum raporu

**24 Kasım 2026 · Europe/Istanbul**

GitHub CLI oturumunun sahibi **ErdemYy** olarak doğrulandı. Önceki lookup HTTP 404 döndürdü. **[ErdemYy/AFET360](https://github.com/ErdemYy/AFET360)** boş ve **PRIVATE** oluşturuldu. Son REST doğrulaması `private=true`, `visibility=private`. Tanımlanan 15 konu eklendi. GitHub Pages kapalı. Yerel Git kimliği ve commit geçmişi korundu.

| Alan | Sonuç |
| --- | --- |
| Git / GitHub CLI | 2.56.1.windows.1 / 2.105.0 |
| Varsayılan dal ayarı | `main` |
| Uzak dal sayısı | 0. İlk push bekleniyor. |
| Yerel origin | `https://github.com/ErdemYy/AFET360.git` |
| Yerel kabul edilmiş main | `6f81bb3a5c5d450646a00ab67371023186591f4f` |
| Uzak main commit’i | Henüz oluşmadı. |
| İlk push | Önceki BLOCKED kararı çözüldü, push öncesi doğrulama tamamlandı. |
| Gerçek GitHub Actions | **NOT_RUN**, GitHub API’de 0 run |

## Gönderim güvenliği

Git geçmişindeki beş commit ve 252 benzersiz blob tarandı. Kabul edilen main ağacı 193 dosya. En büyük blob 148.195 bayt, `pnpm-lock.yaml`. 50 MiB uyarı ve 100 MiB üst sınırını aşan blob yok. Git LFS gereksinimi gözlenmedi. [GitHub dosya boyutu politikası](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)

Gitleaks 8.30.0 ve yerel credential eşitliği kontrolü, tüm erişilebilir geçmişi ve Git görünür çalışma ağacını taradı. Doğrulanmış credential bulgusu **0**. 67 eşleşme, gerçek kaynak dosyalarına karşı doğrulanmış SHA-256 manifest kayıtlarıydı. Çalışma ağacındaki bir test URL’si de yanlış eşleşti. Fixture açıkça programatik URL üretimine dönüştürüldü ve beş allowlist testi geçti. Tarihsel blob denetiminde yasaklı uzantı/yol ve kullanıcıya özgü Windows home yolu eşleşmesi yoktu. Gerçek environment, credential, DB yedeği, cache, model ve Graphify çıktıları scope dışında.

**İlk push engelinin çözümü.** Kullanıcı zararsız teknik envanterin yalnız bu private depoda paylaşılmasına izin verdi. [Phase 0 raporunun 11. satırı](PHASE_0_REPORT.md) beş commit’te aynı blob olarak bulunuyor. Genel OS, Docker/WSL ve bileşen sürümleri ile CPU, GPU, bellek ve tanımlayıcı taşımayan genel disk kapasitesi, geliştirme ortamı teknik bilgisi olarak sınıflandırıldı. Kişisel cihaz/ağ tanımlayıcısı, hassas yerel yol, kişisel belge, parola, API anahtarı, erişim belirteci, private key ve üçüncü taraf credential kategorilerinde doğrulanmış bulgu sıfır. Dört yerel ağ değeri adayı, bağlama ve loopback davranışını sınayan sentetik fixture’larda. Önceki Git geçmişi korunuyor.

Phase 2A teknik kabulü kapandı. Yerel gizli dosya, ham veri, DB yedeği, model ve graf çıktıları push kapsamı dışında. [Phase 2A kabulü](PHASE_2A_ACCEPTANCE.md) · [Kabul kanıtı](../qa/phase-2a/acceptance-verification.json)

## Graphify ve uzak güvenlik

Proje Graphify skill’i ve teknik çalışma kılavuzu kabul edilen geçmişte. Üretilebilir `GRAPH_REPORT.md`, `graph.json`, `graph.html`, manifestler ve cache `graphify-out/` altında yok sayılır. Dört ana çıktı gerçek yerel credential ve kullanıcı home yolu desenleri açısından tarandı, eşleşme görülmedi. README ekinden sonra yalnız yerel incremental yenileme yapıldı. Güncel graf 130 kaynak, 943 düğüm ve 2334 ilişki içeriyor. [Graphify iş akışı](../GRAPHIFY_WORKFLOW.md)

Actions etkin. Repo varsayılan workflow yetkisi salt okunur ve workflow’ların PR onay yetkisi kapalı. Yerel workflow action SHA ile sabit ve `contents: read`. Secret scanning ve Dependabot alerts endpoint’leri HTTP 404 döndürdü. Plan özelliği, izin veya etkinlik durumu bu yanıttan ayrı ayrı doğrulanamadı. Push protection ve branch protection uygulanmadı. Otomatik merge, otomatik yükseltme, ücretli runner veya deployment açılmadı. Lisans eklenmedi.

## İlk push ve CI

Bu checkpoint hazırlanırken GitHub REST doğrulaması hesabı, private görünürlüğü, main varsayılan dal ayarını ve boş repository durumunu doğruladı. Yukarıdaki tablo ilk push öncesi durumu kaydeder. Normal push, hash ve README doğrulaması ile tetiklenen GitHub Actions işinin sonucu işlem sonrasında bu rapora eklenecek. [Önceki GitHub QA kaydı](../qa/phase-2a/github-initial-verification.json)

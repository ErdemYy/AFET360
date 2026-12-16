# AFET360 — MET-2 Tarihsel Kaynak Araştırma ve Kontrollü Edinim Raporu

**Tarih:** 2026-12-16 · **Dal:** `antigravity/meteorology-met2-historical-inventory`  
**Önerilen Edinim Üst Sınırı:** `<= 75 MiB` · **Gerçekleşen Yeni Dış Transfer:** **`0 B`** (salt `HEAD` metadata erişilebilirlik probları; lisans engelli hiçbir kaynaktan izinsiz indirme/scraping yapılmamıştır).

## 1. Kaynak Bazlı Lisans, Erişim ve Metadata Prob Sonuçları (TLS Doğrulamalı)
| Kaynak | URL / DOI | HTTP / Sonuç | Lisans / Edinim Durumu | MET-2 Kararı |
| --- | --- | --- | --- | --- |
| MGM Meteorolojik Afetler | `https://www.mgm.gov.tr/veridegerlendirme/meteorolojik-afetler.aspx` | `HEAD 200` (`0 B`) | `PUBLIC_VIEW_ONLY_NO_BULK` / `LICENSE_REVIEW_REQUIRED` | Yalnız kamuya açık yıllık toplu istatistik referansı (`is_aggregate_summary=true`) |
| ESSL ESWD | `https://www.eswd.eu/` | `HEAD 200` (`0 B`) | `LICENSE_REVIEW_REQUIRED` (`<=25` kamu kaydı sınırı) | 25 kayıt sınırı bypass edilmedi; toplu çekim için ESSL anlaşması zorunlu |
| AFAD TABB | `https://tabb.afad.gov.tr/` | `URLError` (DNS çözümlenemedi) | `LICENSE_REVIEW_REQUIRED` / erişilemez | Ham katalog indirilmedi |
| Kahraman & Markowski (2014) Hortum | `10.1175/MWR-D-13-00364.1` | `HEAD 403` (AMS paywall/bot) | Hakemli makale (ham katalog açık CC-BY tablosu değil) | Metadata-only kaynak kaydı; uydurma olay üretilmedi |
| Kahraman et al. (2016) Dolu | `10.1175/MWR-D-15-0337.1` | `HEAD 403` (AMS paywall/bot) | 1925–2014 `1.489` vaka / `1.107` gün akademik çalışma; açık yeniden dağıtım CSV'si yok | Metadata-only kaynak kaydı; dolu çapı uydurulmadı |
| Zenodo / PANGAEA / Figshare Taraması | Açık depo araması | Açık yeniden dağıtılabilir Türkiye olay CSV'si bulunamadı | Fail-closed | Sahte/uydurma olay envanteri oluşturulmadı |
| CDS ERA5 Günlük İstatistikleri (MET-3) | `10.24381/cds.4991cf48` | `HEAD 200` (`0 B`) | Copernicus Licence (`AUTH_AND_TERMS_REQUIRED`) | MET-3 klimatoloji birincil adayı doğrulandı |

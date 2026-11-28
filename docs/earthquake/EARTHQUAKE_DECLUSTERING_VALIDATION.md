# AFET360 Deprem Modülü — Declustering Doğrulama Raporu (EQ-6)

**Algoritmalar:** `eq6.decluster.gardner_knopoff_1974.v1`, `eq6.decluster.zaliapin_ben_zion_2013.v1` · **Reasenberg (1985):** `FEASIBILITY_ONLY`

---

## 1. Gerçek Katalog Declustering Özeti (Ham Katalog Değiştirilmeden)

| Snapshot & AOI | Olay ($N$) | Yöntem | Arka Plan ($N_{\text{bg}}$) | Kümeli ($N_{\text{cl}}$) | Kümeli Oran | Durum |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `eq2-aegean-v1` (`M >= 3.5`) | 11.026 | Gardner–Knopoff (1974) | 3.627 | 7.399 | `%67,1` | `VALID` |
| `eq2-aegean-v1` (`M >= 3.5`) | 11.026 | Zaliapin–Ben-Zion (2013, `b=1.0`) | 5.447 | 5.579 | `%50,6` | `VALID` |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 2.0`) | 48.934 | Gardner–Knopoff (1974) | 9.346 | 39.588 | `%80,9` | `VALID` |
| `eq4-mugla-offshore-lowmag-v2` (`M >= 2.0`) | 48.934 | Zaliapin–Ben-Zion (2013, `b=1.077`) | 23.293 | 25.641 | `%52,4` | `VALID` |

- **Sentetik Doğrulama:** Bilinen Omori artçı sekansında Gardner–Knopoff `> %80` artçıyı doğru sınıflandırırken ham katalog kayıtları asla silinmez (`test_declustering_gardner_knopoff_and_zaliapin`).
- **Bilimsel Sınır:** Declustering yalnızca istatistiksel ayrıştırmadır; fiziksel neden-sonuç kanıtı değildir.

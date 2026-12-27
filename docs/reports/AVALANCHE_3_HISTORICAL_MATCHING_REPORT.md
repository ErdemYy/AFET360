# AFET360 — AVALANCHE-3 Tarihsel AV-2R Olayları Kar Eşleştirme Raporu

**Tarih:** 27 Aralık 2026 · **Girdi:** AV-2R `11` Kanonik Tarihsel Olay (Salt Okunur)

---

| Olay Grubu | Sayı | MODIS Era | Sentinel-2 Era | ERA5-Land Aylık Era | AV-3 Eşleştirme Statüsü |
| --- | ---: | --- | --- | --- | --- |
| 1992–1993 kesin gün/saat olayları (Üzengili 1993-01-18 ×2, Kastamonu 1992-12-25 & 12-30) | `4` | `False` | `False` | `True` (aylık bağlam) | `PRE_SATELLITE_ERA_NOT_AVAILABLE` |
| 2006 & 2009 kesin gün olayları (Demirkazık 2006-02-11, Zigana 2009-01-25) | `2` | `True` | `False` | `True` | `PRE_EVENT_OBSERVATION_NOT_AVAILABLE` (`ADMIN_PROVINCE_ONLY`, ön-olay sahnesi edinilmedi) |
| Kaba yıl / bilinmeyen tarihli olaylar (1850s, 1890, 1974, 1981, 1993) | `5` | `False` | `False` | `1/5 True` (1993) | `PRE_EVENT_OBSERVATION_NOT_AVAILABLE` |

- MODIS (2000-02-24), Sentinel-1 (2014-10-03) ve Sentinel-2 (2015-06-27) başlangıcından önceki olaylar için **hiçbir uydu gözlemi uydurulmamıştır**.
- Yerleşim merkezi bağlamındaki gözlem, çığ başlangıç alanı kar ölçümü değildir (`settlement_context_is_release_snow=false`).

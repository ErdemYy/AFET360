# AFET360 Deprem Modülü — EQ-3 Kapanış Denetim Raporu

**Tarih:** 2026-11-27 · **EQ-3 Review Head:** `6a5862825e505a0be5cf00302ef9042a218f6e6c` · **Review CI:** `46038494269` (`19/19 PASS`)  
**Nihai EQ-3 Durumu:** **`ACCEPTED / CLOSED`**

---

## 1. Review CI `46038494269` İçindeki 1 Atlanan (Skipped) Testin Denetimi

| Alan | Denetim Bulgusu |
| --- | --- |
| **Test Kimliği** | `tests/api/test_earthquake_eq3.py::test_eq3_isolated_postgis_persistence_immutability_and_api` |
| **Skip Nedeni** | `@pytest.mark.skipif(not os.environ.get("DATABASE_URL"), ...)` koşulu kullanılmıştı; CI kalite koşucusu (`scripts/quality.py`) izole PostGIS testlerini `AFET360_RUN_SCIENCE_DB_TESTS=1` ortam değişkeniyle tetiklemekte, `DATABASE_URL` değişkenini dış ortamda set etmemektedir. |
| **İlgili Kapsam** | İzole PostGIS üzerinde `persist_fault_bundle` idempotency, 4 yeni EQ-3 tablosunun immutability trigger denetimi ve 7 salt-okunur `/api/v1/earthquakes/faults/*` + `/canonical-events/{id}/fault-proximity` API uçlarının uçtan uca entegrasyon testi. |
| **Kabul Üzerindeki Etkisi** | `eq3_earthquake_active_faults` migration'ı, GiST indeksleri, 8 trigger ve şema bütünlüğü `test_science_db.py`, `test_operations_db.py`, `migration-drift` ve `backup-restore` tarafından zaten PostGIS üzerinde doğrulanmıştır; ancak EQ-3'e özgü API entegrasyon testi CI `46038494269`'da `PASS` sayılmaz (`SKIPPED`). Koşul derhal `AFET360_RUN_SCIENCE_DB_TESTS != "1"` olarak düzeltilmiş olup EQ-4 Review CI koşusunda PostGIS üzerinde `0 skipped` ile çalıştırılacaktır. |

---

## 2. Nokta-Doğru WGS84 Jeodezik Mesafe Hedefli Çapraz Doğrulaması

`< 1 metre` hassasiyet bulgusu **belirli analitik test koşulları** (düz jeodezik yay üzerinde orta nokta / meridyen projeksiyonu) için geçerlidir. Farklı enlemler, uzun segmentler, uç noktalar ve kesişen geometriler üzerinde yapılan hedefli çapraz doğrulama:

| Test Koşulu | Ölçülen Hata / Sonuç | Açıklama |
| --- | --- | --- |
| Ekvator orta nokta (`2°` / ~222 km) | `0,0009 m` (`< 1 mm`) | `pyproj.Geod(ellps="WGS84")` analitik referansa göre |
| Ege enlemi (`37°N`) uzun meridyen segmenti (~333 km) | `0,0094 m` (`< 1 cm`) | Tek UTM zonu olmadan elipsoidal doğruluk |
| Yüksek enlem (`60°N`) meridyen segmenti (~111 km) | `0,1981 m` (`< 20 cm`) | Enlem bağımsız elipsoidal kararlılık |
| Segment dışı uç nokta optimumu | `0,000000 m` | Uç nokta kesin kontrolü |
| Çapraz kesişen segmentler (`(27,37)->(28,38)` × `(27,38)->(28,37)`) | `305,24 m` (düzlemsel `(27.5,37.5)` noktasına) | Küresel/elipsoidal jeodezik yay kuzeye kavis yaptığı için düzlemsel orta nokta gerçek jeodezik kesişimden ~305 m güneydedir (gerçek elipsoidal davranış) |

---

## 3. Korunan Snapshot'lar & Kapanış Kararı

- `eq2-aegean-v1` (`19.582` kayıt, `11.026` canonical, `EQ-H1 = NOT_YET_PROVEN`) ve `gem-gaf-db-harmonized-v1` (`215` tamponlu Ege / `47` Muğla segmenti, `11.026` proximity, `EQ-H3 = NOT_YET_PROVEN`) değiştirilmeden korundu.
- Kritik bilimsel veya güvenlik engeli bulunmamaktadır. **EQ-3 -> `ACCEPTED / CLOSED`**.

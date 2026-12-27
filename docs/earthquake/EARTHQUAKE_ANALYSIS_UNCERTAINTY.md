# AFET360 Deprem Modülü — İstatistiksel Belirsizlik ve Duyarlılık Metodolojisi (EQ-4)

**Kapsam:** `b-value` analitik hata, deterministik IID bootstrap, zamansal blok bootstrap ve $M_c$ eşik duyarlılığı.

---

## 1. Üç Katmanlı Belirsizlik Nicelleştirmesi

1. **Shi & Bolt (1982) Analitik Standart Hatası:**
   $$\hat{\sigma}_b = 2.302585 \cdot \hat{b}^2 \cdot \sqrt{\frac{\sum_{i=1}^{N} (M_i - \bar{M})^2}{N(N-1)}}$$
2. **Deterministik Nonparametrik IID Bootstrap (%95 CI):**
   - Sabit tohum (`DEFAULT_BOOTSTRAP_SEED = 20261127`), `300` tekrar, geçerli ve başarısız tekrar sayıları ile `input_checksum` kaydedilir.
   - **Bağımsızlık Varsayımı Uyarısı:** Olay bazlı IID örnekleme, artçı sekanslar nedeniyle korelasyonlu depremleri bağımsız varsayar; gerçek belirsizlik daha geniş olabilir (`iid_assumption_note`).
3. **Zamansal Blok Bootstrap Duyarlılığı (`block_bootstrap_ci95`):**
   - Takvim ayı blokları üzerinden yeniden örnekleme yapılarak artçı kümelenmesinin güven aralığını ne kadar genişlettiği ayrı raporlanır.
4. **$M_c$ Belirsizliğinin $b$-Değerine Etkisi (`mc_sensitivity_b_min/max`):**
   - Eşik $M_c \pm \Delta M$ kaydırılarak elde edilen minimum ve maksimum $\hat{b}$ aralığı raporlanır; yalnızca nokta kestirime dayanılmaz.
5. **Belirsiz Uzlaştırma Kayıtları Duyarlılığı:**
   - `reconciliation_policy = "EXCLUDE_AMBIGUOUS_MEMBERS"` seçeneğiyle belirsiz eşleşme kuyruğundaki olaylar hariç tutularak istatistiksel sonuçların kararlılığı ayrıca test edilir.

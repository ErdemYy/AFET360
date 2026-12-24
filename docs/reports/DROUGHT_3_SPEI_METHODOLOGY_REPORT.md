# AFET360 — DROUGHT-3 SPEI Metodoloji Raporu

**Faz:** DROUGHT-3  
**Yöntem Kimliği:** `spei_loglogistic_unbiased_pwm_v1.0`  
**Birincil SPEI Baseline:** `ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1`  
**Keşifsel SPEI Baseline:** `ERA5_LAND_MONTHLY_SPEI_THORNTHWAITE_EXPLORATORY_1991_2020_V1`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. İklimsel Su Dengesi (Climatic Water Balance)

Her geçerli kara hücresi $(i, j)$ ve takvim ayı $t$ için aylık iklimsel su dengesi:

$$D_{i,j,t} = P_{i,j,t} - ET_{0,i,j,t} \quad [\text{mm/ay}]$$

- $P_{i,j,t}$: DROUGHT-2R kapsamında 2022-09..2024-02 sağlayıcı hatası onarılmış V2 ERA5-Land aylık toplam yağışı (`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`).
- $ET_{0,i,j,t}$: Birincil hatta `fao56_pm_monthly_approx_era5l_v1.0`, keşifsel hatta `thornthwaite_1948_exploratory_v1.0`.
- **Negatif Değerlerin Korunması:** $D < 0$ (su açığı) kuraklık mekanizmasının özüdür; hiçbir noktada sıfıra kırpılmaz.
- **Eksik Veri Politikası:** $P$ veya $ET_0$ değerlerinden biri `NaN`/geçersiz ise $D = \text{NaN}$ olur; eksik aylar asla `0` ile doldurulmaz.

---

## 2. Kayan Pencere Toplamları ve Warm-Up Ayrımı

Desteklenen 6 zaman ölçeği: **$k \in \{1, 3, 6, 9, 12, 24\}$ ay**.

$$D^{(k)}_t = \sum_{m=0}^{k-1} D_{t-m}$$

- **Kesintisiz Pencere Şartı:** Pencere içindeki $k$ ayın tamamı sonlu olmalıdır; tek bir eksik ay bile ilgili $D^{(k)}_t$ değerini `NaN` yapar.
- **Dönem Ayrımı:**
  - `1989-01..1990-12` (24 ay): **Warm-up** (yalnızca $k \le 24$ pencerelerinin 1991-01 başlangıcını eksiksiz hesaplamak için kullanılır; fitting örneklemine girmez).
  - `1991-01..2020-12` (360 ay): **Referans Fitting Dönemi** (her takvim ayı $c \in \{1,\dots,12\}$ için en fazla $N = 30$ bağımsız yıllık örnek).
  - `2021-01..2025-12` (60 ay): **Referans Dışı Uygulama (`OUT_OF_REFERENCE_APPLICATION`)** — dondurulmuş 1991–2020 parametreleri uygulanır, yeniden fit edilmez.

---

## 3. 3-Parametreli Genelleştirilmiş Lojistik / Log-Lojistik Dağılım (Unbiased PWM)

Beguería et al. (2014) ve Hosking (1990) standardı uyarınca, her hücre ve her takvim ayı $(c, k)$ için ayrı ayrı **yansız olasılık ağırlıklı momentler (Unbiased PWM)** uygulanır:

1. Referans dönemi örnekleri küçükten büyüğe sıralanır: $x_{(0)} \le x_{(1)} \le \dots \le x_{(n-1)}$ ($n \ge 20$ zorunlu; $n = 30$ hedef).
2. Yansız PWM'ler ($b_0, b_1, b_2$):
   $$b_0 = \frac{1}{n}\sum_{j=0}^{n-1} x_{(j)}, \quad b_1 = \frac{1}{n}\sum_{j=0}^{n-1} \frac{j}{n-1} x_{(j)}, \quad b_2 = \frac{1}{n}\sum_{j=0}^{n-1} \frac{j(j-1)}{(n-1)(n-2)} x_{(j)}$$
3. L-momentler:
   $$\lambda_1 = b_0, \quad \lambda_2 = 2b_1 - b_0, \quad \lambda_3 = 6b_2 - 6b_1 + b_0, \quad \tau_3 = \frac{\lambda_3}{\lambda_2}$$
4. Genelleştirilmiş Lojistik (GLO) şekil, ölçek ve konum parametreleri ($\kappa = -\tau_3 \in (-1, 1)$):
   - $|\kappa| < 10^{-8}$ ise Lojistik limit: $\alpha_{\text{glo}} = \lambda_2$, $\xi_{\text{glo}} = \lambda_1$.
   - Aksi hâlde:
     $$g = \frac{\pi \kappa}{\sin(\pi \kappa)}, \quad \alpha_{\text{glo}} = \frac{\lambda_2}{g}, \quad \xi_{\text{glo}} = \lambda_1 - \alpha_{\text{glo}} \frac{1 - g}{\kappa}$$
5. **Vicente-Serrano (2010) 3-Parametreli Log-Lojistik Eşdeğerliği:** $\kappa < 0$ (sağ-çarpık) durumunda $\beta = -1/\kappa > 1$, $\alpha = -\alpha_{\text{glo}}/\kappa > 0$, $\gamma = \xi_{\text{glo}} + \alpha_{\text{glo}}/\kappa$ olup iki formül cebirsel olarak özdeştir. GLO parametrizasyonu ek olarak simetrik ($\tau_3 \approx 0$) ve sol-çarpık ($\tau_3 < 0$) gerçek iklimsel su dengesi serilerinde çökmeden tutarlı tahmin verir (R `SPEI` / `lmomco::parglo` standardıyla birebir uyumlu).

---

## 4. Kümülatif Dağılım (CDF), Destek Dışı Gözlemler ve Kuyruk Kırpma

- **Destek Dışı (Out-of-Support) Koruma:** $\kappa \ne 0$ için $y = 1 - \kappa \frac{x - \xi_{\text{glo}}}{\alpha_{\text{glo}}} \le 0$ koşulunu sağlayan (ör. sağ-çarpık Log-Lojistik dağılımda $x \le \gamma$) gözlemler **sessizce uç değere zorlanmaz**; açıkça `NaN` (`out_of_support_count`) olarak alıkonur ve kalite raporunda ayrı sayılır.
- **Standart Normal Dönüşüm (Hosking 1990 GLO CDF, artan $x$ için kesinlikle artan):**
  $$F(x) = \frac{1}{1 + y^{1/\kappa}} = \frac{1}{1 + \exp\left(\frac{1}{\kappa}\ln y\right)} \quad (\kappa \ne 0), \qquad F(x) = \frac{1}{1 + \exp\left(-\frac{x - \xi_{\text{glo}}}{\alpha_{\text{glo}}}\right)} \quad (\kappa = 0), \qquad \text{SPEI} = \Phi^{-1}\!\left(\operatorname{clip}(F(x), 10^{-6}, 1 - 10^{-6})\right)$$
- **Ayrık Kuyruk Kırpma Muhasebesi:** Alt kuyruk ($F < 10^{-6}$, `lower_tail_clipped`) ve üst kuyruk ($F > 1 - 10^{-6}$, `upper_tail_clipped`) kırpma sayıları her pencere için ayrı ayrı raporlanır.

---

## 5. Beş Ayrı Hash ile Provenance Zinciri

Her SPEI parametresi ve değerlendirme çıktısı aşağıdaki 5 bağımsız SHA-256 hash'i ile mühürlenir:
1. `reference_input_manifest_sha256` — Yalnızca 1991–2020 referans girdi manifesti.
2. `fitted_parameter_artifact_sha256` — Yalnızca 1991–2020 fit edilmiş parametre dizileri (`kappa`, `alpha`, `xi`, `gamma_origin`, `fit_ok`); 2021–2025 verisi **hiçbir şekilde** bu hash'e girmez.
3. `evaluation_input_manifest_sha256` — 2021–2025 değerlendirme girdi manifesti.
4. `evaluation_result_artifact_sha256` — Üretilen SPEI sonuç dizisi hash'i.
5. `combined_archive_sha256` — Tüm birleşik `.npz` arşivi dosya hash'i.

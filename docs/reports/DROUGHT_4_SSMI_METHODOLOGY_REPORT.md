# AFET360 — DROUGHT-4 SSMI Metodoloji Raporu

**Faz:** DROUGHT-4  
**Yöntem Kimliği:** `ssmi_empirical_gringorten_normal_score_v1.0` (Klasik Z-score `soil_moisture_standardized_zscore_v1.0` yönteminden kesin olarak ayrıdır)  
**Referans Dönemi:** `1991–2020` (360 ay, takvim ayı bazında $N \le 30$)  
**Değerlendirme Dönemi:** `2021–2025` (60 ay, `OUT_OF_REFERENCE_APPLICATION`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Durum Değişkeni (State Variable) Kayan Ortalama Politikası

Toprak nemi (`m³/m³`) yağış gibi birikimli akı değil, **durum değişkenidir (state variable)**. Bu nedenle çok aylı pencerelerde ($k \in \{1, 3, 6, 12\}$ ay) yağış tarzı toplam **kullanılmaz**; takvim gün sayısına (artık yıllar dâhil) göre ağırlıklandırılmış kesintisiz kayan ortalama uygulanır:

$$\bar{\theta}^{(k)}_t = \frac{\sum_{m=0}^{k-1} d_{t-m}\,\theta_{t-m}}{\sum_{m=0}^{k-1} d_{t-m}}$$

- Penceredeki herhangi bir ay eksikse sonuç `NaN` olur; eksik aylar asla `0` ile doldurulmaz.

---

## 2. Tie-Aware Ampirik Gringorten Olasılığı ve Standart Normal Dönüşüm

Hao & AghaKouchak (2014) çerçevesiyle uyumlu olarak her hücre ve her takvim ayı $c \in \{1,\dots,12\}$ için dondurulmuş 1991–2020 sıralı referans dizisi $R_{(1)} \le \dots \le R_{(N)}$ ($N \ge 24$, sabit seriler reddedilir) üzerinden:

1. Herhangi bir $x$ gözlemi için $c_{<} = \#\{R_j < x\}$ ve $c_{=} = \#\{|R_j - x| \le 10^{-12}\}$ hesaplanır.
2. Eşitlik-duyarlı (tie-aware) orta sıra $r_{\text{mid}}$:
   - Referansla eşleşen/eşit gözlemler için $r_{\text{mid}} = c_{<} + \frac{c_{=} + 1}{2}$.
   - İki referans değeri arasındaki değerlendirme gözlemleri için $r_{\text{mid}} = c_{<} + 0,5$.
   - Tarihsel 1991–2020 minimumunun altındaki ($x < R_{(1)}$) veya maksimumunun üstündeki ($x > R_{(N)}$) değerlendirme gözlemleri sırasıyla $r_{\text{mid}} = 0,5$ ve $r_{\text{mid}} = N + 0,5$ ampirik sınırlarında tutulur ve `below_ref_min_eval_count` / `above_ref_max_eval_count` sayaçlarıyla ayrı raporlanır (**ampirik olarak desteklenmeyen aşırı dönüş süreleri üretilmez**).
3. Gringorten ampirik olasılığı ve SSMI:
   $$p = \frac{r_{\text{mid}} - 0,44}{N + 0,12}, \qquad \text{Yüzdelik} = 100p, \qquad \text{SSMI} = \Phi^{-1}(p)$$
4. **30 Yıllık Referans Kuyruk Çözünürlüğü:** $N = 30$ için referans içi en uç Gringorten olasılıkları $p_{\min} = 0,01859$ ($\text{SSMI} = -2,0837$) ve $p_{\max} = 0,98141$ ($\text{SSMI} = +2,0837$)'dir.
5. **Değerlendirme Bağımsızlığı:** 2021–2025 gözlemleri 1991–2020 referans sıralamasını ve parametre artifact hash'ini hiçbir şekilde değiştirmez.

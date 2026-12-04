# AFET360 Deprem Modülü — Yer Hareketi Modeli (GMM/GMPE) Araştırması (EQ-6)

**Algoritma:** `eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1`  
**Referans:** Akkar, Sandıkkaya & Bommer (2014), *Bulletin of Earthquake Engineering*, 12, 359–387 (Avrupa ve Orta Doğu Bölgesel GMM, Tablo 4 PGA $R_{JB}$).

---

## 1. Uygulanabilirlik ve Fail-Closed Uzaklık Kapısı

- **Uygulanabilirlik Aralığı:** $M_w \in [4.0, 7.6]$, $R_{JB} \in [0, 200]\text{ km}$, $V_{S30} \in [150, 1200]\text{ m/s}$, fay mekanizması (`NORMAL`, `REVERSE`, `STRIKE_SLIP`), çıktı birimi `g` (`median_pga_g`, `p16_pga_g`, `p84_pga_g`, $\tau_{\ln} = 0,3264$, $\phi_{\ln} = 0,5940$, $\sigma_{\text{total}} = 0,6778$).
- **Fail-Closed Uzaklık Koruması:** Model Joyner–Boore uzaklığı ($R_{JB}$) gerektirir. Doğrulanmış sonlu fay kırık geometrisi olmadan episantr uzaklığı (`R_EPI_KM`) otomatik olarak $R_{JB}$ yerine **konulmaz**; bu durumda sistem **`INSUFFICIENT_GROUND_MOTION_INPUTS`** döndürür (`median_pga_g = None`).
- **Referans Zemin Sınırı:** $V_{S30} = 800\text{ m/s}$ ile üretilen tarihsel senaryolar açıkça **`REFERENCE_ROCK_SCENARIO`** olarak etiketlenir; gerçek ölçülmüş PGA, yerel zemin amplifikasyonu, bina hasarı veya parsel güvenliği iddiası **değildir**.

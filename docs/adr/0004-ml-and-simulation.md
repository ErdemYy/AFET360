# ADR 0004 — CPU tabanlı bilimsel iş yükü

**Durum** Önerildi.

Scikit-learn, Logistic Regression ve Random Forest ile başla. XGBoost veya LightGBM'den birini ölçülebilir etki, native dağıtım ve bakım maliyetiyle seç. SHAP boosting açıklamasında değerlendirilir, basit modelde katsayı ve permütasyon yeterli olabilir. PyTorch faz 12'de yeterli veri ve savunulabilir zamansal derin model gerekçesi varsa. Hafif manifest registry önce, MLflow ortak deney koordinasyonu veya uzak registry ihtiyacı kanıtlandığında.

NumPy/SciPy raster ve sayısal hesap, NetworkX DAG, hücresel otomat kontrollü araştırma adayı, Monte Carlo koşullu duyarlılık için. Ölçek veya fiziksel model geçerliliği test edilmeden saha sonucu yayımlanmaz.

Pilot kaynak hedefi 4 işlem thread'i, bir ağır işçi, ağır iş için yaklaşık 4 GiB RAM bütçesi, 20 GiB disk tavanı. CPU paralelliği iş seviyesinde sınırlandırılır, büyük raster pencereli okunur. GPU opsiyoneldir ve model yeniden üretimi için zorunlu değildir. Bu limitler Phase 5/13'te ölçülerek ayarlanır. [Araştırma](../ML_RESEARCH_PLAN.md) · [Simülasyon](../SIMULATION_DESIGN.md) · [Scikit-learn](https://scikit-learn.org/stable/install.html)

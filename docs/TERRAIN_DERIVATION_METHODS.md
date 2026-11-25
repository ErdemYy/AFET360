# Topografik türev yöntemleri

Tüm türevler `EPSG:32635` metrik 30 m yükseklik rasterı (`float32`, metre, `EGM2008`) üzerinden **Horn (1981)** 3 × 3 ağırlıklı sonlu fark algoritmasıyla hesaplanır (`algorithm_version = terrain_v1_horn_30m_epsg32635`).

## Eğim (Slope)

- $dz/dx = ((c + 2f + i) - (a + 2d + g)) / (8 \cdot \Delta x)$, $dz/dy = ((a + 2b + c) - (g + 2h + i)) / (8 \cdot \Delta y)$.
- Varsayılan saklama birimi **derece** (`[0°, 90°]`, `float32`, `NoData = -9999.0`): $\text{slope}_{\text{deg}} = \text{degrees}(\arctan(\sqrt{(dz/dx)^2 + (dz/dy)^2}))$.
- Yüzde eğim dönüşümü yardımcı fonksiyonla ayrılır (`slope_percent = 100 * tan(slope_rad)`).
- 3 × 3 komşulukta herhangi bir NoData veya sonlu olmayan piksel varsa çıktı `SLOPE_NODATA` olur.

## Bakı (Aspect) ve dairesel istatistik

- Azimut konvansiyonu: **UTM 35N grid kuzeyinden saat yönünde** (`0°` Kuzey, `90°` Doğu, `180°` Güney, `270°` Batı; `[0°, 360°)`). Gerçek kuzey (true north) yakınsama düzeltmesi uygulanmaz ve bu durum metadata'da (`UTM_35N_GRID_NORTH_CW`) açıkça belirtilir.
- Eğimi `< 0,05°` olan düz pikseller (`FLAT_SLOPE_THRESHOLD_DEG = 0.05`) `ASPECT_NODATA = -9999.0` alır ve `flat_pixel_count` içinde sayılır; düz yüzeyler kesinlikle `0°` (Kuzey) olarak etiketlenmez.
- Hücre özetlerinde aritmetik ortalama yasaktır. Dairesel bileşenler hesaplanır: $\bar{s} = \text{mean}(\sin \theta)$, $\bar{c} = \text{mean}(\cos \theta)$, ortalama bileşke uzunluğu $R = \sqrt{\bar{s}^2 + \bar{c}^2} \in [0, 1]$ ve dairesel ortalama $\bar{\theta} = \text{atan2}(\bar{s}, \bar{c}) \bmod 360°$.
- $R < 0,15$ olduğunda yön dağılımı zayıf kabul edilir (`aspect_reliable_direction = false`) ve `aspect_dominant_sector` `null` döner.

## Kabartma gölgelendirme (Hillshade)

- Görselleştirme türevidir (`azimuth = 315°`, `altitude = 45°`, `z_factor = 1.0`, `uint8`).
- Geçerli gölgelendirme değerleri `1..255` aralığına ölçeklenir; **`0` yalnızca NoData için ayrılmıştır** (karanlık gölge pikselleri NoData ile karışmaz). Hillshade güneş radyasyonu veya yangın riski göstergesi değildir.

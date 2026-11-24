# Zincirleme tehlike araştırması

Aday zincir **kuraklık ve sıcaklık → yangın tehlikesi → koşullu yangın olayı → yanma ve örtü kaybı → yağışa tepki → sel/heyelan/debris flow**. Yoğun yağış, yangının deterministik sonucu değildir. Ayrı atmosfer koşulu ve zamanlama gerekir. Yangın tehlikesi indeksi, tutuşma, yanık alan, akış olayı, kütle hareketi ve risk farklı aşamalardır.

| Kenar | Ölçülebilir aday ve kontrol |
| --- | --- |
| Kuraklık/sıcaklık → tehlike | NWP/reanalysis VPD ve FWI, mevsim ve insan tutuşma bağlamı. Değişen birliktelik causal varsayım kurmaz. |
| Yangın → arazi değişikliği | Perimeter ve Sentinel-2 dNBR ile severity, recovery NDVI, arazi örtüsü. Uydu proxy'si hidrofobiklik ölçümü değildir. Saha kontrolü varsa ayrı alan. |
| Yağış/tetiklenme → runoff | Yağış yoğunluğu-süre ve antecedent soil moisture, havza alan/şekil, eğim, hidrofobiklik, yüzey akışı/erozyon. |
| Runoff → etki | Bağımsız akım ve sediment olayları, heyelan/debris flow ayrımı, GloFAS nehir ölçeği ve küçük havza farkı. |

İlk tasarım senaryo, koşul girdilerine duyarlı harita ve aralık, gözlemsiz havzada olasılık etiketi yok. H6'da zaman uyumlu post-fire özelliklerle yağış/terrain baseline'a karşı aynı havza olay etiketleri. Yanmış/yanmamış kontrol, benzer yağış rejimi, burn age ve havza özellikleri eşlenir. Havza bazlı dış doğrulama, en az iki iyileşme evresi ve bağımsız olay kaydı. ABD eşikleri yerel kalibrasyonsuz taşınmaz. Ön hasar, maruziyet ve kırılganlık separately validated; resmi operasyonel uyarı veya tahliye önerisi üretilmez.

Kaynaklar [Staley ve ark.](https://doi.org/10.1016/j.geomorph.2016.10.019), [Rengers ve ark.](https://nhess.copernicus.org/articles/24/2093/2024/), [Gill ve Malamud](https://doi.org/10.1002/2013RG000445), [Galaitsi ve ark.](https://doi.org/10.1007/s10669-026-10096-9).

# Kapsamlandırılmış literatür arama protokolü

**Araştırma tarihi** 24 Kasım 2026, Europe/Istanbul. Hızlı, kapsamlandırılmış akademik inceleme. Kayıt kümesi amaçla seçildi. Tam evren taraması ve PRISMA yürütülmedi.

## Adımlar

1. Sekiz kullanıcı adayını özgün DOI/URL ile sorgula. DOI resolver, Crossref tarih/yazar/dergi ile yayıncı/kurum kaydını karşılaştır. PII'yi final PDF adı ve kurum DOI kaydıyla eşleştir. Dizin erişiminde 429 görülürse daha yavaş tekrar ve gerekirse OpenAlex doğrulama/alternatif künye. Yanlış başlık eşleşmelerini ele.
2. OpenAlex `/works` sorguları `per-page=5`, `select=doi,display_name,publication_year,open_access`. Sorgu dizgeleri `wildfire danger forecast satellite detection spatiotemporal model`, `post wildfire flood debris flow rainfall threshold`, `selective prediction calibration spatial transfer wildfire`. Arama sırası zamana göre değişebilir. Örneğin `10.1029/2022GL099368`, `10.5194/nhess-23-65-2023` ve `10.1126/sciadv.adk5713` ana kayıtlara alındı.
3. Yayıncı ve birincil PDF araması aşağıdaki terimlerle yürütüldü. Açık tam metinde yöntem/sonuç bölümü, özetliyse yalnız desteklenen iddia. Dergi kaydıyla preprint sürümü farklıysa iki kanıtı ayır. Kaynaklar DOI casefold, URL resolver ve normalize başlık/yazar ile tekilleştirildi. Birden fazla baskı kaydında dergi künyesi ve ayrı erişim kanıtı.
4. Odak dönemi 2014–24 Kasım 2026, yerleşik yöntem/raporlar için 1972–2013 istisnası. Güncel kaynak seçimi mevsimsel yangın ve etki araştırmasıyla dengelendi. Yayın tarihinden önce yayına alınmış sayı, online tarih varsa bu tarihle kaydedilir.
5. Dahil etme: 20 kullanıcı konusundan birine doğrudan yöntem/veri katkısı, doğrulanabilir birincil makale veya resmî rapor, açık hedef/ölçek veya yöntem katkısı. Hariç tutma: ilgisiz eşleşme, belirsiz DOI, aynı çalışmanın kopyası, doğrulanamayan yöntem iddiası, sırf sayıyı dolduran içerik. Resmî ürün dokümanları ayrı tutuldu.

## Arama terimleri ve kanallar

- `wildfire occurrence predictive modeling European Random Forest wildfire occurrence weather spatial cross validation`, `site:nhess.copernicus.org 23/65/2023 Fennoscandian AUC forest fire day resolution`, `Tonbul Veraverbeke wildfire susceptibility Turkey doi`.
- `SeasFire cube scientific data 0.25 8 days`, `NASA VIIRS 375 active fire Schroeder 2014 MODIS active fires Giglio 2016 cloud omission MCD64A1 Giglio 2018`, `van wagner 1987 development structure canadian forest fire weather index system`, `Next Day Wildfire Spread Huot`.
- `Roberts 2017 spatial temporal cross validation Valavi blockCV Meyer Pebesma area of applicability doi`, `Guo calibration modern neural networks`, `selective classification Geifman El Yaniv risk coverage`, `deep ensembles predictive uncertainty SHAP conformal covariate shift`, `site:docs.feast.dev point in time joins`.
- `post wildfire debris flow Staley 2017 rainfall thresholds`, `Upper limits for post-wildfire floods and distinction from debris flows`, `landslide post-wildfire landslide susceptibility peer reviewed`, `compound events Zscheischler Gill Malamud hazard interactions`.
- `ShakeAlert performance 2019 2023`, `Google flood forecasting ungauged watersheds Nearing Nature 2024`, `Cell2Fire Rothermel fire spread`, `AFAD AYDES`, `CEMS rapid mapping official`, `Open-Meteo single runs previous runs historical weather`.

Kaynak kanalları Crossref, OpenAlex, yayıncı araması, üniversite depoları, resmî Proceedings, NASA/USGS/USDA/Kanada teknik dökümanları ve Copernicus. Model/servis erişim kanıtları [platformlar](COMPETITIVE_ANALYSIS.md) ve [veri stratejisi](DATASET_STRATEGY.md) içinde ayrı.

## Sayım

52 dizin adayı kayıt bazında denetlendi. 48 DOI künyesi çözümlendi, 4 erişim/çözüm belirsizliği kaldı. Bunlardan farklı olarak 6 nihai Proceedings/kurum yayınının künyesi doğrudan resmî sayfadan doğrulandı. OpenAlex üç sorgu toplam 15 sonuç döndürdü; bu liste dizin adaylarıyla örtüşebilir ve aday sayısına eklenmedi. Tüm web arama hit'leri tek tek ekranlanmadığı için hit toplamı raporlanmıyor.

Nihai küme **40** kayıt: **21** yayımlanmış tam metinde yöntem/sonuç kanıtı, **18** özet, **1** dergi künyesi doğrulanan ve yöntem için preprint'i incelenen çalışma. 34 DOI ve 6 DOI'siz resmî künye. Kullanıcı adaylarının sekizinin künyesi çözümlendi, erişim düzeyleri farklı. Bir sonraki taramada candidate selection ve yöntem/abstract erişim koşulları yeniden doğrulanır. [Kayıt ve erişim kanıtı](VERIFIED_SOURCE_REGISTRY.md)

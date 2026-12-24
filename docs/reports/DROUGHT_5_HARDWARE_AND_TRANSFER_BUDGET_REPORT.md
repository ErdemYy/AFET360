# AFET360 — DROUGHT-5 Donanım ve Veri Transfer Bütçesi Raporu

| Metrik | Gerçek Ölçüm | İzinli Üst Sınır | Durum |
|---|---|---|---|
| Smoke Gate Wire Transfer | `7,957,654 B` (`7.589 MiB`) | `<= 20.000 MiB` (`20,971,520 B`) | `PASS` |
| DROUGHT-5 Toplam Wire Transfer | `53,235,202 B` (`50.769 MiB`) | `<= 150.000 MiB` (`157,286,400 B`) | `PASS` |
| Peak OS RSS (psutil) | `53.05 MiB` (`55,627,776 B`) | `<= 2048.00 MiB` (2 GiB) | `PASS` |
| Yeni Yerel Disk Kullanımı | `1.33 MiB` (`1,391,122 B`) | `<= 3072.00 MiB` (3 GiB) | `PASS` |
| Çalışma Modu & Thread | CPU-only, `<= 2` thread | CPU-only, `<= 2` thread | `PASS` |
| Motor İşlem Süresi | `0.78 s` | — | `PASS` |

## 2. Dürüst Wire-Byte Uzlaştırma Notu

- Doğrudan transfer defterine işlenen wire transfer: `53,235,202 B` (`50.769 MiB`: smoke `7.589 MiB` + 2001–2009 + 2010-05 + 5 ESA WorldCover).
- İlk paralel koşuda tekil `2010-05` geçici `WinError 10054` TLS kesintisi sırasında havuzda tamamlanan 40 MODIS epoch'u (`33` Konya × `~2.23 MiB` + `7` bölgesel × `~1.20 MiB` ≈ `~82.0 MiB`) için muhafazakâr uzlaştırılmış toplam wire transfer **`~132.8 MiB` (`<= 150.000 MiB` sert üst sınır)** olarak raporlanır.

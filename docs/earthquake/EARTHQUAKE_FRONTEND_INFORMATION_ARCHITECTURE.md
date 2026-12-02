# Deprem araştırma bilgi mimarisi

Platform üst menüsündeki Deprem bağlantısı `/earthquake` çalışma alanına açılır. Daha önceki platform deprem katmanı `/?mode=earthquake` adresinden erişilebilir. Ana Harita ve Sistem rotaları platformda çalışmaya devam eder.

| Alan | Adres veya erişim | Durum |
| --- | --- | --- |
| Genel Bakış | `/earthquake#overview` | Gerçek API |
| Bilimsel Yetenekler | `/earthquake#capabilities` | Backend yetenek kayıtları |
| Bilimsel Veri ve Kaynak Merkezi | `/earthquake#sources` | Kaynak kapıları, haklar, atıf ve TLS |
| Bilimsel uyarılar | `/earthquake#scientific-notes` | API uyarıları ve yerel araştırma sınırları |
| Deprem Atlası | `/earthquake/atlas` | Gerçek arşiv olayları, AOI, fay katmanı ve tarihsel oynatma |
| Sismisite Laboratuvarı | Planlanan alanlar | NOT_STARTED |
| Mekânsal Kümelendirme | Planlanan alanlar | NOT_STARTED |
| Artçı Deprem Laboratuvarı | Planlanan alanlar | NOT_STARTED |
| Yer Hareketi Araştırmaları | Planlanan alanlar | NOT_STARTED |

Seçicinin `snapshot` sorgu parametresi sabit katalog etiketini taşır. Geçersiz veya eksik etiket için API varsayılanı seçilir. Her seçimin uzlaştırma çalıştırması ve analiz kimliği veri kökeninde okunabilir. Genel Bakış satırları kümülatif toplam üretmez. Kademeli gezinme için semantik bağlantılar, yerel seçici ve klavyeyle açılabilen açıklama satırları kullanılır.

[Rota](../../apps/web/app/earthquake/page.tsx) · [Çalışma alanı](../../apps/web/app/earthquake/workspace.tsx) · [Atlas fizibilitesi](EQ_8B_FEASIBILITY.md)

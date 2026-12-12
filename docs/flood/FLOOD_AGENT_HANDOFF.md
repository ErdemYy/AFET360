# AFET360 — Sel ve Taşkın Modülü Ajan Devir Teslim Kaydı (Flood Handoff)

**Son Güncelleme:** 12 Aralık 2026  
**Son Ajan:** Google Antigravity  
**İzole Worktree:** `C:\Users\Erdem\Documents\AFET360-Flood`  
**Dal:** `antigravity/flood-fl0-foundation`  
**Taban Commit (`main`):** `01c7b99b243de47cac9e4471cf4b19e30781a492`  
**Mevcut Faz:** **FL-0 — `READY_FOR_REVIEW`** (FL-1 `NOT_STARTED`, kullanıcı açık kabulü beklenir)

---

## 1. Kalıcı Ajan Rol Paylaşımı

- **Antigravity:** Bilimsel araştırma, veri kaynak sicili, veri mühendisliği, FastAPI (`afet360_api.flood`), PostgreSQL/PostGIS, hidrolojik/ML algoritmalar, test, güvenlik ve API sözleşmeleri (FL-0..FL-8, FL-10).
- **Codex:** Profesyonel UI/UX, MapLibre görselleştirme, 10 bilimsel araştırma yüzeyi, erişilebilirlik ve görsel kabul (FL-9 — FL-0'da başlatılmadı).

---

## 2. FL-0'da Tamamlananlar

- İzole worktree `C:\Users\Erdem\Documents\AFET360-Flood` `main` (`01c7b99b`) üzerinden açıldı; mevcut 4 worktree (`AFET360`, `AFET360-Earthquake`, `AFET360-WildfireML`, `AFET360-CloudAcquisition`) ve PR #6/#7/#8/#9 dokunulmadan korundu.
- 51 akademik/bilimsel kaynak Crossref API üzerinden bağımsız olarak doğrulandı (`FLOOD_VERIFIED_REFERENCES.md`).
- 29 aday veri kaynağı üzerinde sınırlı metadata/API probları çalıştırıldı (`124.995 B` = `122,07 KiB`, sıfır toplu indirme, sıfır TLS kapatma) ve JSON Schema doğrulamalı makine-okunur sicil üretildi (`docs/flood/contracts/flood_data_source_registry.json`).
- 24 adet `docs/flood/*.md` teknik belgesi, 3 adet ADR (`0011`–`0013`) ve `docs/reports/FL_0_FOUNDATION_REPORT.md` oluşturuldu.
- Sel modülüne özgü Graphify izin listesi (`.graphifyignore`) ve temel graf güncellemesi doğrulandı.

---

## 3. Açık Engelleyiciler ve Sonraki Oturum Kuralları

1. **Kullanıcı Onayı Bekleyenler:** FL-0 kabulü; FL-1 başlangıç onayı; `MERIT Hydro` (CC BY-NC 4.0 / HTTP-only) ve `HydroSHEDS` lisans kullanım kararı; ileride `main` üzerindeki önceden mevcut `pnpm-audit` (`cross-spawn` / `minimatch`) bulgusunun PR #6 ile uzlaştırılması.
2. **Ulusal Veri Kısıtları:** DSİ AGİ, MGM istasyon/radar ve AFAD TABB açık makine-okunur API sunmamaktadır (`RESTRICTED` / `UNAVAILABLE`). FL-1..FL-6 açık küresel veri omurgasıyla ilerleyecektir.
3. **Sır/Veri Hijyeni:** Bu dosyaya ve Git'e asla kimlik bilgisi, token, ham uydu verisi veya kişisel yol yazılmaz.

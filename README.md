# PICkit4 Programlayıcı

Son güncelleme: 03.12.2026 · Sürüm 1.0.2

Microchip **PICkit 4** (ve PICkit 3, Snap, ICD 3/4, PKOB4, REAL ICE) için Python / Tkinter ile yazılmış masaüstü programlama arayüzü. Arka uç MPLAB X ile gelen `ipecmd.exe` (MPLAB IPE komut satırı). Bu nedenle pk2cmd'nin desteklemediği PICkit4 ve bütün aileler kullanılabilir: PIC10/12/16/18, PIC24, dsPIC, **PIC32**, AVR, SAM. Tek koşul, ailenin cihaz paketinin (DFP) kurulu olması.

## Gereken

- Windows, Python 3.10+ (Tkinter dahil)
- MPLAB X IDE / IPE (bu bilgisayarda v6.00): `ipecmd.exe` kendiliğinden bulunur
- Programlanacak ailenin cihaz paketi. Kurulu olanlar açılışta günlükte sayılır.
  **PIC32, PIC24 ve dsPIC paketleri şu an kurulu değil:** MPLAB X → *Tools → Packs* ile `PIC32MX_DFP`, `PIC32MZ-EF_DFP`, `PIC24F-GA-GB_DFP`, `dsPIC33E-GM-GP-MC-MU_DFP` … kurun; araç `~\.mchp_packs` klasörünü de tarar.

## Çalıştırma

`PICkit4.bat`'a çift tıklayın ya da:

```powershell
python -I pickit4_programlayici.py
```

## Kullanım

1. **İşlemci**: çoğu zaman elle seçmek gerekmez:
   - **Hex'ten:** hex seçilince, hex klasöründen yukarı doğru `settings.ini` (`deviceid:18F65K40`), `Araclar\yukleyici_ayar.py` (`PARCA`) ya da `Araclar\build_ayar.py` aranır ve işlemci doldurulur.
   - **Karttan bul:** seçili işlemci, son bulunanlar ve bilinen işlemciler (`PIC18F65K40`, `PIC18F6310`; `ayarlar.json` → `known_parts`) sırayla kimlik okumayla denenir, "found" diyen seçilir (her deneme ~18 sn). ipecmd yanlış işlemci verilince karttaki gerçek kimliği göstermediği için bütün listeyi taramak pratik değil; listede olmayan bir işlemciyi bir kez elle seçin, kimlik okuması başarılı olunca son bulunanlara eklenir.
   - **Elle:** yazdıkça süzülen listeden (ör. `PIC16F1939`, `PIC32MX795F512L`).
2. **Programlayıcı**: varsayılan `PK4 - PICkit 4`. Birden çok PICkit takılıysa seri numarasını yazın.
3. **Hex dosyası**: seçin; son 15 dosya listede kalır.
4. **Seçenekler**: kartı PICkit'ten besleme (varsayılan açık, 3.0 V; 1.8–5.5 V), yazdıktan sonra doğrulama, yazmadan önce cihaz kimliği denetimi (`-OV`, varsayılan açık), reset'ten bırakma, EEPROM'u koruma, LVP, önce VDD, AVR/SAM arayüzü (UPDI, ISP …).
5. **Düğmeler**: Kimlik oku · Programla · Doğrula · Oku (hex'e) · Sil · Boş mu? · Hex checksum · Durdur.

Programla ve Sil, işlemciyi, programlayıcıyı ve beslemeyi gösteren bir onay penceresi açar. Her komutun tam `ipecmd` satırı günlüğe yazılır.

## Notlar

- `ipecmd` Java tabanlıdır: her işlem 10–20 sn sürer. Türkçe yerel ayarda `-W3.3` gerilimini okuyamayıp varsayılana (3.00 V) düştüğü için araç onu İngilizce yerel ayarla başlatır.
- Kod korumalı (CP) hex'lerde Programla yazarken doğrular; ayrı Doğrula başarısız çıkar (kod 7).
- İlk bağlantıda ipecmd PICkit4'ün yazılımını kendiliğinden günceller.
- MPLAB X ya da IPE açıkken PICkit'i tutar; "Programlayıcı bulunamadı (kod 9)" görülürse onları kapatın.
- Ayarlar `ayarlar.json`'da tutulur (git dışı).
- Kod tanımlayıcıları ve yorumlar İngilizce, ekran metinleri Türkçe.

## Tarihçe

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| 1.0.2 | 03.12.2026 | Varsayılan besleme: PICkit'ten 3.0 V. İşlemci otomatik: hex seçilince proje dosyalarından, "Karttan bul" ile bilinen işlemcileri deneyerek (kartta denendi: 6310 değil → 65K40 bulundu, 35.8 sn). |
| 1.0.1 | 03.12.2026 | PICkit4 ile kartta denendi: bir PIC18F65K40 kartı (PICkit'ten 3.3 V) yazıldı, kullanıcı kimliği okundu. ipecmd İngilizce yerel ayarla çalıştırılıyor (3.3 V isteği 3.00 yerine 3.25 V veriyor). Programla artık ayrı `-Y` göndermiyor; Doğrula kod korumalı hex'te uyarıyor; kod 7 açıklaması. |
| 1.0.0 | 03.12.2026 | İlk sürüm: ipecmd arka ucu, işlemci listesi kurulu paketlerden, programla / doğrula / oku / sil / boş denetimi / checksum. Kartsız denendi (kod 9 doğru yorumlanıyor). |

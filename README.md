# PICkit4 Programlayıcı

Son güncelleme: 03.12.2026 · Sürüm 1.0.4

Microchip **PICkit 4** (ve PICkit 3, Snap, ICD 3/4, PKOB4, REAL ICE) için Python / Tkinter ile yazılmış masaüstü programlama arayüzü. Arka uç MPLAB IPE komut satırı (`ipecmd`). Bu nedenle pk2cmd'nin desteklemediği PICkit4 ve bütün aileler kullanılabilir: PIC10/12/16/18, PIC24, dsPIC, **PIC32**, AVR, SAM. Tek koşul, ailenin cihaz paketinin (DFP) bulunması.

## Gereken

- Windows 64 bit, Python 3.10+ (Tkinter dahil)
- `ipecmd`: program klasöründeki **`ipe\`** (taşınabilir kopya, MPLAB X gerekmez) ya da kurulu MPLAB X / IPE. `ipe\` varsa her zaman o kullanılır.
- Programlanacak ailenin cihaz paketi. Bulunanlar açılışta günlükte sayılır.
  **PIC32, PIC24 ve dsPIC paketleri şu an yok:** MPLAB X → *Tools → Packs* ile `PIC32MX_DFP`, `PIC32MZ-EF_DFP`, `PIC24F-GA-GB_DFP`, `dsPIC33E-GM-GP-MC-MU_DFP` … kurun, sonra `ipe\`'yi yeniden hazırlayın.

## Taşınabilir kopya (MPLAB X'siz bilgisayar)

`ipe\` git'te yok (~1.1 GB, Microchip lisansı). MPLAB X kurulu bir bilgisayarda bir kez hazırlanır:

```powershell
python -I hazirla_ipe.py
```

Betik kurulu MPLAB X'ten yalnız gerekenleri kopyalar:
- IPE ve kullandığı MPLAB kütüphaneleri
- MPLAB X'in Java'sı
- PICkit4 araç paketi (`--tum-araclar` ile Snap / ICD4 / PKOB4 de)
- Bütün cihaz paketleri, derleyici klasörleri (`xc8`, `xc16` …) çıkarılmış olarak
- Microchip WinUSB sürücüsü

Sonra program klasörünün tamamı (`ipe\` dahil) USB belleğe ya da NAS'a kopyalanıp başka bilgisayara konur.

Yeni bilgisayarda:
1. Python 3.10+ kurulu olmalı.
2. PICkit4'ü Windows tanımazsa (Aygıt Yöneticisi'nde "Microchip WinUSB Device" yoksa) **`Surucu_Kur.bat`** çalıştırılır; yönetici izni ister. Ardından PICkit4 çıkarılıp yeniden takılır.
3. `PICkit4.bat` ile açılır. Günlükte "Yerel ipecmd kullaniliyor" yazmalı.

ipecmd paket klasörünü kendi yerinden hesaplar (`ipe\mplab_platform\mplab_ipe\ipecmd.jar` → `ipe\packs`). Bu bilgisayarda doğrulandı: yalnız `ipe\packs`'teki bir paketin sürümü değiştirilince "DFP Version Used" o sürümü gösterdi; yerel kopyayla kartın kimliği de okundu (03.12.2026, PIC18F65K40). MPLAB X'i hiç görmemiş bir bilgisayarda henüz denenmedi.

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

**Menüler:**
- **Dosya → Çıkış**
- **Dil → Türkçe / English:** bütün ekran metinleri, onay pencereleri ve günlük mesajları seçilen dile geçer; ipecmd'nin kendi çıktısı İngilizce kalır. Seçim `ayarlar.json`'a kaydedilir, varsayılan Türkçe. İşlem sürerken dil değiştirilemez.
- **Yardım → Hakkında:** sürüm, geliştiren, kullanılan ipecmd (yerel kopya / kurulu MPLAB X), işlemci sayısı, Python / Tk sürümü, proje bağlantısı ve Microchip lisans notu.

## Notlar

- `ipecmd` Java tabanlıdır: her işlem 10–20 sn sürer. Türkçe yerel ayarda `-W3.3` gerilimini okuyamayıp varsayılana (3.00 V) düştüğü için araç onu İngilizce yerel ayarla başlatır.
- Kod korumalı (CP) hex'lerde Programla yazarken doğrular; ayrı Doğrula başarısız çıkar (kod 7).
- İlk bağlantıda ipecmd PICkit4'ün yazılımını kendiliğinden günceller.
- MPLAB X ya da IPE açıkken PICkit'i tutar; "Programlayıcı bulunamadı (kod 9)" görülürse onları kapatın.
- Ayarlar `ayarlar.json`'da tutulur (git dışı).
- Kod tanımlayıcıları ve yorumlar İngilizce. Ekran metinleri `TEXTS` tablosunda Türkçe ve İngilizce; yeni metin eklenirken iki dil birlikte yazılır.

## Tarihçe

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| 1.0.4 | 03.12.2026 | Türkçe / İngilizce dil seçeneği (Dil menüsü, bütün ekran metinleri ve mesajlar; Türkçe metinler artık Türkçe harflerle). Yardım → Hakkında penceresi. Dosya → Çıkış. İki dil ve Hakkında penceresi ekranda denendi; kart işlemleri değişmedi. |
| 1.0.3 | 03.12.2026 | Taşınabilir ipecmd: `hazirla_ipe.py` → `ipe\` (Java + IPE + paketler + sürücü, 1.1 GB); program önce `ipe\`'yi kullanır ve Java'yı doğrudan çalıştırır. `Surucu_Kur.bat`. "Invalid Device ID (0x0)" için Türkçe ipucu. Yerel kopyayla kartta kimlik okundu: PIC18 kartı, PICkit'ten 3.00 V, "Target device PIC18F65K40 found", Revision 0xa0040000, DFP 1.5.114 `ipe\packs`'ten. Yerel kopyayla kod korumalı bir hex yazıldı (`-M -OV`, 3.00 V): "Programming/Verify complete", "Program Succeeded", ardından kimlik yeniden okundu. |
| 1.0.2 | 03.12.2026 | Varsayılan besleme: PICkit'ten 3.0 V. İşlemci otomatik: hex seçilince proje dosyalarından, "Karttan bul" ile bilinen işlemcileri deneyerek (kartta denendi: 6310 değil → 65K40 bulundu, 35.8 sn). |
| 1.0.1 | 03.12.2026 | PICkit4 ile kartta denendi: bir PIC18F65K40 kartı (PICkit'ten 3.3 V) yazıldı, kullanıcı kimliği okundu. ipecmd İngilizce yerel ayarla çalıştırılıyor (3.3 V isteği 3.00 yerine 3.25 V veriyor). Programla artık ayrı `-Y` göndermiyor; Doğrula kod korumalı hex'te uyarıyor; kod 7 açıklaması. |
| 1.0.0 | 03.12.2026 | İlk sürüm: ipecmd arka ucu, işlemci listesi kurulu paketlerden, programla / doğrula / oku / sil / boş denetimi / checksum. Kartsız denendi (kod 9 doğru yorumlanıyor). |

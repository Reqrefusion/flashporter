# as2c geliştirmeleri ve AS2 / AVM1 araştırması

**Güncel öncelik, mevcut as2c AS3 → C sisteminin 3DS'te düzgün çalışması.** Aktif iş oynanış doğruluğu, kare düzeni ve 3DS doğrulaması. AS2/AVM1 desteği, Wii ve genel araç genişletmeleri sonraki aşamada. Buradaki öneri tablosunda P0/P1/P2, sonraki aşamanın kendi iç sırasını gösterir.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `AS2_VS_AS3_DIFFERENCES.md` | AS2 ile AS3 arasındaki dönüştürücü odaklı farklar; 67 maddelik kontrol listesi |
| `AS2_CONVERTER_FEASIBILITY.md` | AS2/AVM1 desteği için fizibilite, seçenekler, yol haritası |
| `FLASHPOINT_HALL_OF_FAME_AS2_AS3.md` | Flashpoint Hall of Fame oyunlarının SWF tag taramasıyla AS2/AS3 sınıflandırması |
| `PORTABLE_3DS_LIST_AS2_AS3.md` | Kullanıcının “3DS Portabale” listesindeki 47 oyunun AS2/AS3 sınıflandırması |

## Kısa durum

- AS1 ve AS2, AVM1 kullanır. AS3, AVM2/ABC kullanır.
- Mevcut as2c, AS3 kaynaklarından C üretir. Özgün AVM1 betiklerini çalıştırmak ayrı eylem okuyucusu, VM ve timeline/host katmanı gerektirir.
- AVM1 desteği geldiğinde as2c'nin SWF girişinden üretilen ilk çıktı küçük PC testleri ve tek bir gerçek oyun akışıyla doğrulanır.
- Papa’s Pizzeria ve yedi yerel AVM2 örneği statik olarak tarandı. Dino'nun özgün SWF'leri, Flashpoint arşivinin tamamı ve cihaz performansı bu turda doğrulanmadı.

## Önerilen okuma sırası

1. `AS2_CONVERTER_FEASIBILITY.md` — güncel 3DS önceliği, sonraki as2c geliştirmeleri ve AVM1 girişinin sınırı.
2. `AS2_VS_AS3_DIFFERENCES.md` — dil ve yürütme farkları.

Makine tabloları (CSV) ve SWF örnek kayıtları `../flixel-3ds/audit/as2` içinde durur.

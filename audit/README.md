# FlashPorter audit kayıtları

Bu klasör, FlashPorter flixel-3ds'ten ayrılırken (2026-11-27) oradaki audit klasöründen alınan raporlardan
**hâlâ açık iş içerenleri** tutar. Yapılmış bulgular ve tamamen kapanmış raporlar 27 Kasım'da silindi.
Özgün raporlar, ham kayıtlar (test günlükleri, kanıt arşivleri, CSV envanterleri) ve elle portlara ait
raporlar `../flixel-3ds/audit` içinde durur; buradaki bağlantılar oraya gider.

Raporlar yazıldıkları tarihteki ortak klasörü anlatır: içlerinde geçen satır numaraları ve `flixel/`,
`platform/3ds/main.c` gibi yollar o tarihe aittir.

| Belge | İçerik |
| --- | --- |
| [Kod taraması, 27 Kasım 2026](CODE_SCAN_2026-11-27.md) | Bu taramada bulunan P1/P2/P3 kod hataları, çalıştırılmış kanıtlar ve düzeltme durumu. 28.11: KS listesinde açık yok; 807/807 test |
| [Ruffle karşılaştırması, 27 Kasım 2026](RUFFLE_COMPARISON_2026-11-27.md) | Ruffle kaynağıyla iki turlu karşılaştırma: çevirici/derleme hataları, display list/fare, metin, Loader/ağ, XML/E4X, RegExp/Date ve API boşlukları. 28 Kasım: 807/807 test, RF-30 kapandı; RF-31/32/40 kısmi, kalan RF backlog'u açık |
| [Açık işler](3DS_AS2C_BIRLESIK_AUDIT.md) | Kalan performans, doğruluk, çevirici ve cihazda doğrulama işlerinin tek listesi |
| [Performans bulguları](PERFORMANCE_FINDINGS.md) | Açık PF kayıtları ve runtime.log alanlarının okunuşu |
| [Çevrilen oyun kodu](TRANSLATED_GAME_FINDINGS.md) · [Oyun kapsamı](TRANSLATED_GAME_INDEX.md) | Oyunların kendi kodundaki maliyetler; denenen sahneler |
| [Büyük performans projeleri](history/README.md) | Başlanmamış dört mimari proje |
| [as2c eksikleri](converters/AS2C_GAP_REPORT.md) · [Çevirici karşılaştırması](converters/CONVERTER_GAPS.md) | Desteklenmeyen dil özellikleri ve Flash API'leri |

## Araştırmalar

- [AS2 / AVM1 fizibilitesi](as2/AS2_CONVERTER_FEASIBILITY.md) ([AS2 klasörü](as2/README.md))
- [Flash dönüşüm yöntemleri](FLASH_CONVERTER_RECOMMENDATIONS.md),
  [üçüncü taraf Flash portları](THIRD_PARTY_FLASH_PORT_REVIEW.md), [Flaxe](FLAXE_TOOL_REVIEW.md)

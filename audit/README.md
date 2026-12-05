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
| (Büyük performans projeleri notu kaldırıldı) | |
| [as2c eksikleri](converters/AS2C_GAP_REPORT.md) · [Çevirici karşılaştırması](converters/CONVERTER_GAPS.md) | Desteklenmeyen dil özellikleri ve Flash API'leri |
| [as2c inceleme raporu, 16 Kasım 2026](AS2C_REVIEW_2026-11-16.md) | Çeviricinin o günkü durumu: test sonuçları, bulgular, öncelikler (eski bir anlık görüntü; 5.12'de `tools/as2c/REVIEW.md`'den taşındı) |
| [AS3 çeviricileri, 16 Kasım 2026](converters/AS3_CONVERTERS_2026-11-16.md) · [as2c, ax3 ve as3-js yan yana, 19 Kasım 2026](converters/AS2C_THREE_WAY_2026-11-19.md) | Tarihli karşılaştırmalar (5.12'de `docs/`'tan taşındı) |
| [Eksik Flash API envanteri](converters/missing_flash_api.csv) | 219 eksik Flash API sinifi (20 High, 125 Medium, 74 Low) |
| [Online (ağ) özellikleri](FLASH_ONLINE_FEATURES_AUDIT.md) | Flash online özellikleri, 3DS'te yapılabilirlik, HTTP/Socket/multiplayer planı |
| [AS2 API eksikleri](AS2_API_GAPS_AUDIT.md) | AS2/AVM1 destegi yok; AS2 API siniflari ve farklar |
| [AS2 vs AS3 detayli karsilastirma](AS2_VS_AS3_DETAILED_COMPARISON.md) | AS2 ve AS3 API'lerinin FlashPorter perspektifinden detayli karsilastirmasi (286 sinif, fark kategorileri) |
| [Starling kütüphane kaynakları ve Nape](STARLING_LIBRARY_SOURCES.md) | 11 Starling projesinin kaynakları nerede, indirilen kütüphaneler, Haxe ile yazılmış Nape için iki yol, fizik motorlarında (Box2D, Nape) izlenecek yol. 3.12: bekliyor |
| [Jangaroo'nun dil testleri ve JooFlash](JANGAROO_LANGUAGE_TESTS.md) | Alınan dil testleri, gösterdikleri çevirmen hataları (düzeltildi), JooFlash'ta neden alınacak bir şey olmadığı |
| [Stage3D ve Starling oyunları](STAGE3D_PLAN.md) | Ertelenen proje: neden, Hungry Hero'nun deneme çevirisinden ölçümler, aşamalar ve riskler |
| [Alt ekran ve 3D planı](LOWER_SCREENS_AND_3D_PLAN.md) | Alt ekranı ya da 3D'si olmayan 12 oyun; Blocks Cometh iki ekranda. 3.12: konuşuluyor |

## Araştırmalar

- (Eski AS2/AVM1 fizibilite araştırması ve üçüncü parti araç incelemeleri kaldırıldı; FlashPorter yalnızca AS3 hedefler.)

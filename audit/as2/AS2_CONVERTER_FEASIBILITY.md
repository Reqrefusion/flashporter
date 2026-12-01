# as2c geliştirme planı ve AS2 / AVM1 fizibilitesi

Tarih: **2026-11-25**  
Kapsam: Mevcut `as2c` çeviricisini geliştirmek, SWF araştırmasından AS3 → C hattına taşınabilecek işleri belirlemek ve AS1/AS2 girişini aynı araca eklemek. Papa’s Pizzeria ve Lego Dino Attack araştırma örnekleridir.  
Kanıt: Depodaki AS3 çeviri yolu, format ve çalışma zamanı belgeleri, yerel SWF'lerin statik taraması. Bu çalışma herhangi bir oyun, motor veya derleme kodunu değiştirmedi.

## 1. Güncel öncelik — mevcut sistemin 3DS'te düzgün çalışması

**Aktif iş, mevcut as2c AS3 → C hattıyla üretilen portların 3DS'te doğru ve akıcı çalışması.** Bu aşamada çevirici, Flash uyumluluk katmanı veya 3DS backend'inde yalnız mevcut portlarda ortaya çıkan doğruluk, oynanabilirlik ve performans sorunlarına yönelik iş yapılır.

- **Oynanış.** Port açılır, menüden oyuna girilir ve temel kontrol, çizim, ses ve varsa kayıt/yükleme davranışı gerçek akışta doğrulanır. Tekrarlanabilir hatalar mevcut betikli girdi ve trace ile sınanır. [Davranış testi yaklaşımı](../../../flixel-3ds/audit/TEST_STRATEGY.md#2-runtime-invariant-testleri-en-önemli-katman)
- **Kare düzeni.** Normal oyun saatinde portun hedef kare hızı ve ekrana sunulan kareler arasındaki süre ölçülür. Ortalama FPS ile birlikte uzun kareler ve kare süresi dağılımı izlenir. [Autotest ve sayaç sınırları](../PERFORMANCE_FINDINGS.md#2-log-alanlarını-doğru-okumak)
- **3DS doğrulaması.** PC ve Azahar regresyon kontrolleri mevcut akışta kullanılır. Gerçek 3DS ölçümleri cihazda yapıldığında ayrı kayda geçirilir. [Mevcut doğrulama durumu](../../docs/AS2C_GENERAL_PLAN.md#state-2026-11-23)

**Sonraki aşamaya alınan işler.** AS2/AVM1 desteği, Wii, genel SWF girişi ve mevcut 3DS sorununu çözmek için gerekmeyen araç genişletmeleri. Aşağıdaki P0/P1/P2 etiketleri sonraki aşamanın kendi iç sırasını gösterir.

### Sonraki aşama — as2c geliştirme adayları

Mevcut `tools/port.py`, translated derlemede `as2c.py --src … --flixel …` çağırır. `as2c.py` AS3 `.as` kaynaklarını C'ye çevirir. SWF'den çıkarılmış kaynak varsa `port.py`, `original_swf/scripts` ağacını seçebiliyor. `swf_roots()` adına rağmen sınıf köklerini SWF dosyasından okumuyor. `.as` kaynaklarındaki `[SWF]` ve `[Frame]` metadata'sını tarıyor. [Kaynak ve kök seçimi](../../tools/port.py#L425) · [Çevirici kaynak yükleme](../../tools/as2c/as2c.py#L202)

| Sıra | as2c'de geliştirilecek iş | Somut doğrulama |
|---|---|---|
| P0 · AS2-14 | **SWF inceleme ve kaynak kimliği.** İsteğe bağlı SWF girdisinden SHA-256, VM bayrağı ve sahne bilgilerini çıkar. AS3'te `SymbolClass` içindeki doküman sınıfını ve varlıkların bağlı sınıflarını mevcut kök/`keep` mekanizmasına aday olarak ver. Yalnız `--src` gelen portlar mevcut `[SWF]` akışını kullanır. | İki Canabalt arşiv sürümünü hash ile ayır. Fear Less! düğmelerini AVM1 betiği sayma. Bir AS3 portunda bulunan köklerin ve asset bağlarının kaynak ağacıyla uyuştuğunu göster. |
| P0 · AS2-15 | **Tam, makinece okunabilir dönüşüm tanıları.** Mevcut `gen_report.txt` içindeki parse hatası, linklenmeyen sınıf, çalışma anında çözülen ad, eksik C bildirimi ve `AS2C_TODO` verilerini tür, dosya, satır ve gerekçeyle yapılandırılmış çıktıya aktar. Oyun veya CI için açık hata politikası tanımla. | `gen_report.txt` bir grupta ilk 12 TODO örneğini gösteriyor. Yapılandırılmış rapor tüm satırları taşımalı. Çalışma anında Flash ile uyumlu hata üreten bir ad, gerçek çeviri hatasıyla aynı sınıfa konmamalı. |
| P0 · AS2-16 | **Üretimi doğruladıktan sonra yayımla.** `cmd_gen` mevcut geçici dizini kullanır. Doküman metadata'sı ve yapılandırılmış tanılar kontrol edildikten sonra kaynak ile `flash_game.c` birlikte yayımlanır. | Eksik doküman metadata'sı veya başarısız çeviride son başarılı çıktı korunur. Başarılı yeniden üretimde içeriği aynı C dosyalarının zaman damgaları korunur. |
| P1 · AS2-17 | **AS3 davranışını referansla ölç.** `tools/as2c/tests` içinde normal kaynak ve FFDec çıktısına özgü girdilerle test kur. Ruffle'ın girdi, sürüm ve beklenen trace'i ayrı tutma biçimini kullan. AS3 için AS3 beklentisi, AVM1 için AVM1 beklentisi kaydedilir. | İlk set, mevcut GAP raporundan bir derleyici davranışını ve kullanılan bir Flash API'sini kapsar. Orijinal ve çevrilmiş davranış ayrıştığında ilk fark raporlanır. |

[Mevcut üretim sırası](../../tools/port.py#L609) · [Mevcut tanı raporu](../../tools/as2c/as2c.py#L349) · [AS3 çevirici bulguları](../converters/AS2C_GAP_REPORT.md) · [Ruffle test biçimi](https://github.com/ruffle-rs/ruffle/blob/master/tests/README.md)

## 2. Aynı kullanılabilecek bileşenler ve AVM1 ihtiyaçları

| Bileşen | Bugünkü koddan alınacak parça | AVM1 için gereken |
|---|---|---|
| Çevirici ve derleme | Aynı `as2c` giriş noktası ve `tools/port.py` içinde üretim, derleme, dağıtım akışı. AS3 parser/emitter kendi girdi yolunda kullanılır. | SWF girdisinin sınıflandırılması, AVM1 çıktı yolu ve derlenecek ortak C yürütücüsünün seçimi. Mevcut build, `Flash_game` ve AS3 host dosyalarını doğrudan derlediği için başlangıç noktası seçilebilir olmalı. |
| Varlıklar | Çıkarılmış PNG/JPEG ve WAV/MP3 için mevcut ARGB/ses dönüştürücüleri ve paketleme altyapısı. | SWF karakter kimliği/linkage → varlık dosyası eşlemesi. Şekil, font ve sprite/timeline etiketlerini gerekli varlıklar ve yerleştirme bilgisine açan aşama. `[Embed]` ve `.as` klasörü taraması AS3 girdi yoluna aittir. |
| Grafik ve ses | Bitmap/piksel işlemleri ve GPU çizim komutları. `SoundBackend_*` ile ses yükleme, çalma ve durdurma. Mevcut PC/3DS uçları bu alt işlevleri sağlar. | AVM1 `MovieClip`, `Button`, `TextField` ve `Sound` host nesneleri bu alt işlevleri çağırır. SWF vektörleri için host'un kullanabileceği çizim verisi gerekir. Mevcut `Flash_frame` AS3 Stage/olay API'sini çağırır. |
| Bellek ve düşük seviye işlevler | String/bitmap işlevleri ve GC ayırıcı altyapısı adaydır. | AVM1 değer/prototype ve kapsam kuralları, AS3 `Any`/reflection davranışından bağımsız uygulanır. GC paylaşımı, AVM1 operand stack, register, closure ve host referanslarının doğru köklenmesi ve yazma bariyerlerinin sınanmasına bağlıdır. |
| Giriş ve test | `platform/common/script.c` girdi betikleri, PC koşusu, beklenen çıktı karşılaştırma biçimi. 3DS düğme ve touch girdisi alttan kullanılabilir. | AVM1 tuş/fare/clip event sırası, sanal saat ve trace çıktısı. Wii hedefinde ortak VM ve timeline, Wii çizim/ses/giriş/dosya uçlarına bağlanır. |
| AVM1 yürütme ve timeline | Her iki dilin kullandığı ortak alt işlevler üstte. | SWF/action okuyucu, stack/register/constant pool, ad ve prototype çözümleme, frame/depth/label ve buton semantiği. Bunlar AVM1 için yeni iş. |

[Çıktı derleme girdileri](../../tools/port.py#L129) · [Varlık dönüştürme](../../tools/port.py#L665) · [GPU komutları](../../flash/gpu.h) · [Ses katmanı](../../flash/sound_backend.h) · [AS3 frame/çizim çağrıları](../../platform/flash/flash_port.c#L417) · [GC arayüzü](../../as3/as3.h#L163) · [Betikli girdi](../../platform/common/script.c)

### AVM1 giriş akışı

Önerilen giriş ve çıktı akışı:

```text
AS3 .as kaynakları  → as2c AS3 parser/emitter → C kaynakları
AVM1 SWF           → as2c SWF/eylem okuyucu  → eylem ve timeline paketi + C bağlantı kodu
Her iki yol        → ortak girdi kimliği, tanılar, varlık doğrulama ve port derleme adımı
```

İlk AVM1 uygulamasında paket ortak C yorumlayıcısıyla çalışır. Bu aşama, eylem ve timeline semantiğini karşılaştırmalı testlerle sabitler. Gerçek oyun ölçümleri gerektirirse, as2c aynı eylem bloklarını ortak AVM1 çalışma zamanı işlevlerini çağıran C fonksiyonlarına çevirebilir. AS3 parser ve C emitter akışı mevcut görevini sürdürür. AS2 kaynak sözdiziminden AS3 üretmek, incelenen araçlarla doğrulanmış bir otomatik yol olmadığından elle kaynak inceleme tekniği olarak belgelenir.

1. **SWF hazırlama, PC'de.** Her girdinin yolu, SHA-256'sı, SWF sürümü, VM bayrağı ve ana/bağımlı dosya rolü kaydedilir. Eylemler sahibiyle birlikte çıkarılır: frame, sprite, init action, buton geçişi ve clip event. Gerekirse vektör, font ve ses konsol hedefi için dışarıda hazırlanır. Pakette format sürümü, etiket/varlık kimliği ve eylem ofseti korunur. [SWF sınıflandırma yöntemi](FLASHPOINT_HALL_OF_FAME_AS2_AS3.md#sınıflandırma-notları)
2. **Ortak AVM1 çekirdeği.** Operand stack, register, çağrı çerçevesi, constant pool ve scope chain ile başla. Şube hedefleri ve fonksiyon gövdeleri ayrıştırılır. Ardından `undefined`/`null` dönüşümleri, SWF sürümüne bağlı ad/karşılaştırma kuralları, prototype, accessor ve `super` çalışır. AS2 kaynak anotasyonlarıyla sınırlı bir parser, hazır SWF'ler için ilk aşamanın parçası değildir. `eval()` AVM1'de dinamik ad/yol çözümlemesidir; metni yeni ActionScript kodu olarak derlemez. [AS2 dil başvurusu](https://luis.leiva.name/asfl/docs/as2-langref.pdf) · [Ruffle AVM1 eylem okuyucusu](https://github.com/ruffle-rs/ruffle/blob/master/swf/src/avm1/read.rs)
3. **Timeline ve host.** Frame girme/çıkma sırası, depth'te yer değiştirme, label'a atlama, init action'ın bir kez çalışması, butonun hit state'i ve `_root/_parent/_level` çözümü çekirdekle birlikte test edilir. `MovieClip`, `Button`, `TextField`, klavye/fare ve ses davranışları hedef akışa göre eklenir. Bir SWF'nin `DoInitAction` kayıtları ve sprite içi eylemleri farklı yaşam döngülerine sahiptir. [Adobe SWF biçim belgesi, Actions](https://open-flash.github.io/mirrors/swf-spec-19.pdf#page=66)
4. **3DS/Wii bağlantısı.** VM, timeline ve paket okuyucusu ortak C olabilir. 3DS tarafındaki çizim, ses, dosya ve girdi işlevleri ancak sözleşmeleri ayrılarak paylaşılır. Mevcut `Flash_init` belge sınıfını AS3 reflection tablosundan kuruyor. Bu başlangıç akışı, AS3 `Any`/sözlük davranışı ve AS3 nesne başlıkları AVM1'e aynen bağlanamaz. GC ancak AVM1 kökleri, scope ve host referansları doğru izlenebiliyorsa paylaşılmalıdır. Wii yolu için ayrı çizim/ses/giriş adaptörü, paket formatında açık byte order ve devkitPPC derlemesi gerekir. Bu raporda 3DS veya Wii çalışması doğrulanmadı. [Mevcut Flash host sözleşmesi](../../platform/flash/flash_port.h)
5. **Birden çok SWF.** Her SWF kendi VM bayrağıyla değerlendirilir. AVM2 `Loader`, yüklenen AVM1 içeriğini `AVM1Movie` olarak görüntüleyebilir. AVM2 kodunun bunun içindeki AVM1 yöntem ve alanlarına doğrudan erişimi yoktur. Yalnız AVM1 hedefleyen ilk sürüm için iki VM arasında genel bir nesne köprüsü gerekmez. [AIR SDK, AVM1Movie](https://airsdk.dev/reference/actionscript/3.0/flash/display/AVM1Movie.html)

### Referans uygulamalardan alınabilecek teknikler

- **Papa’s** `swf_core.py` ve `gen_rig.py` ile depth, matrix ve renk dönüşümü bilgilerini rig/atlas verisine çıkarıyor. **Dino** map literal ve collision mask çıkarımına örnek. Bu araçlar seçilen animasyonları ve verileri hazırlamak için kullanışlıdır. Özgün eylemlerin karar verdiği timeline geçişleri için host yürütmesi gerekir. [Üçüncü taraf port incelemesi](../THIRD_PARTY_FLASH_PORT_REVIEW.md)
- **Lume/Samorost** incelemesinden alınabilecek parçalar girdi manifesti, çıktı doğrulaması ve aşamalı yayın. **FFDec** kaynak, p-code ve varlık inceleme aracı olarak kalır. **Flaxe** AS3 kaynak metnine yönelik desen değiştirme aracıdır. [Varlık hattı önerileri](../FLASH_CONVERTER_RECOMMENDATIONS.md) · [Flaxe incelemesi](../FLAXE_TOOL_REVIEW.md)

## 3. Yerel SWF doğrulaması

### Papa’s Pizzeria

`papaspizzeria_v2.swf`, CWS v9. SHA-256 `86ebb12d28020e534ebd5c9a04788f971cff08a4c73b900c40abff137a40d2c4`. `FileAttributes.ActionScript3=0`. ABC etiketleri 72 ve 82 yok.

| Ölçüm | Sonuç |
|---|---:|
| Ana timeline `DoAction` / `DoInitAction` | 6 / 101 |
| `DefineSprite` ve iç timeline'larındaki `DoAction` | 879 sprite / 703 eylem etiketi |
| `DefineButton2` | 69 sembol, 16 tanesinde sıfırdan farklı `ActionOffset`, 26 koşullu eylem bloğu |
| Clip eylemi taşıyan yerleştirmeler | 2 yerleştirme, 2 eylem bloğu, 37 eylem kaydı |
| Yalnız ana timeline `DoAction` + `DoInitAction` | 52.707 eylem kaydı, 907 fonksiyon tanımı |
| Sprite, buton ve clip eylemleri dahil | **57.276 eylem kaydı, 915 fonksiyon tanımı, 52 farklı opcode** |
| Genişletilmiş sayımda en sık 10 / 20 opcode | %89,7 / %96,5 |

Sayım FWS/CWS açma, ana liste ve `DefineSprite` içi etiketleri gezinme, `DoInitAction` sprite kimliğini atlama ve `DefineButton2` eylem ofsetlerini izleme üzerinden yapıldı. `DefineFunction`, `DefineFunction2`, `With` ve `Try` gövdeleri kendi uzunluklarıyla sayıldı. `ActionEnd` sonlandırıcıları sayıya alınmadı. İki `PlaceObject2` girdisinin clip eylem blokları da sayıldı. Ayrıca yüklenebilecek SWF'ler histogram dışında. Önceki rapordaki yaklaşık 52.814 değeri yerine kapsamı belirtilmiş iki yeniden sayım kullanıldı. Dosya kimliği ve diğer yerel örnekler [örnek kanıt tablosunda](../../../flixel-3ds/audit/as2/swf_sample_evidence.csv).

**%96,5, kodda görülme sıklığıdır.** Hedef oyun akışının çalıştığını göstermek için hangi frame/buton/clip event'inin gerçekten yürüdüğü ve hangi host çağrılarının yapıldığı da kaydedilmeli. Tek bir nadir opcode bile sipariş akışını durdurabilir. 52 farklı opcode sayısı yalnız taranan bloklar için geçerlidir.

### Lego Dino Attack ve Run 1

Dino'nun [hazırlama aracı](../../../FlashGame-Lego-Dino-Attack-3dsport/tools/prepare_game.py) ve [girdi listesi](../../../FlashGame-Lego-Dino-Attack-3dsport/README.md) çoklu SWF ihtiyacını gösteriyor. Yerel kaynak klasöründe gerekli özgün SWF'ler bulunmadığından bu turda launcher, oyun ve harita paketlerinin VM bayrakları veya opcode dağılımı doğrulanmadı. Plan için ilk iş, bu dosyalar elde edildiğinde bağımlılık grafiğini kurmak. Run 1'in ABC'den harita verisi çıkarması AS3 veri çıkarımına örnektir. Bu işlem tek başına oyunun `as2c` ile çevrilebildiğini veya 3DS'te çalıştığını göstermez. [Üçüncü taraf port incelemesi](../THIRD_PARTY_FLASH_PORT_REVIEW.md)

## 4. Sonraki aşama — küçük AVM1 SWF testleri

| Sıra | Teslim | Kabul ölçütü |
|---|---|---|
| P0 · as2c SWF envanteri | Hash'li SWF listesi ve çalıştırılabilir eylem blokları | VM bayrağı, sprite/etiket ve ofset izlenebilir. Opcode ve API kapsamı ayrı raporlanır. Eksik giriş ve bağımlılıklar açıkça belirtilir. |
| P0 · PC test çekirdeği | Küçük AVM1 SWF'leri için trace çalıştırıcısı + ilk timeline/host davranışları | SWF 6/7 ad çözümü, `undefined` dönüşümü, prototype/accessor, `with` scope, init action, frame atlaması, buton ve clip event sırası sürümlü beklenen çıktılarla karşılaştırılır. |
| P1 · Uçtan uca as2c çıktısı | Küçük bir SWF'de frame başlatma, butonla label'a geçme, çizim ve trace | Aynı SWF ve betikli girdide olay sırası, hedef clip yolu, frame label ve ilk sapma raporlanır. Senaryodaki desteklenmeyen eylem veya API sayısı sıfır olmalıdır. |
| P1 · Konsol dikey dilimi | Aynı paket ve çekirdek ile 3DS, ardından Wii | Benzer akışta sabit girdiler ve aynı semantik trace; hedef kare bütçesi, duvar süresi p95/p99, tepe bellek ve ses/kayıt davranışı hedef cihazda kaydedilir. |

**Test kaynağı.** Ruffle'ın SWF regresyon biçimi `test.swf`, `test.toml` ve beklenen trace'i ayrı tutuyor. Rascal ile küçük AVM1 girdileri farklı SWF sürümleri için yeniden derlenebiliyor. Ruffle koşusu sürüme sabitlenmeli. Bir sonuç orijinal Flash Player'dan alınmış beklentiyle ayrışırsa iki çıktı korunmalı. Başlangıç için [Ruffle test biçimi](https://github.com/ruffle-rs/ruffle/blob/master/tests/README.md), [test yazım rehberi](https://github.com/ruffle-rs/ruffle/blob/master/CONTRIBUTING.md) ve [JPEXS komut satırı](https://github.com/jindrapetrik/jpexs-decompiler/wiki/Commandline-arguments). İlk aktarılabilir örnek olarak [Ruffle AVM1 parseInt testi](https://github.com/ruffle-rs/ruffle/tree/master/tests/tests/swfs/avm1/parse_int) kullanılabilir.

**Terminoloji.** `as2_recommendations.csv` AS2-01..AS2-13 AVM1 gereksinimlerini ve AS2-14..AS2-17 gelecekteki as2c geliştirme adaylarını taşır. CSV öncelikleri sonraki aşamanın kendi iç sırasıdır. Aynı çekirdek ve host sözleşmesi oyunlar arasında paylaşılır. Profilin işi girdi ve bağımlılıkları, kontrol eşlemesini ve hedef akışı seçmektir. Opcode, scope veya timeline davranışı oyuna göre dallanmamalıdır.

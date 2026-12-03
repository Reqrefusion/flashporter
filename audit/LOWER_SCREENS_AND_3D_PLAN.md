# Alt ekranı ya da 3D'si olmayan oyunlar: plan (3 Aralık 2026)

**Durum:** Blocks Cometh'in iki ekranı ve 3D'si yapıldı, ötekiler konuşuluyor. "Karar" yazan satırlar kullanıcının kararı,
ötekiler öneri.

## Blocks Cometh: oyun alanı iki ekranda

* **Karar:** oyun alanı iki ekranı birden kaplar. Üst ekran sahnenin üst yarısı, alt ekran alt yarısı. Ayrı bir bilgi ekranı yok.
* Kamera orijinal kalır, karakter iki ekran arasında serbestçe dolaşır.
* Sahne 320x480 (GBPreloader.as `[SWF(width="320", height="480")]`): iki ekrana küçültülmeden sığar, üst ekranın yanlarında
  40'ar nokta boş kalır. Şimdi yarı boyutta tek ekranda.
* **Yapıldı (3 Aralık):** motorda genel seçenek, port.json `"translated": {"screens": "tall"}`. Alt ekrana dokunmak sahnenin alt yarısına
  denk gelir. Azahar'da 1500 kare: resim PC'dekiyle aynı görünüyor, süreler eskisiyle aynı [ölçüldü].
* Gerçek 3DS'te denenmedi. Dokunmayla oynanan yerleri (menü düğmeleri) ayrıca denenmedi.
* **3D yapıldı (3 Aralık):** `blockscometh-3ds/port/common/FlxSprite.c`, yalnız üst ekranda. Arkadan öne: gökyüzü 0,65, şehir 0,45, kirişler
  0,2, oynanan düzlem ve yandaki direkler 0, skor ve GAME OVER yazıları -0,4. Oynanan düzlem tam ekran seviyesinde, yoksa karakter ekran
  değiştirirken derinlik sıçrardı. Başlık ekranı tek resim, düz kaldı.
* Azahar'da 3D açık (8 nokta kayma) 3000 kare: oyunun durumu kayıtla aynı (51 denetimde 0 fark), ortalama 58,0 fps, 50 pencerenin 9'u
  55 fps altında; 3D'den önce de öyleydi [ölçüldü]. Derinliğin göze nasıl geldiği ancak gerçek 3DS'te görülür.
* Denenecek: karakter çoğu zaman iki ekranın birleştiği yere yakın duruyor (`camera_block`, `FlxG.follow`; koddan okundu). Rahatsız
  ederse konuşulacak.

## Öteki oyunlar

**Karar (kullanıcı, 3 Aralık):** üst ekranda hiçbir düğme ve menü kalmaz, hepsi alt ekranda ona göre yapılır; böylece çizimler yukarıda
rahat görünür. Anodyne'da canlar üstte kalır ama siyah şeritte değil, oyun alanının üstünde. Yeni parçalar: `docs/PORTING_GUIDE.md` 7.2.

Durum: hepsi yazıldı ve PC'de betikle oynanıp resimleri gözle bakıldı. Motor değişikliği 963 testin hepsinden geçti [ölçüldü].
**Azahar'da henüz denenmedi (hız, iki ekran, 3D), gerçek 3DS'te denenmedi.**

| Oyun | Alt ekran | 3D |
| --- | --- | --- |
| Canabalt | koşunun bilgileri, düğmeler | katman katman |
| Snailiad | büyük harita, dokunarak seçilen silahlar, özellikler, süre, bütün menüler, kontroller; B menüde geri | gökyüzü ve tepeler uzakta, ön plan ve yazılar önde |
| Anodyne | oda haritası, eşyalar, anahtarlar, kartlar, duraklatma menüsü, başlık | zemin geride, göstergeler önde |
| Robot Wants Kitty | gezdikçe açılan harita, on özellik, süre, ölüm, RESTART (iki dokunuş), başlık | arka duvar geride |
| LevelUp | gün, süre, seviyeler, menü ve sayfaları | var |
| Fearless | menüler ve koşu bilgileri | vardı |
| Pathfinding, Save, Tilemap, Collisions, Particles Demo | büyük düğmeler, haritaya dokunma | vardı |
| Replay Demo | değişmedi | vardı |

Kalan: Azahar denemeleri, düğme ve dokunma yerleri değişen oyunların yeni test betikleri ve kayıtları (eski kayıtlar eski yerlere dokunuyor).

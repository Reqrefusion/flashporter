# Alt ekranı ya da 3D'si olmayan oyunlar: plan (3 Aralık 2026)

**Durum:** Blocks Cometh'in iki ekranı yapıldı (3D'si yok), ötekiler konuşuluyor. "Karar" yazan satırlar kullanıcının kararı,
ötekiler öneri.

## Blocks Cometh: oyun alanı iki ekranda

* **Karar:** oyun alanı iki ekranı birden kaplar. Üst ekran sahnenin üst yarısı, alt ekran alt yarısı. Ayrı bir bilgi ekranı yok.
* Kamera orijinal kalır, karakter iki ekran arasında serbestçe dolaşır.
* Sahne 320x480 (GBPreloader.as `[SWF(width="320", height="480")]`): iki ekrana küçültülmeden sığar, üst ekranın yanlarında
  40'ar nokta boş kalır. Şimdi yarı boyutta tek ekranda.
* **Yapıldı (3 Aralık):** motorda genel seçenek, port.json `"translated": {"screens": "tall"}`. Alt ekrana dokunmak sahnenin alt yarısına
  denk gelir. Azahar'da 1500 kare: resim PC'dekiyle aynı görünüyor, süreler eskisiyle aynı [ölçüldü].
* Gerçek 3DS'te denenmedi. Dokunmayla oynanan yerleri (menü düğmeleri) ayrıca denenmedi.
* 3D yapılmadı. Olursa yalnız üst ekranda; oynanan düzlem tam ekran seviyesinde kalır, yoksa karakter ekran değiştirirken derinlik sıçrar.
* Denenecek: karakter çoğu zaman iki ekranın birleştiği yere yakın duruyor (`camera_block`, `FlxG.follow`; koddan okundu). Rahatsız
  ederse konuşulacak.

## Öteki oyunlar (öneri)

| Sıra | Oyun | Alt ekran | 3D |
| --- | --- | --- | --- |
| 2 | Canabalt | mesafe, en iyi skor, son koşular | katman katman şehir, binalar, koşucu |
| 3 | Snailiad | gezilen yerlerin haritası, can, silahlar, özellikler | gökyüzü, arka plan, zemin, ön plan ayrı haritalar |
| 4 | Anodyne | oda haritası, anahtarlar, can, kartlar, seçili eşya | yalnız yazı kutusu ve göstergeler öne |
| 4 | Robot Wants Kitty | harita, alınan özellikler, süre | arka plan geride |
| 5 | Fearless | koşarken mesafe, para, can; menülerde şimdiki gibi | var |
| 6 | LevelUp | can, özelliklerin seviyeleri, deneyim, başarımlar | önce hız: ortalaması kare başına 13 ms |
| 7 | Pathfinding, Save, Tilemap, Replay Demo | büyük dokunma düğmeleri, açıklamalar | var |

Harita çizen parça Snailiad için genel yazılır, ötekiler de kullanır.

## Cevabı beklenenler

1. Alta taşınan göstergeler üst ekrandan kalksın mı? (öneri: kalksın, can üstte de kalabilir)
2. Alt ekranda dokunarak eşya / silah değiştirilsin mi? (öneri: evet)
3. Harita yalnız gezilen yerleri mi göstersin? (öneri: evet) Robot Wants Kitty'de hiç harita yoktu: olsun mu?
4. Küçük demolar yapılsın mı?

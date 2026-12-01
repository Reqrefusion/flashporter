# Açık işler — AS2C ve translated 3DS

27 Kasım 2026. Bu dosyada yalnızca **yapılmamış** işler var. Yapılanlar ve nasıl yapıldıkları buradan
silindi: kayıtları [flixel-3ds'teki eski audit kopyasında](../../flixel-3ds/audit/AUDIT_VERDICT.md) ve
[genel planda](../docs/AS2C_GENERAL_PLAN.md). Küçük hata listesi (aşağıda "Doğruluk") 27 Kasım'da koda
bakılarak tek tek kontrol edildi.

Kural: oyunların kendi kodu (çevrilen Flixel dahil) değiştirilmez. Oyun koduna ait bir maliyet ancak
çevirici, runtime veya platformdaki genel bir değişiklikle azaltılabilir.

## Performans

| İş | Durum ve ölçüm |
| --- | --- |
| Snailiad'ın dünya kurulum karesi (2833) | Azahar'da 15,5 s → 13,4 s → **10,0 s** (genel dizgi, `split`, sayı ve `indexOf` yolları). Kalan iki kaynak: mini haritanın `FlxSprite.play` isim araması (türsüz dizide dinamik `.name` okuması, karesel) ve dünya haritasının 954.512 sayılık CSV'si. Genel yön: çeviricinin türsüz dizinin eleman türünü çıkarıp dinamik okumayı doğrudan alan okumasına çevirmesi. [Büyük projeler](history/AS2C_3DS_BUYUK_PERFORMANS_IYILESTIRMELERI_2026-11-26.md) |
| Major işaretleme sürerken düşen kareler | Nursery'den sonra Snailiad ortalaması 57 FPS. İşaretleme sürerken 60 karelik pencereler 46–51 FPS'e düşüyor, oyun karesi 11,7'den ~13,9 ms'ye çıkıyor. Bunun bariyerden mi yoksa adımdan mı geldiği henüz ayrılmadı. |
| Runtime bloklarının genç olmaması | Dizgiler, Array'ler ve closure'lar doğduklarında eski sayılıyor. Eski heap'in karede büyüdüğü ~6 KB'nin ~3,5 KB'ı bunlardan. |
| Snailiad kare 4369 | 607 ms, oyunun kendi kodunda (toplayıcı değil). |
| Kingdom render target değişimleri (PF-09) | Karede 27–47 hedef değişimi, 60 karede 42–84 kuyruk yeniden başlatması. Çözüm: GPU komutlarını hedefe göre gruplamak ([proje 3](history/AS2C_3DS_BUYUK_PERFORMANS_IYILESTIRMELERI_2026-11-26.md#3-gpuda-yüzey-sürümlerine-göre-çizimleri-planlamak)). Kingdom'un FPS'ini şu an daha çok GC ve oyun işi sınırlıyor. |
| Üretilen nesnelerin yalnız referans alanlarını taramak | Başlanmadı ([proje 4](history/AS2C_3DS_BUYUK_PERFORMANS_IYILESTIRMELERI_2026-11-26.md#4-üretilen-nesnelerde-gcnin-yalnız-referans-alanlarını-taraması)). |
| citro3d'nin her hedef değişiminde veri önbelleğini boşaltması | Snailiad profilinde ~%7. Bayrakları citro3d kaynağı olmadan doğrulanamadığı için değiştirilmedi. |
| Fear Less! Azahar zirvesi | 600–659 penceresinde 130 ms güncelleme; aynı kayıt PC'de en çok 1,33 ms. Kaynağı bulunmadı. |
| Diğer ölçüm ve iş yükü kayıtları | PF-05, PF-10, PF-11, PF-12, PF-14, PF-19, PF-21: [performans bulguları](PERFORMANCE_FINDINGS.md). |

## Oyunların kendi kodundaki maliyetler

Hepsi ölçülmüş, hiçbiri oyunda değiştirilmeyecek. Genel bir hızlandırma bunları dolaylı olarak düşürür.

- **Snailiad:** her `collide`/`overlap` kendi quadtree'sini kuruyor (karede 20 çağrı, ~2.400 ağaç ve liste düğümü); bir tarafı boş sorgular, aynı karede yeniden reddedilen çiftler, her katı karo için yeni `FlxPoint` (`preCollide`), mini haritanın isim araması, menüde ikinci `loadAll`, kullanılmadan önce hazırlanan dünya karoları.
- **SaveDemo:** düğme aynı kareyi her güncellemede yeniden kirletiyor.
- **MODE:** gruba eklemede iki tarama; döndürülmüş bitmap önbellek kontrolünden önce hazırlanıyor.
- **Anodyne:** her çizimde `sortables` sıralaması (TG-08) ve tam ekran efektleri (TG-09).
- **Kingdom, Blocks Cometh, ReplayDemo:** TG-01–04, TG-06, TG-11 ([oyun bulguları](TRANSLATED_GAME_FINDINGS.md)).
- **120 FPS isteği:** ekran turu başına bir Flash karesi çalışıyor; Flixel'in geçen süre hesabı oyun hızını koruyor. Bilinçli karar.

## Doğruluk: açık küçük hatalar (P3)

27 Kasım'da kodda hâlâ var:

- **Runtime:** `field_write` bir struct alanına değerin sınıfını kontrol etmeden `memcpy` yapıyor (türsüz yanlış değerde fazla okuma); XML/AMF okuyucularında derinlik sınırı yok; `class_extra` tablosu 128 sınıfla sınırlı; süpürme sırasında tahsis yapan bir finalizer (bugün yok); null bir Array'den okuma TypeError #1009 yerine undefined veriyor.
- **Flash/GPU:** bekleyen tint'i olan bir görünümde `getPixel32` tintsiz piksel veriyor; metin ColorTransform'un yalnız alfasını uyguluyor; `Gpu_draw` yüzey kaynağında kırpmayı kaybediyor; `copyPixelsMasked` GPU kamerası için kaydedilmiyor; bitmap dolgusu her zaman tekrarlıyor (`repeat=false` yok); `gpuSparse` ofsetleri tutarsız. (3DS'te `GPUCMD_REFLECT` 27.11 19:04 itibarıyla kodda çiziliyor, Azahar/cihazda henüz görülmedi; [CODE_SCAN KS-10](CODE_SCAN_2026-11-27.md).)
- **Kütüphane:** `URLStream` dosyayı metin olarak okuyor (ikili veri bozulur); RegExp köşe durumları (`/[]/`, `[\b]`, Unicode boşluklar); `Loader` genişlik/yükseklik ve eksik dosya; `TextField.maxChars`/`restrict` uygulanmıyor; `URLLoader.close`, `SoundMixer.computeSpectrum` ve `ApplicationDomain` ad listesi boş.
- **Araçlar:** `as2c --only` çıktısı linklenmiyor.

## Çevirici kapsamı

`Proxy`, aynı adlı iki custom namespace, AS3 `include` / `CONFIG::` ve eksik Flash API'leri (`SimpleButton`, `StyleSheet`, `GraphicsPath`, gradient filtreleri, soketler, `UncaughtErrorEvent` ve diğerleri). Bugünkü 23 oyunun hiçbiri bunları kullanmıyor. [Ayrıntılı rapor](converters/AS2C_GAP_REPORT.md) · [Karşılaştırma](converters/CONVERTER_GAPS.md)

## Düzeltildi, gerçek cihazda veya hedef senaryoda denenmedi

Kod değişti ve derleniyor; bu yollar 3DS'te ya da kendi hata senaryosunda çalıştırılmadı. Ayrıntılar eski
kopyadaki raporlarda.

- 3DS girdisi ve replay: iki oyun karesi arasındaki tuş geçişleri, `.sol.old` başlangıç kaydı, eski `.sol.start` dosyaları (DS-03/04, EKT-02/03). [Rapor](../../flixel-3ds/audit/history/AS2C_3DS_DUZELTME_SONRASI_AUDIT_2026-11-26.md)
- Ses ve sistem: ses konumu, akış tamponu hataları, HOME menüsü ve uyku (OT-06, OT-08, OT-09). [Rapor](../../flixel-3ds/audit/history/AS2C_3DS_UZUN_OTURUM_AUDIT_2026-11-25.md)
- Ekran: doku ayrılamazsa ne olduğu (F3DS-09/OF-03), stereo sağ gözün güncel kareyi okuması (OF-05), GFX-02'nin 3DS backend'i.
- GC: zayıf dinleyici ve zayıf Dictionary anahtarının toplama sonrası bırakılması (OT-01, LSCAN-08), `realloc` hatasında havuz tablosu (AUD-037).
- Varlık ve ses hata yolları, gerçek saatli timer (EKT-04–06, OT-05). [Rapor](../../flixel-3ds/audit/history/AS2C_3DS_EK_TARAMA_2026-11-25.md)
- Derleme ve test araçları: bozuk metadata, artımlı derleme, eski görüntü, emülatör süreç sahipliği, kayıt geri yükleme, özel SD yolu (F3DS-03, DER-01–10). [Rapor](../../flixel-3ds/audit/history/AS2C_3DS_DERLEME_TEST_AUDIT_2026-11-25.md)
- Kenar durumları: eşleme tablosu değişirken tuş bırakma; ses bitiş callback'inde kanal ekleme/silme; aynı ses seviyesi atlanırken ana ses değişimi; hazır bitmap değiştirilince üst kapsayıcının sınırı.
- Nursery: Azahar'da ölçüldü, gerçek New/Old 3DS'te ölçülmedi. Old 3DS için daha küçük nursery denenmedi.

# as2c — Kapatılacak Eksiklerin Ayrıntılı Raporu

Tarih: **2026-11-23**. GAP-03 (tembel static başlatma) yapıldı ve 27 Kasım'da bu rapordan çıkarıldı (test `T_Statics`). Kapsam: `flixel-3ds` içindeki `tools/as2c` ve C/3DS runtime.
Karşılaştırma: **AX3** (AS3→Haxe) ve **as3-js** (AS3→JavaScript).

Bu rapor, `CONVERTER_GAPS.md` içindeki özeti tek tek açılımlandırır. Her eksik için
durum, kanıt, etki, yeniden üretim, beklenen AS3 davranışı, çözüm planı ve kabul kriteri
vardır. Hiçbir kaynak kod değiştirilmedi.

**Güncel kapsam.** P1/P2/P3, bu karşılaştırmadaki eksiklerin göreli önemini gösterir.
Aktif öncelik mevcut translated portların 3DS'te doğru ve akıcı çalışmasıdır. Buradaki
bir eksik bu portlarda doğrulanmış bir hataya yol açıyorsa aktif çalışma kapsamında
değerlendirilir. Genel dil, API ve araç genişletmeleri sonraki aşamadadır.
[3DS önceliği](../../docs/AS2C_GENERAL_PLAN.md)

## 0. Yönetici özeti

| ID | Eksik | Öncelik | Durum | Ana etki |
|---|---|---|---|---|
| GAP-01 | Proxy trap dispatch | **P1** | Açık | Dinamik Proxy tabanlı API'ler |
| GAP-02 | İki custom namespace'in aynı adı çakıştırması | **P2** | Açık | İç API/namespace kullanan kod |
| GAP-04 | `SimpleButton` | P2 | Açık | UI/menu butonları |
| GAP-05 | `StyleSheet`, `TextRenderer`, `TextSnapshot` | P2 | Açık | HTML/CSS metin, metin ölçümü |
| GAP-06 | `GraphicsPath` + `Graphics*Fill/Stroke` | P2 | Açık | Vektörel çizim |
| GAP-07 | `GradientGlowFilter`, `GradientBevelFilter` | P3 | Açık | Görsel efektler |
| GAP-08 | `Socket`, `XMLSocket`, `Responder`, `FileReferenceList` | P3 | Açık | Ağ/yuva tabanlı oyunlar |
| GAP-09 | `UncaughtErrorEvent` | P3 | Açık | Global hata gözlemi |
| GAP-10 | `FrameLabel`, `Scene`, `KeyboardType`, `MouseCursorData`, `Orientation3D` | P4 | Açık | Nadir API'ler |
| GAP-11 | AS3 `include` ön işleme | P2 | Açık | Çok dosyalı kaynak düzeni |
| GAP-12 | `CONFIG::` compile constants | P2 | Açık | Debug/release/platform dalları |
| GAP-13 | Platform kaynak varyantları (`Foo.node.as`) | P3 | Açık | Platforma özel kaynak |
| GAP-14 | SWC / API-only girdi | P3 | Açık | Gövdesiz kütüphane yüzeyi |
| GAP-15 | `#line` / kaynak eşleme | P3 | Açık | Üretilen C'de hata ayıklama |
| GAP-16 | AS3 `with` | P4 | Ortak sınır | Üç dönüştürücüde de yok |
| GAP-17 | Getter'ın field ile override'ı | — | Doğrulanmadı | Muhtemelen eksik değil |

**Kısa sonuç:** as2c doğruluk ve 3DS uygunluğunda önde; en büyük açıklar Proxy,
namespace çakışması, lazy static ve Flash API yüzeyidir. Araç tarafında `include`,
`CONFIG::`, platform varyantları ve SWC/API-only girdi rakiplerde var.

## 0.1 Kanıt tabanı

- as2c, 23 Kasım kanıtı: 515 dosya / 76.843 satır; 131 AS3 testi. PC paketi **398/398**
  ve devkitARM derleme kontrolünü içeriyor. **121/121 Azahar birim testi** düzeltmelerden
  önceki koşuya ait. [Denetim doğrulaması](../../../flixel-3ds/audit/AUDIT_VERDICT.md#verification)
- AX3: 80 derleyici dosyası / 15.332 satır tam okundu; 131 testin **81'i** Haxe üretti.
- as3-js: 12 derleyici dosyası / 12.882 satır tam okundu; varsayılan `translationMode=3`
  ile 131 testin **56'sı** JS üretti.
- Satır kayıtları: `ax3_lines.csv`, `as3js_lines.csv`; SHA-1 doğrulaması
  `../evidence/converter_lines_verify.txt`.
- Test matrisleri: `ax3_test_matrix.csv`, `as3js_test_matrix.csv`.
- Özellik matrisi: `feature_probes.csv`.
- Ayrıntılı karşılaştırma: `CONVERTER_GAPS.md`.
- Çalıştırma kanıtları: `../evidence/converter_runs.txt`.

---

# GAP-01 — Proxy trap dispatch yok

**Öncelik:** P1. **Durum:** açık; as2c'de parse/emit var, runtime dispatch yok.

## Ne var?

as2c `Proxy` ve `flash_proxy` sözdizimini kabul ediyor. Örneğin:

```actionscript3
public dynamic class P extends Proxy {
    override flash_proxy function getProperty(n:*):* { return "got:" + n; }
}
```

`as2c` bu sınıfı çeviriyor ve `P_getProperty` C fonksiyonunu üretiyor. Ancak dinamik
erişim yolu `as3rt.c` içindeki `dyn_get_in`/`dyn_set`/`dyn_callv` fonksiyonları Proxy'ye
bakmıyor. `dyn_get_in` (as3rt.c:3123-3225) sırasıyla engine struct, Dictionary, Array,
XML, ByteArray ve Bitmap özel durumlarını işliyor; sonra normal alan/metot tablosuna
bakıyor. Proxy `getProperty`/`setProperty`/`callProperty`/`deleteProperty` çağrılmıyor.
`hasProperty`/`in` ve `nextName*` yolu da yok.

## Kanıt

- as2c `Probe.c`: `P_getProperty` üretiliyor; fakat `p.foo` için `dyn_get` kullanılıyor.
- `as3rt.c` içinde Proxy dağıtımı yok; yalnızca ilgisiz `setPropertyIsEnumerable` var.
- as3-js: `playerglobal/flash/utils/Proxy.as:17-129` runtime sınıfı;
  `TranslatorProto.as:2032/2134/2183/2186` dinamik `$$get/$$set/$$call/$$delete`.
  Ancak varsayılan `TranslatorPrototype` `_dynamicPropertyAccess=false`
  (`TranslatorPrototype.as:24-25`), yani varsayılan modda Proxy çalışmıyor.
- as3-js'te `hasProperty`/`in` yolu yok; node probe'u `$ is not defined` veriyor
  (`as3_js.node.1.js:4582`, `$` yalnız browser prelude'unda).
- AX3'te doğrulanmış Proxy yolu yok.

## Etki

Proxy tabanlı dinamik API'ler (uzaktan erişim, özel koleksiyonlar, oyun içi komut
çözücüler) as2c'de sessizce `undefined`/etkisiz kalır. Flixel oyunlarının çoğu Proxy
kullanmasa da, genel AS3 uyumluluğu ve kütüphane kodu için P1'dir.

## Test

`T_Proxy`:

```actionscript3
package {
    import flash.utils.Proxy;
    import flash.utils.flash_proxy;

    public dynamic class P extends Proxy {
        private var store:Object = {};
        override flash_proxy function getProperty(n:*):* { return store[n]; }
        override flash_proxy function setProperty(n:*, v:*):void { store[n] = v; }
        override flash_proxy function callProperty(n:*, ...args):* { return String(n) + ":" + args.length; }
        override flash_proxy function deleteProperty(n:*):Boolean { return delete store[n]; }
        override flash_proxy function hasProperty(n:*):Boolean { return store[n] !== undefined; }
    }

    public class T_Proxy {
        public static function run():void {
            var p:P = new P();
            p.a = 1;
            trace(p.a);            // 1
            trace(p.m(1, 2));      // m:2
            trace("a" in p);       // true
            trace(delete p.a);     // true
            trace("a" in p);       // false
        }
    }
}
```

Beklenen: `1`, `m:2`, `true`, `true`, `false`.

Ek test `T_ProxyEnum`: `nextNameIndex`/`nextName`/`nextValue` ile `for each` ve `for in`.

## Çözüm planı

1. Runtime'da `Proxy` işaretini tanı: `flash.utils.Proxy` sınıfı veya `As3Class` üst zinciri.
2. `dyn_get_in`/`dyn_set`/`dyn_delete`/`dyn_callv` başında Proxy hook'u dene:
   `getProperty`, `setProperty`, `deleteProperty`, `callProperty`, `hasProperty`.
3. `for in`/`for each` üretimini Proxy için `nextNameIndex`/`nextName`/`nextValue`
   protokolüne yönlendir.
4. `Proxy` taban sınıfını `tools/as2c/lib/flash/utils/Proxy.as` olarak ekle; alt sınıfların
   override'ları C'ye normal metot olarak çıksın.
5. `hasProperty` için `in` operatörünü `dyn_has` üzerinden geçir.
6. Testleri ASan + collector stress + incremental modda çalıştır.

## Kabul kriterleri

- `T_Proxy` ve `T_ProxyEnum` üç modda geçer.
- Proxy olmayan dinamik sınıflarda davranış değişmez.
- `Expr`/`in`/`delete` için mevcut `T_Dynamic`, `T_DictKeys`, `T_OwnProps` testleri geçer.
- Proxy sınıfı `Proxy.as` yoksa parse aşamasında anlaşılır hata verir (sessiz `undefined`
  yok).

**Efor:** M. **Risk:** Orta; `dyn_*` sıcak yol, her erişimde Proxy kontrolü maliyet
getirebilir. Proxy olmayan nesnelerde hızlı bir sınıf biti/flag ile kontrol edilmeli.

---

# GAP-02 — Aynı adlı iki custom namespace çakışıyor

**Öncelik:** P2. **Durum:** açık; as2c namespace'i public'e indiriyor.

## Ne var?

as2c basit namespace sözdizimini kabul ediyor:

```actionscript3
public namespace ns;
ns static var value:int = 1;
trace(ns::value);
```

Ancak `parse.py:352` açıkça "as2c takes namespaced members as public" diyor;
`parse.py:751` `obj.ns::name` / `ns::name` yolunda namespace'i atıyor. İki namespace aynı
üye adını taşırsa C sembolü çakışıyor.

## Kanıt

Probe:

```actionscript3
public namespace nsA;
public namespace nsB;
public class Probe {
    nsA static var value:int = 1;
    nsB static var value:int = 2;
    public static function run():void { trace(nsA::value, nsB::value); }
}
```

as2c çıktısı: `int32_t Probe_value = 2;`; `run` iki kez `Probe_value` okuyor; beklenen
`1 2`, gözlenen `2 2`.

- AX3: `NamespacedToPublic.hx` alanları public yapıyor; aynı çakışma.
- as3-js: varsayılan `TranslatorPrototype.as:870` custom static property'yi,
  `:932` custom instance property'yi, `:1396`/`:1468` accessor'ları reddediyor;
  `TranslatorProto` kısmi destekliyor, fakat kendi bug'ları var. Yani tam bir örnek yok.

## Etki

Aynı adı farklı namespace'lerde kullanan kütüphane/oyun kodu yanlış değer okur; çakışma
sessiz olduğu için hata ayıklaması zordur. Özellikle `mx_internal`, `mx.core`, özel
`org.flixel` namespace'leri olan kodlarda risk.

## Test

`T_NamespaceDuplicate`:

```actionscript3
package {
    public namespace nsA;
    public namespace nsB;
    public class T_NamespaceDuplicate {
        nsA static var value:int = 1;
        nsB static var value:int = 2;
        public static function run():void {
            trace(nsA::value, nsB::value);   // 1 2
        }
    }
}
```

Ek test: aynı adlı instance field, aynı adlı metot ve aynı adlı accessor.

## Çözüm planı

1. Parser'da namespace qualifier'ı AST'de koru; `parse.py:751`'deki "drop" davranışını
   kaldır.
2. C sembol adına namespace'i ekle: `Class_nsA_value`, `Class_nsB_value`; metotlarda
   `Class_nsA_method`.
3. `emit.py` üye çözümlemesinde qualifier'ı anahtar olarak kullan; `use namespace`
   kapsamını takip et.
4. Aynı namespace + ad gerçekten çakışıyorsa derleme hatası ver.
5. QName/dinamik erişimde namespace URI/localName eşlemesini koru.
6. Eski public davranışı için migration: namespace'siz erişim yalnızca tek aday varsa
   çalışsın.

## Kabul kriterleri

- `T_NamespaceDuplicate` `1 2` verir.
- Tek namespace'li mevcut kod bozulmaz.
- `new QName(...)`, `use namespace`, `ns::member` testleri geçer.
- Çakışan iki namespace aynı C sembolüne düşmez; sembol tablosunda görünür.

**Efor:** M/L. **Risk:** Yüksek; parser/emit sembol isimlendirmesi geniş bir alanı etkiler.
Önce yalnızca statik alanlar/metotlar için dar kapsamlı çözüm, sonra accessor'lar.

---

# GAP-04 — `SimpleButton` yok

**Öncelik:** P2. **Durum:** açık; sınıf `tools/as2c/lib/flash/display` altında yok.

## Ne var?

Flixel'in kendi `FlxButton`'ı var; fakat AS3 `flash.display.SimpleButton` kullanan oyun
kodu as2c'de çözümlenemiyor. `DisplayObject`, `InteractiveObject`, `Sprite`, `MovieClip`
var; `SimpleButton` yok.

## Kanıt

- `Get-ChildItem tools/as2c/lib/flash/display` listesinde `SimpleButton.as` yok.
- as3-js `playerglobal/flash/display/SimpleButton.player.as` (357 satır) stub'ı var.
- AX3 SWC üzerinden `SimpleButton` tipini biliyor.

## Etki

Menü/buton ekranları `SimpleButton` kullanan oyunlarda derleme/çalışma hatası. Flixel
oyunlarında çoğunlukla `FlxButton` kullanılsa da, Flash kütüphanesi/örnek kod uyumu için
gerekli.

## Test

`T_SimpleButton`:

```actionscript3
var b:SimpleButton = new SimpleButton(upState, overState, downState, hitState);
trace(b.hitTestState != null, b.upState != null);
b.addEventListener(MouseEvent.CLICK, function(e:MouseEvent):void { trace("click"); });
```

Beklenen: state'ler korunur, `CLICK` bir kez gelir; `hitTestState` hit alanını belirler.

## Çözüm planı

1. `SimpleButton.as` ekle; dört state `DisplayObject`, `useHandCursor`, `enabled`,
   `trackAsMenu`, `hitTestState`.
2. `hitTest`/mouse olaylarını `hitTestState` üzerinden yürüt.
3. `CLICK`/`MOUSE_DOWN`/`MOUSE_UP`/`ROLL_OVER`/`ROLL_OUT` üret.
4. `InteractiveObject`/`DisplayObjectContainer` ile uyumlu ol.
5. Testte state görselleri ve hit alanı doğrulanır.

## Kabul kriterleri

- `T_SimpleButton` üç modda geçer.
- Mevcut `T_Display`/`T_Events` bozulmaz.
- `SimpleButton` yoksa değil; sınıf tam.

**Efor:** S/M. **Risk:** Düşük/orta; display list ve event sistemine bağlı.

---

# GAP-05 — `StyleSheet`, `TextRenderer`, `TextSnapshot` yok

**Öncelik:** P2. **Durum:** açık; `StyleSheet` yalnızca kullanılmayan bir property.

## Ne var?

- `TextField.as:40` `public var styleSheet:Object;` var; fakat setter/CSS uygulaması yok.
- `TextField.as:133-139` `htmlText` getter/setter tag'leri temizliyor; CSS/`StyleSheet`
  uygulamıyor.
- `TextRenderer`, `TextSnapshot` sınıfları yok.
- as3-js bu sınıfları playerglobal stub'larında taşıyor.

## Kanıt

- `tools/as2c/lib/flash/text` listesinde `StyleSheet.as`, `TextRenderer.as`,
  `TextSnapshot.as` yok; `TextField.as:40` yalnızca kullanılmayan `styleSheet:Object`
  alanını taşıyor.
- `TextField.as:133-139` `htmlText` tag'lerini temizliyor; CSS/class uygulaması yok.
- as3-js `playerglobal/flash/text/StyleSheet.player.as` (82), `TextRenderer` (54),
  `TextSnapshot` (70) stub'larına sahip.

## Etki

HTML/CSS tabanlı metin, `TextRenderer` ile ölçüm/çizim ve `TextSnapshot` ile metin
içeriği okuyan oyunlar as2c'de çalışmaz. Flixel'in kendi `FlxText`'i çoğu oyunda yeterli;
fakat Flash UI kütüphaneleri için gerekli.

## Test

`T_StyleSheet`:

```actionscript3
var tf:TextField = new TextField();
var ss:StyleSheet = new StyleSheet();
ss.setStyle(".red", {color:"#ff0000"});
tf.styleSheet = ss;
tf.htmlText = '<p class="red">hello</p>';
trace(tf.text);
```

Beklenen: `hello`; renk uygulanmış (piksel testi). `T_TextSnapshot`:
`new TextSnapshot(mc).getText(0, len)`.

## Çözüm planı

1. `StyleSheet.as`: `setStyle`, `getStyle`, `clear`, `styleNames`; TextField HTML
   parser'ına sınıf/etiket eşlemesi ekle.
2. `TextRenderer`: `getBitmapData`, `draw`; TextField satır/ölçüm altyapısını kullan.
3. `TextSnapshot`: `getText`, `getSelected`, `hitTestTextNearPos`, `setSelected`;
   display list'teki text parçalarını topla.
4. Testlerde renk/ölçüm/piksel doğrula.

## Kabul kriterleri

- `T_StyleSheet`, `T_TextRenderer`, `T_TextSnapshot` üç modda geçer.
- Mevcut `T_Text`/`T_AuditLang` bozulmaz.
- CSS yoksa htmlText tag temizleme davranışı korunur.

**Efor:** M. **Risk:** Orta; text layout ve HTML parser genişler.

---

# GAP-06 — `GraphicsPath` ve `Graphics*Fill/Stroke` yok

**Öncelik:** P2. **Durum:** açık; `Graphics` temel çizim yapıyor, veri sınıfları yok.

## Ne var?

`Graphics.as` `beginFill`, `lineStyle`, `moveTo`, `lineTo`, `curveTo`, `drawCircle`,
`drawRect` gibi temel API'leri destekliyor. Fakat AS3 `GraphicsPath`, `GraphicsSolidFill`,
`GraphicsGradientFill`, `GraphicsBitmapFill`, `GraphicsStroke`, `GraphicsEndFill`,
`drawPath`, `drawGraphicsData` yok.

## Kanıt

- `Graphics.as` içinde `drawPath`/`drawGraphicsData` yok.
- as3-js playerglobal'da `GraphicsPath.player.as` (54), `GraphicsSolidFill` (19),
  `GraphicsStroke` (54), `GraphicsGradientFill` (55) stub'ları var.
- AX3 SWC'de bu tipler var.

## Etki

Vektörel çizim/şekil kütüphaneleri ve `drawGraphicsData` kullanan oyunlar derlenemez.
Flixel'in `FlxSprite`/`FlxShape`'i çoğunlukla temel Graphics kullanır; fakat AS3 uyumu
için gerekli.

## Test

`T_GraphicsPath`:

```actionscript3
var g:Graphics = sprite.graphics;
var p:GraphicsPath = new GraphicsPath();
p.moveTo(0,0); p.lineTo(10,0); p.lineTo(10,10); p.lineTo(0,0);
g.beginFill(0xFF0000);
g.drawPath(p, null);
g.endFill();
trace(sprite.width, sprite.height); // 10 10
```

Beklenen piksel: (5,5) kırmızı; sınırlar doğru.

## Çözüm planı

1. `GraphicsPath`, `GraphicsSolidFill`, `GraphicsGradientFill`, `GraphicsBitmapFill`,
   `GraphicsStroke`, `GraphicsEndFill`, `IGraphicsData` arayüzleri ekle.
2. `Graphics.drawPath(commands, data, winding)` ve `drawGraphicsData(data)` çevir.
3. `beginFill`/`lineStyle` iç durumunu bu veri sınıflarıyla paylaş.
4. GPU/CPU raster yollarında mevcut `fill` yapılarını kullan.

## Kabul kriterleri

- `T_GraphicsPath` üç modda geçer.
- Mevcut `T_Flash`/`T_Display` bozulmaz.
- Path winding/curve testleri.

**Efor:** M. **Risk:** Orta; raster/GPU yolu.

---

# GAP-07 — `GradientGlowFilter` ve `GradientBevelFilter` yok

**Öncelik:** P3. **Durum:** açık; diğer filtreler var.

## Ne var?

`tools/as2c/lib/flash/filters`: `BevelFilter`, `BitmapFilter`, `BlurFilter`,
`ColorMatrixFilter`, `ConvolutionFilter`, `DisplacementMapFilter`, `DropShadowFilter`,
`GlowFilter`, `ShaderFilter` var. `GradientGlowFilter`/`GradientBevelFilter` yok.
as3-js playerglobal'da ikisi de 134 satırlık stub.

## Kanıt

- `tools/as2c/lib/flash/filters` listesinde `BevelFilter`, `BlurFilter`,
  `ColorMatrixFilter`, `ConvolutionFilter`, `DisplacementMapFilter`, `DropShadowFilter`,
  `GlowFilter`, `ShaderFilter` var; `GradientGlowFilter` ve `GradientBevelFilter` yok.
- as3-js `playerglobal/flash/filters/GradientGlowFilter.player.as` ve
  `GradientBevelFilter.player.as` 134'er satırlık stub.

## Etki

Gradient glow/bevel kullanan görsel efektler yok; genel Flixel oyunlarında nadir.

## Test

`T_GradientFilter`: 1×1/8×8 bitmap üzerinde `GradientGlowFilter` uygula; merkez/kenar
piksel değerleri Flash ile karşılaştırılır.

## Çözüm planı

1. İki filtre sınıfını ve alanlarını ekle (`distances`, `colors`, `alphas`, `ratios`,
   `blurX/Y`, `strength`, `quality`, `type`, `knockout`).
2. CPU/GPU filtre hattına gradient glow/bevel implementasyonu ekle.
3. Piksel testleri ve performans kontrolü.

## Kabul kriterleri

- `T_GradientFilter` üç modda geçer.
- Mevcut filtre testleri bozulmaz.

**Efor:** S/M. **Risk:** Düşük/orta.

---

# GAP-08 — `Socket`, `XMLSocket`, `Responder`, `FileReferenceList` yok

**Öncelik:** P3. **Durum:** açık; `URLLoader`, `URLRequest`, `URLStream`,
`LocalConnection`, `FileReference`, `SharedObject` var.

## Ne var?

`tools/as2c/lib/flash/net` listesi: `FileFilter`, `FileReference`, `LocalConnection`,
`navigateToURL`, `ObjectEncoding`, `registerClassAlias`, `sendToURL`, `SharedObject`,
`SharedObjectFlushStatus`, `URLLoader`, `URLLoaderDataFormat`, `URLRequest`,
`URLRequestHeader`, `URLRequestMethod`, `URLStream`, `URLVariables`.
Eksik: `Socket`, `XMLSocket`, `SecureSocket`, `Responder`, `FileReferenceList`,
`NetConnection`, `NetStream`, `NetGroup*`, `GroupSpecifier`, DRM sınıfları.

## Kanıt

- `tools/as2c/lib/flash/net` listesinde `Socket`, `XMLSocket`, `SecureSocket`,
  `Responder`, `FileReferenceList`, `NetConnection`, `NetStream` yok; `URLLoader`,
  `URLRequest`, `URLStream`, `LocalConnection`, `FileReference`, `SharedObject` var.
- as3-js stub'ları: `Socket.player.as` (346), `XMLSocket` (108), `Responder` (17),
  `FileReferenceList` (29).

## Etki

Socket/XMLSocket tabanlı çok oyunculu veya sunucu bağlantılı oyunlar; `FileReferenceList`
ile toplu dosya yükleme. 3DS'te ağ katmanı sınırlı olsa da PC/çeviri hedefi ve API uyumu
için gerekli.

## Test

`T_Socket`: localhost loopback; `connect`, `send`, `ProgressEvent.SOCKET_DATA`, `close`.
`T_XMLSocket`: satır sonu mesajları. `T_FileReferenceList`: iki dosya seçimi (mock).

## Çözüm planı

1. Platform `socket` backend'i (PC: Winsock; 3DS: SOC) üzerinden `Socket`/`XMLSocket`.
2. `Responder`: `result`/`fault` callback'leri.
3. `FileReferenceList`: `FileReference` listesi.
4. Ağ yoksa anlaşılır `IOError`/`SecurityError`.
5. Event/error testleri.

## Kabul kriterleri

- Loopback testleri PC'de geçer; 3DS'te ağ yoksa kontrollü hata.
- `URLLoader`/`URLStream` regresyonu yok.

**Efor:** M/L. **Risk:** Yüksek; platform I/O ve güvenlik.

---

# GAP-09 — `UncaughtErrorEvent` yok

**Öncelik:** P3. **Durum:** açık; `EventDispatcher` hataları yakalıyor, global olay yok.

## Ne var?

`EventDispatcher.as` listener hatalarını yakalıyor; `as3rt.c` uncaught policy tartışması
AUD-007'de design olarak kayıtlı. `UncaughtErrorEvent`/`UncaughtErrorEvents` sınıfları ve
`LoaderInfo.uncaughtErrorEvents` yok. as3-js'te 34/16 satırlık stub'lar var.

## Kanıt

- `tools/as2c/lib/flash/events` listesinde `UncaughtErrorEvent`/`UncaughtErrorEvents` yok;
  `EventDispatcher` listener hatalarını yakalıyor, global olay üretmiyor.
- as3-js `playerglobal/flash/events/UncaughtErrorEvent.player.as` (34) ve
  `UncaughtErrorEvents` (16) stub'larına sahip.

## Etki

Global hata gözlemi/telemetri yapan oyunlar; hata durumunda UI gösterme.

## Test

`T_UncaughtErrorEvent`: `LoaderInfo.uncaughtErrorEvents` dinleyicisi; bir listener'da
throw; olayın bir kez gelmesi ve `error` alanı.

## Çözüm planı

1. `UncaughtErrorEvent`/`UncaughtErrorEvents` sınıflarını ekle.
2. `NativeError_uncaught`/top-level callback yolunda olayı dispatch et; AUD-007 policy'si
   ile uyumlu ol.
3. Design testini gerçek davranış testine çevir.

## Kabul kriterleri

- `T_UncaughtErrorEvent` geçer; süreç öldürmez (politika release).
- Mevcut `T_Events`/`T_Errors` bozulmaz.

**Efor:** S. **Risk:** Düşük/orta; AUD-007 kararına bağlı.

---

# GAP-10 — Misc API: `FrameLabel`, `Scene`, `KeyboardType`, `MouseCursorData`, `Orientation3D`

**Öncelik:** P4. **Durum:** açık; düşük kullanım.

## Ne var/ne yok?

- `FrameLabel`, `Scene`: `MovieClip` metadata'sı; display list'te eksik.
- `KeyboardType`, `MouseCursorData`, `Orientation3D`: sabit/meta sınıflar; yok.
- Media: `Camera`, `Microphone`, `MicrophoneEnhancedOptions`, `StageVideo`,
  `StageVideoAvailability`, `VideoStatus`, `ID3Info`, `SoundCodec` yok; `Video` var.
- `KeyLocation` var (`KeyboardEvent.as`); `ContextMenu` var.
- as3-js playerglobal'da hepsi stub.

## Kanıt

- `flash/display` listesinde `FrameLabel`/`Scene` yok; `flash/ui` listesinde
  `KeyboardType`/`MouseCursorData` yok; `flash/geom` listesinde `Orientation3D` yok.
- as3-js stub satırları: `FrameLabel` 27, `Scene` 32, `KeyboardType` 20,
  `MouseCursorData` 54, `Orientation3D` 15.

## Etki

Nadir API'ler; çoğu Flixel oyunu kullanmaz. Yine de derleme uyumluluğu için eklenebilir.

## Test

`T_MiscApi`: sabit değerleri ve `MovieClip.currentLabels`/`Scene` metadata'sını doğrula.
`T_MediaApi`: `Camera`/`Microphone` cihaz yoksa `null`/kontrollü hata; `StageVideo` durum
sınıfları.

## Çözüm planı

Sabit sınıfları ekle; `MovieClip` frame label metadata'sını SWF/AS3 tanımından doldur.
Media sınıflarını 3DS'te kontrollü "desteklenmiyor" veya PC'de uygun backend ile bağla.

## Kabul kriterleri

- Derleme ve sabit değer testleri geçer.

**Efor:** S. **Risk:** Düşük.

---

# GAP-11 — AS3 `include` ön işleme yok

**Öncelik:** P2. **Durum:** açık; as3-js'te var.

## Ne var?

as2c kaynak ağacını doğrudan `parse.py` ile okuyor; AS3 `include "dosya.as";` desteği
yok. as3-js `AS3_JS.as:352-383` metinsel include'u recursive işliyor; yorum/string
farkında değil, döngü koruması yok.

## Kanıt

- `as2c.py`/`parse.py`/`emit.py` içinde AS3 `include "..."` işleme yolu yok; yalnızca C
  `#include` üretimi var (`emit.py`).
- as3-js `AS3_JS.as:352-383` metinsel include'u recursive işliyor; yorum/string farkında
  değil ve döngü koruması yok.

## Etki

`include` ile parçalanmış AS3 kaynakları derlenemez; büyük oyunlarda/common kodda
görülebilir.

## Test

`T_Include`: `Main.as` → `parts/Defs.as` → `Nested.as`; yorum/string içindeki
`include` yok sayılmalı; döngüde anlaşılır hata.

## Çözüm planı

1. Lexer'dan önce bir preprocessor: `include "path";` satırlarını recursive genişlet.
2. Yorum/string içindekileri atla; relative path çöz; döngü kümesi tut.
3. Hata konumlarını orijinal dosya/satıra eşle.
4. `--no-include` ve include yolu testleri.

## Kabul kriterleri

- `T_Include` üç modda geçer.
- Include yoksa davranış değişmez.
- Döngü stack overflow değil, açık hata.

**Efor:** S/M. **Risk:** Orta; kaynak konumları.

---

# GAP-12 — `CONFIG::` compile constants yok

**Öncelik:** P2. **Durum:** açık; as3-js'te blok formu var.

## Ne var?

as3-js `AS3_JS.as:94,142` ve `Parser.as:57-76` ile `CONFIG::debug { ... }` bloklarını
destekliyor; modifier formu `Parser.as:402` yüzünden desteklenmiyor. as2c'de compile
constant yok.

## Kanıt

- as2c parser/CLI'da `CONFIG::` veya compile-constant yolu yok.
- as3-js `AS3_JS.as:94,142` `compileConstants` alıyor; `Parser.as:57-76` blok formunu
  işliyor; modifier formu `Parser.as:402` yüzünden reddediliyor.

## Etki

Debug/release/platform dalları; oyun kodu sık kullanır (`CONFIG::debug`, `CONFIG::air`).

## Test

`T_Config`: `CONFIG::debug { ... }` ve `CONFIG::release { ... }`; `--define CONFIG::debug=true`
ile yalnız debug dalı derlenir. Inactive daldaki geçersiz sözdizimi parse edilmemeli.

## Çözüm planı

1. CLI `--define NS::name=value` (veya `--config`) ekle.
2. Parser'a blok-form conditional desteği ekle; inactive bloğu tokenize etmeden atla.
3. Modifier formu için açık hata ver (as3-js gibi).
4. Nested `CONFIG::` için anlaşılır hata.

## Kabul kriterleri

- `T_Config` üç modda geçer.
- Bilinmeyen `CONFIG::` adı hata verir.
- Mevcut testler bozulmaz.

**Efor:** M. **Risk:** Orta; parser'a yeni sözdizimi.

---

# GAP-13 — Platform kaynak varyantları yok

**Öncelik:** P3. **Durum:** açık; as3-js'te var.

## Ne var?

as3-js `Foo.node.as` / `Foo.player.browser.as` dosya varyantlarını seçiyor
(`AS3_JS.as:286-297,321-331`). as2c yalnızca `--skip` regex'i biliyor. Aynı sınıfın
platforma özel iki sürümünü yönetemiyor.

## Kanıt

- as2c yalnızca `--skip` regex'i ile dosya eliyor; platform sonekli dosya seçimi yok.
- as3-js `AS3_JS.as:286-297,321-331` `Foo.node.as` / `Foo.player.browser.as`
  varyantlarını seçiyor; `Foo.Bar.as` adını sessizce atlayabiliyor.

## Etki

PC/3DS veya farklı platform girdileri olan projelerde yanlış dosya derlenir.

## Test

`T_PlatformVariant`: `Net.as`, `Net.node.as`, `Net.browser.as`; iki platformda doğru
sürüm; `Foo.Bar.as` sessizce atlanmamalı.

## Çözüm planı

1. Kaynak toplama aşamasında `*.platform.as` varyantlarını tanı.
2. Hedef platformu CLI (`--platform 3ds|pc`) ile seç.
3. Aynı taban ad için birden fazla varyant varsa hata.
4. `--skip` ile birlikte çalış.

## Kabul kriterleri

- `T_PlatformVariant` iki platformda geçer.
- Dotted normal dosya adları korunur.

**Efor:** S. **Risk:** Düşük.

---

# GAP-14 — SWC / API-only girdi yok

**Öncelik:** P3. **Durum:** açık; AX3 gerçek SWC, as3-js custom JSON.

## Ne var?

- AX3 `SWCLoader.hx` gerçek SWC okuyor.
- as3-js yalnızca kendi `_SWC_` JSON biçimini çalıştırıyor; gerçek Flash SWC yolu
  `SwcUtil.as:55-56` `todo, zip file uncompress`; `flashSwcToJsSwc` AIR-only.
- as2c `--flixel` AS3 kaynakları ve C başlıklarıyla çalışıyor; SWC/API-only yok.
  Bodyless `native` bildirimleri parse edebiliyor (pratik bir kısmi yol).

## Kanıt

- AX3 `SWCLoader.hx` gerçek SWC okuyor.
- as3-js `SwcUtil.as:55-56` gerçek Flash SWC için `todo, zip file uncompress` fırlatıyor;
  yalnızca kendi `_SWC_` JSON biçimi çalışıyor.
- as2c `--flixel` AS3 kaynakları + C başlıkları kullanıyor; SWC/ABC okuyucusu yok.

## Etki

Kapalı kaynak kütüphane/API yüzeyine karşı derleme; büyük projelerde SWC kullanımı.

## Test

`T_ApiOnly`: `api.External` gövdesiz sınıf, `native` metot, statik const, getter/setter;
istemci çağrıları derlenir. SWC varsa `swcOnly` çıktısı round-trip.

## Çözüm planı

1. Önce declaration-only AS3 modu: `native` gövdeler, alan/metot imzaları; codegen yok.
2. Sonra SWC/ABC okuyucu (AX3'ün yaklaşımı) veya mevcut C başlık eşlemesi.
3. API metadata'sını koru; as3-js'in lossy `_SWC_` biçimini kopyalama.
4. Test: API-only istemci + gerçek implementasyon.

## Kabul kriterleri

- `T_ApiOnly` üç modda geçer.
- SWC yoksa mevcut `--flixel` davranışı değişmez.
- Eksik üye çağrısı derleme hatası.

**Efor:** L. **Risk:** Yüksek; yeni dosya biçimi/arabirim.

---

# GAP-15 — `#line` / kaynak eşleme yok

**Öncelik:** P3. **Durum:** açık; AX3 kaynak konumlarını koruyor, as2c/as3-js `#line`
üretmiyor.

## Ne var?

as2c üretilen C'de `#line` yok; hata ayıklama `AS2C_TODO`, `as3:` uyarıları ve trace ile
yapılıyor. AX3 `Printer.hx` kaynak metnini koruyor; as3-js'te source map yok, yalnızca
`//id` banner'ları ve token line/column var.

## Kanıt

- as2c üretilen C'de `#line` yok; hata ayıklama `AS2C_TODO`/`as3:`/trace ile yürüyor.
- AX3 `Printer.hx` kaynak metnini/konumlarını koruyor; as3-js'te source map yok, yalnızca
  `//id` banner'ları ve token line/column var.

## Etki

C derleyici hatası AS3 satırına eşlenemiyor; hata ayıklama yavaş.

## Test

`T_LineMap`: bilinçli bir C derleme hatası üret; `#line` ile AS3 dosya/satırına işaret
etmeli. Debug info (`/Zi`/`-g`) ile adım adım izleme.

## Çözüm planı

1. Emit edilen her C satırına kaynak AS3 satırı eşlemesi tut.
2. `#line N "file.as"` çıktısı (C derleyicisi destekliyorsa) veya yan harita dosyası.
3. `--line-map` seçeneği; varsayılan kapalı.
4. Testte hata satırı doğrulanır.

## Kabul kriterleri

- `T_LineMap` geçer.
- `#line` kapalıyken çıktı byte-identical kalır.
- 3DS GCC ve MSVC yolları aynı eşlemeyi kullanır.

**Efor:** M. **Risk:** Orta; codegen satır numaraları.

---

# GAP-16 — AS3 `with` (ortak sınır, düşük öncelik)

**Durum:** Üç dönüştürücüde de yok. as2c parse hatası veriyor; AX3 parser hatası;
as3-js README'de yok. Bu, rakiplere göre bir eksik değil; AS3'ün nadir kullanılan ve
kapsamı belirsiz bir özelliği. **Öneri:** desteklemek yerine açık bir "unsupported"
hatası vermek; test `T_With` yalnızca hata mesajını doğrular.

## Kanıt

- as2c'de `with` için parser yolu yok; deneme parse hatası veriyor.
- AX3'te Parser/ExprTyper `with` bloğunu işlemiyor; deneme semicolon/parse hatası veriyor.
- as3-js'te `Lexer.as:61` `WithTokenType` var, fakat `Parser.as` içinde bu token için case
  yok; README de desteklemediğini söylüyor.

---

# GAP-17 — Getter'ın field ile override'ı (doğrulanmadı)

**Durum:** Probe'da base getter yerine subclass field'ını okuyan vtable fonksiyonu
üretildi; doğru görünüyor. Bu bir eksik olarak kayda geçirilmedi. **Öneri:** `T_GetterField`
ile runtime doğrulaması; geçerse kapatılır.

## Kanıt

- as2c namespace/getter probe'unun `Probe.c` çıktısında `Probe__Base_get_x` vtable
  fonksiyonu subclass field'ını döndürüyor; kaynak düzeyinde doğru görünüyor.
- Runtime/piksel testi yapılmadı; bu yüzden "kesin eksik" değil, "doğrulanacak" olarak
  işaretlendi.

---

# 5. Öncelik ve yol haritası

## Faz 1 — P1 (doğruluk)

1. GAP-01 Proxy trap dispatch.
2. GAP-04 SimpleButton (API).
3. GAP-02 namespace çakışması (P2 ama yüksek risk).

## Faz 2 — P2 (oyun/API uyumu)

5. GAP-05 text/style.
6. GAP-06 GraphicsPath.
7. GAP-11 include.
8. GAP-12 `CONFIG::`.

## Faz 3 — P3/P4 (tamamlama)

9. GAP-07 gradient filters.
10. GAP-08 net.
11. GAP-09 UncaughtErrorEvent.
12. GAP-13 platform variants.
13. GAP-14 SWC/API-only.
14. GAP-15 line map.
15. GAP-10 misc API.

## Bağımlılıklar

- Proxy, `dyn_*` ve EventDispatcher/`for in` üretimini birlikte etkiler.
- Namespace, parser/emit sembol tablosunu etkiler; SWC/API-only ile kesişir.
- Lazy static, `Game_static_init` ve GC/step hook ile kesişir.
- SimpleButton/StyleSheet/GraphicsPath, display list ve text/raster katmanlarına bağlıdır.

# 6. Test önerileri (özet)

| Test | Kapsar | Beklenen |
|---|---|---|
| `T_Proxy` | GAP-01 | get/set/has/delete/call |
| `T_ProxyEnum` | GAP-01 | `nextName*`, `for in`/`for each` |
| `T_NamespaceDuplicate` | GAP-02 | iki namespace `1 2` |
| `T_SimpleButton` | GAP-04 | state/hitTest/CLICK |
| `T_StyleSheet` | GAP-05 | CSS/renk |
| `T_TextRenderer` | GAP-05 | bitmap/ölçüm |
| `T_TextSnapshot` | GAP-05 | metin seçimi |
| `T_GraphicsPath` | GAP-06 | path + fill pikseli |
| `T_GradientFilter` | GAP-07 | gradient glow/bevel |
| `T_Socket` / `T_XMLSocket` | GAP-08 | loopback |
| `T_FileReferenceList` | GAP-08 | iki dosya |
| `T_UncaughtErrorEvent` | GAP-09 | global hata |
| `T_MiscApi` | GAP-10 | sabitler/metadata |
| `T_MediaApi` | GAP-10 | Camera/Microphone/StageVideo durumu |
| `T_Include` | GAP-11 | nested/cycle |
| `T_Config` | GAP-12 | debug/release |
| `T_PlatformVariant` | GAP-13 | node/browser |
| `T_ApiOnly` | GAP-14 | bodyless API |
| `T_LineMap` | GAP-15 | hata satırı eşlemesi |
| `T_GetterField` | GAP-17 | doğrulama |

Her testin `.expected` dosyası Flash Player'ın çıktısı olmalı; mevcut as2c kuralı bu.

# 7. Kanıt dizini

- `CONVERTER_GAPS.md` — özet karşılaştırma ve karar gerekçeleri.
- `feature_probes.csv` — 24 satırlık özellik matrisi.
- `missing_flash_api.csv` — as3-js playerglobal'ındaki 374 sınıfın as2c durumu
  (138 AS3/lib, 15 native, 2 builtin, 219 eksik; 20 High/125 Medium/74 Low).
- `ax3_lines.csv` / `as3js_lines.csv` — satır bazlı SHA-1 + REVIEWED kaydı.
- `ax3_inventory.csv` / `as3js_inventory.csv` — dosya envanteri ve inceleme durumu.
- `ax3_test_matrix.csv` / `as3js_test_matrix.csv` — 131 testin dönüşüm sonucu.
- `../evidence/converter_runs.txt` — çalıştırma komutları, probe sonuçları, sınırlar.
- `../evidence/converter_lines_verify.txt` — satır CSV doğrulaması.
- as2c probe çıktıları: namespace `Probe.c` (`Probe_value=2`), package static
  `pkgvar_g.c`/`pkgfn_helper_call`, Proxy `Probe_getProperty` + `as3rt.c` hook yokluğu.

# GAP-18 ? Flash API yuzeyi: eksik siniflar ve fonksiyonlar

**Oncelik:** P2/P3. **Durum:** acik; as3-js playerglobal'indaki 374 sinifin 219'u eksik.

## 18.1 Uygulanan (202 sinif)

| Katman | Sayi | Siniflar |
|---|---:|---|
| AS3/lib (AS3 ile yazilmis) | 177 | ArgumentError, Date, Error, EvalError, RangeError, ReferenceError, SecurityError, SyntaxError, TypeError, URIError, VerifyError, decodeURI, decodeURIComponent, encodeURI, encodeURIComponent, escape, unescape, JSON, JSONParser, QName, RegExp, URICodec, flash.accessibility.*, flash.desktop.*, flash.display.* (Bitmap, BitmapData, BitmapDataChannel, BlendMode, CapsStyle, DisplayObject, DisplayObjectContainer, GradientType, Graphics, InteractiveObject, InterpolationMethod, JointStyle, LineScaleMode, Loader, LoaderInfo, MovieClip, PixelSnapping, Shader, ShaderData, ShaderInput, ShaderJob, ShaderParameter, Shape, SpreadMethod, Sprite, Stage, StageAlign, StageDisplayState, StageOrientation, StageQuality, StageScaleMode), flash.errors.*, flash.events.*, flash.external.*, flash.filesystem.*, flash.filters.* (BevelFilter, BitmapFilter, BitmapFilterQuality, BitmapFilterType, BlurFilter, ColorMatrixFilter, ConvolutionFilter, DisplacementMapFilter, DropShadowFilter, GlowFilter, ShaderFilter), flash.geom.* (Matrix, Matrix3D, PerspectiveProjection, Transform, Utils3D, Vector3D), flash.media.* (AudioPlaybackMode, Sound, SoundChannel, SoundLoaderContext, SoundMixer, SoundTransform, Video), flash.net.* (FileFilter, FileReference, LocalConnection, navigateToURL, ObjectEncoding, registerClassAlias, sendToURL, SharedObject, SharedObjectFlushStatus, URLLoader, URLLoaderDataFormat, URLRequest, URLRequestHeader, URLRequestMethod, URLStream, URLVariables), flash.system.* (ApplicationDomain, Capabilities, LoaderContext, Security, SecurityDomain, System), flash.text.* (AntiAliasType, Font, FontStyle, FontType, GridFitType, TextField, TextFieldAutoSize, TextFieldType, TextFormat, TextFormatAlign, TextLineMetrics, engine.*), flash.ui.* (ContextMenu, ContextMenuBuiltInItems, ContextMenuItem, Keyboard, Mouse, MouseCursor, Multitouch, MultitouchInputMode), flash.utils.* (clearInterval, clearTimeout, Endian, setInterval, setTimeout, Timer, TimerQueue), flash.xml.XMLNode, JSON, QName, RangeError, ReferenceError, RegExp, SecurityError, SyntaxError, TypeError, URIError, VerifyError, URICodec, unescape |
| Native (C) | 8 | NativeBitmap, BitmapData, Point, As3List, As3Dict, As3Closure, As3Xml, As3Bytes |
| Builtin (dil) | 22 | Object, Math, Matrix, ColorTransform, Dictionary, Function, Class, Number, int, uint, Boolean, String, Array, XML, XMLList, Bitmap, Sound, Date, ByteArray, Rectangle, BitmapData, Point |
| **Toplam** | **207** | |

## 18.2 Eksik (219 sinif, oncelik sirasiyla)

### High (20) - kritik, oyunlarda kullaniliyor

| Sinif | Kullanan oyunlar | Aciklama |
|---|---|---|
| flash.utils.Proxy | blockscometh, snailiad, lava-river, zfstarlingtd, starling, particle-system, platformgame, levelup, whack, hungryhero, fearless | Dinamik dispatch (getProperty/setProperty/hasProperty/deleteProperty/callProperty/nextName/nextValue) yok |
| flash.display.SimpleButton | anodyne, blockscometh, fearless, levelup, snailiad | State/hitTest/click |
| flash.text.StyleSheet | snailiad, zfstarlingtd | TextField CSS uygulamasi yok |
| flash.text.TextRenderer | lava-river, zfstarlingtd | Metin render yonetimi |
| flash.text.TextSnapshot | snailiad, levelup | Metin icerigi okuma |
| flash.display.GraphicsPath | - | drawPath + fill pikseli |
| flash.display.GraphicsBitmapFill | - | Bitmap fill veri sinifi |
| flash.display.GraphicsEndFill | - | End fill veri sinifi |
| flash.display.GraphicsGradientFill | - | Gradient fill veri sinifi |
| flash.display.GraphicsSolidFill | - | Solid fill veri sinifi |
| flash.display.GraphicsStroke | - | Stroke veri sinifi |
| flash.filters.GradientGlowFilter | - | Gradient glow filtresi |
| flash.filters.GradientBevelFilter | - | Gradient bevel filtresi |
| flash.net.Socket | - | TCP soket |
| flash.net.XMLSocket | - | XML soket |
| flash.net.SecureSocket | - | Guvenli soket |
| flash.net.Responder | snailiad | NetConnection callback |
| flash.net.FileReferenceList | - | Coklu dosya secimi |
| flash.events.UncaughtErrorEvent | zfstarlingtd | Yakalanmamis hata olayi |
| flash.display.FrameLabel | fearless, zfstarlingtd, splitscreen, flixel, kingdomgen | MovieClip frame etiketi |

### Medium (125) - orta oncelik

Scene, KeyboardType, MouseCursorData, Orientation3D, flash.display3D.* (Stage3D haric), flash.media.Camera, flash.media.Microphone, flash.printing.PrintJob, flash.sampler.*, flash.accessibility.*, flash.globalization.*, flash.debugger.*, flash.desktop.* (NativeProcess, NativeProcessStartupInfo var; NativeApplication var), flash.external.* (ExternalInterface, ExtensionContext var), flash.filesystem.* (File, FileMode, FileStream var), flash.filters.* (ConvolutionFilter, DropShadowFilter, GlowFilter var; GradientGlowFilter, GradientBevelFilter eksik), flash.geom.* (Matrix3D, PerspectiveProjection, Utils3D, Vector3D var), flash.media.* (Video var), flash.net.* (LocalConnection, URLStream, URLVariables var), flash.system.* (Capabilities, LoaderContext, Security, SecurityDomain, System var), flash.text.* (engine.* var), flash.text.engine.* (TextBlock, TextElement, TextLine, ElementFormat, FontDescription var), flash.ui.* (ContextMenu, ContextMenuBuiltInItems, ContextMenuItem, Multitouch, MultitouchInputMode var), flash.utils.* (Timer, TimerQueue var), flash.xml.* (XMLNode var).

### Low (74) - 3DS'te anlamsiz

flash.display.Stage3D, flash.display3D.*, flash.media.Camera, flash.media.Microphone, flash.media.StageVideo, flash.printing.PrintJob, flash.globalization.*, flash.accessibility.*, flash.sampler.*, flash.debugger.*, flash.net.NetConnection, flash.net.NetStream, flash.net.SharedObject (var), flash.net.LocalConnection (var).

### Eksik fonksiyonlar (mevcut siniflarda)

| Sinif | Eksik fonksiyon/ozellik | Aciklama |
|---|---|---|
| TextField | styleSheet (setter/CSS) | Alan var ama CSS uygulamasi yok (GAP-05) |
| TextField | htmlText CSS sinif eslemesi | Tag temizleme var, CSS yok |
| Graphics | drawPath, drawTriangles, drawGraphicsData | GraphicsPath veri siniflari eksik (GAP-06) |
| Graphics | beginBitmapFill repeat/smooth | repeat flag C raster'da okunmuyor (her zaman repeats) |
| BitmapData | threshold, paletteMap, histogram | Piksel isleme fonksiyonlari eksik |
| BitmapData | encode (JPEG/PNG) | Sikistirma destegi yok |
| DisplayObject | filters (cizim) | filters ozelligi var ama cizilmiyor (ADAPTATION) |
| DisplayObject | scale9Grid, cacheAsBitmap, pixelSnapping | ADAPTATION: desteklenmiyor |
| MovieClip | frame script'leri | Yuklenen SWF'in frame script'leri calismiyor (ADAPTATION) |
| Loader | JPEG/GIF decode | Sadece PNG decode ediliyor (ADAPTATION) |
| Sound | extract, id3 | Dynamic sound kismen destekleniyor (ADAPTATION) |
| URLLoader | BINARY dataFormat | Text veriyor, ByteArray tam degil (ADAPTATION) |
| SharedObject | typed object round-trip | Plain Object olarak geri geliyor (ADAPTATION) |
| Transform | skew | Display list skew desteklemiyor (ADAPTATION) |
| TextField | bold/italic/underline cizimi | Cizilmiyor (ADAPTATION) |
| TextField | non-ASCII glyph'ler | Sadece ASCII (ADAPTATION) |
| Date | timezone | UTC (ADAPTATION) |
| ByteArray | AMF0 | AMF3 only (ADAPTATION) |
| Shader / ShaderFilter / ShaderJob | Pixel Bender | Yok (ADAPTATION) |
| NativeApplication | AIR ozellikleri | Konsol programi, AIR yok (ADAPTATION) |

## 18.3 Ozet

- Toplam Flash API sinifi (as3-js playerglobal): 374
- Uygulanan: 202 (177 lib AS3 + 8 native C + 22 builtin)
- Eksik: 219 (20 High, 125 Medium, 74 Low)
- Kritik eksikler (3DS portlari icin): Proxy, SimpleButton, StyleSheet, TextRenderer, TextSnapshot, GraphicsPath, GradientGlowFilter, GradientBevelFilter
- 3DS'te anlamsiz eksikler: Stage3D, Camera, Microphone, PrintJob, globalization, accessibility, sampler, debugger (74 sinif)

'''# 8. Sonuç

as2c bu proje için doğru dönüştürücü; test ve 3DS doğrulaması rakiplerin önünde. Ancak
Proxy, namespace çakışması, lazy static ve API yüzeyi kapatılmadan "tam AS3 uyumlu"
denemez. Araç tarafında `include`, `CONFIG::`, platform varyantları ve SWC/API-only
girdi rakiplerde var; bunlar oyun kaynaklarının taşınmasını kolaylaştırır.

Öncelik sırası: **Proxy → namespace → lazy static → SimpleButton/text/graphics →
include/CONFIG → kalan API ve SWC/line-map.**

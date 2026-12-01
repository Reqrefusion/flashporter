# AS2 vs AS3 — dönüştürücü odaklı farklar

Tarih: **2026-11-25**  
Kapsam: ActionScript 2.0 / AVM1 ile ActionScript 3.0 / AVM2 arasındaki, bir AS2 dönüştürücüsü ve runtime'ı için **uygulanması gereken** farklar.  
Yöntem: Adobe AS2/AS3 language reference ve migration guide, FFDec/Ruffle özellikleri, mevcut `AS2_CONVERTER_FEASIBILITY.md` ve Papas/Dino kanıtları. Yeni kod çalıştırılmadı; bu bir **kontrol listesi raporudur**.  
Not: AS2 ve AS1 aynı AVM1 ailesidir; AS2, AVM1 üzerine **derleme zamanı** sınıf/tip sözdizimi ekler. AS3 ise ayrı bir VM ve ayrı bir nesne modelidir.

**Öncelik:** **P0** = herhangi bir AS2 runtime için olmazsa olmaz; **P1** = Papas/Dino gibi gerçek oyunlar için gerekli; **P2** = generic kapsam/iyileştirme.

---

Hazır oyun SWF'si için çalışma birimi AVM1 eylem bloğudur. Kaynak sözdizimi maddeleri yalnız kaynak okuyucu tasarlanırsa uygulanır. SWF sürümü, yüklenen filmin kimliği ve timeline bağlamı davranışa dahil edilir.

## 1. Yönetici özeti

AS2'yi AS3'ün "eski sürümü" gibi ele almak mümkün değil. Dönüştürücü açısından belirleyici olan on fark:

1. **AVM1 vs AVM2**: Ayrı bytecode, ayrı yürütme modeli.
2. **Prototype vs trait**: AS2'de sınıflar prototype zincirine indirilir; AS3'te trait/vtable vardır.
3. **Timeline/buton script'leri**: AS2 kodun önemli kısmı frame, buton ve clip event'lerine gömülüdür.
4. **Dinamik `this` ve scope**: AS2'de `this` çağrıya/timeline'a göre değişir; AS3'te metot bağlıdır.
5. **Tek `Number`**: AS2'de `int`/`uint` tipi yoktur; sayısal davranış farklıdır.
6. **Eski API yüzeyi**: `_root`, `attachMovie`, `MovieClipLoader`, `LoadVars`, `Color`, `Key.addListener`...
7. **Event modeli**: `on()`, `onClipEvent`, `onEnterFrame`, `AsBroadcaster` vs `addEventListener`.
8. **SWF taşıyıcısı**. `FileAttributes.ActionScript3`, gerçek action payload'ı ve ABC etiketleri birlikte incelenir.
9. **Coercion/undefined**: `==`, `parseInt`, varsayılan değerler AS3'ten farklı.
10. **Derleme zamanı vs runtime**: AS2 tipleri ve `private` çoğunlukla derleme zamanıdır; AS3 runtime'da denetlenir.

**Sonuç:** AS2 desteği "AS3 parser'ına bir bayrak" değil; **ayrı AVM1 front-end + stack VM + timeline/host + built-in katmanı** işidir.

---

## 2. A. Yürütme ve derleme modeli

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-01** | Sanal makine | AVM1 (AS1 ve AS2 aynı VM) | AVM2 | Ayrı AVM1 yorumlayıcısı; AS3 VM'i yeniden kullanılamaz | P0 |
| **AS2D-02** | Bytecode | `ACTIONRECORD` akışı. Ana timeline, sprite timeline, init, buton ve clip event sahipleri | ABC constant pool, method body ve trait | Eylem bloklarını etiket sahibi ve ofsetiyle ayrıştır; sprite içini tara | P0 |
| **AS2D-03** | Derleme ve SWF taşıyıcısı | Sınıf ve timeline kodu AVM1 eylemine derlenir | AS3 kodu ABC'ye derlenir. `as2c` AS3 `.as` kaynağını alır | `FileAttributes.ActionScript3`, etiket kanıtı ve alt SWF'yi dosya bazında kaydet | P0 |
| **AS2D-04** | Runtime tip bilgisi | Tip anotasyonları derleme zamanı; runtime çoğunlukla dinamik | Trait/vtable/verifier; runtime tip denetimi | AS2 tipini "hint" olarak al; runtime'da dinamik değer modeli kullan | P0 |
| **AS2D-05** | Sınıf temsili | `class` sözdizimi prototype zincirine indirilir | Trait/vtable; fixed property inheritance | Prototype tabanlı nesne modeli; sınıfları prototype'a bağla | P0 |
| **AS2D-06** | Birden çok VM | Her SWF kendi VM seçimine sahip | AVM2 `Loader`, AVM1 içeriğini `AVM1Movie` olarak gösterebilir | Görüntüleme ve yükleme sınırını modelle. AVM1 alan ve metodlarına doğrudan erişim yok | P1 |

---

## 3. B. Dil ve tip sistemi

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-07** | Sayısal tipler | `Number` double; `int()` fonksiyonu ve bit işlemlerinde tamsayı dönüşümü | `int`, `uint`, `Number` | AVM1 opcode dönüşümlerini ayrı test et | P0 |
| **AS2D-08** | Tip anotasyonu / untyped | `:Type` derleme zamanı hint; `Object` untyped sayılır; coercion gevşek | `*` untyped; `Object` null olabilir; tipler verify edilir | AS2 `Object`/untyped ayrımı; `undefined` kabul eden değer modeli | P0 |
| **AS2D-09** | `Void` / `void` | AS2 kaynakta `Void` | AS3 kaynakta `void` | Yalnız kaynak okuyucu gereksinimi. SWF yorumlayıcısı eylem ve dönüş değerini işler | P2 |
| **AS2D-10** | Varsayılan değerler | Tipli değişkenler varsayılan `undefined`; `Number` de `undefined` | `int`/`uint` 0, `Number` NaN, `Boolean` false, `Object`/`String` null; `undefined` yalnız untyped | Varsayılan değer tablosu; `undefined` ayrı sentinel | P0 |
| **AS2D-11** | `const` | Yok; yalnız convention | Var; atama hatası | AS2'de `const` yok; parser kabul etmez | P2 |
| **AS2D-12** | Default/rest parametre | Default değer ve `...rest` yok | İkisi de var | AS2 parser'ında yok; çağrıda eksik argüman `undefined` | P2 |
| **AS2D-13** | `for each..in` | Yok; yalnız `for..in` | Var | AS2'de `for..in` enumerasyonu; `for each` yok | P1 |
| **AS2D-14** | `is` / `as` | Yok; `instanceof` prototype zinciri | Var | AS2'de `instanceof` semantiği; `is`/`as` yok | P1 |
| **AS2D-15** | Labeled break/continue | Yok | Var | AS2 parser'ında label yok | P2 |
| **AS2D-16** | `with` | Yaygın; timeline scope için kullanılır | Dil spec'inde var ama nadir; mevcut `as2c` desteklemiyor | `with` scope push/pop; dinamik isim çözümü | P1 |
| **AS2D-17** | `eval` | Metinden değişken, özellik, nesne veya clip referansı çözer | Global `eval` kaldırıldı | AVM1 değişken/yol çözümlemesi. Dinamik kaynak derleme gerekmez | P1 |
| **AS2D-18** | Compiler directives | `#include`, `#initclip`, `#endinitclip` | `include`; initclip yok | Kaynak yönergelerini parse etmek yerine `DoInitAction` zamanlamasını ve sprite bağını doğrula | P1 |
| **AS2D-19** | `intrinsic` | Var (derlenmiş sınıf bildirimi) | `native` | Parser'da `intrinsic` kabul; runtime etkisi yok | P2 |
| **AS2D-20** | Legacy Flash 4 sözdizimi | `set variable`, `add`, `eq`, `lt`, `call`, `tellTarget` | Kaldırıldı | AVM1 legacy opcode/parser; decompile çıktısında görülebilir | P2 |
| **AS2D-21** | `try/catch/finally` | Var (Flash 7+); hata tipleri gevşek | Var; typed errors, `Error` hiyerarşisi | AVM1 exception handling; catch type matching | P1 |
| **AS2D-22** | `delete` / `arguments` | Obje referansı/property silinebilir; function içinde `var` ile tanımlı değişken silinemez; `arguments.caller` var | `delete` yalnız dinamik obje property'si; `arguments.caller` yok; `callee` var | AS2 `delete` semantiği; arguments object | P2 |
| **AS2D-23** | Equality/coercion | `==`/`===` var; Number/String/undefined coercion AS3'ten farklı; `parseInt("010")` octal | Strict typing; `parseInt` radix verilmezse decimal | AS2 coercion tablosu; `parseInt` octal davranışı | P0 |
| **AS2D-24** | `this` ve scope | `this` çağrı biçimi ve action bağlamına göre seçilir | Sınıf metodunun closure'ı alıcıya bağlıdır | Fonksiyon tanımının scope'u, çağrı alıcısı, timeline scope'u ve `with` birlikte test edilir | P0 |
| **AS2D-25** | Getter/setter + interface | `get`/`set`, `interface`/`implements` var; çoğu derleme zamanı | Runtime accessor/trait | AS2 accessor lowering; interface check compile-time | P1 |
| **AS2D-26** | Erişim belirleyicileri | `public`/`private`/`static`; `private` derleme zamanı; `protected`/`internal`/`final`/`override` yok | Hepsi var; runtime enforcement | AS2 `private`'ı runtime'da public gibi ele al; modifier tablosu | P1 |
| **AS2D-27** | Package/namespace | `package` yok; classpath + `import` | `package`/`namespace` | AS2 classpath çözümü; fully-qualified sınıf adları | P1 |
| **AS2D-28** | Dynamic/sealed | `dynamic` derleyicinin erişim kontrolünü değiştirir. AVM1 nesne sistemi dinamik ve prototype tabanlıdır | Sealed varsayılan. `dynamic` sınıf örneğine dinamik özellik eklenebilir | AS2 kaynak bildirimi yüzünden AVM1 nesnesini sealed yapma | P0 |
| **AS2D-29** | `Vector` / E4X | Yok; `Array` ve eski `XML` | `Vector.<T>`, E4X | AS2'de Vector/E4X yok; XML API ayrı | P2 |
| **AS2D-30** | `Proxy` / `__resolve` / `addProperty` | `__resolve`, `Object.addProperty`, `ASSetPropFlags` | `Proxy`, getter/setter, `describeType` | AS2 dinamik lookup; `__resolve`; property attributes | P1 |
| **AS2D-31** | `Object.registerClass` | Linkage ID → sınıf eşlemesi | `SymbolClass`/linkage class | AS2 linkage tablosu; `attachMovie` ile sınıf | P1 |
| **AS2D-32** | `super` / prototype | `super` method/constructor; `__proto__`/`prototype`/`constructor` first-class | `super()`/`super.method()`; prototype yalnız uyumluluk katmanı | Prototype chain + `super` çözümü | P0 |

---

## 4. C. Timeline ve display

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-33** | Frame script'leri | Kod doğrudan frame'e gömülür (`DoAction`) | Timeline code mümkün ama sınıf/display list modeli | Frame'e bağlı action çalıştırma; frame sırası | P0 |
| **AS2D-34** | Buton eylemleri | `DefineButton` veya `DefineButton2` içinde eylem verisi | `SimpleButton` ve event; `DefineButton2` görsel tanım da taşıyabilir | `ActionOffset`/koşulları, hit state ve geçiş sırasını doğrula | P0 |
| **AS2D-35** | Clip event'leri | `onClipEvent`, `onEnterFrame`, `onLoad`, `onData` | `addEventListener(Event.ENTER_FRAME, ...)` | Her clip için event dispatch; enterFrame sırası | P0 |
| **AS2D-36** | `_root` / `_parent` / `_level` / `_global` | Timeline hiyerarşisi ve global obje | `root`/`parent`/`stage`; global yok | Path çözümü; `_level` stack; `_global` tablosu | P0 |
| **AS2D-37** | Clip oluşturma | `attachMovie`, `duplicateMovieClip`, `createEmptyMovieClip`, `removeMovieClip` | `new`, `addChild`, `removeChild` | Library linkage + runtime clip factory; duplicate semantiği | P0 |
| **AS2D-38** | Depth modeli | Sayısal depth, aynı depth'te değiştirme ve `swapDepths` | Çocuk sırası ve `swapChildren` | Seyrek depth ve yer değiştirme davranışını koru | P0 |
| **AS2D-39** | MovieClip property'leri | `_x`, `_y`, `_width`, `_height`, `_xscale`, `_yscale`, `_alpha`, `_visible`, `_rotation`, `_currentframe`, `_totalframes`, `_framesloaded`, `_droptarget`, `_target`, `_url` | `x`, `y`, `width`, `height`, `scaleX`, `scaleY`, `alpha`, `visible`, `rotation`, `currentFrame`, `totalFrames`, `framesLoaded`, `dropTarget`, `name`, `loaderInfo.url` | Property eşleme tablosu; ölçek/alpha dönüşümleri | P0 |
| **AS2D-40** | TextField | `createTextField`, `_x/_y`, `text`, `html`, `htmlText`, `autoSize`, `selectable`, `border`, `background`, `wordWrap`, `multiline`, `restrict`, `maxChars`, `variable` | `new TextField()` + `addChild`; `x/y`, `text`, `htmlText`, `autoSize`... | Text host; font/text format; input field | P1 |
| **AS2D-41** | Çizim API'si | `MovieClip.beginFill/lineStyle/moveTo/lineTo/curveTo` | `Graphics` nesnesi | Çizim komutlarını shape/command buffer'a çevirme | P1 |
| **AS2D-42** | Movie yükleme | `loadMovie`, `loadMovieNum`, `unloadMovie`, `MovieClipLoader` | `Loader`, `LoaderInfo`, `URLLoader` | Loader host; alt-SWF; `_level` davranışı | P1 |
| **AS2D-43** | Hit-test / drag | `hitTest`, `startDrag`, `stopDrag`, `getBounds`, `localToGlobal` | `hitTestPoint`, `hitTestObject`, `startDrag`, `getBounds`, `localToGlobal` | Geometry + input; hit-test semantiği | P1 |
| **AS2D-44** | Timeline kontrolü | `gotoAndPlay/Stop`, `play/stop`, `nextFrame/prevFrame`, `nextScene/prevScene` | MovieClip metodları | Timeline motoru; label/scene çözümü | P0 |
| **AS2D-45** | Sahne/frame label | Scene + frame label | Scene + frame label (MovieClip) | Label/scene tablosu; `gotoAndStop("label")` | P1 |

---

## 5. D. Event modeli

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-46** | `on()` / `onClipEvent` | Buton ve clip üzerinde handler | `addEventListener` + event objects | Handler kayıt/çalıştırma; `this` = clip/buton | P0 |
| **AS2D-47** | Broadcaster/EventDispatcher | `AsBroadcaster`, `mx.events.EventDispatcher` | `flash.events.EventDispatcher` | AS2 listener listesi; broadcast semantiği | P1 |
| **AS2D-48** | Key/Mouse/Stage/Selection | `Key.addListener`, `Mouse.addListener`, `Stage.addListener`, `Selection.addListener` | `KeyboardEvent`, `MouseEvent`, `Event.RESIZE`, `FocusEvent` | Global listener'lar; event sırası | P1 |
| **AS2D-49** | Event flow | Çoğunlukla doğrudan callback; bubbling/capture yok | Capture/target/bubble | AS2'de basit dispatch; AS3 event flow yok | P1 |
| **AS2D-50** | Component event'leri | v2 component'ler (`mx.controls`) | `fl.controls` / Flex | Component varsa ayrı API; oyunlarda genelde yok | P2 |

---

## 6. E. Built-in API yüzeyi

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-51** | MovieClip/Button | Timeline clip'i, buton | Display list nesneleri | MovieClip/Button host; timeline + depth | P0 |
| **AS2D-52** | TextField/TextFormat/StyleSheet | `createTextField`, `TextFormat`, `TextField.StyleSheet` | `flash.text.*` | Text/font/format host | P1 |
| **AS2D-53** | Sound | `new Sound(mc)`, `start/stop`, `onSoundComplete` | `Sound`, `SoundChannel`, `SoundMixer` | Sound host; kanal/loop/volume | P1 |
| **AS2D-54** | Color | `Color` sınıfı: `setRGB`, `getRGB`, `setTransform` | `ColorTransform` + `transform.colorTransform` | Renk dönüşümü; `Color` shim | P1 |
| **AS2D-55** | XML/LoadVars | Eski `XML`, `LoadVars` | E4X `XML`, `URLLoader`/`URLVariables` | XML parser; form/URL loader | P1 |
| **AS2D-56** | SharedObject/LocalConnection | Yerel kayıt ve süreçler arası bağlantı. AVM1 kayıtları AMF0 | `SharedObject.objectEncoding`, AMF0 veya AMF3 | Oyun kaydı ve eski `.sol` uyumluluğunu ayrı hedefle. LocalConnection oyun kullanıyorsa değerlendir | P1 |
| **AS2D-57** | ExternalInterface/fscommand/getURL | `ExternalInterface`, `fscommand`, `getURL` | `ExternalInterface`, `fscommand`, `navigateToURL` | Platform köprüsü; 3DS'te çoğu no-op | P2 |
| **AS2D-58** | BitmapData/filters/geom | Flash 8'de var; sınırlı | Daha geniş; `BitmapData`, filtreler, `flash.geom` | Bitmap/filter/geometry host | P2 |
| **AS2D-59** | Tween/TransitionManager/components | `mx.transitions.Tween`, `TransitionManager`, v2 components | `fl.transitions.Tween`, Flex | Oyun kullanıyorsa shim; yoksa atla | P2 |
| **AS2D-60** | System/print/context menu | `System.capabilities`, `System.security`, `print`, `ContextMenu` | `Capabilities`, `Security`, `PrintJob`, `flash.ui.ContextMenu` | Platform bilgisi; print/menu çoğu no-op | P2 |

---

## 7. F. SWF ve asset taşıyıcısı

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-61** | Script etiketleri | `DoAction`, `DoInitAction`, gerçek buton ve clip eylemleri | ABC 82 ve eski 72 | `DefineButton2` tek başına AVM kanıtı sayılmaz. `FileAttributes` ve payload birlikte değerlendirilir | P0 |
| **AS2D-62** | Sprite/clip tag'leri | `DefineSprite`, `PlaceObject2`, clip actions | `DefineSprite`, `PlaceObject3`, `SymbolClass` | Timeline/display list kurulumu; clip action'ları | P0 |
| **AS2D-63** | Linkage | `ExportAssets` + `attachMovie` ID | `SymbolClass` / linkage class | Export asset tablosu; ID → sınıf/clip | P0 |
| **AS2D-64** | Asset türleri | Shape, button, font, text, sound, video, morph | Aynı aile + yeni tipler | Shape/button/font/text/sound/video/morph okuyucu | P1 |

---

## 8. G. Araçlar ve doğrulama

| ID | Konu | AS2 / AVM1 | AS3 / AVM2 | AS2 tarafında gereken | P |
|---|---|---|---|---|---|
| **AS2D-65** | Decompiler | FFDec AS1/2'yi ayrı decompile eder; `-dumpAS2` | FFDec AS3/ABC | FFDec AS2 çıktısını kaynak/veri olarak kullan | P0 |
| **AS2D-66** | Davranış referansı | Ruffle AVM1 ve Flash Player beklentileri | Ruffle AVM2 ve Flash Player beklentileri | Sürümü sabitle. Trace, girdi, frame ve beklenen çıktıyı karşılaştır | P1 |
| **AS2D-67** | Derleyici ve test | Flash IDE / MTASC, Ruffle AVM1 testleri ve Rascal | Flex/ASC ve AS3 test altyapısı | SWF sürümüne göre test üret; Flash Player beklentisi/farkı kaydedilsin | P0 |

---

## 9. Papas / Dino için minimum AS2 runtime (MVP)

Bu tablo, 67 farkın hangilerinin **ilk oynanabilir hedef** için gerekli olduğunu özetler. Kesin opcode/API
listesi, hedef SWF'lerin action dump'ı ve string/constant-pool taramasıyla **spike aşamasında**
kesinleştirilmelidir.

| Bileşen | İçerik | Öncelik |
|---|---|---|
| **AVM1 decoder** | `DoAction`, `DoInitAction`, `DefineButton`/`DefineButton2` eylemleri, clip action; `Push`, `Pop`, `Get/SetVariable`, `Get/SetMember`, `CallFunction`, `CallMethod`, `NewObject/NewMethod`, `DefineFunction/2`, `Return`, `If`, `Jump`, `Equals2`, `Less2`, `Add2`, `InitArray`, `InitObject`, `ConstantPool`, `StoreRegister` | P0 |
| **Değer/nesne modeli** | `undefined`/`null`, Number/String/Boolean, dynamic object, prototype chain, `__proto__`, property attributes | P0 |
| **Timeline/display** | Frame script, `stop/play/gotoAndPlay`, depth, `PlaceObject2`, `DefineSprite`, `_root/_parent/_level` | P0 |
| **Buton/clip event** | `on()`, `onClipEvent`, `onEnterFrame`, `onLoad`, `onData` | P0 |
| **Clip factory** | `attachMovie`, `duplicateMovieClip`, `createEmptyMovieClip`, `removeMovieClip` | P0 |
| **Temel built-in'ler** | `MovieClip`, `Button`, `TextField`, `Sound`, `Color`, `Key`, `Mouse`, `Stage`, `Selection` | P0/P1 |
| **Veri/IO** | `LoadVars`, `XML`, `SharedObject`, `LocalConnection` (oyun kullanıyorsa) | P1 |
| **Asset pipeline** | Shape/sprite/button/font/text/sound; atlas/rig/collision/map | P1 |
| **Coercion** | `==`, `===`, `parseInt` octal, `undefined`/`NaN`, `int()` | P0 |
| **Doğrulama** | Ruffle/Flash frame-frame diff; opcode/API coverage; fail-closed manifest | P0 |

### İlk aşamada gerekmeyenler

- AVM2/ABC, AS3 trait/vtable, `Vector.<T>`, E4X, `Proxy`, package/namespace.
- Flex/v2 component setinin tamamı.
- `ExternalInterface`, print, context menu, camera/microphone gibi platform API'leri (oyun kullanmıyorsa).
- Generic AS2'nin tamamı; önce Papas/Dino profil subseti.

---

## 10. AS2 için gerekenler — kısa kontrol listesi

1. **AVM1 action decoder**. Hazır SWF için AS2 kaynak parser'ı gerekmez. Frame, sprite, init, buton ve clip eylemlerini sahipleriyle kaydet.
2. **AVM1 stack VM**: operand stack, register, function call, branch, exception, dynamic lookup.
3. **Prototype nesne modeli**: `__proto__`, `prototype`, `constructor`, `Object.addProperty`, `ASSetPropFlags`, `__resolve`.
4. **Timeline/display host**: frame script, clip event, buton action, depth, `_root/_parent/_level`, `attachMovie`.
5. **Built-in katmanı**: MovieClip/Button/TextField/Sound/Color/Key/Mouse/Stage/Selection; oyunun kullandığı veri/IO.
6. **Coercion/undefined/this**: AS2'nin gevşek semantiği; `parseInt` octal; dinamik `this`.
7. **Asset pipeline**: shape/sprite/button/font/text/sound/video; atlas/rig/collision/map.
8. **Doğrulama**: FFDec AS2 dump, Ruffle AVM1 oracle, opcode/API coverage, fail-closed manifest.

---

## 11. Kaynaklar

- Adobe **ActionScript 2.0 Language Reference** (statements, operators, class/interface, `try/catch/finally`, `delete`, `with`).
- Adobe **ActionScript 3.0 Language Reference** ve **AS2→AS3 migration guide** (`airsdk.dev/reference/actionscript/3.0/migration.html`): global fonksiyon/property/API eşlemeleri, `parseInt`, `_root`, `onEnterFrame`, `Color`, `Key`, `TextField` vb.
- **FFDec** (JPEXS): AS1/2 ve AS3 decompile, `-dumpAS2`, SWF→FLA; dönüştürme yapmaz.
- [Ruffle SWF test biçimi](https://github.com/ruffle-rs/ruffle/blob/master/tests/README.md) ve [Rascal kılavuzu](https://github.com/ruffle-rs/ruffle/blob/master/CONTRIBUTING.md) — sürümlü test girdileri ve beklenen Flash Player çıktıları.
- [Adobe SWF biçim belgesi](https://open-flash.github.io/mirrors/swf-spec-19.pdf), [AS2 dil başvurusu](https://luis.leiva.name/asfl/docs/as2-langref.pdf) ve [AIR AVM1Movie başvurusu](https://airsdk.dev/reference/actionscript/3.0/flash/display/AVM1Movie.html).
- Mevcut proje raporları: `AS2_CONVERTER_FEASIBILITY.md`, `../THIRD_PARTY_FLASH_PORT_REVIEW.md` (Papas/Dino asset ve timeline teknikleri).

---

## 12. Kapsam ve sınırlar

- **Okunan/karşılaştırılan:** Adobe AS2/AS3 language reference ve migration guide; FFDec/Ruffle özellik listeleri; mevcut `AS2_CONVERTER_FEASIBILITY.md`; Papas/Dino SWF tag taramaları.
- **Doğrulama kapsamı.** Papa’s için sprite ve buton bloklarını içeren güncel statik sayım [fizibilite raporunda](AS2_CONVERTER_FEASIBILITY.md#3-yerel-swf-doğrulaması). Dino'nun özgün SWF'leri, oyun akışı, çalıştırılan API'ler ve cihaz performansı bu turda doğrulanmadı.
- **Açık testler.** `DoInitAction` ve `Object.registerClass` sırası, SWF 6/7 ad çözümü, `_lockroot`, `MovieClipLoader` ve varsa yerel kayıt davranışı gerçek oyun akışında ölçülmeli.
- Bu rapor yalnız incelemedir; `as2c`, oyunlar veya build hattı değiştirilmedi.

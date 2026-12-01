# AS3 dönüştürücü karşılaştırması ve as2c eksikleri

> **Ayrıntılı, tek tek eksik raporu:** [`AS2C_GAP_REPORT.md`](AS2C_GAP_REPORT.md).
> Bu dosya özet karşılaştırmayı, ayrıntılı rapor her eksiğin kanıt/çözüm/kabul
> kriterlerini içerir.

Tarih: **2026-11-23**. Kapsam: `flixel-3ds` içindeki `tools/as2c` ile iki açık AS3
dönüştürücüsü: **innogames/ax3** (AS3 → Haxe) ve **johnbrandle/as3-js** (AS3 → JavaScript).

Bu rapor yalnızca dönüştürücü özelliklerini karşılaştırır; oyun portları kapsam dışıdır.
Kaynak kodlara dokunulmadı. Dönüştürücü kopyaları geçici çalışma alanındadır:

- `ax3`: commit `70f0ae5f9ce466b207c70952163aaa83a7aff357` (2021-06-14)
- `as3-js`: commit `91467fdef78159e6104b5f29eadca03fce973659` (2023-03-14)
- as2c: bu depo, 515 dosya / 76.843 satır, 131 AS3 testi, PC **398/398**

## 1. Yöntem ve satır kapsamı

| Kaynak | Dosya | Satır | İnceleme |
|---|---:|---:|---|
| AX3 derleyici (`src/ax3`) | 80 | 15.332 | tamamı okundu/karşılaştırıldı (parser, typer, filtreler, üretim, yardımcılar) |
| AX3 compat + compat-test | 19 | 1.736 | tamamı okundu |
| AX3 vendor (`src-nodejs-zip`) | 1 | 35 | statik envanter |
| as3-js derleyici (`sweetrush`) | 12 | 12.882 | tamamı okundu (satır kapsamı `as3js_lines.csv`); parser, analyzer, iki translator, SWC, runtime |
| as3-js Flash API stub (`playerglobal`) | 378 | 29.437 | API envanteri; çalıştırılmadı |
| as3-js builtin stub | 29 | 564 | API envanteri |
| as3-js test | 1 | 53 | okundu (`StaticTest.as`) |

Dosya bazlı satır envanteri:

- `ax3_inventory.csv`
- `as3js_inventory.csv`

Tam satır kapsamı (her satırın SHA-1'i ve inceleme durumu):

- `ax3_lines.csv` — 80 derleyici dosyası / 15.332 satır, hepsi `REVIEWED`
- `as3js_lines.csv` — 12 derleyici dosyası / 12.882 satır, hepsi `REVIEWED`

AX3'ün `converter.jar` dosyası Java 17 ile çalıştırıldı; Haxe derleyicisi kurulu olmadığı
için Haxe çıktısı derlenmedi. as3-js, indirilen taşınabilir Node.js 20.18 ile çalıştırıldı;
onun da kendi SWC yolu bu kopyada `flash.display.BitmapData` gibi sınıfları çözmediği için
test matrisi sınırlıdır.

## 2. Bizim 131 testinin dönüştürücülerde çalıştırılması

Her test, bağımlı olduğu destek sınıflarıyla ayrı bir geçici kaynak ağacına kondu ve tek tek
dönüştürüldü. Amaç çıktıyı çalıştırmak değil, **hangi testin dönüştürücü tarafından kabul
edildiğini** görmekti.

| Dönüştürücü | Haxe/JS üretti | Üretmedi | Not |
|---|---:|---:|---|
| AX3 | **81 / 131** | 50 | 104 çağrı exit 0, 27 çağrı exit 1; bazıları hata yazıp yine de 0 dönüyor |
| as3-js | **56 / 131** | 75 | Çoğu hata `could not lookup root construct: flash...`; E4X ve parser hataları da var |

Tam matrisler: `ax3_test_matrix.csv`, `as3js_test_matrix.csv`.

AX3'ün üretmediği testlerin ana nedenleri:

- **XML/E4X (10 test):** `T_Xml`, `T_Xml2`, `T_XmlCoerce`, `T_XmlNew`, `T_E4xList`,
  `T_AuditXml`, `T_AuditLang`, `T_AmfVector`, `T_LangGaps`, `T_StrBuild`.
  AX3 `Scanner.hx:635`: `XML is not supported yet!`.
- **try/finally (3):** `T_Try`, `T_Finally`, `T_Errors`.
  AX3 `ExprTyper.hx:997`: `finally is unsupported`; bir kısmı assert ile kapanıyor.
- **Etiketli break/continue (1):** `T_Labels`; AX3 parser'ı etiketi kabul etmiyor.
- **Local function (1):** `T_Closures`; AX3 `TypedTreeTools.hx:535` `TELocalFunction ... throw "TODO"`.
- **Array alt sınıfı (1):** `T_LangGaps`; `LG_Box extends Array` → `Unknown type: Array`.
- **Dinamik işlemler / SWC eksikleri:** `T_Objects` (`Dynamic +`), `T_Dynamic`
  (`extra` alanı), `T_Arrays` (`Array.reverse` SWC'de yok), `T_PrivateByName`
  (destek sınıfında dynamic array access).
- **Katı imza/parser farkları:** `T_AuditArgs`, `T_AuditFrame`, `T_AuditLib`, `T_Display`,
  `T_ArrayBox`, `T_ArrayRefs`, `T_ClassBody`, `T_DescribeType`, `T_IntStr`, `T_NumConst`,
  `T_Numbers`, `T_ShortArray`, `T_StringBuild`, `T_Utf16`, `T_Globals`, `T_GcMove`,
  `T_ShortList`, `T_Text`.
- **Çıktı üretmeyen sessiz hatalar (10):** `T_AssignValue`, `T_AuditSave`, `T_BlockSizes`,
  `T_ByteArrayDynamic`, `T_LoadPng`, `T_LoaderNames`, `T_LongString`, `T_ReturnEnd`,
  `T_SharedObjectBytes`, `T_WeakListeners`.

as3-js'in üretmediği testlerin büyük kısmı bizim testlerimizin kullandığı Flash sınıflarının
bu kopyadaki SWC'de bulunmamasındandır (`flash.display.BitmapData`, `flash.errors.IOError`,
`flash.events.KeyboardEvent`, `flash.net.SharedObject`, ...). Buna ek olarak:

- `T_Xml`, `T_AuditXml`, `T_AuditLang`, `T_LangGaps`: `E4X is not supported`.
- `T_Numbers`, `T_IntStr`: `could not lookup identifier: e21` (sayı literali/parser).
- `T_ClassBody`, `T_Xml2`, `T_NumConst`: parser token hataları.
- `T_Functions`, `T_PreSuper`, `T_Dynamic`: analyzer/type hataları.

Bu matris bir "dönüştürücü kalite puanı" değildir; özellikle as3-js tarafında SWC yolu ve
Node çalışma zamanı bizim test ortamımızla tam eşleşmiyor. as3-js matrisi varsayılan
`translationMode=3` (`TranslatorPrototype`) ile alındı; mode 0/1 `TranslatorProto` farklı
davranabilir. Yine de hangi dil özelliklerinin kabul edildiğini göstermesi bakımından
kullanışlıdır.

### as3-js kaynak satırlarında doğrulanan sınırlar

- **E4X yok:** `Parser.as:806` `throw new Error('E4X is not supported')`;
  `TranslatorPrototype.as:2233` ve `TranslatorProto.as:1914` aynı hatayı E4X attribute erişiminde
  veriyor. Bizim `T_Xml`/`T_AuditXml`/`T_E4xList` testlerimiz bu yüzden as3-js'te dönüşmüyor.
- **Custom namespace kısmi:** varsayılan `TranslatorPrototype.as:870` custom static property,
  `:932` custom namespace property, `:1396`/`:1468` custom accessor için hata veriyor.
  `TranslatorProto` (mode 0/1) farklı yollar deniyor, fakat `:859` native custom namespace
  static'i reddediyor.
- **`with` yok:** `Lexer.as:61` `WithTokenType`'i tanıyor, fakat `Parser.as` içinde bu token
  için bir case yok; README de desteklemediğini söylüyor.
- **Package-level static yok:** README'de açık; `package { var g:int=5; }` probe'u
  `Unexpected token found1. token type VarTokenType` ile reddedildi. Compiler yalnızca class
  initializer'larını (`initializerStatements`) işliyor (`Analyzer.as:905-906`,
  `TranslatorPrototype.as:468-502`).
- **Static init:** `AS3_JS.as:219-243` modül yüklenirken yalnızca prototip kurulumu
  `$$sinit`'i çağırır; sınıf static alanlarının initializer'ı `$$cinit` içinde ve ilk static
  erişimde çalışır (`TranslatorPrototype.as:465-507`, erişimlerde `:1012`, `:1032`, `:1067`).
  Yani as3-js class static'lerinde lazy; as2c değil.
- **Named closure in if/else yok:** `Analyzer.as:1553`, `TranslatorPrototype.as:1865`,
  `TranslatorProto.as:1550`.
- **Nested compile constants yok:** `Parser.as:51,60,64,234,243,247,379,388,392,886`.
- **Proxy:** derleyici dosyalarında Proxy özel dalı yok; dinamik erişim `$es4.$$get/$$set/$$call/$$delete`
  üzerinden üretiliyor (`TranslatorProto.as:2032,2134,2183,2186`) ve Proxy davranışı
  `playerglobal/flash/utils/Proxy.as` runtime sınıfında. Bizim derlenmiş Proxy probe'u
  `$ is not defined` ile yükleme hatası verdi; bu yüzden runtime doğrulaması açık kaldı.

### as3-js'in iki translator modu

Varsayılan `translationMode=3` `TranslatorPrototype`'ı, mode 0/1 `TranslatorProto`'yu
kullanır (`AS3_JS.as:93,172`). Satır bazlı okumada çıkan fark:

| Konu | `TranslatorPrototype` (mode 3) | `TranslatorProto` (mode 0/1) |
|---|---|---|
| Dinamik property access | Zorla kapalı (`:24-25`) | Çağıranın flag'ine bağlı (`:24-25`) |
| Proxy get/set/call/delete | Yok; doğrudan JS erişimi | Dinamik modda `$es4.$$get/$$set/$$call/$$delete` (`:2032-2186`) |
| Proxy `hasProperty` / `in` | Yok | Yok |
| Custom static field | Throw (`:870`) | `$es4.$$cnamespace_property` (`:774`; `$es4.` öneki eksik) |
| Custom instance field | Throw (`:932`) | Destekli (`:834`) |
| Custom static method | `TODO` string (`:1046`, `:1090`) | Destekli (`:936`; `$es4.` öneki eksik) |
| Custom static/instance accessor | Throw (`:1396`, `:1468`) | Destekli (`:1094`, `:1171`) |
| Class static init | Lazy `$$cinit` (`:465-507`) | Lazy `$$cinit` (`:383-468`) |
| Named closure in if/else | Throw (`:1865`) | Throw (`:1550`) |
| E4X `@attr` | Throw (`:2233`) | Static throw (`:1914`); dynamic `$$attributes` (`:2101`) |
| Vector | Array'a düşürülür (`Analyzer.as:611,655`) | Aynı |

Bu tablo, as3-js'in "tek bir dönüştürücü" gibi davranmadığını; mod seçiminin dil desteğini
değiştirdiğini gösteriyor. Bizim test matrisimiz varsayılan mode 3 ile alındı.

## 3. Özellik matrisi

Tam CSV: `feature_probes.csv`.

| Özellik | as2c | AX3 | as3-js | Kanıt |
|---|---|---|---|---|
| `try/finally` | **var** | yok | var | `T_Finally`; AX3 `ExprTyper.hx:997` |
| XML literal / E4X | **var** | yok | yok | `T_Xml`; AX3 `Scanner.hx:635`; as3-js `E4X is not supported` |
| Etiketli `break`/`continue` | **var** | yok | var | `T_Labels`; AX3 parser |
| Local named function | **var** | yok | var (kaynak) | `T_Closures`; AX3 `TypedTreeTools.hx:535` |
| Anonymous function | var | var | var | `T_Closures`; AX3 `Test5.hx` |
| `Function.apply` / `call` | **var** | var | var | `T_Closures`; AX3 `FunctionApply.hx` |
| Basit custom namespace | kısmi (public'e indirgeniyor) | kısmi | kısmi | `NamespacedToPublic.hx`; as3-js custom static TODO |
| İki namespace, aynı üye adı | **yok (çakışıyor)** | yok (çakışıyor) | kısmi | as2c `Probe.c`: `Probe_value=2`; as3-js `TranslatorPrototype.as:870` |
| `Proxy` get/set/call/delete | **yok** | yok/doğrulanmadı | kısmi: `TranslatorProto` dinamik modda; varsayılan modda yok; `hasProperty` yok | as2c `as3rt.c` Proxy hook'u yok; `Proxy.as`; `TranslatorPrototype.as:24-25` |
| Tam RegExp | **var** | var | var | as2c `RegExp.as`; AX3 `compat/RegExp.hx`; JS |
| `int`/`uint` aritmetiği | **var** | yanlış | var | `T_IntMath`; AX3 `ExprTyper` |
| `===` / strict switch | **var** | yanlış/type error | var | `T_Equality` |
| Error nesneleri | **var** | var | var | `T_Errors` |
| `Vector.<T>` öğe tipi | **var** | var | kısmi (Array'a indirgeniyor) | `T_Vector`; as3-js `Analyzer.as:611,720,736` |
| `Array` alt sınıfı | **var** | yok | var | `T_LangGaps`; AX3 `Unknown type: Array` |
| Package-level static | **var** | kısmi | yok | as2c `pkgvar_g.c`; AX3 `WrapModuleLevelDecls`; as3-js README |
| Lazy class static init | **var** (ilk kullanımda, `X_inited`; `T_Statics`) | açılışta (Haxe) | **lazy (`$$cinit`)** | as3-js `TranslatorPrototype` `$$cinit` (465-507, 1012) |
| SWC girdisi / tipli ön uç | **yok** | var (gerçek SWC) | kısmi (custom JSON SWC; gerçek Flash SWC TODO) | AX3 `SWCLoader.hx`; as3-js `SwcUtil.as:55-56` `todo, zip file uncompress` |
| AS3 `include` ön işleme | **yok** | yok | var | as3-js `AS3_JS.as:352-383`; as2c'de include yok |
| `CONFIG::` compile constants | **yok** | yok | var (block form) | as3-js `AS3_JS.as:94,142`; `Parser.as:57-76`; modifier form `Parser.as:402` |
| Platform source variants (`Foo.node.as`) | **yok** | yok | var | as3-js `AS3_JS.as:286-297,321-331`; as2c yalnızca `--skip` |
| Kaynak eşleme / `#line` | **yok** | kısmi (kaynak korunur) | yok | AX3 `Printer.hx`; as2c/as3-js üretilen çıktıda `#line` yok |
| AS3 `with` | yok | yok | yok | üçünde de parse/README hatası |
| Getter'ın field ile override'ı | büyük olasılıkla var | var | büyük olasılıkla | as2c `Probe.c` vtable; AX3 `HaxeProperties.hx` |

## 4. as2c'de doğrulanmış eksikler

### G1 — `Proxy` dinamik davranışı yok (P1/P2)

`Proxy` sınıfı parse ediliyor ve `getProperty` C'ye çevriliyor, ancak `dyn_get`, `dyn_set`,
`dyn_delete` ve `dyn_callv` bu metotlara hiç bakmıyor. `as3rt.c` içinde `Proxy`/`getProperty`
dağıtımı yok; yalnızca ilgisiz `setPropertyIsEnumerable` var. Bu yüzden:

```actionscript3
public dynamic class P extends Proxy {
    override flash_proxy function getProperty(n:*):* { return "got:" + n; }
}
var p:* = new P();
trace(p.foo);          // Flash: got:foo, as2c: undefined
```

as3-js'te `playerglobal/flash/utils/Proxy.as` satır 17-24 `$$isProxy`, 36-129
`getProperty`/`setProperty`/`hasProperty`/`deleteProperty`/`callProperty` ve
`$$get`/`$$set`/`$$call`/`$$delete` hook'larını tanımlıyor. Ancak varsayılan
`translationMode=3` olan `TranslatorPrototype` `_dynamicPropertyAccess`'i zorla `false`
yapıyor (`TranslatorPrototype.as:24-25`), dolayısıyla varsayılan modda Proxy çalışmaz.
`TranslatorProto` (mode 0/1) dinamik modda `$es4.$$get` (`:2032`), `$$call` (`:2134`),
`$$set` (`:2183`) ve `$$delete` (`:2186`) üretiyor; `hasProperty`/`in` için bir yol yok.
Ayrıca node hedefinde üretilen Proxy kodu `$['flash.utils'].flash_proxy` kullanıyor; `$`
yalnızca browser prelude'unda tanımlı (`as3_js.node.1.js:4582`), bu yüzden bizim node probe'u
`ReferenceError: $ is not defined` verdi. Yani as3-js'te Proxy **kısmi ve moda bağlı**;
AX3'te doğrulanmış bir Proxy yolu yok. Bizde eksik olan, Proxy'nin **runtime dispatch**
kısmıdır.

**Test önerisi:** `T_Proxy` — get/set/has/delete/call ve `nextName`/`nextValue`; beklenen
çıktı Flash Player'ınki. `dyn_*` fonksiyonlarına `AS3_PROXY_*` hook'u eklenmeli.

### G2 — Aynı adlı iki custom namespace çakışıyor (P2)

İki namespace aynı üye adını taşırsa as2c üye adını namespace'siz C sembolüne indiriyor:

```actionscript3
public namespace nsA;
public namespace nsB;
public class Probe {
    nsA static var value:int = 1;
    nsB static var value:int = 2;
    public static function run():void { trace(nsA::value, nsB::value); }
}
```

as2c çıktısı: tek `int32_t Probe_value = 2;`, iki okuma da `2`. AS3'te beklenen `1 2`.
AX3 de `NamespacedToPublic.hx` ile namespaced alanları public yapıyor; aynı düzleştirme
orada da var. as3-js'te varsayılan `translationMode` **3**'tür ve `TranslatorPrototype` kullanılır
(`AS3_JS.as:93,172`). Bu modda `TranslatorPrototype.as:870` custom static property, `:932`
custom namespace property, `:1396`/`:1468` custom namespaced accessor için açıkça hata verir.
`TranslatorProto` (mode 0/1) ayrı yollar içerir, fakat orada da
`cannot have native custom namespace native static` (`TranslatorProto.as:859`) vardır. Yani
as3-js'te custom namespace desteği seçilen translator moduna göre değişir; tam ve taşınabilir
bir destek yoktur. as2c'de ise **sessiz çakışma** var; bu bir doğruluk hatası.

**Test önerisi:** `T_NamespaceDuplicate` — iki namespace, aynı adlı static/instance üye;
beklenen `1 2`. Semboller namespace'i içermeli (`Probe_nsA_value`) veya çakışma açık hata
vermelidir.

### G4 — Flash API yüzeyi (P1/P2/P3, sınıfa göre)

as3-js'nin `playerglobal` stub'ları 378 sınıf içeriyor; bizim `tools/as2c/lib` + native
katmanımız daha küçük. En etkili eksikler:

- **Yüksek:** `flash.utils.Proxy`; `flash.display.SimpleButton`; `flash.text.StyleSheet`;
  `flash.text.TextRenderer`, `flash.text.TextSnapshot`;
  `flash.display.GraphicsPath` ve `Graphics*Fill/Stroke` veri sınıfları;
  `flash.filters.GradientGlowFilter`, `GradientBevelFilter`.
- **Orta:** `flash.net.Socket`, `XMLSocket`, `Responder`, `FileReferenceList`;
  `flash.events.UncaughtErrorEvent`; `flash.display.FrameLabel`, `Scene`;
  `flash.ui.KeyboardType`, `MouseCursorData`, `Orientation3D`.
- **Düşük / 3DS'te anlamsız:** `flash.display.Stage3D`/`display3D.*` (Starling portları
  kapsam dışı), `Camera`/`Microphone`/`StageVideo`, `PrintJob`, `globalization.*`,
  `accessibility.*`, `sampler.*`, `debugger.*`.

Bunların bir kısmı zaten C/native olarak var (`BitmapData`, `ByteArray`, `XML`, `QName`,
`RegExp`, `Dictionary`, `getDefinitionByName`, `describeType`); yukarıdaki liste yalnızca
gerçekten bulunmayan/eksik olan sınıfları içerir. **Tam envanter** `missing_flash_api.csv`
içinde: as3-js playerglobal'ındaki 374 benzersiz sınıfın **138'i AS3/lib**, **15'i native**,
**2'si builtin**, **219'u eksik**; eksiklerin **20'si High**, **125'i Medium**, **74'ü Low**
olarak sınıflandırıldı. `implemented-native` satırları C kaynaklarında ad eşleşmesiyle
işaretlendi; bu nedenle düşük seviyeli birkaç sınıfın durumu manuel doğrulama isteyebilir,
ama hiçbir sınıf envanter dışında bırakılmadı.

**Test önerileri:** `T_SimpleButton` (state/hitTest/click), `T_StyleSheet` (TextField'a CSS),
`T_GraphicsPath` (drawPath + fill pikseli), `T_UncaughtErrorEvent`, `T_Socket`/`T_XMLSocket`
(loopback), `T_GradientFilter` (piksel).

### G5 — SWC girdisi, tipli ön uç ve kaynak eşleme (araç seviyesi)

AX3 gerçek SWC okuyor (`SWCLoader.hx`). as3-js'te yalnızca kendi `_SWC_` JSON biçimi
çalışıyor; gerçek Flash SWC yolu `SwcUtil.as:55-56` içinde `todo, zip file uncompress` ile
kapanıyor, `flashSwcToJsSwc` AIR-only. as2c ise C başlıkları + AS3 bildirimleriyle çalışıyor;
SWC/API-only yüzey okuyamıyor. AX3 kaynak konumlarını koruyor; as2c üretilen C'de
`#line`/kaynak eşlemesi yok. Bu bir runtime hatası değil, hata ayıklama ve tip doğrulama
eksikliğidir. Öneri: `--line-map` (veya `#line`) ve isteğe bağlı `--swc` girdisi; önce bir
`#line` testi.

### G6 — `with` (ortak eksik, öncelik düşük)

Üç dönüştürücü de AS3 `with` bloğunu desteklemiyor. as2c parse hatası veriyor; AX3 parser
hatası; as3-js README'de açıkça yok. Bu turda bizim özel bir eksiğimiz değil.

### G7 — Getter'ın field ile override'ı (doğrulanmadı, muhtemelen eksik değil)

`Probe.c` çıktısında base getter'ın yerine subclass field'ını okuyan bir vtable fonksiyonu
üretildi; bu doğru görünüyor. Bu satırı "kesin eksik" saymıyorum; `T_GetterField` ile
runtime doğrulaması önerilir.

### G8 — AS3 `include`, `CONFIG::` ve platform varyantları (P2, as3-js'te var)

Bunlar dil runtime'ı değil, derleyici ön işleme özellikleri; as2c'de yok, as3-js'te var:

- **`include`**: as3-js `AS3_JS.as:352-383` metinsel include'u recursive işliyor; as2c'de
  AS3 include yok. as3-js'in uygulaması yorum/string farkında değil ve döngü koruması yok;
  as2c'ye eklenirse daha güvenli olmalı.
- **`CONFIG::`**: as3-js `AS3_JS.as:94,142` ve `Parser.as:57-76` blok biçimini destekliyor;
  modifier biçimi `Parser.as:402` yüzünden desteklenmiyor. as2c'de compile-constant yok.
- **Platform varyantları**: as3-js `Foo.node.as` / `Foo.player.browser.as` seçimini yapıyor
  (`AS3_JS.as:286-297,321-331`); as2c yalnızca `--skip` regex'i biliyor.
- **SWC/API-only**: G5'te; as3-js'in gerçek SWC yolu TODO, AX3'ün SWC'si gerçek.

**Test önerileri:** `T_Include` (nested + comment/string + cycle), `T_Config` (debug/release
blokları), `T_PlatformVariant` (node/browser dosya seçimi), `T_ApiOnly` (gövdesiz sınıf).
Bunlar as2c'nin mevcut 398 testinde yok.

## 5. as2c'nin dönüştürücülerden daha iyi olduğu yerler

Bunlar eksik değil, korunması gereken yetenekler:

- `try/finally`, XML literal/E4X, etiketli `break`/`continue`, local function: AX3'te yok;
  as3-js'te E4X yok.
- Package-level `var`/`const` ve package function: as2c üretiyor; as3-js'in `package { var g }`
  probe'u `VarTokenType` ile reddediliyor, package function da lookup'ta düşüyor.
- `Vector.<T>` öğe tipi: as3-js `Vector`'ı `Array`'a indiriyor (`Analyzer.as:611,720,736`);
  as2c `T_Vector` ile öğe coercion'ını koruyor.
- `Array` alt sınıfı: AX3 `Unknown type: Array`; as2c `T_LangGaps` ile geçiyor.
- `int`/`uint` aritmetiği ve `===`/switch: AX3 yanlış; as2c `T_IntMath`, `T_Equality`.
- Error nesneleri, `Vector.<T>` öğe tipi, `String(null)`: as2c testli.
- 398 PC testi; AX3'ün dönüştürücü golden testi yok, as3-js'nin test script'i placeholder.

## 6. Önerilen yeni testler (öncelik sırası)

1. **`T_Proxy`** — G1; get/set/has/delete/call/nextName.
2. **`T_NamespaceDuplicate`** — G2; iki namespace aynı ad.
4. **`T_SimpleButton`** — G4; state/hitTest/click.
5. **`T_StyleSheet`** — G4; TextField CSS.
6. **`T_GraphicsPath`** — G4; path + fill.
7. **`T_UncaughtErrorEvent`** — G4; yakalanmayan hata olayı.
8. **`T_GetterField`** — G7 doğrulaması; şimdilik geçmesi bekleniyor.
9. **`T_Socket`/`T_XMLSocket`** — G4; loopback; 3DS'te ağ yok, PC'de.
10. **`T_With`** — G6; üçünde de beklenen başarısızlık; düşük öncelik.
11. **`T_Include`** — G8; nested include, yorum/string içindeki include, döngü hatası.
12. **`T_Config`** — G8; `CONFIG::debug` / `CONFIG::release` blokları.
13. **`T_PlatformVariant`** — G8; `Foo.node.as` / `Foo.browser.as` seçimi.
14. **`T_ApiOnly`** — G8/G5; gövdesiz sınıf ve `native` metotlarla derleme.

Her testin `.expected` dosyası Flash Player'ın çıktısı olmalı; as2c'nin mevcut kuralı bu.

## 7. Sınırlar

- Not: eski `as2c` scratchpad notlarında `arguments`, E4X/XML, `Vector.<T>`, package-level
  `var` ve package function eksik görünüyordu. Güncel as2c ile yeniden denendi: bu dördü de
  çevriliyor (`T_Functions`, `T_Xml`, `T_Vector`, `pkgvar_g.c`, `pkgfn_helper_call`).
  Rapordaki "as2c eksiği" listesi bu güncel probe'lara göre daraltıldı.

- AX3'ün Haxe çıktısı Haxe/Neko kurulu olmadığı için derlenmedi; yalnızca dönüşüm kabulü
  ölçüldü.
- as3-js'in kendi SWC yolu bu kopyada bazı Flash sınıflarını çözmedi; 56/131 sonucu
  dönüştürücünün dil yeteneğinin alt sınırı değildir. Proxy probe'u derlendi fakat yüklenirken
  `ReferenceError: $ is not defined` verdi; üretilen Proxy kodu `$['flash.utils']` kullanıyor,
  `$` ise yalnızca browser prelude'unda tanımlı (`as3_js.node.1.js:4582`). Bu nedenle
  "as3-js Proxy'yi node'da tam destekliyor" demiyorum, yalnızca kaynakta Proxy runtime'ı
  olduğunu söylüyorum.
- Gerçek 3DS donanımı ve Azahar bu turda çalıştırılmadı; 3DS kanıtı önceki 121/121 Azahar
  koşusudur.
- Dönüştürücü kaynakları geçici dizindedir; bu depoya eklenmedi. Rapordaki commit'ler
  sabittir.

## 8. Kanıt dosyaları

- `ax3_inventory.csv`, `as3js_inventory.csv` — dosya/satır envanteri ve inceleme durumu
- `ax3_lines.csv`, `as3js_lines.csv` — her derleyici satırının SHA-1'i, bayrakları ve `REVIEWED` durumu
- `ax3_test_matrix.csv`, `as3js_test_matrix.csv` — 131 testin dönüşüm sonucu
- `feature_probes.csv` — özellik matrisi
- `../evidence/converter_runs.txt` — çalıştırma komutları ve özet çıktılar
- `../evidence/converter_lines_verify.txt` — satır CSV'lerinin SHA-1 doğrulaması

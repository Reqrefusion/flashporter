# Flaxe (AS3 → Haxe) incelemesi

Tarih: **2026-11-25**  
Kapsam: [`EricBishton/Flaxe`](https://github.com/EricBishton/Flaxe) — `master` (`a0b8248`, son commit **2021-07-31**), release `1.0` jar (**2019-07-09**), README, 5 Java sınıfı (fork'ta +1), commit/release metadata, bir fork diff'i.  
Yöntem: Beş Java dosyasının tamamı okundu (~550 satır, lisans/yorum dahil); release jar Java 17'de sentetik bir AS3 sınıfı üzerinde çalıştırıldı. Haxe derleyicisi bu makinede yok; Haxe çıktısı statik olarak değerlendirildi.  
Not: Bu bir **inceleme raporudur**; `flixel-3ds`, mevcut converter, oyunlar veya build hattı değiştirilmedi.

---

## 1. Kısa hüküm

| Soru | Cevap |
|---|---|
| Flaxe nedir? | AS3 **kaynak dosyalarında** satır bazlı string değiştiren küçük bir ön-işlemci |
| Converter/derleyici mi? | **Hayır**; parser, AST, ABC/AVM, sembol tablosu, tip analizi yok |
| SWF/ABC okuyor mu? | **Hayır**; yalnız `.as` metin dosyaları |
| Flash oyunu (SWF) için faydalı mı? | **Hayır**; SWF, timeline, asset veya runtime okumaz |
| Run 1 (AS3) için yeterli mi? | **Hayır**; tipli analiz ve `flash.*` kapsamı yok |
| Haxe ile 3DS yolu var mı? | Resmî hedef yok; topluluk **Haxe3DS** (hxcpp → 3DSX/CIA) + **CitroEngine** var; genç, lisanssız, WIP |
| Bizim için değeri | Tip eşleme tablosu, “sıfır riskli rewrite” politikası, veri tabanlı kural fikri |
| Kullanılmalı mı? | **Hayır**; yalnız checklist/ilham olarak evet |

---

## 2. Ne olduğu ve ölçeği

- **5 Java sınıfı**, ~**550 satır** (lisans/yorum dahil); yorum/boşluk hariç ~**330 satır**. Fork'ta bir sınıf daha var (`CustomPattern`), ama işlevsel fark yok.
- 2019-07-09 oluşturuldu; **15 commit**; son commit 2021-07-31; **21 yıldız**, 4 fork; **Apache-2.0**; 26 KB.
- Tek branch (`master`), tek tag (`1.0`). Release jar **12.993 bayt** (2019), 147 indirme.
- `build.gradle:12` JUnit bağımlılığı tanımlıyor ama repoda **tek bir test kaynağı yok**.
- README kendini “An AS3 to Haxe conversion script” diye tanımlıyor (`README.md:4`).

**Ne değil:** bir SWF/ABC/AVM okuyucu değil, bir AS3 parser’ı değil, bir Haxe derleyicisi değil. Yaptığı iş, `.as` dosyalarını satır satır okuyup `String.replace` ile değiştirmek.

---

## 3. Gerçekte yaptığı dört geçiş

1. **`fixConstructor`** (`ConvertFile.java:115-133`): dosya adıyla aynı olan `public function Foo(` → `public function new(`.
2. **`fixPackage`** (`ConvertFile.java:62-111`): `package foo {` → `package foo;`; açılış/kapanış parantezlerini satır sezgisiyle siler.
3. **`injectImport`** (`ConvertFile.java:142-159`): herhangi bir satırda “Vector” geçiyorsa ilk `import` satırının önüne `import openfl.Vector;` ekler.
4. **`convertLine`** (`ConvertFile.java:44-47`): 25 adet düz string deseni (`Patterns.java:33-55`).

Desen tablosunun tamamı:

| AS3 | Haxe/OpenFL |
|---|---|
| `:int`, `:void`, `:Number`, `:Boolean`, `:uint` | `:Int`, `:Void`, `:Float`, `:Bool`, `:UInt` |
| `Vector.<int>` / `Vector.<Boolean>` / `Vector.<Number>` / `Vector.<T>` | `Vector<Int>` / `Vector<Bool>` / `Vector<Float>` / `Vector<T>` |
| `[int]`, `>[]`, `new <T>` | `[Int]`, `>()`, `new Vector<T>` |
| `import flash.` | `import openfl.` |
| `Dictionary` (dört ayrı yazım) | `Map<>` |
| `new Dictionary(` | `new Map<>()` |
| `function get ` / `function set ` | `function get_` / `function set_` |
| `public class` | `class` |

---

## 4. Çalıştırma deneyi (release 1.0 jar)

Örnek AS3 sınıfı (özet):

```actionscript
package foo.bar {
    public class Test {
        private var n:Number = 0;
        private var d:Dictionary;
        private var v:Vector.<int>;
        private var s:String = "package :Number import flash.display.Sprite";

        public function Test() { d = new Dictionary(); }
        public function get value():int { return n; }
        public function set value(v:int):void { n = v; }
    }
}
```

Jar'ın ürettiği çıktı (birebir):

```haxe
package foo.bar;

	class Test
	{
		private var n:Float = 0;
		private var d:Map<>;
		private var v:Vector<Int>;
import openfl.Vector;
		private var s:String = "package :Float import openfl.display.Sprite";;

		public function new()
		{
			d = new Map<>();
		}

		public function get_value():Int
		{
			return n;
		}

		public function set_value(v:Int):Void
		{
			n = v;
		}
	}
```

Bu tek örnek beş ayrı hatayı ve doğru çalışan birkaç deseni gösteriyor:

1. **String literal içi de değişti:** `":Number"` → `":Float"`, `"import flash."` → `"import openfl."`.
2. **String içindeki “package”** yüzünden satır sonuna `;` eklendi → `";;` (`fixPackage`, `ConvertFile.java:72`).
3. **String içindeki “import”** yüzünden `import openfl.Vector;` **sınıf gövdesine** eklendi (`injectImport`, `ConvertFile.java:148`).
4. **`Map<>` / `new Map<>()`**: Haxe'de `Map` iki tip parametresi ister (`Map<K,V>`); bu biçimiyle eksik/geçersizdir. Ayrıca AS3 `Dictionary`'nin nesne anahtarı ve weak-key semantiğini karşılamaz.
5. **Getter/setter:** `get value` → `get_value`, `set value` → `set_value`; ne property tanımı (`var value(get,set):Int`) ekleniyor ne de çağrı yerleri (`obj.value`) değiştiriliyor. Yani çıktı derlense bile AS3 anlamını taşımaz.
6. **Doğru çalışan tek şeyler:** `public class` → `class`, constructor → `new()`, basit `package` braces. Bunlar da yalnızca dosya tek sınıflıysa ve başka `package`/`import` metni yoksa tutuyor.

### Release ile HEAD uyuşmuyor

- Release `1.0` jar (2019) CLI'si: `<base-src> <base-dest> <folder> <action>`, eylemler `copy`/`convert`.
- Master README (2021) CLI'si: `<action> <source> <dest>`, eylemler `rename`/`convert`.
- Jar'ın **kendi kullanım metni** `copy`/`replace` diyor, ama jar `replace` girdisini reddedip `convert` istiyor.

Yani “release'i indir, README'yi uygula” çalışmıyor; iki sürüm arasında CLI kırılmış. Bu, bakım/bırakılmışlık açısından somut bir kanıt.

---

## 5. Kod seviyesindeki diğer sınırlar

| Konu | Kanıt / sonuç |
|---|---|
| AST yok | `convertLine` her satırda `String.replace` (`ConvertFile.java:44-47`) |
| String/yorum ayrımı yok | Aynı yol; literal ve yorumlar da değişir (deneyde kanıtlandı) |
| `package` sezgisi | `line.contains("package")` her satırı tetikler (`ConvertFile.java:72`); son `}` körlemesine silinir (`:104`) |
| Uzantı değiştirme | `path.replace(".as", ".hx")` yolun **herhangi bir yerindeki** `.as`'ı değiştirir (`Flaxe.java:89`); `foo.as/Bar.as` → `foo.hx/Bar.hx` |
| Dosya filtresi | `indexOf(".as") != -1` (`FileHelper.java:49`); `.as.bak`, `x.as.txt` gibi dosyaları da alabilir |
| Dil kapsamı | `protected`/`internal`/`final`/`interface`/`implements`/`override`/`super`, E4X, `for each`, `with`, label, `delete`, `typeof`, namespace yok |
| Getter/setter | Yalnız isim değişiyor; property tanımı ve çağrı yerleri yok |
| `Dictionary` | AS3 nesne anahtarı/weak key semantiği düz `Map<K,V>` ile karşılanmaz |
| Haxe sürümü | 2019/Haxe 3 dönemi; Haxe 4 property ve tipli `Map` kullanımıyla uyumsuz |
| Test | JUnit bağımlılığı var, test yok; golden/negative test yok |
| Bakım | 2021'den beri commit yok; release 2019'da kalmış |

Fork durumu: `kennylerma/Flaxe` iki commit ileride; eklediği şeyler `CustomPattern` sınıfı ve proje-özel desenler (`import src.` silme, `FailModesMenu` alanını silme, `parseFloat` → `Std.parseFloat`, `protected function` → ` function`). Bu, aracın genel bir converter değil, **kişisel proje ön-işlemcisi** olarak kullanıldığını gösteriyor.

---

## 6. Flash / 3DS için anlamı

- Yalnız `.as` dosyası gezer; SWF tag'i, ABC, timeline veya asset okumaz.
- Decompile edilmiş Flash kaynağına uygulansa bile yalnız `:Number` gibi tip adlarını değiştirir. `_root`, `_parent`, `onEnterFrame`, `onClipEvent`, `on()`, `attachMovie`, `duplicateMovieClip`, `gotoAndPlay` olduğu gibi kalır; Haxe/OpenFL'ta bunların Flash semantiği yoktur.
- Bu yüzden **Flash oyunları için sıfır katkı**: parser, tipli analiz, `flash.*` kapsamı, timeline ve 3DS hedefi yok. Yalnız AS3 kaynak kodu için sınırlı bir desen yardımcısı.

---

## 7. İşe yarayan fikirler

### 7.1 Tip eşleme tablosu — regression checklist

| AS3 | Bizim C hedefi | Flaxe/Haxe | Not |
|---|---|---|---|
| `int` | `int32_t` | `Int` | |
| `uint` | `uint32_t` | `UInt` | Haxe `UInt` her hedefte native değil (Flaxe'ın kendi notu, `Patterns.java:35`) |
| `Number` | `double` | `Float` | |
| `Boolean` | `bool` | `Bool` | |
| `String` | `As3String*` | `String` | |
| `void` | `void` | `Void` | |
| `Vector.<T>` | `As3Vector*` | `Vector<T>` | |
| `Dictionary` | `As3Dict*` | `Map<K,V>` | AS3 object-key/weak-key semantiği için düz `Map` yetmez |
| `Object` / `*` | `Any` | `Dynamic` / `ASAny` | |

Bu tablo yeni bir şey değil; ama **her satır için bir test** yazmak için hazır bir checklist: `uint` wrap, `int` taşması, `Number` → `double`, `Vector` tip parametresi, `Dictionary` anahtar tipi.

### 7.2 “Sıfır riskli rewrite” politikası

Flaxe README'si diyor ki: “it only does things that cannot introduce errors” ve “leave logic conversions to humans”. **Politika doğru, uygulama yanlış**: satır bazlı `String.replace` tam da bu politikayı ihlal ediyor (string içinde değişiklik, yanlış import, kırık getter).

Bizim converter TODO işareti + fail-closed yaklaşımımız aynı ilkenin doğru hali: otomatikleştirilen her dönüşüm için “semantik fark üretemez” önkoşulu, negatif test ve raporlanan TODO. Bu rapor için çıkarım: **kural tablosuna yeni bir desen eklerken önce “hangi girdide yanlış olabilir?” testi yaz; yoksa ekleme.**

### 7.3 Veri tabanlı kural tablosu

`Patterns.java` gibi kullanıcı tarafından genişletilebilir tablo fikri, API alias/stub eşlemeleri için yararlı olabilir. Ama:

- token/AST seviyesinde olmalı (string değil),
- her kuralın önkoşulu ve post-check'i olmalı,
- oyun-özel hack'ler (`FailModesMenu` silme gibi) çekirdek tabloya girmemeli, ayrı bir “game profile”ta durmalı.

### 7.4 Aşamalı taşıma

`rename` modu (içerik değiştirmeden `.as` → `.hx` kopyala) ve hedef klasör varsa reddetme (`README.md:49`), “önce iskeleti taşı, sonra dönüştür” fikri. Bizdeki transactional publish/manifest ile aynı aile; yeni bir şey katmıyor.

---

## 8. İlgili araçlar

| Araç | Ne | Durum | Bizim için |
|---|---|---|---|
| **as3hx** | AST tabanlı AS3 → Haxe (HaxeFoundation, MIT) | 181★, son push 2020; README “no longer maintained” → ax3 | Flaxe'dan çok daha yetkin bir AS3→Haxe referansı |
| **ax3** | Tipli tree + SWC + filtre hattı, AS3 → Haxe (InnoGames, MIT) | 49★, son push 2022; “not planning to maintain” | `docs/AS3_CONVERTERS.md`'de zaten incelendi; en iyi mimari referansı |
| **Ruffle** | Flash runtime (Rust) | aktif | Flash davranış oracle'ı; kod almak gerekmez |
| **FFDec** | SWF decompiler / asset export | aktif | Flash script ve asset çıkarma |
| **Haxe3DS** | Haxe → (değiştirilmiş) hxcpp → 3DSX/CIA | 24★, 2025-08'de oluşturuldu, son push 2026-03; Haxe 4.3.7 öneriliyor; **lisans dosyası yok** | 3DS için resmî hedef değil; prototip/araştırma; lisans netleşmeden üretimde kullanılamaz |
| **CitroEngine** | HaxeFlixel tabanlı 3DS oyun kütüphanesi (citro2d/citro3d) | 20★, 2025-08, son push 2026-03; **WIP**, lisans yok | Flixel benzeri oyunlar için ilginç yan yol; üretim için değil |

Flaxe bu listede **en zayıf** AS3→Haxe seçeneği; as3hx/ax3 ise gerçek parser'a ve tipli analize sahip. Haxe3DS/CitroEngine ise Haxe'in 3DS'e *resmî* olmayan, genç ve lisanssız bir yan yolunu gösteriyor; ana hattı değiştirmiyor.

---

## 9. Öneriler

| ID | Bulgu / öneri | Öncelik |
|---|---|---|
| **FLX-01** | Flaxe 5 sınıf/~550 satırlık bir string-replace aracı; converter değil. Yalnız desen/checklist olarak kullanılabilir. | INFO |
| **FLX-02** | Repo açıklaması koddan daha geniş Flash kapsamı iddia ediyor; araç yalnız `.as` kaynağı görüyor, SWF/ABC/timeline yok. | P0 |
| **FLX-03** | Release 1.0 (2019) ile HEAD (2021) CLI uyuşmuyor; release jar'ın kendi usage metni de hatalı. Release artifact'ına değil, HEAD kaynağına bakılmalı. | P3 |
| **FLX-04** | String/comment içinde rewrite, `;;`, sınıf gövdesine import, `Map<>`, kırık getter: satır bazlı dönüşüm ana hatta sokulmamalı. | P0 |
| **FLX-05** | Path/filter/package sezgileri ve dil kapsamı yetersiz; bu sezgiler kopyalanmamalı. | P2 |
| **FLX-06** | Tip eşleme tablosunu regression checklist olarak kullan (`int/uint/Number/Boolean/Vector/Dictionary`). | P2 |
| **FLX-07** | “Sıfır riskli rewrite + gerisini TODO” politikasını koru; converter TODO işareti/fail-closed ile aynı çizgi. | P1 |
| **FLX-08** | Veri tabanlı kural tablosu fikrini AST/token seviyesinde değerlendir; oyun-özel hack'leri ayrı profile koy. | P2 |
| **FLX-09** | AS3→Haxe gerekirse as3hx/ax3'e bak, Flaxe'a değil; Ruffle/FFDec'i Flash oracle/asset aracı olarak tut; Haxe3DS/CitroEngine'i lisans/WIP riskiyle yan yol olarak izle. | P3 |
| **FLX-10** | Flash/3DS yol haritası değişmiyor: AS3 için doğrudan C; satır bazlı desen aracı ana hatta girmemeli. | P0 |

Makine tablosu: `flaxe_recommendations.csv`.

---

## 10. Sonuç

- Flaxe bir converter değil; 2019'dan kalma, 2021'de son commit'ini almış bir **desen değiştirici**.
- “Flash” iddiası koddan geniş; Flash oyunları için **sıfır katkı**.
- Bizim için değeri üç başlıkta: **tip eşleme checklist'i**, **“sıfır riskli rewrite” politikası**, **veri tabanlı kural fikri** — ve satır bazlı string değiştirmenin neden yeterli olmadığının somut kanıtı.
- Ana yol değişmiyor: **AS3 için doğrudan C (mevcut converter)**. Haxe/OpenFL'ın 3DS için resmî hedefi yok; topluluk tarafında **Haxe3DS** (hxcpp → 3DSX/CIA, Haxe 4.3.7) ve **CitroEngine** (HaxeFlixel tabanlı, citro2d/3d) var. İkisi de 2025 doğumlu, WIP ve **lisanssız**; ana hat değil, izlenecek yan yol.

---

## 11. Kapsam ve okunmayanlar

- **Okunan:** beş Java dosyasının tamamı, `README.md`, `build.gradle`, commit/release metadata, `kennylerma/Flaxe` fork diff'i; Haxe3DS ve CitroEngine README/API metadata'sı (lisans ve bakım durumu için).
- **Çalıştırılan:** release `1.0` jar, Java 17, sentetik AS3 sınıfı (`Test.as`); çıktı yukarıda birebir.
- **Okunmayan/denenmeyen:** `LICENSE.md` tam metni; Haxe derleyicisiyle çıktı derleme (Haxe kurulu değil); büyük proje veya SWF üzerinde deneme; tüm fork'lar.
- Bu rapor yalnız incelemedir; hiçbir kaynak kod, test veya CI değiştirilmedi.

# Lume + Samorost dönüşüm hatları — Flash çevirici için öneriler

Tarih: **2026-11-25**  
Kapsam: `lume-3ds` ve `samorost1-3ds` dönüşüm hatları; ikisinin ortak `source/engine` snapshot'ı; `docs/`, `scripts/`, doğrulama ve testler.  
Amaç: Bu iki Flash kaynaklı portun dönüşüm yaklaşımından **bizim Flash çeviricimiz** için çıkarılacak tasarım önerileri.  
Not: Bu bir **inceleme/öneri raporudur**; Lume/Samorost veya çevirici kaynak koduna müdahale edilmedi.

**Kapsam ve sınırlar (önemli):** Bu pass'te **tüm kod satırları okunmadı**. Lume'da `source` + `scripts` + `build` + `release` yaklaşık **37.771 satır**; Samorost'ta aynı kapsam yaklaşık **18.795 satır**. Satır satır okunan başlıca dosyalar: Lume `full.py` (131), `pipeline.py` (180), `original_swf.py` (103), `recover.py` (258), `contract.py` (177), `fast_assets.py` (128), `compress.py` (73), `swf_document.py` (118), `asset_pipeline.py` (334); Samorost `prepare.py` (88), `lvl.py` (60), `atf.py` (64), `timeline.py` (47), `bake_animations.py` (43), `port_rules.py` (234), `tests/baked_animation.py` (70), `tests/game_smoke.py` (109). Ayrıca `BUILDING.md`, `BAKED_ANIMATION.md`, `LAYER_REVIEW.md`, `actionscript-mapping.json`, `rules-provenance.json` ve üretim/test logları okundu. **Okunmayanlar:** `source/engine` C/C++ modüllerinin tamamı, oyun-spesifik `source/game`, Java üreticileri (`scripts/java`), kalan dönüşüm betikleri (`assemble.py`, `mpeg_video.py`, `prepared_maps.py`, `stereo_*.py` vb.) ve testlerin çoğu. Bu nedenle aşağıdaki öneriler **boru hattı mimarisi ve örneklenen kod** üzerinedir; satır-seviyesi kesin iddia için tam kod okuması gerekir.

Kanıt özeti:
- İki port da `source/engine` snapshot'ını aynı hash ile kullanıyor: `engine-lock.json` → `b91f531b3e2c9893d80739aae621a461df07d8f41a4a8e5dd3a4cf334ced33bd`.
- Lume: EXE içinden statik CWS/SWF çıkarımı, Java/FFDec render, FFmpeg video, özel `LAN/LVS/LRC1/TSF1` formatları; `logs/EXEDEN_BOYUT.json` → 1.424 dosya, 204,6 MB çıktı.
- Samorost: `Main.swf` + `.lvl`/ATF/window media; `SPK1/STX1/LBK1/PCM1` paketleri; 8 seviye; `tests/baked_animation.py` ile 14.304 hazır frame'in yorumlayıcıyla byte-byte karşılaştırılması.

---

## 1. Kısa hüküm

Lume/Samorost'un güçlü tarafı **kod çevirmek değil, içerik dönüştürmek**: statik SWF/EXE okuma, sınırlı parser'lar, içerik-adresli iş grafiği, atomik yayın, sözleşme doğrulaması, ortak engine snapshot'ı ve hazır/yorumlanan animasyon diferansiyel testi. Bizim Flash çeviricimiz için en değerli dersler bunlar.

Zayıf tarafı ise **tek bir çevirici çekirdeği yerine oyuna özel boru hatları** olması: Lume ve Samorost aynı engine'i paylaşıyor ama dönüşüm betikleri ayrı; sabit asset ID'leri, sabit hash'ler, regex tabanlı AS3 çevirisi ve platforma bağlı decoder'lar var. Aşağıdaki öneriler bu iki tarafı ayırıyor: **iyi desenleri al, oyuna özel kırılganlıkları çevirici çekirdeğine taşıma.**

### 1.1 Çeviricimize katacağı artılar (özet)

| # | Artı | Lume/Samorost'taki örnek | Bize katkısı |
|---|---|---|---|
| 1 | **Kaldığı yerden devam eden dönüşüm** | Lume `state.py` + `pipeline.py:120-135`; Samorost `prepare.py:75-80` cache | Tek asset değişince tüm oyunu baştan çevirmeyiz; geliştirme döngüsü kısalır |
| 2 | **Deterministik çıktı + manifest** | `assets.sha256.json`, `source-manifest.json`, `content-manifest.json` | Aynı girdi → aynı çıktı; CI cache, diff ve hata tekrarı kolaylaşır |
| 3 | **Atomik yayın** | Lume `full.py:12-37` staging + checksum + `os.replace` | Yarım dönüşüm kurulu sürümü bozmaz; geri dönüş kolay |
| 4 | **Sözleşme doğrulaması** | Lume `contract.py:45-177` | “Dönüşüm bitti” değil, “runtime'ın istediği her asset doğru formatta var” garantisi |
| 5 | **Bounded parser / güvenli okuma** | `swf_document.py:59-118`, `lvl.py:5-14` | Bozuk SWF'de OOM/sessiz yanlış çıktı yerine net hata; fuzz/CI mümkün |
| 6 | **Tek çekirdek + oyun profili** | İki port aynı engine snapshot'ını kullanıyor (`b91f...`) | Yeni oyun için çeviriciyi forklamayız; profil + adapter yeter |
| 7 | **Hibrit animasyon** | Samorost `bake_animations.py` + `tests/baked_animation.py:1-65` | Basit frame'lerde hız; karmaşık timeline'da yorumlayıcı fallback |
| 8 | **Texture/asset bütçeleri** | `asset_pipeline.py:13-26,82-99,211-318`; Samorost STX/Morton tile | VRAM/pixel/RGBA bütçesiyle öngörülebilir bellek; atlas/alpha bleed |
| 9 | **Cross-platform decoder katmanı** | Lume Java/FFDec, Samorost PowerShell/WPF; ihtiyaç aynı | Windows/Linux CI'da aynı sonuç; decoder sürümü pinlenir |
| 10 | **Metin/çeviri ayrımı** | Lume `languages/` + `UPDATE_LANGUAGES.cmd` + `contract.py:168-173` | Metin güncellemesi için tüm asset'leri yeniden üretmeyiz; kapsam kontrolü |
| 11 | **Uçtan uca test** | Samorost `game_smoke.py`, `stereo_audit.py`; Lume `release/tests` | Asset'ler doğru olsa da oyun akışı bozulmaz; regresyon erken yakalanır |
| 12 | **Kaynak izlenebilirliği** | `actionscript-mapping.json`, `rules-provenance.json`, `LAYER_REVIEW.md` | Hangi çıktı hangi SWF tag/frame'inden geldi belli olur; audit kolaylaşır |

**İlk üç öncelik:** (1) incremental dönüşüm, (2) sözleşme doğrulaması, (3) atomik yayın. Bunlar çeviriciyi “çalışan bir script”ten “güvenilir bir üretim hattı”na taşır; diğer artılar bunun üzerine eklenir.

---

## 2. Alınması gereken iyi desenler

| Desen | Kanıt | Neden bizim çeviriciye gerekli |
|---|---|---|
| **Statik çıkarım, Flash VM çalıştırma yok** | `lume-3ds/scripts/exe/recover.py:1-2`, `samorost1-3ds/scripts/prepare.py:1` | Güvenlik, determinizm ve yeniden üretilebilirlik; orijinal EXE/SWF çalıştırılmadan dönüşüm |
| **Sınırlı reader ve açık bütçeler** | `source/engine/tools/swf_document.py:11-118` (max uncompressed/tag), `lvl.py:5-14`, `timeline.py:5-47` | Bozuk/patolojik SWF'de OOM/sonsuz döngü yerine net hata |
| **İçerik-adresli iş grafiği + resume** | `lume-3ds/scripts/exe/pipeline.py:14-24,120-135` (`Tasks`/`Lock`) | Aynı girdi aynı çıktı; yarıda kalan üretimi tekrar etmeden sürdürme |
| **Transaction/atomic publish** | `lume-3ds/scripts/exe/full.py:12-37` | Bozuk asset ağacını kurulu sürümün üzerine yazmama |
| **Sözleşme tabanlı doğrulama** | `lume-3ds/scripts/exe/contract.py:45-177` | “Üretim bitti” değil, “runtime'ın istediği her asset doğru formatta var” |
| **Ortak engine snapshot + manifest** | `engine-lock.json`, `source/engine/source-manifest.json` | İki oyun aynı runtime'ı kullanıyor; çevirici de tek runtime hedeflemeli |
| **Hazır animasyon + yorumlayıcı fallback** | `samorost1-3ds/source/engine/BAKED_ANIMATION.md`, `tests/baked_animation.py:1-65` | Hız için bake, doğruluk için yorumlayıcı; fark byte-by-byte test ediliyor |
| **Game smoke + stereo/depth audit** | `samorost1-3ds/tests/game_smoke.py`, `tests/stereo_audit.py`; `lume-3ds/release/tests` | Asset'ler tek tek doğru olsa da oyun akışı bozulabilir; uçtan uca test şart |
| **Dış içerik, repoda asset yok** | README/SETUP; `content-manifest.json` | Telif ve dağıtım sınırı; çevirici yalnız kullanıcının kendi kopyasından üretmeli |
| **Yeniden kullanılabilir engine/tool ayrımı** | `source/engine/tools/*`, `source/engine/modules.json` | Oyun-spesifik kod ile ortak dönüşüm araçlarını ayırma |

---

## 3. Tespitler ve çevirici önerileri

### CR-01 — Dönüşüm mantığı Lume ve Samorost arasında kopyalanmış

**Kanıt:**
- `source/engine` snapshot aynı (`b91f...`), `scripts/state.py`, `windows-wheels.json`, `windows-vclibs.json` birebir aynı.
- Buna rağmen Lume `scripts/exe/`, Samorost `scripts/` altında ayrı boru hatları; `dependencies.py` farklı.
- Lume `pipeline.py`/`full.py` task graph ve publish'i kendi içinde; Samorost `prepare.py` doğrudan `out/` yazıyor.

**Öneri:** Çeviriciyi **tek çekirdek + oyun profili** olarak ayır:
```
converter/
  core/        # reader, IR, task graph, validation, publish, format registry
  profiles/
    lume/      # input adapter + asset rules
    samorost/  # input adapter + asset rules
```
Ortak `state.py`/publish/validation kopyalanmasın; oyun farkı yalnız profil ve adapter'da kalsın. Bu, Lume/Samorost'un engine'i paylaşırken dönüşümü paylaşmamasından çıkan en net ders.

---

### CR-02 — Sabit oyun profilleri, ID'ler ve hash'ler çevirici koduna gömülü

**Kanıt:**
- Lume `pipeline.py:22` dört video ID'sini (`175,740,940,945`) zorunlu tutuyor; `contract.py:140` aynı film ID'lerini, `contract.py:8-43` ise yüzlerce asset adını elle listeliyor.
- Samorost `scripts/prepare.py:12` sabit seviye listesi (`Univerzal...Strojovna`), `:68` tek `Main.swf` SHA'sı; `port_rules.py:21` sabit sahne listesi.
- Bu, aynı oyunun farklı sürümünde veya başka bir Flash oyunda çeviriciyi yeniden kodlamayı gerektirir.

**Öneri:** Sürümlü **game profile** şeması:
```json
{
  "format": 1,
  "game": "samorost1",
  "versions": [{"sha256": "...", "profile": "1.13.2"}],
  "levels": [...],
  "asset_ids": {...},
  "text_keys": {...},
  "rules": "profiles/samorost/rules.json"
}
```
Profil, kaynak hash'iyle eşleşmezse net “desteklenmeyen sürüm” hatası versin; sihirli ID listeleri koddan çıksın. Lume `actionscript-mapping.json` gibi kanıt dosyaları runtime kaynağı değil, **profil kanıtı** olarak ayrı tutulmalı.

---

### CR-03 — Samorost'ta regex tabanlı AS3 çevirisi kırılgan

**Kanıt:** `samorost1-3ds/scripts/port_rules.py:1-11` “deliberately small translator”; `:41-117` `replace`/`re.sub` ile `this.`, `null`, `String`, `switch`, property çağrıları; `:109-111` yalnız `'Starling'`, `'Tween'`, `'var '` substring'i ile “untranslated” kontrolü; `:121-227` sabit sahne ve fallthrough yamaları.
- String literal/comment içindeki `this.` veya `var ` da değişebilir; yeni bir AS3 ifadesi sessizce yanlış C++'a dönüşebilir.

**Öneri:** Kod çevirisinde **regex kullanma**; AST/typed IR kullan:
- Desteklenen düğümleri beyaz listeye al, her düğüm için source span'lı hata üret.
- Oyun-spesifik yamaları kod içine gömme; `rules/<game>/<version>.json` + test fixture olarak tut.
- “Bilinmeyen”i sessizce geçirme; **fail-closed**.
- Bu, as2c'nin `emit.py` yaklaşımına yakın; farkı typed IR ve closure cache olmalı (bkz. TG-01/06/08/10).

---

### CR-04 — Lume SWF kurtarmada bazı hatalar yalnız “warning” olarak kalıyor

**Kanıt:**
- `scripts/exe/recover.py:125-188` her tag'i `try/except` içinde işler, hatayı `self.errors`'a ekleyip devam eder.
- `pipeline.py:20-24` yalnız dört video eksik/çakışıksa hata verir; diğer eksik tag'ler manifest'te warning olarak kalabilir.
- `original_swf.py:55-103` tag allowlist'i dışındaki tag'leri atlar; karakter referansları eksik kalabilir.

**Öneri:** **Kapsam/severity politikası**:
- Referans verilen her karakter/tag/frame dönüştürülmeli; dönüştürülemeyen referans **fail**.
- Yalnız gerçekten kullanılmayan (unreferenced) tag'ler warning olabilir.
- Manifest'e `tag_coverage`, `character_coverage`, `unresolved_references` ekle; CI'da “0 unresolved” kapısı.
- Lume'un `contract.py` doğrulaması iyi bir örnek; fakat “eksik asset” listesi runtime referanslarından otomatik üretilmeli (CR-09).

---

### CR-05 — Platforma bağlı decoder'lar (Java/FFDec, PowerShell/WPF JPEG-XR) yeniden üretilebilirliği zorlaştırıyor

**Kanıt:**
- Lume `full.py:56-71` Java `SourceGame` ile render; `docs/BUILDING.md` Java 17/FFDec/FFmpeg istiyor.
- Samorost `scripts/atf.py:47-63` ATF DXT5 için `powershell.exe` + `decode_jxr.ps1` (Windows WPF JPEG-XR) çağırıyor; `docs/BUILDING.md` setup'ı Windows x64'e bağlıyor.
- Aynı girdi Linux CI'da yeniden üretilemiyor; Java sürümü/decoder sürümü çıktıyı değiştirebilir.

**Öneri:**
- Decoder'ları **pinned container/tool adapter** arkasına al; her tool için sürüm + hash manifest.
- Mümkünse saf Python/C cross-platform decoder kullan; WPF/JPEG-XR için önceden decode edilmiş cache üret ve cache anahtarına input hash + tool hash koy.
- Setup'ta “hangi decoder kullanıldı” raporu; CI'da Linux ve Windows matrix.
- Başarısızlıkta net hata; sessiz fallback yok.

---

### CR-06 — Lume'un elle yazılmış SWF reader'ı sınırsız; ortak `SwfDocument` kullanılmalı

**Kanıt:**
- `source/engine/tools/swf_document.py:59-72` tag sayısı/boyut bütçesi, `:78-98` uncompressed/encoded limitleri var.
- Lume `scripts/exe/recover.py:17-41` `Bits.get` sınır kontrolü yapmıyor; `string()` `b.index(0)` ile patlayabilir; `Recovery.scan` recursive `DefineSprite` için derinlik/tag bütçesi yok (`:125-188`).
- `original_swf.py:8-16` tag döngüsü de global bütçe kullanmıyor.

**Öneri:** Tek bir bounded SWF reader (mevcut `SwfDocument` veya eşdeğeri) kullan; `max_tags`, `max_depth`, `max_uncompressed`, `max_string` limitleri koy. Fuzz testleriyle truncation/derin nesting/bozuk CWS doğrula. Lume'un ayrı reader'ı ile ortak reader arasındaki fark, çevirici çekirdeğinin neden tek olması gerektiğinin somut örneği.

---

### CR-07 — Samorost 1024 px üstü dokuları sessizce yeniden boyutlandırıyor

**Kanıt:** `samorost1-3ds/scripts/prepare.py:22-27`:
```python
width=min(1024,image.width); height=min(1024,image.height)
if image.size!=(width,height):
    image=image.resize((width,height),Image.Resampling.LANCZOS)
```
- En-boy oranı korunmuyor; 2048×512 → 1024×512 (yatayda yarıya) veya 512×2048 → 512×1024 (dikeyde yarıya) gibi bozulmalar olabilir.
- `asset_pipeline.py:18-26` ise 1024 üstünü **hata** olarak reddediyor; iki hat farklı politika uyguluyor.

**Öneri:** Sessiz resize yok:
- Doku 1024'ü aşıyorsa **tile/atlas böl** veya **fail**; profil bazlı açık `resize_policy` (allow/deny, max scale, aspect koruma) olsun.
- Manifest'e `source_size`, `output_size`, `scale`, `policy` yaz.
- VRAM/pixel/RGBA bütçelerini `asset_pipeline.py`'deki gibi zorunlu tut.

---

### CR-08 — Samorost çıktıyı doğrudan `out/` altına yazıyor; atomik değil

**Kanıt:** `scripts/prepare.py:66-85` her seviyeyi doğrudan `out/3ds/samorost1` altına yazıyor; `content-manifest.json` en sonda üretiliyor. Dönüşüm ortasında hata olursa yarım `levels/`, `textures/`, `audio/` ağacı kalır.
- Lume `full.py:12-37` ise staging + checksum + backup + `os.replace` ile transaction uyguluyor.

**Öneri:** Samorost/Lume için ortak **publish** katmanı: staging dizini → tüm çıktı hash'leri → atomik replace → eski ağacı backup. Manifest yalnız başarılı publish sonrası yazılsın; yarım çıktı asla “hazır” görünmesin.

---

### CR-09 — Runtime sözleşmesi elle kopyalanıyor; tek kaynak yok

**Kanıt:** Lume `contract.py:8-43` yüzlerce asset adını elle listeliyor; `:88-177` ayrıca format/offset kontrolleri. Bu liste runtime'ın gerçek referanslarından bağımsız; yeni bir asset eklendiğinde contract güncellenmezse doğrulama yanlış geçer veya gereksiz fail verir.
- Samorost `content-manifest.json` ve `prepare.py` benzer şekilde üretim listesini kodda taşıyor.

**Öneri:** **Tek kaynak**: runtime asset referanslarını (veya IR'yi) okuyup doğrulama listesini otomatik üret. Contract, “runtime ne istiyorsa onu” kontrol etsin; ayrı kopya liste olmasın. Format bilgileri (magic/version/offset) bir **format registry**'de tanımlansın; her format için reader/writer/validator aynı yerden gelsin.

---

### CR-10 — Animasyon stratejisi iyi ama kapsam ölçülmüyor

**Kanıt:** Samorost `bake_animations.py:11-31` yalnız `op 2/128` içeren saf property-update frame'lerini bake ediyor; diğerleri yorumlayıcıda kalıyor. `BAKED_ANIMATION.md` bunu açıkça söylüyor; `tests/baked_animation.py` 14.304 frame'i byte-byte karşılaştırıyor.
- Lume ise Java ile ön-render edilmiş `.lan` klipleri kullanıyor; farklı bir “bake” stratejisi.

**Öneri:** Çevirici için **hibrit animasyon IR**:
- Yapısal/olay frame'leri her zaman yorumlanmalı; yalnız güvenli property-update frame'leri bake edilmeli.
- Her oyun için `baked_frames / interpreted_frames` oranı, bellek ve yükleme süresi raporlanmalı.
- Prepared vs interpreted diferansiyel testi zorunlu; fallback bozulursa test fail.
- Lume'un ön-render yaklaşımı görsel sadakat için güçlü, ama asset boyutu ve yeniden üretim maliyeti yüksek; profil bazlı seçim yapılmalı.

---

### CR-11 — “Fast lossless” repack boyutu büyütebiliyor; fayda ölçülmeli

**Kanıt:** `scripts/exe/fast_assets.py:1-5` yükleme hızı için lossless repack; `:38-62` LAN zlib → LZ4, `:64-103` 8 MB büyüme bütçesi. `logs/player-setup.log`:
```
Fast lossless asset: anim_intro.lan 3570128 -> 4671076
Fast lossless asset: studio_intro.lan 7855563 -> 9574134
```
- Toplam çıktı 204,6 MB; “other” 110,4 MB, animasyon 74,0 MB, video 20,1 MB (`logs/EXEDEN_BOYUT.json`).

**Öneri:** Repack'i **ölçülen yükleme kazancı** ile kapılandır:
- Her dosya için `before/after`, decode süresi, bellek; kazanç yoksa uygulama.
- Büyüme bütçesini global 8 MB yerine asset grubu/VRAM hedefiyle ilişkilendir.
- Büyük `.lan`/`.lvs` için streaming/seek grup boyutu; SD okuma maliyeti testi.
- Sonuç raporu CI'da trend olarak tutulsun.

---

### CR-12 — Metin/çeviri çıkarımı merkezi değil

**Kanıt:** Lume `languages/` + `UPDATE_LANGUAGES.cmd` + `contract.py:168-173` ile anahtar bazlı çeviri ve eksik çeviri kontrolü yapıyor. Samorost metinleri sahne paketlerinin içinde (`SPK1` strings) taşıyor; ayrı bir çeviri IR'si yok.
- Lume'da çeviri güncellemesi video/animasyonları yeniden üretmiyor; bu iyi bir ayrım.

**Öneri:** Çevirici metni **ayrı, anahtarlı bir text IR** olarak çıkarsın:
- `text_keys.json` + dil paketleri; runtime asset'lerinden bağımsız.
- Her anahtarın kaynak yolu/frame'i ve fallback'i olsun; eksik çeviri CI'da fail.
- Lume'daki “dil güncellemesi yalnız UI” yaklaşımını genelleştir; ağır assetleri yeniden üretmeden metin güncelle.

---

## 4. Önerilen çevirici mimarisi

```text
[input adapter]
  SWF / CWS-in-EXE / LVL / ATF / PNG / MP3
        |
        v
[bounded parser + provenance]
  hash, version, tag/command coverage, warnings
        |
        v
[canonical IR]
  scene graph | timeline | sprite/shape | texture | audio | video | text
        |
        +--> [validators]  coverage, budgets, format registry, reference graph
        |
        +--> [profile rules]  game/version-specific mapping (AST/IR, not regex)
        |
        v
[asset baker]
  atlas/texture, animation (bake or interpret), audio/video, depth/stereo
        |
        v
[manifest + hashes + validation report]
        |
        v
[atomic publish]
```

Temel ilkeler:
- **Tek çekirdek, çok profil**: Lume/Samorost gibi oyunları fork etme; `profiles/<game>` ile besle.
- **Fail-closed**: Referanslı bir asset dönüşmüyorsa build durur; warning yalnız kullanılmayan içindir.
- **IR tabanlı kod çevirisi**: Regex değil; AST/typed IR, source span'lı hata.
- **Format registry**: Her container için tek reader/writer/validator; magic/version/offset tek yerde.
- **Ölçüm**: asset boyutu, decode/yükleme süresi, VRAM, baked/interpreted oranı; profilsiz optimizasyon yok.

---

## 5. Öncelik sırası

| Öncelik | Madde | Neden |
|---|---|---|
| **P0** | CR-01 (tek çekirdek/profil), CR-03 (AST/IR), CR-04 (fail-closed kapsam), CR-06 (bounded parser) | Yanlış/eksik dönüşümü derleme aşamasında durdurur |
| **P1** | CR-02 (profil şeması), CR-05 (cross-platform decoder), CR-07 (texture politikası), CR-08 (atomic publish), CR-09 (tek sözleşme) | Yeniden üretilebilirlik ve asset güvenilirliği |
| **P2** | CR-10 (animasyon kapsamı), CR-11 (repack ölçümü), CR-12 (text IR) | Kalite/performans optimizasyonu; ölçümle değer kazanır |

---

## 6. Çevirici için test önerisi

1. **Golden corpus**: Geçerli/bozuk SWF, CWS, LVL, ATF, PNG, MP3; truncated tag, derin DefineSprite, bilinmeyen komut, 1024+ doku.
2. **Determinizm**: Aynı girdi + aynı profil → aynı manifest/hash; iki kez üret ve `diff`.
3. **Kapsam kapısı**: Her referanslı karakter/tag/frame/text anahtarı dönüştü mü? `unresolved=0`.
4. **Format sözleşmesi**: Her çıktı için magic/version/length/offset/CRC; runtime reader ile aynı validator.
5. **Animasyon**: Prepared vs interpreted byte-by-byte; bozuk/stale/truncated LBK fallback.
6. **Oyun smoke**: En az bir tam playthrough; asset yolu, geçiş, kayıt/ayar.
7. **Stereo/depth**: Mevcut `stereo_audit.py` benzeri göz simetrisi, near/far, slider 0 testi.
8. **Performans**: Yükleme süresi, bellek, VRAM, SD okuma; repack öncesi/sonrası.
9. **Platform matrix**: Windows + Linux CI; decoder sürümleri pinli.

---

## 7. as2c / mevcut audit ile ilişki

- **Kod çevirici** (as2c) için dersler: closure cache (TG-01/06/10), typed IR (TG-08), dynamic lookup azaltma, `AS2C_TODO` fail-closed (TG-07). Lume/Samorost'un asset hattı bu sorunları çözmez; kod ve asset dönüşümü ayrı çekirdekler olmalı.
- **Asset çevirici** için dersler: Lume/Samorost'un task graph, validation, atomic publish ve differential testleri; bunlar as2c'nin generated-code audit'inde eksik olan “çıktı sözleşmesi” yaklaşımını tamamlar.
- Ortak ilke: **tek bir kanonik IR**; kod tarafı AST/typed IR, asset tarafı scene/timeline/asset IR. İkisi de “girdi hash'i + profil + doğrulama raporu” ile üretilmeli.

---

## 7.1 Üçüncü taraf Flash portları

Papas Pizzeria, Lego Dino Attack ve Run 1 portları ayrı bir raporda (`THIRD_PARTY_FLASH_PORT_REVIEW.md`) incelendi. Oradan çeviriciye eklenebilecek başlıklar:

- **TP-01:** ABC/bytecode veri tablosu çıkarıcı (Run 1 `advLevels` 50 map).
- **TP-02:** Timeline/rig IR + rig baker (Papas `PRIG`, slot/matrix/expression track).
- **TP-03:** Collision mask baker (Dino hit-zone → 100×100 bitmask).
- **TP-04:** Girdi manifesti/validator (Dino zorunlu SWF/SHA/fps/frame).
- **TP-05:** Data-literal parser (Dino `lMap` map verisi).
- **TP-06:** Atlas packer + metadata; **TP-07:** premultiplied alpha/bleed.
- **TP-08:** Save schema (Dino iki slot, Run1 checksum).
- **TP-09:** Kaynak hash/sayı manifesti; **TP-10:** kontrollü fallback + uyarı.
- **TP-11:** Basit timeline script → veri track; **TP-12:** üretilen ikiliyi readback doğrulama.

Ayrıntı ve kanıtlar: `THIRD_PARTY_FLASH_PORT_REVIEW.md`, makine tablosu: `third_party_port_recommendations.csv`.

---

## 8. Sonuç

Lume ve Samorost, Flash içeriğini **oyun motoruna körü körüne çevirmek yerine** varlıkları kanonik paketlere dönüştüren olgun bir yaklaşım sergiliyor. Bizim Flash çeviricimiz için en büyük kazanç, bu yaklaşımın **tek çekirdek + oyun profili + fail-closed doğrulama + atomik yayın** haline getirilmesi; en büyük risk ise Samorost'taki gibi regex tabanlı kod çevirisi ve Lume'daki gibi oyuna özel sabit ID/hash'lerin çekirdeğe sızması.

Kısa yol haritası: **önce tek çekirdek ve bounded parser + profil şeması; sonra AST/IR kod çevirisi ve kapsam kapısı; ardından cross-platform decoder, atomik publish ve asset bütçeleri; en son animasyon/text/repack optimizasyonları.**

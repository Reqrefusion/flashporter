# Papas Pizzeria / Lego Dino Attack / Run 1 — üçüncü taraf Flash portları incelemesi

Tarih: **2026-11-25**  
Kapsam: `PapasPizzeria-n3DS`, `FlashGame-Lego-Dino-Attack-3dsport`, `Run1-3DS` (kaynak ZIP'i açılarak incelendi).  
Amaç: Bu portların **Flash→3DS dönüşüm tekniklerinden bizim Flash çeviricimize katılabilecek artıları** çıkarmak.  
Not: Bu bir **inceleme/öneri raporudur**; üç porta veya kendi çeviricimize kod değişikliği yapılmadı.

**Kapsam ve sınırlar:** Tüm kod satırları okunmadı. Yaklaşık satır sayıları: Papas **18.510** (16.371 source + 2.139 tools), Dino **4.902** (3.077 tools + 1.825 runtime), Run1 **~1.800**. Bu pass'te satır satır okunan başlıca dosyalar: Papas `tools/swf_core.py` (210), `tools/gen_rig.py` (395), `tools/verify_rig.py` (~60), `source/Papas_ResourceManager.cpp` (160); Dino `tools/swf.py` (314), `prepare_game.py` (68), `collision_masks.py` (141), `pack_atlases.py` (162), `extract_maps.py` (145), `bake_sprites.py` (ilk 120); Run1 `parse_run_full.py` (95), `parse_run_abc.py` (43), `extract_run_maps.py` (82), `source/game.c` (189), `source/render.c` (326), `source/main.c` (ilk 120), `source/save.c` (130). Ayrıca README/ARCHITECTURE/DECISIONS ve manifestler okundu. **Okunmayanlar:** Papas `Papas_Scenes.cpp` (3.025) ve diğer runtime/tool dosyaları; Dino `build_prototype.py` (45 KB) ve diğer export script'leri; Run1 `original_maps.c`, testler ve runtime'ın kalanı. Bu nedenle öneriler **örneklenen kod ve dönüşüm mimarisi** üzerinedir.

---

## 1. Kısa hüküm

Üç port da **Flash VM çalıştırmıyor**; SWF/ABC verisini statik okuyup native C/C++ runtime'a paketliyor. Bizim çeviriciye katabilecekleri en değerli şeyler:

- **Run 1:** ABC bytecode içinden **veri tablosu çıkarma** (50 seviyenin tamamı, `advLevels` array'i), kaynak hash'li manifest ve kompakt `uint16` harita verisi.
- **Papas:** SWF timeline'ından **rig/karakter animasyonu bake etme**: depth kalıcılığı, matrix/cxform, label/segment, `gotoAndStop` ifade track'i, `PRIG` ikili formatı, alpha-bleed'li atlas.
- **Dino Attack:** **girdi manifesti + doğrulama**, map literal parser'ı, **collision mask baker** (100×100 bitmask), atlas shelf packing ve iki slotlu checksum'lı save.

Ortak risk: üçünde de oyuna özel sabit ID/liste/pattern var. Çeviriciye **teknik** alınmalı, **sabitler** alınmamalı.

---

## 2. Papas Pizzeria

### Dönüşüm hattı
`papaspizzeria_v2.swf` (CWS) → `tools/swf_core.py` tag/timeline parser → FFDec ile shape/sprite/script export → `tools/gen_rig.py` ile `customer.rig` + `.t3s` atlasları → C++ runtime (`Papas_Scenes.cpp`, `Papas_Renderer.cpp`).

### Alınacak teknikler

| Teknik | Kanıt | Çeviriciye katkısı |
|---|---|---|
| **Kalıcı depth timeline** | `swf_core.py:127-147` — `PlaceObject2` matrix/cxform, `RemoveObject2`; depth state frame'ler arası korunuyor | SWF timeline IR'sinde “display list durumu” doğru kurulur; her frame bağımsız sanılmaz |
| **Frame'ler arası union bounds** | `swf_core.py:169-187` — nested sprite'ları matrix ile dönüştürüp tüm frame'lerin render bounds'unu birleştiriyor | Atlas hücresi/offset'leri titremesiz; sprite'ın maksimum kapladığı alan doğru |
| **Script'ten stop frame / child frame** | `swf_core.py:189-210` — FFDec `stop()` script'lerini okuyup çocuk animasyonun durduğu frame'i buluyor | Timeline kontrol script'lerini veriye çevirme; basit `stop`/`gotoAndStop` için runtime VM gerekmez |
| **Rig bake** | `gen_rig.py:132-160` slot/depth isimleri; `:262-318` segmentler, `frame×slot` matrixleri, tip/parça tabloları, `PRIG` v4 ikili formatı | Karakter/costume animasyonunu **kompakt rig** olarak dışa aktarma; runtime'da matrix çarpımıyla çizim |
| **İfade track'i** | `gen_rig.py:270-282` — FFDec AS'deki `clip.gotoAndStop(n)` çağrılarını frame×slot alt-frame indeksine çeviriyor | Yüz/ifade gibi küçük durum makinelerini script çalıştırmadan veri track'i olarak bake etme |
| **Premultiplied alpha + bleed** | `gen_rig.py:330-368` — premultiplied LANCZOS, alpha eşiği, 6 geçişli renk bleed | Atlas kenarlarında koyu hale/siyah fringe önlenir; mevcut `asset_pipeline.py` ile aynı aile |
| **Rig readback doğrulaması** | `verify_rig.py` — `PRIG` başlığını, slot/segment/tip tablolarını, matrix stride'ını okuyup AABB basıyor | Üretilen ikili rig'in runtime ile aynı şemada olduğunu bağımsız doğrulama |

### Çeviriciye eklenebilecek modül
- `rig_ir`: sprite/slot/depth/segment/matrix/expression track.
- `rig_baker`: FFDec PNG + timeline → `PRIG` benzeri sürümlü ikili.
- `bounds_provider`: SWF shape bounds yerine FFDec SVG render bounds (stray Bezier control point'lerinden kaçınmak için).
- `script_data`: yalnız `stop`, `gotoAndStop`, label gibi basit timeline kontrollerini veriye çevir; gerçek script mantığını çalıştırma.

### Kopyalanmaması gerekenler
- `gen_rig.py` içinde sabit `clip 409`, `PARTS`, `customer<type>_<part>` klasör adları var; bunlar oyuna özel. Çevirici bunları **profil** olarak almalı.
- FFDec SVG çıktısına bağımlılık; alternatif bir shape/raster yolu yoksa araç sürümü pinlenmeli.

---

## 3. Lego Dino Attack

### Dönüşüm hattı
Kullanıcı SWF'leri → `tools/prepare_game.py` zorunlu dosya/hash/parser kontrolü → FFDec script/sprite export → `extract_maps.py` (map literal), `collision_masks.py` (hit-zone → bitmask), `bake_sprites.py`/`pack_atlases.py` → `build_prototype.py` ile seviye başına C verisi → `dino-port` runtime.

### Alınacak teknikler

| Teknik | Kanıt | Çeviriciye katkısı |
|---|---|---|
| **Girdi manifesti + doğrulama** | `prepare_game.py:14-63` — zorunlu dosya listesi, SHA-256, fps/frame sayısı, parser hata sayısı, `manifest.json` | Çevirici “hangi sürüm/eksik dosya” sorununu baştan yakalar; desteklenmeyen sürümü net reddeder |
| **Map literal parser'ı** | `extract_maps.py:15-93` — tokenizer, `lMap = [...]`, dikdörtgen hücre kontrolü, `{b,f,m}` şeması, entity tekrar/taşma kontrolü | Flash içine gömülü map/config verisini **çalıştırmadan** ayrıştırma; generic “data literal” modülü |
| **Collision mask baker** | `collision_masks.py:16-141` — `bclip/fclip` hit-zone sprite'ları, timeline transform, 100×100 alpha→bitmask, 1250 bayt mask, deduplikasyon, pass-through | Shape hit-test'i yerine **piksel çözünürlüklü bitmask**; fizik için doğrudan kullanılabilir veri |
| **Atlas shelf packing + metadata** | `pack_atlases.py:94-158` — trim, 512×512 sheet, shelf pack, orijinal offset/boyut, animasyon state/timing metadata | Sprite atlasını deterministik paketleme; runtime'a offset/trim bilgisi |
| **İki slotlu save** | `dino-port/source/main.c:314-411` — version, game-data fingerprint, generation, FNV checksum, A/B slot, bozuk slot fallback | Çeviricinin ürettiği save şeması için sağlam desen; veri sürümüne bağlama |
| **Save fingerprint'i asset'lerden üretme** | `build_prototype.py:539-547` — save hash'i map/mask/asset içeriğinden hesaplanıyor | Oyun verisi değişince eski save'in yanlış yüklenmesini engelleme |
| **Seviye başına üretim** | `build_prototype.py` + `build_level_tests.py` — her seviye kendi map/mask/atlas/ses verisiyle ayrı proje | Büyük oyunda paralel/izole dönüşüm; bir seviyenin hatası diğerlerini bozmaz |

### Çeviriciye eklenebilecek modül
- `input_manifest`: zorunlu dosyalar, sürüm hash'leri, parser hata sayısı.
- `data_literal`: gömülü array/object literal parser'ı; şema doğrulaması.
- `collision_baker`: shape/sprite hit-zone → bitmask; tile başına dedupe; pass-through flag.
- `atlas_packer`: trim + shelf + metadata; **premultiplied alpha/bleed** eklenmeli (Papas'taki gibi).
- `save_schema`: version + fingerprint + checksum + iki slot.

### Kopyalanmaması gerekenler
- `SCALE=0.5` ve 512 sheet sabitleri; profil/VRAM hedefi olmalı.
- `pack_atlases.py` RGBA'yı doğrudan LANCZOS ile küçültüyor; premultiplied alpha/bleed yok → haleler. Papas'ın `stage_scaled`'i burada kullanılmalı.
- Asset'ler executable içine gömülüyor; büyük oyunda external `romfs` + manifest daha iyi.
- Sabit 9 seviye / zorunlu dosya listesi; profil şemasına taşınmalı.

---

## 4. Run 1

### Dönüşüm hattı
`Run.swf` → `parse_run_abc.py`/`parse_run_full.py` ABC sabit havuzu ve method/trait parse → `run_disasm.py` + `extract_run_maps.py` bytecode içinde `advLevels` array'ini bulma → `source/original_maps.c` + manifestler → native C runtime (`game.c`, `render.c`).

### Alınacak teknikler

| Teknik | Kanıt | Çeviriciye katkısı |
|---|---|---|
| **ABC sabit havuzu/method parser'ı** | `parse_run_full.py:5-79` — int/uint/double/string, namespace, multiname, method/body/trait | AS3 bytecode içindeki **veri tablolarını** çıkarma; decompiler'a körü körüne güvenmeme |
| **Bytecode pattern ile veri array'i bulma** | `extract_run_maps.py:23-44` — `newarray 50` + 50 `pushstring` + `initproperty advLevels` | Seviye/config array'lerini **tam ve doğrulanabilir** şekilde çıkarma; “tahmini” map üretmeme |
| **Kesin sayı/hash doğrulaması** | `extract_run_maps.py:43-80` — tam 50 map yoksa hata; SHA-256, segment sayısı, renk, uyarı manifesti | Çevirici çıktısında “50/50 map, 0 eksik” gibi kapsam kapısı |
| **AS3 semantiğini veri decode'una çevirme** | `game.c:23-40` — 16-bit satırın nibble sırası (right/floor/left/ceiling), 6×6 lane | Oyunun orijinal veri formatını **byte-accurate** çözme; test edilebilir decoder |
| **Kompakt veri + atlas** | `game.c` 50 map'i `uint16` dizisi; `render.c:9-157` t3x sprite sheet + fallback | Büyük map/asset verisini küçük tutma; atlas yükleme ve fallback |
| **Manifest + fallback** | `original_map_manifest.json`, `original_graphics_manifest.json`, `ORIGINAL_MUSIC_MANIFEST.json`; `render.c` atlas yoksa placeholder | Kaynak izlenebilirliği; eksik asset'te çökmek yerine kontrollü fallback (ama raporlanmalı) |
| **Checksum'lı save** | `save.c:7-55` — magic/version/checksum; ayarlar ayrı dosya | Basit ve taşınabilir save şeması |

### Çeviriciye eklenebilecek modül
- `abc_data`: sabit havuzu + basit disassembler; **generic constant array finder** (sabit 50'ye bağlı değil).
- `semantic_decoder`: oyunun veri formatını (nibble/lane, tile flags) profille çöz; golden test.
- `asset_manifest`: her çıktı için kaynak hash + sayı + uyarı.
- `fallback_policy`: eksik asset'te placeholder + açık uyarı; sessiz fallback yok.

### Kopyalanmaması gerekenler
- `extract_run_maps.py` sabit `50` ve `advLevels` adına bağlı; generic array finder + profil olmalı.
- `parse_run_abc.py:42` `/mnt/data/...` hardcoded yolu; çıktı yolu parametre olmalı.
- Parser'larda bazı yerlerde bounds kontrolü yok (`Reader.u8/u16`, `assert r.i == len(blob)`); üretim çeviricisinde bounded reader kullanılmalı.
- Fizik değerleri (`FORWARD_SPEED`, `GRAVITY`, coyote vb.) orijinalden ölçülmemiş; çevirici bunları “tahmini” olarak işaretlemeli.

---

## 5. Ortak sonuç: çeviriciye katılacak 12 yetenek

| ID | Yetenek | Kaynak | Öncelik |
|---|---|---|---|
| TP-01 | **ABC/bytecode veri tablosu çıkarıcı** (constant array, exact count) | Run1 | P0 |
| TP-02 | **Timeline/rig IR + rig baker** (depth, matrix, label, expression track) | Papas | P0 |
| TP-03 | **Collision mask baker** (hit-zone → bitmask, dedupe, pass-through) | Dino | P1 |
| TP-04 | **Girdi manifesti/validator** (dosya, SHA, fps/frame, parser hatası) | Dino | P0 |
| TP-05 | **Data-literal parser** (map/config array/object) | Dino | P1 |
| TP-06 | **Atlas packer + metadata** (trim, shelf, offset, state/timing) | Dino/Papas | P1 |
| TP-07 | **Premultiplied alpha + bleed** (texture kalitesi) | Papas | P1 |
| TP-08 | **Save schema** (version, fingerprint, checksum, iki slot) | Dino/Run1 | P1 |
| TP-09 | **Kaynak hash + sayı manifesti** (üretim çıktısı provenance) | Run1/Dino | P0 |
| TP-10 | **Kontrollü fallback + uyarı** (eksik asset'te placeholder) | Run1 | P2 |
| TP-11 | **Basit timeline script → veri track** (`stop`/`gotoAndStop`) | Papas | P2 |
| TP-12 | **Üretilen ikiliyi readback doğrulama** (rig/atlas/save) | Papas/Dino | P1 |

### Önerilen çevirici akışı

```text
SWF / ABC / data literal
        ↓
bounded parser + manifest
        ↓
canonical IR:
  timeline | rig | map | collision mask | atlas | text | audio
        ↓
game profile (IDs, scenes, scales, save schema)
        ↓
bakers:
  rig_baker | collision_baker | atlas_packer | data_table
        ↓
manifest + hash + coverage report
        ↓
atomic publish → runtime
```

---

## 6. Test önerileri (bu üç porttan öğrenilen)

1. **Run1 tarzı veri testi:** `advLevels` gibi array'lerde tam sayı (50/50), segment toplamı, hash; eksikse fail.
2. **Papas tarzı rig readback:** üretilen `PRIG`/rig'i bağımsız reader ile aç, slot/frame/matrix/segment sayılarını ve AABB'yi doğrula.
3. **Dino tarzı manifest:** tüm zorunlu dosyalar, SHA, fps/frame, parser hata sayısı; `errors=0` kapısı.
4. **Collision mask golden test:** aynı tile için üretilen bitmask'i FFDec hit-zone render'ıyla karşılaştır; pass-through ve boş maskeleri doğrula.
5. **Atlas alpha testi:** bleed öncesi/sonrası kenar pikselleri; koyu hale yok.
6. **Save corruption testi:** iki slotan biri bozuk/checksum yanlış → diğerinden yükleme; fingerprint uyuşmazlığı → red.
7. **Fallback testi:** atlas/asset eksikken placeholder devreye girsin ve raporda `degraded` görünsün.

---



## 7. Sonuç

Bu üç port, bizim Flash çeviricimiz için **birbirini tamamlayan üç teknik** sunuyor:

- **Run1:** “Veriyi bytecode'dan kesin çıkar” — map/config array'leri, hash ve tam sayı doğrulaması.
- **Papas:** “Timeline'ı rig'e bake et” — karakter animasyonu, matrix/cxframe, expression track, atlas.
- **Dino:** “Shape'ten collision ve asset manifesti üret” — hit-zone bitmask, map literal parser, iki slotlu save.

Bunları alırken üçündeki **oyuna özel sabitleri** (50, clip 409, 9 seviye, sabit dosya listesi) çevirici çekirdeğine gömmemek; **profil + bounded parser + manifest + fail-closed** ilkeleriyle birleştirmek gerekir.

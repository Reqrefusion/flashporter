# Flixel-3DS — Translated oyun kodu bulguları (generated C)

> Tarihli kaynak ve ölçüm kaydı. [Güncel iş listesi](3DS_AS2C_BIRLESIK_AUDIT.md).

Tarih: **2026-11-24**  
Kapsam: `*-3ds/translated/game/gen/*.c` — as2c'nin ürettiği **translated oyun kodu**. Native `game/` kodu ayrı raporda (`NATIVE_GAME_FINDINGS.md`); motor `as3/flash/flixel/platform` ayrı (`PERFORMANCE_FINDINGS.md`).

Amaç: translated oyunların kendi generated kodunu satır satır incelemek; performans bulgularının hangi oyun kodu satırlarından geldiğini göstermek.

---

### TG-01 — Kingdom `PlayState_update`: her frame 18 ayrı `FlxG_collide/overlap` (her biri kendi quadtree'si + closure allocation)

**Durum:** CONFIRMED code structure; impact likely (profiler yok) · **Önem:** Yüksek

**Kod — `kingdomgen-3ds/translated/game/gen/PlayState.c:402-425`:**
```c
FlxG_collide(level, coins);        // 402
FlxG_collide(level, trolls);       // 403
FlxG_collide(level, trollsNoCollide); // 404
FlxG_collide(level, gibs);         // 405
FlxG_collide(trolls, trolls);      // 406
FlxG_overlap(trolls, walls, PlayState_trollWall); // 407
FlxG_overlap(trollsNoCollide, walls, ...);        // 408
FlxG_overlap(arrows, trolls, ...);                // 409
FlxG_overlap(arrows, trollsNoCollide, ...);       // 410
FlxG_overlap(arrows, bunnies, ...);               // 411
FlxG_overlap(coins, characters, ...);             // 412
FlxG_overlap(coins, player, ...);                 // 413
FlxG_overlap(coins, beggars, ...);                // 414
FlxG_overlap(coins, trolls, ...);                 // 415
FlxG_overlap(coins, trollsNoCollide, ...);        // 416
FlxG_overlap(trolls, characters, ...);            // 417
FlxG_overlap(trollsNoCollide, characters, ...);   // 418
FlxG_overlap(trolls, beggars, ...);               // 419
FlxG_overlap(trollsNoCollide, beggars, ...);      // 420
FlxG_overlap(trolls, player, ...);                // 422
FlxG_overlap(trollsNoCollide, player, ...);       // 423
FlxG_overlap(characters, player, ...);            // 425
```
Yaklaşık **22 çağrı**; aktif path'te ~18.

**Motor tarafı:**
- `flixel/FlxG.c:245-258` — her `FlxG_overlap` yeni bir `FlxQuadTree_new` kurar, `FlxQuadTree_load` + `execute` + `destroy`.
- `as3/as3rt.c:1933-1943` — `any_fn(self, fn)` her çağrıda `as3_alloc` ile `As3Closure` ayırır. Yani frame başına ~18 closure allocation.
- `flixel/FlxQuadTree` node/list pool'lu (`FlxU.c:441-468`) ama her çağrı tree kurup yıkıyor.

**Log/PC trace:** `kingdomgen-tr` `game avg 23.4 ms`; PC trace `kingdomgen_play`: 127–129 active, 27–31 visible. Bu kadar çok quadtree + closure, 23 ms'nin önemli kısmı olabilir; kesin atıf için fonksiyon profiler gerekir.

**Test/Öneri:**
- Çağrıları grupla: aynı `level`/`trolls`/`coins` için tek quadtree veya doğrudan grup çiftleri; `FlxG_overlap` yerine bir kez kurulmuş spatial index.
- `any_fn` closure'larını `PlayState` alanlarında cache'le (18 closure/frame yerine bir kez).
- Ölçüm: `FlxG_overlap` toplam süresi, `as3_alloc` sayısı, frame başına closure.

---

### TG-02 — Kingdom `PlayState_draw`: her frame tam ekran darkness fill + ColorMatrix filter + geçici allocation

**Durum:** CONFIRMED code structure; impact likely · **Önem:** Yüksek

**Kod:**
- `kingdomgen-3ds/translated/game/gen/PlayState.c:1049-1056`:
  ```c
  self->darkness->dirty = true;
  FlxSprite_fill(self->darkness, weather->darknessColor); // full 400x240
  FlxGroup_draw(self);
  ColorMatrix_applyFilter(weather->ambientTransform, FlxG_camera->buffer);
  ```
- `kingdomgen-3ds/translated/game/gen/ColorMatrix.c:425-433`:
  ```c
  _t3 = BitmapData_get_rect(bitmapData); // Rectangle allocation
  _t4 = Point_alloc(0, 0);               // Point allocation
  _t5 = ColorMatrix_get_filter(self);    // ColorMatrixFilter allocation
  V_BitmapFilter_applyTo(_t5, ...);
  ```
- `ColorMatrixFilter.c:55-59` → `FilterNative_colorMatrix` (tam ekran CPU/GPU filter).
- `FlxSprite_fill` (`flixel/FlxSprite.c`) → `BitmapData_fillRect`; GPU'da fill komutu, CPU'da 96k piksel.

**Log:** Kingdom `drawing ms/frame` steady: `copy 6.0-7.5`, `shape 3.0-4.8`, `filter 0.0`, `fill 1.7-3.7`; GC 24 MB/frame allocation döngüsü. Filter/fill maliyeti doğrudan bu satırlarla uyumlu; kesin profiler yok.

**Test/Öneri:**
- `ColorMatrixFilter`/`Rectangle`/`Point` nesnelerini cache'le; her frame yeni allocation yapma.
- Darkness'ı yalnız renk değiştiğinde güncelle; her frame `dirty=true` + fill yerine GPU tint kullan.
- Ölçüm: `ColorMatrix_applyFilter` süresi, `BitmapData_get_rect`/`Point_alloc` sayısı, GC live.

---

### TG-03 — Kingdom `saveProgress`/`setProgress`: string birleştirme ve regex allocation'ları (save/load yolu)

**Durum:** CONFIRMED code; load/save-time · **Önem:** Orta (load/save spike)

**Kod:**
- `PlayState.c:850-886` — `saveProgress`: `AS3_CAT` zinciri (~15 kez) ve `List_new`/`List_push`; her gün kaydında allocation.
- `PlayState.c:888-958` — `setProgress`: her alan için `RegExp_new` + `RegExp_stringMatch` (10 regex), `Citizen_new`/`morph` döngüleri.
- `PlayState.c:847` — `daybreak` her gün `saveProgress` çağırır.

**Log:** Kingdom `max 860`/`173 ms` load/GC pencereleri; save `io_ms` native Kingdom'da 206 ms (native hand port, ayrı). Translated save yolu `SharedObject`/`FlxSave` üzerinden; burada regex/string maliyeti load sırasında.

**Test/Öneri:** Regex'leri statik cache'le; string için tek `StringBuilder`/buffer; save'i frame dışına taşı; ölçüm: `setProgress` süresi ve allocation.

---

### TG-04 — Kingdom `buildObjects`: her level objesi için `as3_getDefinitionByName` + `as3_newv` + `setjmp`

**Durum:** CONFIRMED code; load-time · **Önem:** Orta (level açılış 860 ms)

**Kod:**
- `PlayState.c:347-370` — `buildObjects`: her XML node için:
  ```c
  as3_try_enter(&_try2);
  if (setjmp(_try2.jb) == 0) {
      classRef = as3_getDefinitionByName(objType);
      obj = as3_newv(classRef, 2, ...);
  }
  ```
- `PlayState_buildLevel` `PlayState.c:206-342` — XML parse, `FlxTilemap_loadMap`, full-screen `BitmapData_noise` (281), `FlxSprite_makeGraphic` colliders, tüm gruplar.

**Log:** `kingdomgen-tr` frame 120 `max 860 ms`; PC trace `MenuState→PlayState` frame 31. Bu yol state açılışında bir kez; steady değil.

**Test/Öneri:** `objType` → constructor tablosunu bir kez kur; `setjmp`/dynamic lookup'ı load dışında yap; level objelerini batch oluştur; ölçüm: `buildObjects` toplam süresi.

---

### TG-05 — MODE menüsünde 650 parçacık ayrılıyor, kare maliyetinin payı açık

**Durum:** Kaynak ve PC trace doğrulandı · Menü parçacıklarının süreye katkısı ölçülmedi.

`MenuState.c:68-74`, menü kurulurken `FlxEmitter_makeParticles(..., 650, 32, ...)` çağırıyor. `FlxEmitter.c:141` parçacıkları başta `exists=false` yapıyor. Havuz boyutu tek başına her karede kaç parçacığın güncellendiğini veya çizildiğini göstermiyor.

PC menü trace'inde frame 34'te 658 aktif ve 653 görünür nesne, PlayState frame 200 civarında 18–84 aktif nesne var. Azahar günlüğü `autotest=1`: 120. kare penceresinde 19,7 FPS (hedef 50), oyun güncellemesi ortalama 18,0 ms, GPU çizimi 31,9 ms ve son GC 34 ms. 300. kare penceresinde oyun güncellemesi 4,9 ms ve test döngüsü 60,1 FPS. PC ve Azahar kayıtları ayrı koşular. [Ham MODE günlüğü](../../flixel-3ds/audit/evidence/FRAME_PACING_2026-11-24.txt#L69)

**Doğrulama:** Aynı menü, sabit girdi ve aynı saat düzeniyle havuz miktarını değiştir. Kurulum, aktif parçacık sayısı, oyun güncellemesi, GPU çizimi ve GC duraklamasını karşılaştır.

### TG-06 — Blocks Cometh `BlocksGameScreen_update`: 5 `FlxU_overlap` + closure per frame

**Durum:** CONFIRMED code; likely CPU · **Önem:** Orta

**Kod — `blockscometh-3ds/translated/game/gen/BlocksGameScreen.c:772-776`:**
```c
FlxU_overlap(thePlayer, _blocks,  any_fn(self, blockCollidePlayer)); // 772
FlxU_overlap(thePlayer, _objects, any_fn(self, blockCollidePlayer)); // 773
FlxU_overlap(_objects, _objects,  any_fn(self, blockCollided));      // 774
FlxU_overlap(_blocks, _objects,   any_fn(self, blockCollided));      // 775
FlxU_overlap(_bullets, _objects,  any_fn(self, overlapped));         // 776
```
- `any_fn` her çağrıda `As3Closure` ayırır (`as3/as3rt.c:1933-1943`).
- `FlxU_overlap` grup/grup çiftlerini dolaşır; `_objects`/`_blocks` büyüdükçe O(n²).
- Aynı çağrılar `BlocksGameScreen.c:301-305` create/update yolunda da var.

**Log:** `blockscometh-tr` frames 180/240 44.2/43.4 (asset load), frames 300 58.5; steady gameplay 58.5. Bu 5 overlap, asset yüklemesi olmayan pencerelerde de CPU tüketir; kesin pay profiler gerekir.

**Test/Öneri:** Callback'leri cache'le; `_objects`/`_blocks` çiftleri için tek geçişli kontrol; gereksiz overlap'leri kaldır; ölçüm: `FlxU_overlap` süresi/closure sayısı.

**İlgili oyun hatası:** Aynı oyunda `onFloor` hiç `true` olmadığı için zıplama yalnız ilk hava zıplamasıyla sınırlı; kök neden `game/compat.c` hit callback'leri + translated build'de eksik `FlashGame.onFrame` → **NG-06** (`NATIVE_GAME_FINDINGS.md`).

### TG-07 — Starling deneyleri eksik API'lerle generator çıktısı üretiyor

**Durum:** CONFIRMED code / UNSUPPORTED · **Önem:** Yüksek (bu oyunlar translated Flixel olarak çalışmıyor)

**Kod:**
- `dynamic-lighting-3ds/translated/game/gen/Demo.c:83-94` — Starling/Texture/TextureAtlas için `AS2C_TODO`. Yerel `gen_report.txt`, 102 TODO kaydediyor.
- `lava-river-3ds/translated/game/gen/Main.c:54` — aynı `new Starling` TODO; `River.c`/`Interface.c` Starling çağrıları.
- `hungryhero-3ds/translated/game/gen/InGame.c` ve `Welcome.c` — 42/23 Starling/`AS2C_TODO` kullanımı; `PoolItem`/`DisplayObject` karışık.

**Log:** Azahar'da `dynamic-lighting-tr`, `lava-river-tr`, `hungryhero-tr` **runtime.log yok**; yalnız native/Starling logları var. Çalışan translated 3DS portu için bu taramada çalışma kanıtı yok. Kaynak çıktısı eksik Starling API'lerini gösteriyor.

**Etki:** Bu üç oyun "translated Flixel" değil; Starling/Stage3D API'leri TODO. Performans değil, **desteklenmeyen çeviri** sorunu. Kullanıcı bunları translated listesinde görürse yanıltıcı.

**Test/Öneri:**
- `Starling`/`Texture`/`TextureAtlas`/`MovieClip` API'leri için gerçek bir backend veya bu oyunları "Starling portu, translated Flixel dışı" olarak işaretle.
- `AS2C_TODO` içeren translated build'i çalıştırma; build aşamasında "unsupported Starling" hatası ver.
- Diğer translated oyunlarda `AS2C_TODO` taraması yap (bu üçü dışında yok).

---

### TG-08 — Anodyne `PlayState_draw`: her frame `sortables` grubunu `"y_bottom"` dinamik lookup ile sıralıyor

**Durum:** CONFIRMED code; gameplay logu yok (ölçülmedi) · **Önem:** Orta-Yüksek

**Takip kanıtı.** [LSCAN-15](../../flixel-3ds/audit/history/AS2C_TRANSLATED_LINE_AUDIT_2026-11-25.md#lscan-15--tg-08-takip-ölçümü--sıralama-tamponlarının-tahsis-maliyeti) aynı tahsis yolunu kontrollü PC örneğinde ölçtü. Bu ölçüm TG-08 altında izlenir.

**Kod:**
- `anodyne-3ds/translated/game/gen/PlayState.c:1880`:
  ```c
  FlxGroup_sort((FlxGroup *)self->sortables, "y_bottom", FlxGroup_ASCENDING);
  ```
  Her `draw` çağrısında, grup değişmese bile.
- `anodyne-3ds/translated/game/gen/FlxGroup.c:338-344`:
  ```c
  self->_sortIndex = AS3_WB(const char *, Index);
  self->_sortOrder = Order;
  List_sort(self->members, 1, any_fn(self, (void *)FlxGroup_sortHandler));
  ```
  `any_fn` her sıralamada yeni `As3Closure` ayırır (`as3/as3rt.c:1933-1943`); `List_sort` ayrıca iki geçici liste ayırır (`as3/as3rt.c:1507`).
- `anodyne-3ds/translated/game/gen/FlxGroup.c:661-670`: her karşılaştırmada `dyn_index_in(NULL, any_obj(Obj1), any_str("y_bottom"))` ve aynısı `Obj2` için; yani **O(n log n) karşılaştırma × 4 dinamik property lookup**.
- Aynı desen `RoamState.c:587`'de de var (aynı `sortables` + `"y_bottom"`); Anodyne'de `FlxGroup_sort` çağrısı yalnız bu iki state'te.
- `sortables` her karede değişmiyor; dirty flag yok. `y_bottom` zaten `FlxSprite_postUpdate` içinde `y + height` olarak güncelleniyor (`FlxSprite.c:368`), yani ayrı bir türetilmiş alan.

**Log/PC trace:** `anodyne-tr` frames 120-300: `game avg 1.9-2.0 ms`, `commands 12`, `fill/copy 0.0`. PC trace `out/scan/pc/anodyne_play/trace.csv` 1525 frame: **TitleState 786 + IntroScene 739**, hiç `PlayState` yok. Yani bu log oyun içi `draw`/`sort` yolunu **çalıştırmıyor**; etki ölçülmedi.

**Test/Öneri:**
- `y` ile sırala (engine `FlxGroup_sortValue` "y"/"x" destekliyor) veya `y_bottom` için doğrudan C comparator yaz; dinamik lookup'ı kaldır.
- Yalnızca `sortables` değiştiğinde sırala (dirty flag); callback closure'ını state alanında cache'le.
- Ölçüm: `FlxGroup_sort` süresi, karşılaştırma sayısı, `dyn_index_in` çağrıları; oyun içi PlayState penceresi.

---

### TG-09 — Anodyne tam ekran `draw` efektleri: wave 28.800 piksel, glitch copyPixels, static filter, darkness fill

**Durum:** CONFIRMED code; efektler logda kapalı (ölçülmedi) · **Önem:** Yüksek (tetiklendiğinde)

**Kod — `anodyne-3ds/translated/game/gen/PlayState.c`:**
- **Darkness fill (1876):** `FlxSprite_fill(self->darkness, 0xff000000u)` her `draw`; karanlık haritalarda tam ekran 400×240 fill.
- **Glitch (1924-1952):** oyuncu grid dışındayken `GFX_GLITCH_ALWAYS_ON`; `BitmapData_lock` + `PlayState_glitch_iters` kez `BitmapData_copyPixels`; her iterasyonda 6 `dyn_index_in`/`List_get` (1934-1946).
- **Static filter (1954-1956):** `V_BitmapFilter_applyTo(..., BitmapData_get_rect(buffer), Point...)`; full-screen filter + `Rectangle`/`Point` allocation.
- **Wave (2035-2062):** `Registry_GFX_WAVE_EFFECT_ON` iken `BitmapData_get_rect` + full buffer copy; sonra **180×160 = 28.800** iterasyon, her pikselde `BitmapData_setPixel32` + `BitmapData_getPixel32` + `List_get` + `Math_min/max` + `any_add` (2049-2051). `Player.c:369-383` `sig_reverse` ile bu efekti tetikliyor.

**Log:** `anodyne-tr` frames 120-300 `fill 0.0 copy 0.0 filter 0.0`; wave/glitch/static o pencerede kapalı, PC trace PlayState'e girmiyor. Etki ölçülmedi; kod yolu kesin.

**Test/Öneri:**
- Wave'i GPU shader veya önceden hesaplanmış lookup ile yap; 28.800 piksellik CPU döngüsünü kaldır.
- Glitch'te `dyn_index_in`/`List_get` yerine C dizi kullan; `copyPixels` sayısını düşür.
- Static filter'ı ve `Rectangle`/`Point` nesnelerini cache'le.
- Darkness fill'i yalnızca alpha/renk değiştiğinde yap; ölçüm: efekt açık/kapalı A/B frame süresi.

---

### TG-10 — Snailiad `PlayState_update`: frame başına 20 collide/overlap, 12 oyun closure'ı + 16 iç closure, 20 quadtree

**Durum:** CONFIRMED code; gameplay logu yok (ölçülmedi) · **Önem:** Yüksek (kalabalık odalarda)

**Kod — `snailiad-3ds/translated/game/gen/PlayState.c:800-823`:**
- **8 `FlxU_collide`:** 800, 801, 803, 805, 806, 812, 814, 823. Her biri yeni `FlxQuadTree_new` kurar (`FlxU.c:386-399`) ve içinde iki `any_fn(NULL, FlxU_solveXCollision / solveYCollision)` closure'ı ayırır (`FlxU.c:401-412`).
- **12 `FlxU_overlap`:** 808, 809, 810, 811, 815, 816, 817, 818, 819, 820, 821, 822. Her biri oyun callback'i için `any_fn(self, ...)` + yeni quadtree.
- Toplam: **20 quadtree + 12 oyun closure + 16 iç closure = 28 closure/frame**.
- `FlxU_quadTree` global; her çağrı ağacı kurup yıkıyor.

**Log:** `snailiad-tr` frames 60-300: `game avg 1.1-5.3 ms`, `commands 6`, `flash fps 59.8 (of 120)`. Bu pencereler menü/splash (`STATE_GAME` değil); PC trace yok. Yani 20 çağrılık oyun içi yol ölçülmedi; kod yolu kesin.

**Test/Öneri:**
- Çağrıları tek quadtree'de birleştir; callback'leri cache'le.
- `FlxU_collide` içindeki iki çözüm geçişini tek geçişe indir.
- AI trigger çiftlerini uzamsal indeksle; ölçüm: `FlxU_overlap` süresi/closure sayısı, oyun içi PC trace.

---

### TG-11 — ReplayDemo `PlayState_update`: her frame yeni `FlxPoint` (cursor scale)

**Durum:** CONFIRMED code; ölçülen etki yok (küçük) · **Önem:** Düşük

**Kod — `replaydemo-3ds/translated/game/gen/PlayState.c:103-105`:**
```c
self->theCursor->scale = AS3_WB(FlxPoint *, FlxPoint_new(1, 1));
if (Mouse_pressed((Mouse *)FlxG_mouse)) {
    self->theCursor->scale = AS3_WB(FlxPoint *, FlxPoint_new(2, 2));
}
```
`FlxPoint_new` her update'te yeni allocation; eski point GC'ye gidiyor. 60 alloc/s; ölçülen FPS etkisi yok (`replaydemo-tr` 57.9, 4 active) ama gereksiz.

**Test/Öneri:** İki sabit `FlxPoint` kullan veya `scale` alanını doğrudan set et; ölçüm: allocation sayısı.

## 2. Satır satır okunan translated dosyalar

Aşağıdaki tablo **26 oyunun tamamını** kapsar. "Hot path" = oyunun kendi `create`/`update`/`draw` ve ana entity dosyaları; her oyunun `translated/game/gen` altındaki kopyalanmış motor dosyaları (`reflect.c`, `FlxG.c`, `FlxSprite.c` vb.) oyun kodu değil, paylaşılan engine kopyasıdır ve motor audit'inde ele alınır.

| Oyun | Okunan game-specific kod | Bulgu |
|---|---|---|
| anodyne | `PlayState.c` 448-620, 1860-2064; `Player.c` 322-531; `FlxGroup.c` 338-344/661-670; `RoamState.c` 587 | **TG-08, TG-09** |
| blockscometh | `BlocksGameScreen.c` 1-932; `player.c`, `FlxObject.c`, `FlxU.c`, `flash_game.c` (jump/collision) | **TG-06 / NG-06** |
| canabalt | `PlayState.c` 1-418 (create/update, 500 smoke + 100 shard + 6 collideArrays) | PASS |
| collisionsdemo | `PlayState.c` 1-333 (200 crates, 2 update loops, collide) | PF-05 (oyun-kodu nedeni) |
| dynamic-lighting | `Main.c` 54; `Demo.c` 83-94 (Starling/TODO) | **TG-07** |
| ezplatformer | `PlayState.c` 1-268 (create/update) | PASS |
| fearless | `EscapeState.c` 561-941 (update, tüm state dalları) | PASS |
| flxbloom | `PlayState.c` 1-121 (create/draw) | PASS |
| flxblur | `PlayState.c` 1-91 (create/update) | PASS |
| flxcollisions | `PlayState.c` 1-159 (create/update) | PASS |
| flxinvaders | `PlayState.c` 1-172 (create/update, 50 alien/64 shield/2 overlap) | PASS |
| flxteroids | `PlayState.c` 1-134 (create/update, 100 star/32 bullet/3 overlap) | PASS (NG-01 native) |
| helloworld | `PlayState.c` 1-43; `HelloWorld.c` 1-61 | PASS |
| hungryhero | `InGame.c`/`Welcome.c` Starling/TODO | **TG-07** |
| kingdomgen | `PlayState.c` 1-1115; `ColorMatrix.c`/`ColorMatrixFilter.c`/`BitmapFilter.c`/`FlxTilemap.c` ilgili yollar | **TG-01..04** |
| lava-river | `Main.c` 54; `River.c`/`Interface.c` Starling/TODO | **TG-07** |
| levelup | `LevGameState.c` 1001-1142 (update), 645-663 (spawnBoss), 805-841 (winToBoss/changeTime) | PASS |
| mode | `MenuState.c` 1-119; `PlayState.c` 1-391 (create/update/level) | **TG-05** |
| particlesdemo | `PlayState.c` 1-198; `ParticlesDemo.c` 1-60 | PASS |
| pathfinding | `PlayState.c` 1-169 (create/update/draw, A* + collide + path debug) | PASS (PF-05) |
| replaydemo | `PlayState.c` 1-164 (create/update) | **TG-11** |
| robotwantskitty | `PlayState.c` 1-405; `Player.c` 1-455 | PASS |
| savedemo | `PlayState.c` 1-252 (create/update/save/load) | PASS |
| snailiad | `PlayState.c` 728-862 (update/collisions); `Player.c` 908-970 (update) | **TG-10** |
| splitscreen | `PlayState.c` 1-243; `SplitScreen.c` 1-60 | PF-06 düzeltildi (oyun kodu: 3 kamera + collide all) |
| tilemapdemo | `PlayState.c` 1-301 (create/update/draw) | PASS |

**Kapsam:** 26/26 oyunun game-specific ana state ve entity hot path'i satır satır okundu. Her oyunun `gen` klasöründe kopyalanan ortak motor dosyaları (ör. anodyne'de 280 dosya / 110.622 satır) ayrı engine audit'in konusu; oyun-kodu değerlendirmesi bu dosyaları tekrar okumaz. Toplam generated kod ~1.5M satır olduğu için kapsam "oyun-specific + hot path" olarak tanımlı.

## 3. Sonuç

- **TG-01** ve **TG-02** Kingdom'un 23 ms game + 24 MB allocation/GC döngüsünün en olası oyun-kodu kaynakları: 18-22 quadtree/closure ve her frame tam ekran darkness/filter.
- **TG-03/TG-04** load/save anı; 860 ms level açılışı ve save sırasında.
- **TG-08/TG-09** Anodyne: her draw'da dinamik `"y_bottom"` sıralaması + tam ekran wave/glitch/static/darkness efektleri. Log yalnız Title/Intro'yu kapsıyor; oyun içi etki ölçülmedi.
- **TG-10** Snailiad: frame başına 20 quadtree + 28 closure. Log menü/splash; oyun içi etki ölçülmedi.
- **TG-11** ReplayDemo: her frame `FlxPoint` allocation; etki küçük.
- Bunlar converter'ın çeviri hatası değil; **translated oyun kodunun** kendi yapısı. Yine de generator/engine API'si (closure cache, `FlxG_overlap` batch, filter cache, typed sort) ile azaltılabilir.
- **Ölçüm boşluğu:** `anodyne_play` PC trace'i hiç `PlayState`'e girmiyor (1525 frame Title/Intro); `snailiad`, `levelup`, `fearless`, `robotwantskitty` için PC trace yok; `snailiad-tr` ve `levelup-tr` logları menü ağırlıklı. Bu oyunlarda "steady FPS" değerleri oyun içi kanıt sayılmamalı; gerçek cihaz gameplay trace'i gerekir.

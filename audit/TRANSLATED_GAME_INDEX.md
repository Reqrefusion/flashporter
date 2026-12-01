# Translated oyunlar — tek tek değerlendirme indeksi

Tarih: **2026-11-24**  
Kapsam: `C:\Users\furka\Documents\GitHub\*-3ds\translated\game\gen` — as2c'nin ürettiği translated oyun kodu.  
Durum kodları:
- **TAM**: oyunun game-specific ana dosyaları ve `create`/`update`/`draw`/entity hot path'i satır satır okundu; yeni sorun yok.
- **TAM + TG**: aynı kapsam okundu, bulgu `TRANSLATED_GAME_FINDINGS.md`'de.
- **TAM + PF**: oyun-kodu bulgusu yok; runtime/perf bulgusu `PERFORMANCE_FINDINGS.md`'de.
- **N/A**: Starling/`AS2C_TODO`; translated Flixel değil (TG-07).

| # | Oyun | Okunan game-specific kod | Log / PC trace | Durum | Kanıt / not |
|---:|---|---|---|---|---|
| 1 | anodyne | `PlayState.c` 448-620, 1860-2064; `Player.c` 322-531; `FlxGroup.c` 338-344/661-670; `RoamState.c` 587 | 1.9-2.0 ms game, 12 cmd; PC trace 1525 frame **TitleState/IntroScene**, PlayState yok | **TAM + TG-08/09** | Her draw `sortables` "y_bottom" dyn sort; wave/glitch/static/darkness tam ekran; gameplay ölçülmedi |
| 2 | blockscometh | `BlocksGameScreen.c` 1-932; `player.c`, `FlxObject.c`, `FlxU.c`, `flash_game.c` (jump/collision) | 58.5 med / 43.4 min; düşük pencereler asset load | **TAM + TG-06 + NG-06** | 5 `FlxU_overlap`/closure; ayrıca zıplama `onFloor` hiç true olmuyor (NG-06) |
| 3 | canabalt | `PlayState.c` 1-418 (create/update) | 550 cmd, 10.6 ms, 58.9; frame 240 geçiş max 283 | **TAM** | 500 smoke + 100 shard + 6 `collideArrays`; steady stabil |
| 4 | collisionsdemo | `PlayState.c` 1-333 (create/update) | 208 active, 10.6 ms, 56.7 / 51.8 | **TAM + PF-05** | 200 crate (2×100), 2 update loop, 1 collide; bütçe sınırı |
| 5 | dynamic-lighting | `Demo.c` 83-94; `gen_report.txt` | translated log yok | **N/A (TG-07)** | 102 TODO; Starling/Texture/TextureAtlas eksikleri |
| 6 | ezplatformer | `PlayState.c` 1-268 (create/update) | 44 active, 59.8 / 56.4 | **TAM** | 3 collide/overlap; ilk pencere load |
| 7 | fearless | `EscapeState.c` 561-941 (update; menü + oyun dalları) | 660. kare penceresi 28,7/30 FPS, ortalama oyun 4,1 ms, en uzun 130 ms | **TAM + PF** | Tek uzun kare ortalamada kayboluyor. Takılmanın nedeni henüz belirlenmedi. |
| 8 | flxbloom | `PlayState.c` 1-121 (create/draw) | 52 active, 59.8 / 37.5 | **TAM** | 50 particle + `stamp`/screen blend; amaçlanan efekt |
| 9 | flxblur | `PlayState.c` 1-91 (create/update) | 52 active, 59.8 / 41.0 | **TAM** | 50 particle + alpha bg; stabil |
| 10 | flxcollisions | `PlayState.c` 1-159 (create/update) | 199 active, 59.5 / 53.8 | **TAM** | 100 gibs emitter, 4 crate, 3 state |
| 11 | flxinvaders | `PlayState.c` 1-172 (create/update) | 68 active, 59.8 / 57.2 | **TAM** | 50 alien, 64 shield, 2 overlap/closure; küçük ölçek |
| 12 | flxteroids | `PlayState.c` 1-134 (create/update) | 6 active/106 visible, 57.9 / 37.5 | **TAM** | 100 star, 32 bullet, 3 collide/overlap; native spike NG-01 |
| 13 | helloworld | `PlayState.c` 1-43; `HelloWorld.c` 1-61 | 1 active, 59.8 / 55.4 | **TAM** | Tek sahne; yeni sorun yok |
| 14 | hungryhero | `InGame.c`/`Welcome.c` Starling/TODO | translated log yok | **N/A (TG-07)** | 107 `AS2C_TODO` |
| 15 | kingdomgen | `PlayState.c` 1-1115; `ColorMatrix.c`/`ColorMatrixFilter.c`/`BitmapFilter.c`/`FlxTilemap.c` ilgili yollar | 129 active, 23.4 ms, 27.3 / 19.7 | **TAM + TG-01..04** | 18-22 quadtree/closure, full-screen filter, save/load, buildObjects |
| 16 | lava-river | `Main.c` 54; `River.c`/`Interface.c` Starling/TODO | translated log yok | **N/A (TG-07)** | 55 `AS2C_TODO` |
| 17 | levelup | `LevGameState.c` 1001-1142 (update), 645-663, 805-841 | 19 cmd, 4.0 ms, 59.8 / 59.8 | **TAM** | 7 `overlapArray` + gem başına tilemap collide; ölçülen düşüş yok |
| 18 | mode | `MenuState.c` 1-119; `PlayState.c` 1-391 (create/update/level) | PC menü trace'i 658 aktif nesne. Azahar autotest 120. kare penceresi 19,7 FPS, 300. kare penceresi 60,1 FPS. | **TAM + TG-05** | Menü 650 parçacık ayırıyor. Parçacık, GPU ve GC payları ayrı ölçülmedi. |
| 19 | particlesdemo | `PlayState.c` 1-198; `ParticlesDemo.c` 1-60 | 206 active, 59.8 / 54.5 | **TAM** | 200 particle + 1 collide; stabil |
| 20 | pathfinding | `PlayState.c` 1-169 (create/update/draw) | 8 active, 49.5 / 48.5 (50 hedef) | **TAM + PF-05** | A* butonla bir kez; frame'de collide + path debug |
| 21 | replaydemo | `PlayState.c` 1-164 (create/update) | 4 active, 57.9 / 55.6 | **TAM + TG-11** | Her frame `FlxPoint_new` (cursor scale); etki küçük |
| 22 | robotwantskitty | `PlayState.c` 1-405; `Player.c` 1-455 | 326 cmd, 2.0-2.2 ms, 59.8 / 56.7 | **TAM** | 8 collision pass/frame; 0.1 s acid tile loop; ölçülen spike yok |
| 23 | savedemo | `PlayState.c` 1-252 (create/update/save/load) | 26 aktif nesne, 59,8 medyan / 47,6 min | **TAM + PF-19** | `tests/play.txt` kaydetme düğmesine dokunma girdisi gönderir. Yazımın kareye maliyeti ayrı ölçülmedi. |
| 24 | snailiad | `PlayState.c` 728-862 (update/collisions); `Player.c` 908-970 | 6 cmd, 1.1-5.3 ms, 59.8; menü/splash, PC trace yok | **TAM + TG-10** | 20 quadtree + 28 closure/frame; oyun içi ölçülmedi |
| 25 | splitscreen | `PlayState.c` 1-243; `SplitScreen.c` 1-60 | 4 active, 37.5 / 34.6 | **TAM** (PF-06 düzeltildi) | 3 camera + `collide(NULL,NULL)`; VRAM surface fallback |
| 26 | tilemapdemo | `PlayState.c` 1-301 (create/update/draw) | 6 active, 59.8 / 54.7 | **TAM** | 1 collide + drawDebug; yeni sorun yok |

## Kapsam notu

- **26/26 oyun** değerlendirildi: her oyunun game-specific ana state'i ve entity hot path'i okundu; tablo satırları okunan dosya/satır aralığını gösterir.
- **Bulgu dağılımı:** 6 oyunda yeni translated-game bulgusu (Kingdom, Mode, Blocks Cometh, Anodyne, Snailiad, ReplayDemo); 3 oyun Starling/TODO (TG-07); kalan 17 oyunda yeni oyun-kodu sorunu yok. Bunların bir bölümünde oyun dışı zamanlama veya kayıt bulguları mevcut (PF-05, PF-06, PF-19 ve tarama sınırı).
- **Ölçüm boşluğu:** `anodyne_play` PC trace'i 1525 frame boyunca yalnız TitleState/IntroScene; `snailiad`, `levelup`, `fearless`, `robotwantskitty` için PC trace yok; `snailiad-tr`/`levelup-tr` logları menü ağırlıklı. Bu oyunlarda "steady FPS" oyun içi kanıt değildir; gerçek cihaz gameplay trace'i gerekir (raporda "ölçülmedi" olarak işaretli).
- **Kapsam dışı:** Her `gen` klasöründe kopyalanan ortak motor dosyaları (`reflect.c`, `FlxG.c`, `FlxSprite.c` vb.) oyun kodu değil; motor audit'i `PERFORMANCE_FINDINGS.md`/`MODULE_FINDINGS.md` kapsamında. Toplam ~1.5M satırın tamamı değil, oyun-specific + hot path okundu.
- `translated_game_eval.csv`: 26 oyunun log median/min, `AS2C_TODO` sayısı ve durum tablosu.

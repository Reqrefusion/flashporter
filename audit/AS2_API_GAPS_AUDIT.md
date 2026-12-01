# AS2 (ActionScript 2) API eksikleri — audit raporu

**Tarih:** 2026-12-02. **Kapsam:** FlashPorter AS3 hedefli; AS2/AVM1 destegi yok. Bu rapor, AS2 API'sinin FlashPorter'da ne kadar eksik oldugunu ve ne yapilmasi gerektigini belgeler. AS2 destegi AS2->AS3 cevirici ile saglanabilir (Yol A).

## 1. AS2 vs AS3 temel farklar

| Ozellik | AS2 (AVM1) | AS3 (AVM2) | FlashPorter durumu |
|---|---|---|---|
| Sanal makine | AVM1 (interpreter) | AVM2 (JIT) | Sadece AVM2 destekleniyor |
| Tip sistemi | Prototype-based, loose typing | Class-based, strict typing | Sadece class-based |
| XML | XML (DOM-like, E4X yok) | E4X (XML, XMLList) | E4X destekleniyor |
| Event model | onPress, onRelease, onEnterFrame (MovieClip'a bagli) | addEventListener (EventDispatcher) | EventDispatcher destekleniyor |
| Display list | MovieClip-centric | DisplayObjectContainer | DisplayObject destekleniyor |
| String | Unicode (UTF-16) | UTF-8 (UTF-16 pozisyonlar) | UTF-8 + UTF-16 pozisyonlar |
| Array | Prototype-based | Class-based | Class-based destekleniyor |
| Function | Function (closure) | Function (closure) | Closure destekleniyor |
| SharedObject | LocalConnection, SharedObject | SharedObject | Yerel destekleniyor |

## 2. AS2 Flash API siniflari

### AS2'ye ozgu siniflar (AS3'te yok veya farkli)

| AS2 sinifi | Aciklama | FlashPorter durumu |
|---|---|---|
| MovieClip (AS2) | `_root`, `_parent`, `_x`, `_y`, `_rotation`, `_xscale`, `_yscale`, `_alpha`, `_visible`, `_width`, `_height`, `_currentframe`, `_totalframes`, `_framesloaded`, `_droptarget`, `_focusrect`, `_highquality`, `_name`, `_quality`, `_soundbuftime`, `_target`, `_url`, `_xmouse`, `_ymouse` | AS3 DisplayObject/MovieClip'te benzer ozellikler var ama AS2'nin prototype-based erisimi farkli |
| Button (AS2) | `onPress`, `onRelease`, `onReleaseOutside`, `onRollOver`, `onRollOut`, `onDragOver`, `onDragOut`, `onKillFocus`, `onSetFocus`, `enabled`, `useHandCursor`, `hitArea` | Yok (AS3'te SimpleButton var ama AS2 Button farkli) |
| Key | `addListener`, `removeListener`, `getCode`, `getAscii`, `isDown`, `isToggled` | AS3 Keyboard var ama AS2 Key sinifi farkli API |
| Mouse | `addListener`, `removeListener`, `hide`, `show` | AS3 Mouse var ama farkli |
| Stage | `align`, `height`, `scaleMode`, `showMenu`, `width` | Stage (AS3) |
| Selection | `getBeginIndex`, `getEndIndex`, `getCaretIndex`, `getFocus`, `setFocus`, `setSelection`, `addListener`, `removeListener` | Yok (AS3'te yok, TextField'de secim var) |
| Color (AS2) | `getRGB`, `getTransform`, `setRGB`, `setTransform` | AS3 ColorTransform var ama AS2 Color sinifi farkli |
| Sound (AS2) | `attachSound`, `loadSound`, `start`, `stop`, `setVolume`, `setPan`, `getVolume`, `getPan`, `duration`, `position`, `id3` | AS3 Sound/SoundChannel var ama AS2 Sound sinifi farkli |
| Video (AS2) | `attachVideo`, `clear`, `close`, `deblocking`, `smoothing`, `height`, `width` | Yok |
| XML (AS2) | `load`, `send`, `sendAndLoad`, `parseXML`, `createElement`, `createTextNode`, `appendChild`, `insertBefore`, `removeNode`, `cloneNode`, `firstChild`, `lastChild`, `childNodes`, `parentNode`, `previousSibling`, `nextSibling`, `attributes`, `nodeName`, `nodeValue`, `nodeType`, `xmlDecl`, `docTypeDecl`, `status`, `ignoreWhite` | AS3 E4X farkli model; AS2 XML DOM-like |
| LoadVars | `load`, `send`, `sendAndLoad`, `onData`, `onLoad`, `toString`, `addRequestHeader` | Yok (AS3'te URLLoader + URLVariables var) |
| LocalConnection | `connect`, `send`, `close`, `domain`, `onStatus`, `allowDomain`, `allowInsecureDomain` | Yok |
| SharedObject (AS2) | `getLocal`, `getRemote`, `flush`, `clear`, `getSize`, `data`, `onStatus`, `onSync` | AS3 SharedObject var (sadece yerel) |
| NetConnection (AS2) | `connect`, `call`, `close`, `onStatus`, `onResult`, `uri` | Yok |
| NetStream (AS2) | `play`, `pause`, `seek`, `close`, `setBufferTime`, `attachAudio`, `attachVideo`, `onStatus`, `onMetaData`, `bufferTime`, `bufferLength`, `bytesLoaded`, `bytesTotal`, `time`, `currentFps` | Yok |
| Camera (AS2) | `get`, `names`, `width`, `height`, `fps`, `bandwidth`, `quality`, `motionLevel`, `motionTimeout`, `activityLevel` | Yok (3DS'te anlamsiz) |
| Microphone (AS2) | `get`, `names`, `gain`, `rate`, `silenceLevel`, `silenceTimeout`, `setLoopback`, `setUseEchoSuppression`, `activityLevel` | Yok (3DS'te anlamsiz) |
| PrintJob (AS2) | `start`, `addPage`, `send`, `orientation`, `pageWidth`, `pageHeight`, `paperWidth`, `paperHeight` | Yok (3DS'te anlamsiz) |
| System (AS2) | `capabilities`, `security`, `settings`, `showSettings`, `useCodepage` | AS3 System/Capabilities var (kismen) |

## 3. Cozum yollari

AS2 -> AS3 otomatik cevirici yok (Adobe, ax3, as3-js hicbiri desteklemiyor). Uc yol:

**Yol A: AS2 -> AS3 cevirici yaz, sonra as2c ile portla**
- AS2 syntax'ini AS3 syntax'ina cevir (onEnterFrame -> addEventListener, _root -> this, prototype-based -> class-based)
- AS2 API'lerini AS3 karsiliklarina esle (Button -> SimpleButton, Sound -> Sound/SoundChannel, XML -> E4X)
- Sonra mevcut as2c ile portla
- Avantaj: mevcut altyapi kullanilir
- Dezavantaj: semantic farklar (prototype-based vs class-based, event model, XML model) ceviriyi zorlastirir

**Yol B: as2c'ye AS2/AVM1 destegi ekle** (onerilen)
- Yeni translator (AVM1 bytecode -> C) veya AS2 parser
- AVM1 runtime (as2/ runtime, as3/ yerine)
- AS2 API kutuphanesi (tools/as2c/lib_as2/)
- AS2 Flash API (MovieClip, Button, TextField, Sound, Video, XML, LoadVars, NetConnection, NetStream, LocalConnection, SharedObject, Key, Mouse, Stage, Selection, Color, Camera, Microphone, PrintJob, System)
- AS2 test suite

Bu, tamamen yeni bir altyapi (translator + runtime + API) gerektirir. Buyuk bir is ama en dogru yol.

**Yol C: AS2 oyunlarini decompiler ile AS3'e cevir, sonra portla** (MUMKUN DEGIL)
- FFDec (JPEXS) AS2'yi AS2 kaynak koduna decompile eder, AS3'e CEVIREMEZ.
- AVM1 bytecode'u AVM2 bytecode'u'na ceviremez.
- Bu yol gercekte mumkun degil.

**Onerilen: Yol B (as2c'ye AS2/AVM1 destegi)**
Yol C (FFDec) mumkun degil. Yol A (AS2->AS3 cevirici) semantic farklar nedeniyle cok zor. En mantikli yol, as2c'ye dogrudan AS2/AVM1 destegi eklemek.

**Oncelik:** P3/P4 (AS3 odakli proje, AS2 nadir).

## 4. Ozet

| Kategori | AS3 (FlashPorter) | AS2 (eksik) |
|---|---|---|
| Dil destegi | Tam (AVM2) | Yok (AVM1) |
| Display list | DisplayObject/Sprite/MovieClip | MovieClip-centric (farkli) |
| Event model | EventDispatcher | onPress/onRelease/onEnterFrame |
| XML | E4X | DOM-like XML |
| Network | HTTP (URLLoader) | LoadVars, NetConnection, NetStream |
| Video | Yok | Yok |
| SharedObject | Yerel | Uzak + callback'ler |
| Sound | Sound/SoundChannel | Farkli API |
| Text | TextField (kismen) | Farkli API |
| Input | Keyboard/Mouse | Key/Mouse (farkli API) |
| Stage | Stage | Stage |

**Sonuc:** FlashPorter AS2 desteklemiyor. AS2 destegi, as2c'ye AS2/AVM1 destegi ekleyerek (Yol B) saglanabilir. Bu, tamamen yeni bir altyapi (translator + runtime + API) gerektirir. Buyuk bir is ama en dogru yol. Mevcut 23 oyun AS3 tabanli. AS2 oyunlari varsa once AS3'e cevrilmeli veya AS2 destegi eklenmeli.
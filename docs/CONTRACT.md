# Module contract (src/main.js wires these together)

Game: **Odər — Abşeron əjdahası**. Medieval-fantasy Absheron peninsula (Caspian coast), player rides a full-grown fire dragon.
PC only, Chrome/Edge, keyboard + mouse. All player-facing text in Azerbaijani. Everything must work offline from file:// (single-file build
inlines every asset), so: no CDN, no network fetch at runtime except through `src/core/assets.js` (`await loadAsset('audio/x.ogg') -> ArrayBuffer`).
Put runtime files in `public/<dir>/` and always read them with loadAsset (never fetch / <audio src> / css url()).

## Audio — `src/audio/index.js`
```js
export function createAudio() -> {
  async load(onProgress /*0..1*/),
  unlock(),                        // called inside a user gesture; resumes AudioContext
  setVolumes({ master, music, sfx }) // each 0..1
  setPaused(bool),                 // duck/low-pass music and mute sfx on pause
  setMusic('menu'|'explore'|'battle'|'none'), // cross-fades; explore <-> battle in sync
  play(name, { position: {x,y,z}?, volume=1, rate=1 }), // one-shot; positional if position
  ui(name),                        // 'hover' | 'click' | 'open' | 'back' | 'start'
  update(dt, s)                    // every frame
}
// s = { camera: {position:{x,y,z}, forward:{x,y,z}, up:{x,y,z}},
//   speed (m/s 0..95), altitude (m above ground), wind 0..1, breathing bool (fire breath on), boost bool,
//   dragon:{x,y,z}, grounded bool,
//   fires: [{x,y,z,power 0..1}]  (up to 6 strongest burning places near camera),
//   nearSea 0..1, nearTown 0..1, nearNature 0..1, night 0..1 }
```
One-shots used by the game: `flap` (each down-stroke, volume by effort), `roar`, `roar_short`, `fireball_launch`, `fireball_hit`,
`ignite` (something catches fire), `collapse_wood`, `collapse_stone`, `land` (heavy thump), `step` (dragon footstep), `takeoff`,
`scream` (crowd panic, 3+ variations), `camel`, `sheep`, `bell`, `arrow`, `gull`, `hurt`.
Continuous layers driven by update(): wind by speed, breath loop with separate start/loop/tail, burning (positional roar + crackle),
sea, town murmur/market, nature (cicada/birds by day, crickets by night).

## UI — `src/ui/index.js`, `src/ui/ui.css` (imported from JS)
```js
export function createUI(root /*HTMLElement*/, handlers) -> {
  showLoading(), setLoading(progress 0..1, text), 
  showMenu(), showGame(), showPause(), showMap(mapInfo), hideMap(),
  updateHUD(h),          // every frame, must be cheap: touch the DOM only when a shown value changed
  toast(text),           // short centre-top message
  place(name, sub),      // large place-name reveal when entering a settlement
  setSettings(settings), // initial values
  get state()            // 'loading'|'menu'|'game'|'pause'|'map'
}
// handlers = { onStart(mode /*'abseron'|'test'*/), onResume(), onQuit() /*to menu*/, onSettings(settings), onUiSound(name), onFastTravel(id), onMapClose(), onResetFires() }
// settings = { quality:'low'|'medium'|'high'|'ultra', master, music, sfx (0..1), sensitivity 0.2..3, invertY bool, fov 55..100, shake bool, showFps bool, time:'morning'|'noon'|'evening'|'night' }
// h = { speed km/h, altitude m, stamina 0..1, fire 0..1 (breath energy), health 0..1, heading rad (0 = north, clockwise), mode 'fly'|'ground'|'glide'|'hover',
//   burned (count), fps, hint (string|null), aim {x,y}|null (screen fraction of fire aim point), charge 0..1, markers:[{name, bearing rad, dist m}] }
// mapInfo = { image: HTMLCanvasElement (top view, north up), bounds:{minX,maxX,minZ,maxZ} (north = -z, east = +x), places:[{id,name,kind:'capital'|'castle'|'town'|'village'|'landmark',x,z}], player:{x,z,heading} }
```
Controls to document in the UI: mouse = look/steer (no button needed), W speed up, S slow/hover, A/D bank, Space climb, C dive, Shift boost,
left mouse = fire breath (hold), right mouse = fireball (hold to charge, release), E land / take off, R roar, V camera, M map, H hide HUD, T time of day, Esc menu.

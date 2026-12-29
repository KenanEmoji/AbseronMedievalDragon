# Odər: Abşeron əjdahası

Orta əsr Abşeronunda keçən, brauzerdə işləyən 3D əjdaha oyunu. Yalnız PC üçündür (Chrome və ya Edge, klaviatura və siçan).

![Əsas menyu](docs/screens/menu.jpg)

## Necə açım?

**Ən asan yol:** [`release/Oder-Abseron.html`](release/Oder-Abseron.html) faylını yüklə və iki dəfə klikləyərək Chrome və ya Edge-də aç. İnternet və quraşdırma lazım deyil.

**Kodla:** Node.js 22+ quraşdır, sonra `npm install` və `npm run dev`.

## İki rejim

- **Abşeron:** 6 × 6 km açıq dünya. Paytaxt Səbail, 5 qala şəhəri, 6 qəsəbə, 10 kənd, onları birləşdirən yollar, karvanlar, bazarlar, tarlalar, neft quyuları, Yanardağ və Atəşgah.
- **Sınaq meydanı:** bütün tikililərin, ağacların və əşyaların səliqə ilə düzüldüyü düz ərazi. Yanğını burada sına.

## İdarə

| Düymə | Nə edir |
|---|---|
| Siçan | baxış və istiqamət (düymə basmaq lazım deyil) |
| W / S | sürətlən / yavaşla, havada dayan |
| A / D | dön |
| Space / C | havalan, yüksəl / en |
| Space × 2 | güclü qanad zərbəsi (yerdə və havada) |
| Shift | sürətli uçuş (dözüm sərf edir) |
| Sol klik | alov püskür |
| Sağ klik | saxla və burax: alov topu |
| E | yerə en / havaya qalx |
| R | nərə |
| V | kamera (uzaq, yaxın, sürücü gözü) |
| M | xəritə və sürətli uçuş |
| T | səhər, günorta, axşam, gecə |
| H | göstəriciləri gizlət |
| Esc | fasilə və ayarlar |

![Nardaran yanır](docs/screens/nardaran.jpg)
[Səbail](docs/screens/sebail.jpg) · [Gecə](docs/screens/gece.jpg)

## Necə qurulub

| Yer | Məzmun |
|---|---|
| `src/dragon` | əjdahanın animasiyası, uçuş modeli, kamera |
| `src/fire` | alov, yanğının yayılması, tüstü, partlayış |
| `src/world` | relyef, tikili dəsti, insanlar, karvanlar, buludlar |
| `src/core` | işıq, səma, kölgə, son görüntü emalı, siçan və klaviatura |
| `src/ui`, `src/audio` | menyu və göstəricilər, musiqi və səslər |
| `tools/dragon/build_dragon.py` | əjdaha modelini yaradır (GLB, Unity və Blender-də də açılır) |
| `tools/fire/sim.c` | alov kadrları üçün 3D yanma simulyasiyası |
| `tools/textures/bake.py` | bütün teksturalar |
| `tools/bake-world.mjs` | Abşeron xəritəsi: `npm run bake` |
| `tools/audio` | musiqi və səslərin sintezi |

`npm test` xəritəni və modelləri yoxlayır, `npm run build` tək fayllı versiyanı yeniləyir.

## Mənbələr

Model, tekstura, musiqi və səslər bu layihə üçün kodla yaradılıb. Sahil xətti: Natural Earth (ictimai mülkiyyət). Yüksəklik: Mapzen Terrain Tiles, SRTM və GMTED2010 (USGS), ETOPO1 (NOAA). Bu cədvəl [MedivialDragon](https://github.com/BirNeferIs/MedivialDragon) layihəsindən götürülüb. Şrift: Fira Sans (OFL). Mühərrik: three.js (MIT). Relyef və yerlərin mövqeyi oyun üçün dəyişdirilib.

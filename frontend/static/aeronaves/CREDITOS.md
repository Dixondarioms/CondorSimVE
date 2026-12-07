# Imágenes de las unidades en el mapa

Las imágenes `<id>_000.png … <id>_345.png` (24 rumbos cada una, 160 px, fondo transparente) son **renderizados
propios** de modelos 3D con licencia libre, vistos con una cámara inclinada 42° (ver `tools/sprites3d/`). Los modelos
originales **no se incluyen** en el repositorio.

Notas:

- **F-16 y Su-30 (diciembre de 2026):** sus imágenes se rehicieron con modelos CC BY 4.0 (tabla de abajo); antes
  usaban modelos con licencia «Sketchfab Standard». Se pintaron de gris para quitar las libreas ajenas.
- **Escala:** el F-16 se renderizó a 15,06 m y el Su-30 a 21,94 m de largo (marcos de 11,07 m y 15,44 m de
  semilado), de modo que a la misma escala en pantalla conservan su tamaño relativo real (ver `SPRITES` en
  `js/modelo3d.js`).
- Las aeronaves sin modelo (p. ej. un caza enemigo no identificado) se dibujan con un caza genérico procedural
  (`js/modelo3d.js`), sin imágenes.

## Modelos 3D con licencia libre (octubre de 2026)

Estas imágenes (`<id>_000.png … <id>_345.png`, 24 rumbos, 160 px) son **renderizados propios** de modelos 3D con
licencia **CC0** (dominio público) o **CC BY 4.0** (uso libre con atribución: autor, obra y licencia, que figuran
abajo). Los modelos sin pintura (STL y OBJ) se pintaron de un solo tono; al Short Tucano y al Boeing 737 se les quitó
la librea original. Cómo se renderizó cada uno: `tools/sprites3d/modelos.json`.

| Imágenes | Se usan para | Modelo 3D | Autor | Licencia | Origen |
|---|---|---|---|---|---|
| `a29_*.png` | EMB-314 Super Tucano (A-29) | Airplane emb 314 Super Tucano | igor_ihs | CC BY 4.0 | https://www.thingiverse.com/thing:2290210 (copia: https://archive.org/details/thingiverse-2290210) |
| `at27_*.png` | EMB-312 Tucano (AT-27) | Short Tucano | mgg8 | CC0 | https://sketchfab.com/3d-models/27e4951f09eb44a7a126184fd2681f91 (descarga: airmuseums.co.uk) |
| `k8_*.png` | Hongdu K-8W | PAC K8 trainer | Waseem Shaukat | CC BY 4.0 | https://www.thingiverse.com/thing:5229573 (copia: https://archive.org/details/thingiverse-5229573) |
| `f22_*.png` | F-22A Raptor | F-22 Rapter Complete | Gabemiester08 | CC BY 4.0 | https://www.thingiverse.com/thing:3699149 (copia: https://archive.org/details/thingiverse-3699149) |
| `fa18_*.png` | F/A-18 (también Super Hornet y Growler) | F-18 Hornet | FoxFan | CC BY 4.0 | https://www.thingiverse.com/thing:5232638 (copia: https://archive.org/details/thingiverse-5232638) |
| `f35_*.png` | F-35A y F-35B | Lockheed Martin F-35 Lightning II | mgg8 | CC0 | https://sketchfab.com/3d-models/1161f64164ce481189ce67d39502c068 (descarga: airmuseums.co.uk) |
| `mi17_*.png` | Mi-17V-5 y Mi-8AMTSh | Hip H Helicopter (Mi-17) | Pfelpensson | CC BY 4.0 | https://www.thingiverse.com/thing:4592107 (copia: https://archive.org/details/thingiverse-4592107) |
| `mi24_*.png` | Mi-35M | Soviet rotary wing (Mi-24D) | mgg8 | CC0 | https://sketchfab.com/3d-models/21f5bfe5f831452b816391c1cbe99c5c (descarga: airmuseums.co.uk) |
| `ah64_*.png` | AH-64E Apache | AH-64 Apache and AH-1 Cobra | mgg8 | CC0 | https://sketchfab.com/3d-models/d52dfce9eed74c14b602fca5869fea56 (descarga: airmuseums.co.uk) |
| `mq1_*.png` | MQ-1 Predator | General Atomics MQ-1 Predator | mgg8 | CC0 | https://sketchfab.com/3d-models/969dd1f037ad44fe9ae9eb82fce6bff8 (descarga: airmuseums.co.uk) |
| `shahed136_*.png` | Shahed-136 | Shahed-136 (Geran-2) scale model | Yprit | CC BY 4.0 | https://www.thingiverse.com/thing:5807626 (copia: https://archive.org/details/thingiverse-5807626) |
| `e2_*.png` | E-2D Hawkeye | Northrop Grumman E-2 Hawkeye | IronManMX | CC0 | https://www.thingiverse.com/thing:5371937 (copia: https://archive.org/details/thingiverse-5371937) |
| `b737_*.png` | Cisternas sin modelo propio (Boeing 737 tanquero) | Boeing 707, 737 and 747 | mgg8 | CC0 | https://sketchfab.com/3d-models/e3224d0aa8c54f41a612ac74e35e045e (descarga: airmuseums.co.uk) |
| `su30_*.png` | Su-30MK2 y la familia Flanker | Sukhoi Su-30 flanker c | andertan | CC BY 4.0 | https://sketchfab.com/3d-models/92ca062c90fd45ffb6ce8144dc46004a |
| `f16_*.png` | F-16 (todas las versiones) | Lockheed Martin F-16e/f "Fighting Falcon" | andertan | CC BY 4.0 | https://sketchfab.com/3d-models/d54c72e055a647ad9173e01548e50db3 |
| `y8_*.png` | Y-8, Y-8W, Y-9 y An-12 | Shaanxi Y-8X | hrd4588 | CC BY 4.0 | https://sketchfab.com/3d-models/175181266f1641cb88f9fe7065ffa534 |
| `c130_*.png` | C-130H, C-130J y KC-130J | C130 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/ce61f8750c9346a8b2e4e4160bd6c845 |
| `uh60_*.png` | UH-60 y MH-60 | US Army UH-60M Black Hawk low poly model | WTigerTw | CC BY 4.0 | https://sketchfab.com/3d-models/854bf0feee5b42dc92ac5329976f7942 |
| `mq9_*.png` | MQ-9 Reaper | MQ-9 | IProZenoN | CC BY 4.0 | https://sketchfab.com/3d-models/fabe963feb354c5584b51f9c470c3f7e |
| `mi26_*.png` | Mi-26 | Mi-26 | dannzjs | CC BY 4.0 | https://sketchfab.com/3d-models/272597d721e74a45914f7ffb846dda2a |
| `f15_*.png` | F-15A, F-15C y F-15E | F15 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/41f899ab2bef4cc3a1a40929569d5f96 |
| `ch47_*.png` | CH-47 Chinook | Boeing CH-47 Chinook Military Transport Aircraft | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/cdac73e931f6482e86960a326fef73bf |
| `kc135_*.png` | KC-135 | Boeing KC-135R Stratotanker | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/86f1e11310e546db9bf323fa1a62f069 |
| `e3_*.png` | E-3 Sentry | Boeing E-3A Sentry AWACS | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/ea83f2a9677d42dab9b3f53eddd3562e |
| `b52_*.png` | B-52H | Boeing B-52 Stratofortress | bohmerang | CC BY 4.0 | https://sketchfab.com/3d-models/38b0c64bd552431394efa8625d7f5144 |
| `c17_*.png` | C-17 Globemaster III | C17 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/0ea680cbc9f244978e3fab3793dd5a77 |
| `a10_*.png` | A-10 Thunderbolt II | A-10 Thunderbolt II | AIRMANMagazine | CC BY 4.0 | https://sketchfab.com/3d-models/9521ff6ba5d448958ea45a89e94ab23d |
| `mig29_*.png` | MiG-29 | Mikoyan Mig 29 M2 Jet Righter - Toshueyi | jonathanto99 | CC BY 4.0 | https://sketchfab.com/3d-models/b56167496a6346fb822af1294cf2e521 |
| `su25_*.png` | Su-25 | Su-25 | tnikita | CC BY 4.0 | https://sketchfab.com/3d-models/88b71eb848cf4418a95dff497c07cefc |
| `tb2_*.png` | Bayraktar TB2 | Ukrainian Bayraktar TB2 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/9738e42238894e5bbc51646c79eadec7 |
| `rq4_*.png` | RQ-4 Global Hawk | RQ4_global_hawk | kio00 | CC BY 4.0 | https://sketchfab.com/3d-models/dd87adcff26b46e58639e9256f5301c4 |
| `mohajer6_*.png` | Mohajer-6 | Qods Mohajer-6 - Iranian Surveillance UAV drone | flightclubua | CC BY 4.0 | https://sketchfab.com/3d-models/454fa50f1c95418ca25e54d44148bb33 |
| `bmp3_*.png` | Blindados sin modelo propio | BMP-3 IFV (1/100) | thommo1137 | CC BY 4.0 | https://www.thingiverse.com/thing:4087551 (copia: https://archive.org/details/thingiverse-4087551) |
| `2s19_*.png` | 2S19 Msta-S y artillería sin modelo propio | 2S19 MSTA SP Artillery | cpangracs | CC BY 4.0 | https://www.thingiverse.com/thing:4674581 (copia: https://archive.org/details/thingiverse-4674581) |
| `ural4320_*.png` | Convoyes (transporte) | Ural 4320 Truck (1/285) | Pfelpensson | CC BY 4.0 | https://www.thingiverse.com/thing:4597363 (copia: https://archive.org/details/thingiverse-4597363) |
| `ddg51_*.png` | Destructores (Arleigh Burke) | Arleigh Burke Class Destroyer | Scuderia | CC BY 4.0 | https://www.thingiverse.com/thing:4207292 (copia: https://archive.org/details/thingiverse-4207292) |
| `ffg7_*.png` | Fragatas sin modelo propio | USS Oliver Hazard Perry (FFG-7) | R_ain_D_own_ | CC BY 4.0 | https://www.thingiverse.com/thing:3581945 (copia: https://archive.org/details/thingiverse-3581945) |
| `nimitz_*.png` | Portaaviones (Nimitz) | USS Carl Vinson Nimitz Class | VinnyBoomBoom | CC BY 4.0 | https://www.thingiverse.com/thing:2104619 (copia: https://archive.org/details/thingiverse-2104619) |

CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ · CC0: https://creativecommons.org/publicdomain/zero/1.0/

### Modelos de la vista 3D (diciembre de 2026)

Los archivos `frontend/static/modelos3d/<id>.c3d` (a29, at27, k8, f22, fa18, f35, mi17, mi24, ah64, mq1, shahed136,
e2, b737, su30, f16, y8, c130, uh60, mq9, mi26, f15, ch47, kc135, e3, b52, c17, a10, mig29, su25, tb2, rq4 y mohajer6)
son **versiones simplificadas** (unos 5.000 triángulos, a su tamaño real) de los mismos modelos de la tabla de arriba,
con el mismo autor y licencia. Se hicieron con `tools/sprites3d/exportar.html`. Al Mi-17 le faltan las palas del rotor
principal (así viene el modelo original).
Sketchfab llama «CC Attribution» a la licencia CC BY 4.0.

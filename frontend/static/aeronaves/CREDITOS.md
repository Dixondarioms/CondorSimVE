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
| `kfir_*.png` | Kfir, Mirage 5 y Dagger | Colombian Kfir C.10 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/7035bc90046f41f49a474d215f619c69 |
| `a37_*.png` | A-37 Dragonfly | Cessna A-37B | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/79f2a4e1a1a1414db6a6cd32a836be01 |
| `sf260_*.png` | SF-260 | SIAI-Marchetti SF.260 | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/7d4e31ca4e3d41df938e8a6c20710b14 |
| `c212_*.png` | C-212 Aviocar | Casa C 212 Aviocar | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/2364de016cd34129a008c02918b667dc |
| `bell212_*.png` | Bell 212 y Bell 412 | Bell 212 Helicopter | Mamad.Taheri | CC BY 4.0 | https://sketchfab.com/3d-models/ef8fe75ae5f24975a13985fde96c07c0 |
| `uh1y_*.png` | UH-1Y y UH-1H | USMC UH-1Y Venom | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/6a3faf6814244239929097cbebdedfe8 |
| `mig21_*.png` | MiG-21 | Indian MiG-21 Bison | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/dfa91ea83d484fd2b8d52034b582cc00 |
| `mig23_*.png` | MiG-23 | Mig23 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/cfd1f4a833434061b9f25f718fe0667a |
| `mirage2000_*.png` | Mirage 2000 | Mirage2000 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/3efefc5b6230418eb5d39a4afcb95657 |
| `mirage_f1_*.png` | Mirage F1 | Dassault Mirage F1 | civorsky | CC BY 4.0 | https://sketchfab.com/3d-models/9f7ea1b8ca934986833ab8f265f4b661 |
| `f5e_*.png` | F-5E | F5 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/8089d66a8a8748b2a4b049b3c06f6a02 |
| `gripen_*.png` | Gripen | JAS39 Gripen | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/a2b70c2f92af45d18d95f02b60621dbf |
| `rafale_*.png` | Rafale | Dassault Rafale | andertan | CC BY 4.0 | https://sketchfab.com/3d-models/fabb8472bc2e413282c80406b13ff1a7 |
| `typhoon_*.png` | Typhoon | Eurofighter Typhoon EF-2000 | andertan | CC BY 4.0 | https://sketchfab.com/3d-models/84c33660f1824d14babc9267967af865 |
| `su57_*.png` | Su-57 | Sukhoi Su-57 "Felon" | andertan | CC BY 4.0 | https://sketchfab.com/3d-models/09d546b4355c4fa6882ca46e05069bee |
| `su24_*.png` | Su-24 | Su24 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/3439ae4000df438894a44127ebda538c |
| `f14a_*.png` | F-14A | F-14 Tomcat Top Gun (Gear UP) | dwsd | CC BY 4.0 | https://sketchfab.com/3d-models/9d2d0c87539046aa8c2198fcc47cdcf8 |
| `f4e_*.png` | F-4E y F-4G | F4 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/f7d8189af9fb40db9b4968830aabe29e |
| `tornado_*.png` | Tornado | Tornado | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/9fd925dabddc4c1998b7c3df5ac47bf8 |
| `av8b_*.png` | AV-8B y Sea Harrier | AV-8B Harrier II | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/8482e199f18b44f3bede5a5806aa1cb1 |
| `super_etendard_*.png` | Super Étendard | super-etendard | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/3589004316f54dba90ed7f34455eeeb2 |
| `l39_*.png` | L-39 y L-159 | L39 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/4b37b2b4ae9e40ac9a6fb876e2142672 |
| `hawk_*.png` | Hawk (el modelo es un T-45, el Hawk naval) | T45 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/cce874fc92f947b5adaa44158525facf |
| `j10c_*.png` | J-10C | Chengdu J-10S | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/aa7c517fbded47439a526cafb78b4618 |
| `tu95_*.png` | Tu-95MS | Tupolev Tu-95 "Bear" | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/c0f87ce4c461451a96e9d0a0990831b3 |
| `tu160_*.png` | Tu-160 | Tupolev TU-160 | ioai25312 | CC BY 4.0 | https://sketchfab.com/3d-models/d3af9e67f8024dcc9b23a3e91d492e40 |
| `tu22m3_*.png` | Tu-22M3 | Tupolev Tu-22M3 Strategic Bomber | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/0778970b6d82471c9431d29ba817a7a0 |
| `b1b_*.png` | B-1B | B1 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/59371234237e496da0f67cfcdc3acb20 |
| `b2_*.png` | B-2 | B2 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/a9be2ca923aa44809194613209810d06 |
| `il76_*.png` | Il-76MD e Il-78 | Ilyushin Il-76 | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/ab71a5f790f940798cc755246a7a8a7f |
| `a400m_*.png` | A400M | Airbus A400M Atlas | Spark_Customs | CC BY 4.0 | https://sketchfab.com/3d-models/3469fd009fc548f5a4e89b9da87325e3 |
| `y20_*.png` | Y-20 | Xi'an Y-20 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/1df63a1d32cc4e9289c63c8b8c735d28 |
| `e7_*.png` | E-7 Wedgetail | Boeing E-7 Wedgetail AEW&C | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/4fe7519b19324d0bb4817dda7581afb2 |
| `a330mrtt_*.png` | A330 MRTT, A330, KC-46 y KC-767 | Airbus A330 MRTT | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/7c9813a7ba594fc8b466b5d1d65c06e4 |
| `p3c_*.png` | P-3C Orion | Lockheed P-3 Orion VP-11 | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/66f5f500267e43cbaee979abe76b1407 |
| `ka52_*.png` | Ka-52 | Russian Ka-52 Alligator | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/9b31733ceed24be49b2f621487b35ea9 |
| `mi28_*.png` | Mi-28 | Mi-28N Havoc | rukh3d | CC BY 4.0 | https://sketchfab.com/3d-models/3e80c95bbadf46abbafba9d9a08afc68 |
| `tiger_*.png` | Tigre | Eurocopter Tiger Attack Helicopter | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/a8ae9b61995a49a1a2fa2de57e8ce4ef |
| `nh90_*.png` | NH90 | nh90 | davidmarton1987 | CC BY 4.0 | https://sketchfab.com/3d-models/ab261bf86f604c79b6a65912170bf13f |
| `mv22_*.png` | V-22 Osprey | Bell Boeing V-22 Osprey | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/cf00a682505f479a903e9600cce051f7 |
| `akinci_*.png` | Akıncı | Bayraktar Akinci | Kellot | CC BY 4.0 | https://sketchfab.com/3d-models/6888b15081a8436f83baf35f5e0d50ed |
| `mig25_*.png` | MiG-25 | Mig25 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/afe67617c5294dce9056106a22f640ff |
| `mig31_*.png` | MiG-31 | Mig31 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/61911bc14a1445359e2f1847717b4bb6 |
| `j7_*.png` | J-7 | Pakistani J-7 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/ad16d1abb08245f1845de589aa8bec5a |
| `j20_*.png` | J-20 | Chinese Chengdu J-20 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/b9e81062c94545ffb0232d3ac6b7adc5 |
| `tejas_*.png` | Tejas | HAL Tejas | dimal965 | CC BY 4.0 | https://sketchfab.com/3d-models/fd95c85e2452490cbe32f80175498441 |
| `f2_*.png` | F-2 | F-2 VIPER ZERO | mymeria | CC BY 4.0 | https://sketchfab.com/3d-models/9d2a58aede43413c8b51273f45201934 |
| `fa50_*.png` | FA-50 | Fa-50_sk | elarad | CC BY 4.0 | https://sketchfab.com/3d-models/026f4759765d44fea875def97d077c7a |
| `yak130_*.png` | Yak-130, M-346 y L-15 | Vietnam People Air Forces - Yak-130 | U.SSCIFI | CC BY 4.0 | https://sketchfab.com/3d-models/e94ec7950d4b4d378dbde1ae988f0914 |
| `f111f_*.png` | F-111F y EF-111A | F111 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/00e9e6b9dbc34dc1ae691529688ab000 |
| `f117a_*.png` | F-117A | Lockheed F-117A Nighthawk Stealth Bomber | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/037698ed02624d45b5ba5cd774d54b68 |
| `ea6b_*.png` | EA-6B y A-6E | Ea6 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/2b121bdd0edc468db67f161b840451c6 |
| `mb339_*.png` | MB-339 | Aermacchi MB 339 | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/ab6694051fd04111a1b578b43909e604 |
| `pc7_*.png` | PC-7, PC-9, T-6, KT-1 y PC-21 | Pilatus PC-7 Mk I | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/b13c98ceef134febac09dacc51c005f7 |
| `t38_*.png` | T-38 | Northrop T-38 Talon | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/d5d22b4b37944f0e9bb1e77ede028f2f |
| `h6k_*.png` | H-6K (es el Tu-16) | Tu16 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/9c4ee54ca28e44d7a4604be112acab9f |
| `il38_*.png` | Il-38N | Ilyushin IL-38 (May) | hrd4588 | CC BY 4.0 | https://sketchfab.com/3d-models/41853c1718d54e94973d8c51958d0b9f |
| `c390_*.png` | C-390 | Embraer KC-390 "Millennium" | ioai25312 | CC BY 4.0 | https://sketchfab.com/3d-models/ed745ffba2fe45b796cbc833116e3adc |
| `an26_*.png` | An-26 y An-32 | Antonov An-26 - full interior | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/df3d6b1359144a459d170abef262211d |
| `an124_*.png` | An-124 | An124 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/408cdd130fdd46d3b0f396e94ef41c35 |
| `c5m_*.png` | C-5M (es el C-5) | C5 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/056cfd8c9b984719b1f96fd7829c981d |
| `dhc6_*.png` | Twin Otter | Twin Otter | DutchDemon12 | CC BY 4.0 | https://sketchfab.com/3d-models/62272b3249514ac79ea73a1748ef694f |
| `a50u_*.png` | A-50U (es el A-50) | Beriev A50 | MaX3Dd | CC BY 4.0 | https://sketchfab.com/3d-models/e0a7e6d5dfe54ce986870103fb9916c0 |
| `sa227_*.png` | Metro ELINT | Fairchild Swearingen Metroliner | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/eb8574a0debb4a6b8b18774abf2a6328 |
| `p1_*.png` | P-1 | Kawasaki P-1 | hrd4588 | CC BY 4.0 | https://sketchfab.com/3d-models/8a869980e8e941d39338592d75be2e7f |
| `as332_*.png` | Super Puma, Cougar y H225M (es el Puma) | Westland SA330E Puma HC.1 | mgg8 | CC0 | https://sketchfab.com/3d-models/99d0500fe9b94cbb8ab1896f19d77a76 |
| `ah1z_*.png` | AH-1Z y AH-1W | AH-1Z Viper Attack Helicopter – Military Gunship | DevPoly3D | CC BY 4.0 | https://sketchfab.com/3d-models/5dcf02be61c44d6badfca44f71765958 |
| `aw101_*.png` | AW101 | Agusta Westland Merlin AW101 | cloudhub | CC BY 4.0 | https://sketchfab.com/3d-models/10ce28cff53d40d5b7feb9a017a02806 |
| `aw139_*.png` | AW139 y AW109 | Aw139 Chopper | Bannerz | CC BY 4.0 | https://sketchfab.com/3d-models/e023735d15b445f0a0b7b250176f894a |
| `orlan10_*.png` | Orlan-10 | Orlan-10 | flightclubua | CC BY 4.0 | https://sketchfab.com/3d-models/e2efb223c1814b7291818a9a7b4e80c5 |
| `ka27_*.png` | Ka-27 | Ka27 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/7fe5deb6632344d6a01b22b0cb3fc412 |
| `harop_*.png` | Harop | Israeli IAI UAV Harop | flightclubua | CC BY 4.0 | https://sketchfab.com/3d-models/de1e70c0ec6245d58fb4837c9ade2dee |
| `lancet3_*.png` | Lancet | ZALA LANCET | RotodrelloCompamy | CC BY 4.0 | https://sketchfab.com/3d-models/d8a934c43fd34f9c873ed54c296e2939 |
| `a320neo_*.png` | A320neo | Airbus A320 S7 Airlines | tnikita | CC BY 4.0 | https://sketchfab.com/3d-models/3ddd1bb9dd5e4d1eb7c6e082e5e75178 |
| `a340_*.png` | A340 | plane a340 | tnikita | CC BY 4.0 | https://sketchfab.com/3d-models/d3ad0996a8564a94a24ee4b3528b554b |
| `a350_*.png` | A350 | A350 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/cdeb75381f434353b0cbe00c9244556e |
| `b777_*.png` | 777 y 787 | boeing 777 aeroflot | tnikita | CC BY 4.0 | https://sketchfab.com/3d-models/32c3ca1705bc4c05b5ea3b9052241491 |
| `atr72_*.png` | ATR 72 y ATR 72MP | ATR 72 - 600 | sofyankurniawan | CC BY 4.0 | https://sketchfab.com/3d-models/1e1a7186f7444d288675262fcee44744 |
| `b747f_*.png` | 747-8F (es el 747-8i) | Boeing 747-8i | jsong.js.us | CC BY 4.0 | https://sketchfab.com/3d-models/cd1977bedc32412fa1ce2cda23520b84 |
| `q400_*.png` | Dash 8-400 | Bombardier Dash Q400 - Qantas Link | sofyankurniawan | CC BY 4.0 | https://sketchfab.com/3d-models/5b13a73be7d74161a3a9f9ce982a8345 |
| `jf17_*.png` | JF-17 | JF-17 | dimal965 | CC BY 4.0 | https://sketchfab.com/3d-models/b57660f346314df1877e15b85d6e74be |
| `kf21_*.png` | KF-21 | KF-21A Boramae Fighter Jet | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/f4f82afcfe5a41bfab790418f9b94ba2 |
| `a7e_*.png` | A-7E | A-7E Corsair II with AGM-62A Walleye I | Jeyhun1985 | CC BY 4.0 | https://sketchfab.com/3d-models/0a1f6959ef724e9fb45852ddd2488931 |
| `jh7_*.png` | JH-7A | JH-7A Flying Leopard | Revoulution_Quokka | CC BY 4.0 | https://sketchfab.com/3d-models/820969479fce43ad9aa12fb5597c27af |
| `pampa_*.png` | IA-63 Pampa | IA-63 Pampa Argentine Light Fighter Jet | Lolmom1313 | CC BY 4.0 | https://sketchfab.com/3d-models/99bbe3cce23248cf88fb5be6c4808c59 |
| `sp2h_neptune_*.png` | SP-2H Neptune | Lockheed P2V Neptune | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/3ddd00be9a31482785c6882f36686171 |
| `e99_*.png` | E-99 (es el ERJ-145) | Embraer ERJ 145 | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/d0e93f7b8717493b959d797cad7a7051 |
| `globaleye_*.png` | GlobalEye | Saab Globaleye | SurprisedEar1686 | CC BY 4.0 | https://sketchfab.com/3d-models/26d1e0ba74f44f50b7a2717e2c4396b5 |
| `erieye_*.png` | Saab 340/2000 Erieye (es el Saab 340) | Saab 340 | Cad-lego | CC BY 4.0 | https://sketchfab.com/3d-models/4a060c2084cb451898f6ea17c739e01e |
| `il20_*.png` | Il-22 (es el Il-20) | Ilyushin Il-20 | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/dbaeb6d5138448b7b47b9006dc5f244d |
| `kc10_*.png` | KC-10 | McDonnell Douglas KC-10A Extender | MirzaArrafiERV_45 | CC BY 4.0 | https://sketchfab.com/3d-models/559b98176d224eada43136fee44ea07b |
| `bt67_*.png` | BT-67 (es el DC-3) | Dc3 | manilov.ap | CC BY 4.0 | https://sketchfab.com/3d-models/1668ac86c20b4c3eb2a04d22959a87e1 |
| `md83_*.png` | MD-83 (es el MD-82) | mcdonnell douglas md-82 | 1883 | CC BY 4.0 | https://sketchfab.com/3d-models/5b559b81762e45cc9093db23607c63dd |
| `mh6m_*.png` | MH-6M y AH-6M | Helicopters MH-6 Little Bird | mariogpymario117 | CC BY 4.0 | https://sketchfab.com/3d-models/69cb05db3fc3483cb729734262abf28e |
| `a129_*.png` | A129 y T129 | Aw129_final | maddex88 | CC BY 4.0 | https://sketchfab.com/3d-models/cb588ed825ff4a788deddb96d0617d3e |
| `z10_*.png` | Z-10 | Changhe Z-10W | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/617cb4a91dfd4eaaa59161e06691df7f |
| `ch53e_*.png` | CH-53E y MH-53J | CH-53 Sea Stallion | 42manako | CC BY 4.0 | https://sketchfab.com/3d-models/38eef86b42b449a7bbfa7853f2f4688d |
| `h125_*.png` | H125 | AS350 B2 | Artyoptrix | CC BY 4.0 | https://sketchfab.com/3d-models/76cf31c232bf4514ab1794d28a2b0ee1 |
| `h145m_*.png` | H145M | Airbus EC145 E-2 HUNAF | cloudhub | CC BY 4.0 | https://sketchfab.com/3d-models/614e03667a344363a9d171e857d08083 |
| `bell206_*.png` | Bell 206 / OH-58 | Jet Ranger | rtulloch | CC BY 4.0 | https://sketchfab.com/3d-models/742d79bd765146339a8178d79051913d |
| `wildcat_*.png` | Wildcat (es el Lynx) | Lynx Helicopter | artfletch | CC BY 4.0 | https://sketchfab.com/3d-models/9028fe1f38a74a789a023300e034efd3 |
| `z9_*.png` | Z-9 (es el Dauphin) | Airbus-Helicopter S365 Dauphin | helijah | CC BY 4.0 | https://sketchfab.com/3d-models/43d8641e790c45cbb698773cbc9ad51c |
| `bmp3_*.png` | Blindados sin modelo propio | BMP-3 IFV (1/100) | thommo1137 | CC BY 4.0 | https://www.thingiverse.com/thing:4087551 (copia: https://archive.org/details/thingiverse-4087551) |
| `2s19_*.png` | 2S19 Msta-S y artillería sin modelo propio | 2S19 MSTA SP Artillery | cpangracs | CC BY 4.0 | https://www.thingiverse.com/thing:4674581 (copia: https://archive.org/details/thingiverse-4674581) |
| `ural4320_*.png` | Convoyes (transporte) | Ural 4320 Truck (1/285) | Pfelpensson | CC BY 4.0 | https://www.thingiverse.com/thing:4597363 (copia: https://archive.org/details/thingiverse-4597363) |
| `ddg51_*.png` | Destructores (Arleigh Burke) | Arleigh Burke Class Destroyer | Scuderia | CC BY 4.0 | https://www.thingiverse.com/thing:4207292 (copia: https://archive.org/details/thingiverse-4207292) |
| `ffg7_*.png` | Fragatas sin modelo propio | USS Oliver Hazard Perry (FFG-7) | R_ain_D_own_ | CC BY 4.0 | https://www.thingiverse.com/thing:3581945 (copia: https://archive.org/details/thingiverse-3581945) |
| `nimitz_*.png` | Portaaviones (Nimitz) | USS Carl Vinson Nimitz Class | VinnyBoomBoom | CC BY 4.0 | https://www.thingiverse.com/thing:2104619 (copia: https://archive.org/details/thingiverse-2104619) |

CC BY 4.0: https://creativecommons.org/licenses/by/4.0/ · CC0: https://creativecommons.org/publicdomain/zero/1.0/

### Modelos de la vista 3D (diciembre de 2026)

Los archivos `frontend/static/modelos3d/<id>.c3d` (a29, at27, k8, f22, fa18, f35, mi17, mi24, ah64, mq1, shahed136,
e2, b737, su30, f16, y8, c130, uh60, mq9, mi26, f15, ch47, kc135, e3, b52, c17, a10, mig29, su25, tb2, rq4, mohajer6,
kfir, a37, sf260, c212, bell212, uh1y, mig21, mig23, mirage2000, mirage_f1, f5e, gripen, rafale, typhoon, su57, su24,
f14a, f4e, tornado, av8b, super_etendard, l39, hawk, j10c, tu95, tu160, tu22m3, b1b, b2, il76, a400m, y20, e7, a330mrtt,
p3c, ka52, mi28, tiger, nh90, mv22, akinci, mig25, mig31, j7, j20, tejas, f2, fa50, yak130, f111f,
f117a, ea6b, mb339, pc7, t38, h6k, il38, c390, an26, an124, c5m, dhc6, a50u, sa227, p1, as332, ah1z, aw101, aw139,
orlan10, ka27, harop, lancet3, a320neo, a340, a350, b777, atr72, b747f, q400,
jf17, kf21, a7e, jh7, pampa, sp2h_neptune, e99, globaleye, erieye, il20, kc10, bt67, md83, mh6m, a129, z10, ch53e, h125, h145m, bell206, wildcat y z9)
son **versiones simplificadas** (unos 5.000 triángulos, a su tamaño real) de los mismos modelos de la tabla de arriba,
con el mismo autor y licencia. Se hicieron con `tools/sprites3d/exportar.html`. Al Mi-17 le faltan las palas del rotor
principal (así viene el modelo original).
Sketchfab llama «CC Attribution» a la licencia CC BY 4.0. El KC-46 y el KC-767 usan el A330 MRTT: el modelo libre del
KC-46 venía inclinado en vuelo y no se usó.

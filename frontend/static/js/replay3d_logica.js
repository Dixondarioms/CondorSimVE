/* Cuentas de la repeticion en 3D (replay3d.js) que no dependen de three.js: el area del ejercicio, la proyeccion a
 * kilometros, la interpolacion entre cuadros, la region y el zoom de la foto satelital y sus teselas. Se prueban en
 * tests/replay3d.test.js. */
(function (raiz) {
  "use strict";

  const KM_GRADO = 111.32;
  const NO_UNIDAD = ["misil_crucero", "misil_balistico", "torpedo", "municion_merodeadora"];  // no se dibujan como unidades

  /** Rectangulo {s, w, n, e} que contiene a todas las unidades de todos los cuadros, con margen y un tamaño minimo. */
  function limites(cuadros, margen = 0.12, minimo = 0.3) {
    let s = 90, w = 180, n = -90, e = -180;
    for (const c of cuadros || []) {
      for (const u of c.unidades || []) {
        if (NO_UNIDAD.includes(u.clase)) continue;
        s = Math.min(s, u.lat); n = Math.max(n, u.lat); w = Math.min(w, u.lon); e = Math.max(e, u.lon);
      }
    }
    if (s > n) return null;
    const dLat = Math.max(minimo, n - s), dLon = Math.max(minimo, e - w);
    const cLat = (s + n) / 2, cLon = (w + e) / 2;
    const mLat = dLat * (0.5 + margen), mLon = dLon * (0.5 + margen);
    return { s: cLat - mLat, n: cLat + mLat, w: cLon - mLon, e: cLon + mLon };
  }

  /** km al este (x) y al sur (z) del centro del rectangulo (la escena usa 1 unidad = 1 km). */
  function proyectar(lat, lon, lim) {
    const lat0 = (lim.s + lim.n) / 2, lon0 = (lim.w + lim.e) / 2;
    return { x: (lon - lon0) * KM_GRADO * Math.cos(lat0 * Math.PI / 180), z: -(lat - lat0) * KM_GRADO };
  }

  /** Hacia donde va la unidad `id` en el instante `t` de la repeticion: su avance (grados de lat/lon) en el tramo
   * entre cuadros que esta recorriendo; si en ese tramo no se mueve, el tramo con movimiento mas cercano (primero
   * el anterior, asi conserva el rumbo con que llego). Sale del recorrido y no de lo que se vio en pantalla, de modo
   * que al saltar hacia atras o volver a empezar no queda mirando al reves. null si no se mueve en `busca` tramos. */
  const indices = new WeakMap();
  function posEn(cuadro, id) {
    if (!cuadro) return null;
    let m = indices.get(cuadro);
    if (!m) { m = new Map((cuadro.unidades || []).map((u) => [u.id, u])); indices.set(cuadro, m); }
    return m.get(id) || null;
  }
  function avanceEn(cuadros, t, id, busca = 4) {
    if (!cuadros || cuadros.length < 2) return null;
    const i = Math.max(0, Math.min(cuadros.length - 1, Math.floor(t)));
    const tramo = (j) => {
      const a = posEn(cuadros[j], id), b = posEn(cuadros[j + 1], id);
      if (!a || !b) return null;
      const dLat = b.lat - a.lat, dLon = b.lon - a.lon;
      return Math.abs(dLat) + Math.abs(dLon) > 1e-6 ? { dLat, dLon } : null;
    };
    for (let paso = 0; paso <= busca; paso++) {
      for (const j of paso === 0 ? [i] : [i - paso, i + paso]) {
        if (j < 0 || j >= cuadros.length - 1) continue;
        const d = tramo(j);
        if (d) return d;
      }
    }
    return null;
  }

  /** Rectangulo de la escena: el de las unidades, pero sin franjas angostas (lo estira hasta que el lado corto sea al
   *  menos 1/proporcion del largo), para que el terreno se vea como una region y no como una tira. */
  function encuadrar(lim, proporcion = 1.4) {
    if (!lim) return null;
    const lat0 = (lim.s + lim.n) / 2, lon0 = (lim.w + lim.e) / 2;
    const cos = Math.cos(lat0 * Math.PI / 180) || 1;
    let alto = lim.n - lim.s, ancho = (lim.e - lim.w) * cos;  // en grados de latitud (iguales en km)
    if (ancho * proporcion < alto) ancho = alto / proporcion;
    if (alto * proporcion < ancho) alto = ancho / proporcion;
    return { s: lat0 - alto / 2, n: lat0 + alto / 2, w: lon0 - ancho / cos / 2, e: lon0 + ancho / cos / 2 };
  }

  /** El mismo rectangulo agrandado `factor` veces alrededor de su centro (el terreno de contexto hasta el horizonte). */
  function ampliar(lim, factor) {
    const lat0 = (lim.s + lim.n) / 2, lon0 = (lim.w + lim.e) / 2;
    const mLat = (lim.n - lim.s) * factor / 2, mLon = (lim.e - lim.w) * factor / 2;
    return { s: Math.max(-84, lat0 - mLat), n: Math.min(84, lat0 + mLat), w: lon0 - mLon, e: lon0 + mLon };
  }

  function tamanoKm(lim) {
    const lat0 = (lim.s + lim.n) / 2;
    return { ancho: (lim.e - lim.w) * KM_GRADO * Math.cos(lat0 * Math.PI / 180), alto: (lim.n - lim.s) * KM_GRADO };
  }

  /** Unidades en el instante `t` (indice de cuadro con decimales): las posiciones se interpolan entre dos cuadros. */
  function unidadesEn(cuadros, t) {
    if (!cuadros || !cuadros.length) return [];
    const i = Math.max(0, Math.min(cuadros.length - 1, Math.floor(t)));
    const k = Math.max(0, Math.min(1, t - i));
    const a = cuadros[i], b = cuadros[Math.min(cuadros.length - 1, i + 1)];
    const siguiente = new Map((b.unidades || []).map((u) => [u.id, u]));
    return (a.unidades || []).filter((u) => !NO_UNIDAD.includes(u.clase)).map((u) => {
      const v = siguiente.get(u.id);
      if (!v || k === 0) return { ...u };
      return { ...u, lat: u.lat + (v.lat - u.lat) * k, lon: u.lon + (v.lon - u.lon) * k };
    });
  }

  /** La region con foto satelital (la mas detallada) que contiene el centro del rectangulo; si no, la primera con
   * relieve que lo contenga. Devuelve {id, carpeta: "tiles_sat"|"tiles", z_max} o null. */
  function regionDeFoto(mapas, lim) {
    const lat = (lim.s + lim.n) / 2, lon = (lim.w + lim.e) / 2;
    const contiene = (m) => m.bbox && lon >= m.bbox[0] && lon <= m.bbox[2] && lat >= m.bbox[1] && lat <= m.bbox[3];
    const cubre = (m) => m.bbox && lim.w >= m.bbox[0] && lim.e <= m.bbox[2] && lim.s >= m.bbox[1] && lim.n <= m.bbox[3];
    const candidatas = (mapas || []).filter(contiene).sort((a, b) => (b.z || 0) - (a.z || 0));
    // la mas detallada que cubre todo el rectangulo (si no, quedan franjas sin foto); si ninguna, la del centro
    const sat = candidatas.find((m) => m.satelite && cubre(m)) || candidatas.find((m) => m.satelite);
    if (sat) return { id: sat.id, carpeta: "tiles_sat", z_min: sat.satelite.z_min, z_max: sat.satelite.z_max, bbox: sat.bbox };
    const rel = candidatas[0];
    return rel ? { id: rel.id, carpeta: "tiles", z_min: rel.z_min || 2, z_max: rel.z, bbox: rel.bbox } : null;
  }

  /** Metros de terreno por pixel de una tesela de zoom `z` a la latitud `lat`. */
  const mppTesela = (z, lat) => 40075016 * Math.cos(lat * Math.PI / 180) / (256 * 2 ** z);

  /** Sector con foto detallada alrededor del punto que mira la camara (`centro` {x, z} en km de escena, `dist` km de
   * la camara a ese punto): un cuadrado de lado proporcional a la distancia. `mppBase`: m/px de la foto general;
   * `mppMin`: m/px de la tesela mas fina que hay; `px`: ancho de la foto del sector. null si casi no gana nitidez. */
  function sectorDetalle(centro, dist, { mppBase, mppMin, px = 2048, minimo = 3, factor = 2.5 }) {
    const lado = Math.max(minimo, dist * factor);
    const mpp = Math.max(mppMin, (lado * 1000) / px);
    if (!(mpp < mppBase / 1.5)) return null;
    return { x0: centro.x - lado / 2, x1: centro.x + lado / 2, z0: centro.z - lado / 2, z1: centro.z + lado / 2, lado, mpp };
  }

  /** Si hay que pedir la foto de `nuevo` en lugar de la de `actual`: el centro se corrio mas de un quinto del lado o
   * el tamano cambio mas de 1,7 veces (al acercarse o alejarse). */
  function renovarDetalle(actual, nuevo) {
    if (!nuevo) return false;
    if (!actual) return true;
    const dx = Math.abs((nuevo.x0 + nuevo.x1) - (actual.x0 + actual.x1)) / 2;
    const dz = Math.abs((nuevo.z0 + nuevo.z1) - (actual.z0 + actual.z1)) / 2;
    const r = nuevo.lado / actual.lado;
    return Math.max(dx, dz) > actual.lado * 0.2 || r > 1.7 || r < 1 / 1.7;
  }

  /** Altura (km de escena) en (x, z) de una malla de grilla regular de `ancho` x `alto` vertices sobre `rect`
   * ({x0, x1, z0, z1}; la fila 0 al norte, en z0), triangulada como el PlaneGeometry de three.js; `hKm`: la altura de
   * cada vertice. Es la altura exacta de lo que se dibuja (no la del promedio de la celda). null fuera del rect. */
  function alturaEnGrilla(hKm, ancho, alto, rect, x, z) {
    if (!(x >= rect.x0 && x <= rect.x1 && z >= rect.z0 && z <= rect.z1)) return null;
    const fx = ((x - rect.x0) / (rect.x1 - rect.x0)) * (ancho - 1), fy = ((z - rect.z0) / (rect.z1 - rect.z0)) * (alto - 1);
    const i = Math.min(ancho - 2, Math.floor(fx)), j = Math.min(alto - 2, Math.floor(fy));
    const dx = fx - i, dy = fy - j;
    const a = hKm[j * ancho + i], b = hKm[(j + 1) * ancho + i], c = hKm[(j + 1) * ancho + i + 1], d = hKm[j * ancho + i + 1];
    // cada celda son dos triangulos: (a, b, d) arriba a la izquierda y (b, c, d) abajo a la derecha
    return dx + dy <= 1 ? a + (d - a) * dx + (b - a) * dy : c + (b - c) * (1 - dx) + (d - c) * (1 - dy);
  }

  /** Sector con relieve fino alrededor del punto que mira la camara: un cuadrado de lado proporcional a la distancia,
   * dentro del `area` del ejercicio ({ancho, alto} km, centrada en 0). `celdaBase`: km entre puntos del relieve
   * general; `celdaMin`: lo mas fino que vale la pena (la celda de los datos de altura). null si no gana detalle. */
  function sectorRelieve(centro, dist, { celdaBase, celdaMin, area, celdas = 161, factor = 2.5, minimo = 4 }) {
    const lado = Math.max(minimo, dist * factor, celdaMin * 8);
    if (lado > Math.min(area.ancho, area.alto) * 0.9) return null;
    const n = Math.max(9, Math.min(celdas, Math.round(lado / celdaMin) + 1));
    const celda = lado / (n - 1);
    if (!(celda < celdaBase / 1.5)) return null;
    const meter = (v, medio) => Math.max(-medio + lado / 2, Math.min(medio - lado / 2, v));
    const cx = meter(centro.x, area.ancho / 2), cz = meter(centro.z, area.alto / 2);
    return { x0: cx - lado / 2, x1: cx + lado / 2, z0: cz - lado / 2, z1: cz + lado / 2, lado, celdas: n, celda };
  }

  /** Peso del relieve fino en el vertice (i, j) de una grilla de n x n: 0 en el borde (alli coincide con el relieve
   * general y no queda costura) y 1 a `k` celdas hacia adentro, con una curva suave. */
  function pesoBorde(i, j, n, k) {
    const t = Math.min(1, Math.min(i, j, n - 1 - i, n - 1 - j) / k);
    return t * t * (3 - 2 * t);
  }

  /** Exageracion del relieve elegida (1, 2 o 3); cualquier otra cosa (lo guardado roto o nada), `defecto`. */
  function exageracionValida(v, defecto = 3) {
    const n = Number(v);
    return v != null && v !== "" && [1, 2, 3].includes(n) ? n : defecto;
  }

  /** Rectangulo en km de escena ({x0, x1, z0, z1}) a lat/lon {s, w, n, e}: la inversa de proyectar. */
  function limitesDe(rect, lim) {
    const lat0 = (lim.s + lim.n) / 2, lon0 = (lim.w + lim.e) / 2;
    const kmLon = KM_GRADO * Math.cos(lat0 * Math.PI / 180);
    return { n: lat0 - rect.z0 / KM_GRADO, s: lat0 - rect.z1 / KM_GRADO, w: lon0 + rect.x0 / kmLon, e: lon0 + rect.x1 / kmLon };
  }

  const lon2x = (lon, z) => (lon + 180) / 360 * 2 ** z;
  const lat2y = (lat, z) => {
    const r = lat * Math.PI / 180;
    return (1 - Math.log(Math.tan(r) + 1 / Math.cos(r)) / Math.PI) / 2 * 2 ** z;
  };

  /** Zoom para que el ancho del rectangulo ocupe unos `px` pixeles de teselas (dentro de lo que tiene la region). */
  function zoomPara(lim, px, zMin, zMax) {
    let z = zMin;
    while (z < zMax && (lon2x(lim.e, z + 1) - lon2x(lim.w, z + 1)) * 256 <= px) z += 1;
    return z;
  }

  /** Teselas a pedir para el rectangulo en el zoom z: [{x, y}] y el origen en pixeles de la primera. */
  function teselas(lim, z) {
    const x0 = Math.floor(lon2x(lim.w, z)), x1 = Math.floor(lon2x(lim.e, z));
    const y0 = Math.floor(lat2y(lim.n, z)), y1 = Math.floor(lat2y(lim.s, z));
    const lista = [];
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) lista.push({ x, y });
    return { lista, x0, y0, columnas: x1 - x0 + 1, filas: y1 - y0 + 1 };
  }

  /** Las teselas de la lista que tocan el recuadro de la region [oeste, sur, este, norte]: fuera de el no hay fotos
   *  descargadas (pedirlas solo llenaba la consola de avisos). Sin recuadro, todas. */
  function teselasDeLaRegion(lista, bbox, z) {
    if (!Array.isArray(bbox) || bbox.length !== 4) return lista;
    const x0 = Math.floor(lon2x(bbox[0], z)), x1 = Math.floor(lon2x(bbox[2], z));
    const y0 = Math.floor(lat2y(bbox[3], z)), y1 = Math.floor(lat2y(bbox[1], z));
    return lista.filter((p) => p.x >= x0 && p.x <= x1 && p.y >= y0 && p.y <= y1);
  }

  const colorBando = (b) => (b === "azul" ? 0x3b82f6 : b === "rojo" ? 0xef4444 : 0xd4d4d8);

  // ---------------------------------------------------------------- disparos
  const CLASES_AA = ["antiaerea", "antiaerea_portatil", "artilleria_antiaerea"];
  const CLASES_RADAR = ["radar", "alerta_temprana"];
  const CLASES_OBUS = ["artilleria", "lanzacohetes", "mortero"];

  /** Como se dibuja un disparo: "misil" (aeronaves, antiaereas, buques o a mas de 8 km), "obus" (artilleria: va en
   * arco) o "trazadora" (fuego directo a corta distancia). */
  function tipoDisparo(atacante, distanciaKm) {
    if (!atacante) return "misil";
    if (CLASES_OBUS.includes(atacante.clase)) return "obus";
    if (atacante.tipo === "aerea" || atacante.tipo === "naval" || CLASES_AA.includes(atacante.clase)) return "misil";
    return distanciaKm > 8 ? "misil" : "trazadora";
  }

  /** Segundos (reales, a 1x) que tarda en verse un disparo segun la distancia: entre 0,6 y 2,2 s. */
  const vueloDisparo = (distanciaKm) => Math.max(0.6, Math.min(2.2, 0.5 + distanciaKm / 60));

  /** Punto de la trayectoria de un disparo en la fraccion `k` (0 a 1). `a` y `b`: {x, y, z}. El obus sube en arco
   * (un cuarto de la distancia); el misil sube un poco y baja sobre el blanco. */
  function puntoDisparo(a, b, k, tipo) {
    const d = Math.hypot(b.x - a.x, b.z - a.z);
    const sube = tipo === "obus" ? d * 0.25 : tipo === "misil" ? Math.min(6, d * 0.08) : 0;
    return { x: a.x + (b.x - a.x) * k, y: a.y + (b.y - a.y) * k + sube * 4 * k * (1 - k), z: a.z + (b.z - a.z) * k };
  }

  // ---------------------------------------------------------------- alcances
  /** Cupula de alcance de una unidad: {tipo: "defensa"|"radar", radioKm} o null. Defensas antiaereas: alcance de sus
   * armas; radares de tierra: alcance de deteccion. */
  function cupulaDe(u, ficha) {
    if (!u || !ficha || u.tipo === "aerea") return null;
    if (CLASES_AA.includes(u.clase) && ficha.alcance_km > 0) return { tipo: "defensa", radioKm: Math.max(2, ficha.alcance_km) };
    if (CLASES_RADAR.includes(u.clase) && ficha.deteccion_km > 0) return { tipo: "radar", radioKm: Math.max(2, ficha.deteccion_km) };
    return null;
  }

  // ---------------------------------------------------------------- luz y clima
  const minutosDe = (hora) => {
    const m = /^(\d{1,2}):(\d{2})/.exec(hora || "");
    return m ? (Number(m[1]) * 60 + Number(m[2])) % 1440 : 720;
  };
  const mezclar = (a, b, k) => a.map((v, i) => Math.round(v + (b[i] - v) * k));
  const hex = ([r, g, b]) => (r << 16) | (g << 8) | b;

  /** Luz de la escena segun la hora y el clima. Sol: sale a las 06:00, cenit a las 12:00, se pone a las 18:00.
   * Devuelve {elevacion (grados, negativa de noche), azimut (grados desde el norte), sol, ambiente (intensidades),
   * colorSol, cielo (colores 0xRRGGBB), niebla (0 a 1, cuanto se acerca), nubes (0 a 1), lluvia (bool), noche (bool)}. */
  function luzPara(hora, clima) {
    const min = minutosDe(hora);
    const elevacion = 90 * Math.sin(((min - 360) / 720) * Math.PI);  // -90 a medianoche, 90 al mediodia
    const azimut = 90 + ((min - 360) / 720) * 180;  // este (90) a oeste (270)
    const dia = Math.max(0, Math.min(1, (elevacion + 6) / 26));  // 0 de noche, 1 con el sol a mas de 20 grados
    const ocaso = Math.max(0, 1 - Math.abs(elevacion - 4) / 14) * (elevacion > -6 ? 1 : 0);  // luz dorada al salir y ponerse
    const nubes = { despejado: 0, nublado: 0.6, lluvia: 0.85, tormenta: 1 }[clima] ?? 0;
    const tapa = 1 - 0.45 * nubes;
    let cielo = mezclar([22, 32, 58], [156, 195, 230], dia);
    cielo = mezclar(cielo, [232, 160, 130], ocaso * 0.35);  // rosado al salir y ponerse el sol
    cielo = mezclar(cielo, [120, 128, 138], nubes * 0.6 * Math.max(0.3, dia));
    // cielo en degradado: el cenit mas profundo que el horizonte (el horizonte es el color de la niebla: `cielo`)
    let cenit = mezclar([6, 10, 26], [62, 120, 196], dia);
    cenit = mezclar(cenit, [96, 104, 116], nubes * 0.7 * Math.max(0.3, dia));
    // el mar: refleja el cielo y oscurece de noche
    let agua = mezclar([18, 40, 70], [28, 84, 122], dia);
    agua = mezclar(agua, [70, 82, 92], nubes * 0.45 * dia);
    return {
      elevacion, azimut, cenit: hex(cenit), agua: hex(agua), estrellas: +Math.max(0, 1 - dia * 4).toFixed(3) * (1 - nubes),
      sol: +(1.7 * dia * tapa).toFixed(3),
      ambiente: +(0.62 + 1.0 * dia * (1 - 0.2 * nubes)).toFixed(3),
      colorSol: hex(mezclar([255, 255, 250], [255, 170, 96], ocaso)),
      cielo: hex(cielo),
      niebla: { despejado: 0, nublado: 0.15, lluvia: 0.45, tormenta: 0.65 }[clima] ?? 0,
      nubes, lluvia: clima === "lluvia" || clima === "tormenta", noche: dia === 0,
    };
  }

  // ---------------------------------------------------------------- rutas
  /** Recorrido real de una unidad: sus posiciones en todos los cuadros (sin repetir puntos quietos). */
  function trayectoria(cuadros, id) {
    const pts = [];
    for (const c of cuadros || []) {
      const u = (c.unidades || []).find((x) => x.id === id);
      if (!u) continue;
      const ult = pts[pts.length - 1];
      if (!ult || Math.abs(ult[0] - u.lat) > 1e-4 || Math.abs(ult[1] - u.lon) > 1e-4) pts.push([u.lat, u.lon]);
    }
    return pts;
  }

  /** Misiones que corresponden a una unidad (la que la vuela). */
  const misionesDe = (misiones, id) => (misiones || []).filter((m) => m.unidad_id === id);


  // ---------------------------------------------------------------- marcas en la barra de tiempo
  /** Momentos clave para marcar en la barra: los cuadros con mas combate (por daño causado), las unidades destruidas
   * y los objetivos cumplidos. Devuelve [{t, tipo: "combate"|"baja"|"objetivo", bando, texto}] (una marca por tipo
   * y cuadro). */
  function marcasDeTiempo(cuadros) {
    const marcas = [];
    if (!cuadros || cuadros.length < 2) return marcas;
    const dano = cuadros.map((c) => (c.combates || []).reduce((s, x) => s + (x.perdida_defensor || 0), 0));
    const ordenado = dano.filter((d) => d > 0).sort((a, b) => a - b);
    // minimo de daño para "intenso": 40 puntos por cada 5 min de cuadro (los cuadros nuevos son de 2 min)
    const cada = cuadros[1].sim_segundos != null && cuadros[0].sim_segundos != null ? Math.max(60, cuadros[1].sim_segundos - cuadros[0].sim_segundos) : 300;
    const umbral = Math.max(40 * cada / 300, ordenado.length ? ordenado[Math.floor(ordenado.length * 0.75)] : Infinity);
    for (let i = 1; i < cuadros.length; i++) {
      const c = cuadros[i], antes = cuadros[i - 1], cuando = c.hora || `turno ${c.turno}`;
      if (dano[i] >= umbral) {
        marcas.push({ t: i, tipo: "combate", bando: null, texto: `${cuando}: combate intenso (${(c.combates || []).length} enfrentamientos)` });
      }
      const estabaViva = new Set((antes.unidades || []).filter((u) => u.estado !== "destruida").map((u) => u.id));
      const caidas = (c.unidades || []).filter((u) => u.estado === "destruida" && estabaViva.has(u.id) && !NO_UNIDAD.includes(u.clase));
      if (caidas.length) {
        const nombres = caidas.slice(0, 3).map((u) => u.nombre).join(", ") + (caidas.length > 3 ? ` y ${caidas.length - 3} más` : "");
        const bandos = [...new Set(caidas.map((u) => u.bando))];
        marcas.push({ t: i, tipo: "baja", bando: bandos.length === 1 ? bandos[0] : null, texto: `${cuando}: destruida(s) ${nombres}` });
      }
      for (const b of ["azul", "rojo"]) {
        const ahora = ((c.marcador || {})[b] || {}).cumplidos || 0, previo = ((antes.marcador || {})[b] || {}).cumplidos || 0;
        if (ahora > previo) marcas.push({ t: i, tipo: "objetivo", bando: b, texto: `${cuando}: el bando ${b} cumple ${ahora - previo} objetivo(s)` });
      }
    }
    return marcas;
  }

  // ---------------------------------------------------------------- modo presentacion
  const distanciaKm = (a, b) => {
    const x = (b.lon - a.lon) * KM_GRADO * Math.cos(((a.lat + b.lat) / 2) * Math.PI / 180), y = (b.lat - a.lat) * KM_GRADO;
    return Math.hypot(x, y);
  };

  /** Grupos de combates cercanos (a menos de `radioKm` del primero del grupo), del mas al menos importante (por el
   * daño causado). Devuelve [{lat, lon, n, peso, extensionKm, ids: [unidades]}]. */
  function agruparCombates(combates, radioKm = 40) {
    const grupos = [];
    for (const c of combates || []) {
      if (c.lat == null || c.lon == null) continue;
      let g = grupos.find((x) => distanciaKm(x.semilla, c) <= radioKm);
      if (!g) grupos.push((g = { semilla: { lat: c.lat, lon: c.lon }, lista: [] }));
      g.lista.push(c);
    }
    return grupos.map((g) => {
      const n = g.lista.length;
      const lat = g.lista.reduce((s, c) => s + c.lat, 0) / n, lon = g.lista.reduce((s, c) => s + c.lon, 0) / n;
      const extensionKm = Math.max(0, ...g.lista.map((c) => distanciaKm({ lat, lon }, c)));
      const ids = [...new Set(g.lista.flatMap((c) => [c.atacante_id, c.defensor_id]))];
      return { lat, lon, n, peso: g.lista.reduce((s, c) => s + (c.perdida_defensor || 0) + 1, 0), extensionKm, ids };
    }).sort((a, b) => b.peso - a.peso);
  }

  // ---------------------------------------------------------------- camaras de presentacion (atajos de teclado)
  const ORDEN_BANDO = { azul: 0, rojo: 1 };
  /** Ids de las unidades en el orden en que se recorren con la tecla N: azul, rojo y el resto; por nombre. */
  function ordenUnidades(lista) {
    return [...(lista || [])].sort((a, b) => (ORDEN_BANDO[a.bando] ?? 2) - (ORDEN_BANDO[b.bando] ?? 2)
      || String(a.nombre || "").localeCompare(String(b.nombre || ""), "es")).map((u) => u.id);
  }

  /** El que sigue (sentido 1) o el anterior (-1) a `actual` en `ids`, dando la vuelta; si `actual` no esta, el primero
   * (o el ultimo hacia atras). null si no hay ninguno. */
  function siguienteEnCiclo(ids, actual, sentido = 1) {
    if (!ids || !ids.length) return null;
    const i = ids.indexOf(actual);
    if (i < 0) return sentido < 0 ? ids[ids.length - 1] : ids[0];
    return ids[(i + (sentido < 0 ? -1 : 1) + ids.length) % ids.length];
  }

  /** La marca de la barra de tiempo (momento clave) que sigue a `t` (sentido 1) o la anterior (-1); null si no hay.
   * Si hay varias en el mismo cuadro, la de combate primero. */
  function marcaSiguiente(marcas, t, sentido = 1) {
    const prioridad = { combate: 0, baja: 1, objetivo: 2 };
    const orden = [...(marcas || [])].sort((a, b) => a.t - b.t || (prioridad[a.tipo] ?? 3) - (prioridad[b.tipo] ?? 3));
    if (sentido < 0) {
      const antes = orden.filter((m) => m.t < t - 0.01);
      if (!antes.length) return null;
      const ultimo = antes[antes.length - 1].t;
      return antes.find((m) => m.t === ultimo);
    }
    return orden.find((m) => m.t > t + 0.01) || null;
  }

  /** A donde mirar en el momento de una marca: el grupo de combates con mas daño de ese cuadro o, en una baja, donde
   * cayeron las unidades. {lat, lon, distKm, ids} o null (un objetivo cumplido no tiene un lugar). */
  function focoDeMarca(cuadros, marca) {
    const c = cuadros && marca ? cuadros[marca.t] : null;
    if (!c) return null;
    const grupos = agruparCombates(c.combates);
    if (grupos.length && marca.tipo !== "baja") {
      const g = grupos[0];
      return { lat: g.lat, lon: g.lon, distKm: Math.min(140, Math.max(35, g.extensionKm * 2.5 + 30)), ids: g.ids };
    }
    const antes = cuadros[marca.t - 1];
    const vivas = new Set(((antes && antes.unidades) || []).filter((u) => u.estado !== "destruida").map((u) => u.id));
    const caidas = (c.unidades || []).filter((u) => u.estado === "destruida" && vivas.has(u.id) && u.lat != null);
    const puntos = caidas.length ? caidas : grupos.length ? [grupos[0]] : [];
    if (!puntos.length) return null;
    const lat = puntos.reduce((s, u) => s + u.lat, 0) / puntos.length, lon = puntos.reduce((s, u) => s + u.lon, 0) / puntos.length;
    const ext = Math.max(0, ...puntos.map((u) => distanciaKm({ lat, lon }, u)));
    return { lat, lon, distKm: Math.min(140, Math.max(30, ext * 2.5 + 25)), ids: caidas.map((u) => u.id) };
  }

  // ---------------------------------------------------------------- detecciones
  /** Quien tiene en su alcance de deteccion a quien: radares y aviones de alerta temprana contra aeronaves enemigas.
   * Es lo que el sensor podria ver por distancia (sin contar relieve ni interferencias). Hasta `maxPorBlanco`
   * sensores por blanco, los mas cercanos. Devuelve [{sensor, blanco, km}]. */
  function detecciones(unidades, fichas, maxPorBlanco = 2) {
    const vivas = (unidades || []).filter((u) => u.estado !== "destruida" && !NO_UNIDAD.includes(u.clase));
    const sensores = vivas.filter((u) => CLASES_RADAR.includes(u.clase) && fichas && fichas[u.id] && fichas[u.id].deteccion_km > 0);
    const pares = [];
    for (const b of vivas) {
      if (b.tipo !== "aerea" || (b.bando !== "azul" && b.bando !== "rojo")) continue;
      const cerca = sensores
        .filter((s) => s.bando !== b.bando && (s.bando === "azul" || s.bando === "rojo"))
        .map((s) => ({ sensor: s, blanco: b, km: distanciaKm(s, b) }))
        .filter((p) => p.km <= fichas[p.sensor.id].deteccion_km)
        .sort((x, y) => x.km - y.km)
        .slice(0, maxPorBlanco);
      pares.push(...cerca);
    }
    return pares;
  }

  /** Detecciones reales guardadas en el cuadro ([[sensor, blanco], ...]) como pares de unidades, sin las que no son
   * de un sensor (emisiones, sonoboyas) ni las de unidades que no estan. null si el cuadro no las trae (ejercicios
   * anteriores): entonces se estiman por alcance (`detecciones`). */
  function deteccionesDelCuadro(cuadro, porId) {
    if (!cuadro || !Array.isArray(cuadro.detecciones)) return null;
    const pares = [];
    for (const [s, b] of cuadro.detecciones) {
      const sensor = porId.get(s), blanco = porId.get(b);
      if (!sensor || !blanco || sensor.bando === blanco.bando || blanco.estado === "destruida") continue;
      if ((blanco.bando !== "azul" && blanco.bando !== "rojo") || NO_UNIDAD.includes(blanco.clase)) continue;
      pares.push({ sensor, blanco });
    }
    return pares;
  }

  // ---------------------------------------------------------------- objetivos
  /** Estado de un objetivo en un cuadro: "cumplido" o "fallido" desde el turno en que se resolvio (como el
   * marcador), "pendiente" antes. */
  function estadoObjetivo(o, cuadro) {
    if (!o || (o.estado !== "cumplido" && o.estado !== "fallido")) return "pendiente";
    if (o.turno_resuelto == null || !cuadro || cuadro.turno == null) return o.estado;
    return cuadro.turno >= o.turno_resuelto ? o.estado : "pendiente";
  }

  // ---------------------------------------------------------------- nombres que se enciman
  /** Ids de los rotulos que hay que esconder para que no se encimen: cada uno es una caja {id, x, y, w, h,
   * prioridad} en pixeles de pantalla (centro y tamaño); se dejan primero los de mas prioridad. */
  function rotulosTapados(cajas, margen = 2) {
    const orden = [...cajas].sort((a, b) => (b.prioridad || 0) - (a.prioridad || 0));
    const visibles = [];
    const tapados = new Set();
    for (const p of orden) {
      const choca = visibles.some((q) => Math.abs(q.x - p.x) < (q.w + p.w) / 2 + margen && Math.abs(q.y - p.y) < (q.h + p.h) / 2 + margen);
      if (choca) tapados.add(p.id);
      else visibles.push(p);
    }
    return tapados;
  }

  // ---------------------------------------------------------------- calidad
  const CALIDADES = ["alta", "media", "baja"];
  /** Calidad con la que arrancar: media en tabletas, telefonos y equipos de pocos nucleos; alta en el resto. */
  function calidadInicial(agente, nucleos) {
    if (/Android|iPhone|iPad|Mobile|Tablet/i.test(agente || "") || (nucleos && nucleos <= 4)) return "media";
    return "alta";
  }
  /** Calidad siguiente segun los cuadros por segundo medidos: baja un escalon si se ve entrecortado (menos de 24),
   * salvo que sean muy pocos (menos de 6: la pagina esta oculta o en segundo plano y no cuenta). Nunca sube sola. */
  function calidadSegun(fps, actual) {
    if (!(fps >= 6) || fps >= 24) return actual;
    return CALIDADES[Math.min(CALIDADES.length - 1, CALIDADES.indexOf(actual) + 1)] || actual;
  }
  /** Velocidad de la repeticion: cuantos cuadros avanzar por segundo real para que pasen `minPorSegundo` minutos del
   *  ejercicio por cada segundo de repeticion. `segPorCuadro`: segundos simulados entre dos cuadros. */
  function cuadrosPorSegundo(minPorSegundo, segPorCuadro) {
    const v = Number(minPorSegundo), s = Number(segPorCuadro);
    if (!(v > 0) || !(s > 0)) return 0;
    return (v * 60) / s;
  }

  /** Pixeles por pixel de pantalla para cada calidad. */
  const resolucionPara = (calidad, dpr) => (calidad === "alta" ? Math.min(2, dpr || 1) : calidad === "media" ? 1 : 0.7);

  // ---------------------------------------------------------------- tamaño de las unidades
  /** Radio real aproximado (km) de una unidad sin modelo 3D real, segun su tipo y el tamaño relativo `tam` de su
   * miniatura (1 = un caza de unos 15 m). Solo sirve para que de cerca no se vea mas grande que lo que es. */
  function radioRealKm(tipo, tam = 1) {
    const base = { aerea: 0.0075, terrestre: 0.004, naval: 0.05, base: 0.15 }[tipo] || 0.005;
    return base * (tam || 1);
  }
  /** Radio (km) con que se dibuja una unidad a `d` km de la camara:
   *  - lejos, como siempre: `radioVista` (vista general) achicandose con la raiz de la distancia;
   *  - mas cerca, al menos `minRad` radianes (unos pixeles fijos en pantalla, para que se siga viendo);
   *  - nunca menos que su radio real: de muy cerca se ve a su tamaño verdadero. */
  function radioVisible(d, { radioVista, radioReal, lado, minRad }) {
    const lejos = radioVista * Math.min(1, Math.sqrt(Math.max(0, d) / (lado * 1.1)));
    return Math.max(radioReal, Math.min(lejos, Math.max(0, d) * minRad));
  }

  // ---------------------------------------------------------------- modelos 3D reales (.c3d)
  /** Lee un modelo .c3d (tools/sprites3d/exportar.mjs): posiciones en metros (x estribor, y arriba, -z proa),
   * normales, colores lineales (0-1), indices y medidas reales. Devuelve null si el archivo no es valido. */
  function leerC3d(buf) {
    if (!buf || buf.byteLength < 28) return null;
    const dv = new DataView(buf);
    if (String.fromCharCode(dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3)) !== "CND3") return null;
    const nv = dv.getUint32(4, true), ni = dv.getUint32(8, true), escala = dv.getFloat32(12, true);
    const al4 = (x) => (x + 3) & ~3;
    const oPos = 28, oNor = al4(oPos + nv * 6), oCol = al4(oNor + nv * 3), oIdx = al4(oCol + nv * 3);
    const anchoIdx = nv > 65535 ? 4 : 2;
    if (buf.byteLength < oIdx + ni * anchoIdx) return null;
    const P = new Int16Array(buf, oPos, nv * 3), N = new Int8Array(buf, oNor, nv * 3), C = new Uint8Array(buf, oCol, nv * 3);
    const posiciones = new Float32Array(nv * 3), normales = new Float32Array(nv * 3), colores = new Float32Array(nv * 3);
    const lineal = (c) => (c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));  // sRGB -> lineal
    for (let i = 0; i < nv * 3; i++) {
      posiciones[i] = P[i] * escala;
      normales[i] = N[i] / 127;
      colores[i] = lineal(C[i] / 255);
    }
    const indices = anchoIdx === 4 ? new Uint32Array(buf.slice(oIdx, oIdx + ni * 4)) : new Uint16Array(buf.slice(oIdx, oIdx + ni * 2));
    return { posiciones, normales, colores, indices,
      largo: dv.getFloat32(16, true), envergadura: dv.getFloat32(20, true), alto: dv.getFloat32(24, true) };
  }


  /** Alcance de un radar o una defensa por azimut, cortado por el relieve: desde la antena (altura `hPlano`, en
   * unidades de escena) se avanza en linea recta y el alcance termina en el primer punto donde el terreno sube por
   * encima de la antena (detras de esa cresta el radar no ve a baja cota). `alturaEn(x, z)` da la altura del terreno.
   * Devuelve un Float32Array con `azimuts` distancias (azimut k: angulo 2*pi*k/azimuts desde +x hacia +z). */
  function alcanceRadial(alturaEn, x0, z0, hPlano, radio, azimuts = 180, muestras = 120) {
    const r = new Float32Array(azimuts);
    const paso = radio / muestras;
    for (let k = 0; k < azimuts; k++) {
      const a = (k / azimuts) * Math.PI * 2, cx = Math.cos(a), cz = Math.sin(a);
      let hasta = radio;
      for (let j = 1; j <= muestras; j++) {
        const d = j * paso;
        if (alturaEn(x0 + cx * d, z0 + cz * d) > hPlano) { hasta = Math.max(0, d - paso * 0.5); break; }
      }
      r[k] = hasta;
    }
    return r;
  }

  /** Como se ve el daño de una unidad segun su fuerza (0..100) y estado: cuanto se oscurece el modelo (0..1), y
   * cuantas bocanadas de humo y lenguas de fuego por segundo echa. Sana (>= 85 %) no cambia. */
  function aspectoDanio(fuerza, estado) {
    if (estado === "destruida") return { oscuro: 0.75, humo: 5, fuego: 3, nivel: 3 };
    const f = Math.max(0, Math.min(100, fuerza ?? 100));
    const perdida = Math.max(0, 85 - f) / 85;  // 0 sana .. 1 sin fuerza
    if (perdida <= 0 && estado !== "averiada") return { oscuro: 0, humo: 0, fuego: 0, nivel: 0 };
    const p = estado === "averiada" ? Math.max(perdida, 0.35) : perdida;
    return {
      oscuro: Math.min(0.6, 0.12 + 0.5 * p),
      humo: 1.5 + 6 * p,
      fuego: p >= 0.45 ? 2 + 6 * (p - 0.45) : 0,
      nivel: p >= 0.45 ? 2 : 1,
    };
  }

  const api = {
    limites, encuadrar, ampliar, proyectar, tamanoKm, unidadesEn, regionDeFoto, zoomPara, teselas, teselasDeLaRegion, lon2x, lat2y, colorBando, KM_GRADO, NO_UNIDAD,
    tipoDisparo, vueloDisparo, puntoDisparo, cupulaDe, luzPara, minutosDe, trayectoria, misionesDe, CLASES_AA, CLASES_RADAR,
    marcasDeTiempo, rotulosTapados, agruparCombates, distanciaKm, detecciones, deteccionesDelCuadro, estadoObjetivo, calidadInicial, calidadSegun, resolucionPara, CALIDADES, cuadrosPorSegundo,
    radioRealKm, radioVisible, leerC3d, avanceEn, mppTesela, sectorDetalle, renovarDetalle, limitesDe, alturaEnGrilla,
    sectorRelieve, pesoBorde, exageracionValida, ordenUnidades, siguienteEnCiclo, marcaSiguiente, focoDeMarca,
    alcanceRadial, aspectoDanio,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Replay3DLogica = api;
})(typeof window !== "undefined" ? window : globalThis);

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
    const candidatas = (mapas || []).filter(contiene).sort((a, b) => (b.z || 0) - (a.z || 0));
    const sat = candidatas.find((m) => m.satelite);
    if (sat) return { id: sat.id, carpeta: "tiles_sat", z_min: sat.satelite.z_min, z_max: sat.satelite.z_max };
    const rel = candidatas[0];
    return rel ? { id: rel.id, carpeta: "tiles", z_min: rel.z_min || 2, z_max: rel.z } : null;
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
    let cielo = mezclar([16, 24, 44], [156, 195, 230], dia);
    cielo = mezclar(cielo, [236, 150, 92], ocaso * 0.55);
    cielo = mezclar(cielo, [120, 128, 138], nubes * 0.6 * Math.max(0.3, dia));
    return {
      elevacion, azimut,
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

  const api = {
    limites, proyectar, tamanoKm, unidadesEn, regionDeFoto, zoomPara, teselas, lon2x, lat2y, colorBando, KM_GRADO, NO_UNIDAD,
    tipoDisparo, vueloDisparo, puntoDisparo, cupulaDe, luzPara, minutosDe, trayectoria, misionesDe, CLASES_AA, CLASES_RADAR,
  };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Replay3DLogica = api;
})(typeof window !== "undefined" ? window : globalThis);

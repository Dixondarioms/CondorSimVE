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

  const api = { limites, proyectar, tamanoKm, unidadesEn, regionDeFoto, zoomPara, teselas, lon2x, lat2y, colorBando, KM_GRADO, NO_UNIDAD };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Replay3DLogica = api;
})(typeof window !== "undefined" ? window : globalThis);

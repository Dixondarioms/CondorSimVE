/* Importar figuras de Google Earth (archivo KML): polígonos, líneas y puntos con su nombre. Lectura por texto (sin
 * DOM), así funciona igual en el navegador y en las pruebas (tests/kml.test.js). En Google Earth: clic derecho sobre
 * la carpeta o el lugar → «Guardar lugar como…» → tipo KML (no KMZ). */
(function (raiz) {
  "use strict";

  const MAX_VERTICES = 60;  // el mismo tope de una zona (engine/zonas.py)

  function desescapar(t) {
    return String(t || "").replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'").replace(/&amp;/g, "&").trim();
  }

  /** "lon,lat[,alt] lon,lat ..." -> [[lat, lon], ...] (descarta lo que no son numeros validos) */
  function coordenadas(texto) {
    const out = [];
    for (const tupla of String(texto || "").trim().split(/\s+/)) {
      const [lon, lat] = tupla.split(",").map(Number);
      if (Number.isFinite(lat) && Number.isFinite(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180) out.push([lat, lon]);
    }
    return out;
  }

  /** Deja a lo sumo `max` puntos, repartidos a lo largo de la figura (siempre el primero y el ultimo). */
  function simplificar(puntos, max = MAX_VERTICES) {
    if (puntos.length <= max) return puntos.slice();
    const out = [];
    for (let i = 0; i < max; i++) out.push(puntos[Math.round(i * (puntos.length - 1) / (max - 1))]);
    return out;
  }

  const bloques = (texto, etiqueta) => [...String(texto).matchAll(new RegExp(String.raw`<(?:\w+:)?${etiqueta}\b[^>]*>([\s\S]*?)</(?:\w+:)?${etiqueta}>`, "g"))].map((m) => m[1]);

  /** Figuras del KML: [{tipo: "poligono"|"linea"|"punto", nombre, puntos: [[lat, lon], ...]}]. */
  function leerKml(texto) {
    const figuras = [];
    for (const pm of bloques(texto, "Placemark")) {
      const nombre = desescapar((bloques(pm, "name")[0] || "")).slice(0, 60);
      for (const poli of bloques(pm, "Polygon")) {
        const exterior = bloques(poli, "outerBoundaryIs")[0] || poli;
        let p = coordenadas(bloques(exterior, "coordinates")[0]);
        if (p.length > 3 && p[0][0] === p[p.length - 1][0] && p[0][1] === p[p.length - 1][1]) p = p.slice(0, -1);
        if (p.length >= 3) figuras.push({ tipo: "poligono", nombre, puntos: simplificar(p) });
      }
      for (const linea of bloques(pm, "LineString")) {
        const p = coordenadas(bloques(linea, "coordinates")[0]);
        if (p.length >= 2) figuras.push({ tipo: "linea", nombre, puntos: simplificar(p, 200) });
      }
      for (const punto of bloques(pm, "Point")) {
        const p = coordenadas(bloques(punto, "coordinates")[0]);
        if (p.length) figuras.push({ tipo: "punto", nombre, puntos: [p[0]] });
      }
    }
    return figuras;
  }

  /** Resumen para el aviso: "3 zonas, 1 línea de fase y 2 puntos de control". */
  function resumen(figuras) {
    const n = { poligono: 0, linea: 0, punto: 0 };
    for (const f of figuras) n[f.tipo] += 1;
    const partes = [];
    if (n.poligono) partes.push(`${n.poligono} zona${n.poligono === 1 ? "" : "s"}`);
    if (n.linea) partes.push(`${n.linea} línea${n.linea === 1 ? "" : "s"} de fase`);
    if (n.punto) partes.push(`${n.punto} punto${n.punto === 1 ? "" : "s"} de control`);
    return partes.length > 1 ? `${partes.slice(0, -1).join(", ")} y ${partes[partes.length - 1]}` : (partes[0] || "ninguna figura");
  }

  const api = { leerKml, simplificar, coordenadas, resumen, MAX_VERTICES };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Kml = api;
})(typeof window !== "undefined" ? window : globalThis);

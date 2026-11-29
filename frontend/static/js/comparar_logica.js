/* Cuentas de la comparacion de dos ejercicios (comparar.html): que indicadores se comparan, si el cambio de A a B
 * es una mejora para el bando, y los trazos de la curva del marcador. Sin DOM; se prueban en
 * tests/comparar.test.js. */
(function (raiz) {
  "use strict";

  // mejor: "mas" (subir es bueno), "menos" (bajar es bueno) o null (solo informativo).
  const INDICADORES = [
    { clave: "puntos", nombre: "Puntos del marcador", mejor: "mas" },
    { clave: "cumplidos_pct", nombre: "Objetivos cumplidos (%)", mejor: "mas" },
    { clave: "dano_infligido", nombre: "Daño causado al enemigo", mejor: "mas" },
    { clave: "destruidas", nombre: "Unidades propias destruidas", mejor: "menos" },
    { clave: "fuerza_perdida", nombre: "Fuerza propia perdida", mejor: "menos" },
    { clave: "fuego_amigo", nombre: "Fuego amigo", mejor: "menos" },
    { clave: "colateral", nombre: "Penalidad por daño colateral", mejor: "menos" },
    { clave: "ordenes_rechazadas", nombre: "Órdenes rechazadas", mejor: "menos" },
    { clave: "combates_iniciados", nombre: "Combates iniciados", mejor: null },
    { clave: "ordenes_emitidas", nombre: "Órdenes emitidas", mejor: null },
    { clave: "misiones", nombre: "Misiones aéreas planificadas", mejor: null },
    { clave: "misiles", nombre: "Misiles disparados", mejor: null },
    { clave: "bombas", nombre: "Bombas lanzadas", mejor: null },
  ];

  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);

  /** Filas de la tabla de un bando: valor en A, en B, diferencia (B - A) y si es mejora, empeora, igual o
   * informativo. */
  function comparar(a, b, bando) {
    const va = (a && a.bandos && a.bandos[bando]) || {}, vb = (b && b.bandos && b.bandos[bando]) || {};
    return INDICADORES.map((ind) => {
      const x = num(va[ind.clave]), y = num(vb[ind.clave]);
      const dif = x === null || y === null ? null : Math.round((y - x) * 10) / 10;
      let veredicto = "neutro";
      if (ind.mejor && dif !== null) veredicto = dif === 0 ? "igual" : (dif > 0) === (ind.mejor === "mas") ? "mejor" : "peor";
      return { clave: ind.clave, nombre: ind.nombre, a: x, b: y, dif, veredicto };
    });
  }

  /** Cuantos indicadores mejoraron y empeoraron de A a B. */
  function balance(filas) {
    return {
      mejor: filas.filter((f) => f.veredicto === "mejor").length,
      peor: filas.filter((f) => f.veredicto === "peor").length,
    };
  }

  /** Numero con separador de miles y a lo sumo un decimal ("—" si falta). */
  function formato(v) {
    if (v === null || v === undefined) return "—";
    return Number(v).toLocaleString("es-VE", { maximumFractionDigits: 1 });
  }

  /** Puntos "x,y" de una polilinea SVG para la curva de un bando, en un cuadro de ancho x alto (con margen). */
  function trazo(curva, bando, maxX, maxY, ancho, alto, margen = 40) {
    if (!curva || !curva.length) return "";
    const ex = (ancho - 2 * margen) / (maxX || 1), ey = (alto - 2 * margen) / (maxY || 1);
    return curva.map((p) => `${(margen + p.x * ex).toFixed(1)},${(alto - margen - (p[bando] || 0) * ey).toFixed(1)}`).join(" ");
  }

  /** Escala comun de las dos curvas: el mayor tiempo y el mayor puntaje (redondeado hacia arriba). */
  function escalaCurvas(curvaA, curvaB, bando) {
    const todas = [...(curvaA || []), ...(curvaB || [])];
    const maxX = Math.max(1, ...todas.map((p) => p.x));
    const maxY = Math.max(10, ...todas.map((p) => p[bando] || 0));
    const paso = Math.pow(10, Math.floor(Math.log10(maxY)));
    return { maxX, maxY: Math.ceil(maxY / paso) * paso };
  }

  const api = { INDICADORES, comparar, balance, formato, trazo, escalaCurvas };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.CompararLogica = api;
})(typeof window !== "undefined" ? window : globalThis);

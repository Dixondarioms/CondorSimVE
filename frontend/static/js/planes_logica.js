/* Cuentas de la pagina de prueba de planes (planes.html): la tabla que compara los planes (con el mejor valor de cada
 * fila marcado) y el color de una probabilidad. Sin DOM; se prueban en tests/planes.test.js. */
(function (raiz) {
  "use strict";

  // clave del resumen (backend/app/planes.py), nombre y si es mejor "mas" o "menos"
  const INDICADORES = [
    { clave: "exito_pct", nombre: "Éxito (todos los objetivos)", mejor: "mas", sufijo: " %", simple: true },
    { clave: "puntos", nombre: "Puntos propios", mejor: "mas" },
    { clave: "puntos_enemigo", nombre: "Puntos del enemigo", mejor: "menos" },
    { clave: "aeronaves_perdidas", nombre: "Aeronaves propias perdidas", mejor: "menos", dec: 1 },
    { clave: "unidades_destruidas", nombre: "Unidades propias destruidas", mejor: "menos", dec: 1 },
    { clave: "enemigo_aeronaves_perdidas", nombre: "Aeronaves enemigas derribadas", mejor: "mas", dec: 1 },
    { clave: "enemigo_unidades_destruidas", nombre: "Unidades enemigas destruidas", mejor: "mas", dec: 1 },
    { clave: "fuego_amigo_pct", nombre: "Corridas con fuego amigo", mejor: "menos", sufijo: " %", simple: true },
  ];

  const num = (v, dec = 0) =>
    v === null || v === undefined || Number.isNaN(Number(v)) ? "—"
      : Number(v).toLocaleString("es-VE", { maximumFractionDigits: dec, minimumFractionDigits: 0 });

  /** Valor comparable de un indicador en el resumen de un plan (la media si tiene rango). */
  function valor(plan, ind) {
    const x = plan ? plan[ind.clave] : null;
    if (x === null || x === undefined) return null;
    return ind.simple ? Number(x) : Number(x.media);
  }

  /** Filas de la tabla: [{nombre, celdas: [{texto, rango, mejor}]}]. Con un solo plan no se marca ninguno. */
  function filasComparacion(planes) {
    const conDatos = (planes || []).filter((p) => p && p.corridas);
    return INDICADORES.filter((ind) => conDatos.some((p) => valor(p, ind) !== null)).map((ind) => {
      const vals = (planes || []).map((p) => (p && p.corridas ? valor(p, ind) : null));
      const validos = vals.filter((v) => v !== null);
      const objetivo = validos.length ? (ind.mejor === "mas" ? Math.max(...validos) : Math.min(...validos)) : null;
      const todosIguales = validos.every((v) => v === validos[0]);
      return {
        nombre: ind.nombre,
        celdas: (planes || []).map((p, k) => {
          const v = vals[k];
          const x = p ? p[ind.clave] : null;
          const rango = !ind.simple && x && x.min !== x.max ? `${num(x.min, ind.dec)}–${num(x.max, ind.dec)}` : "";
          return {
            texto: v === null ? "—" : `${num(v, ind.dec)}${ind.sufijo || ""}`,
            rango,
            mejor: conDatos.length > 1 && !todosIguales && v !== null && v === objetivo,
          };
        }),
      };
    });
  }

  /** Color de una probabilidad de exito: verde desde 80 %, ambar desde 50 %, rojo debajo. */
  function colorProb(p) {
    if (p === null || p === undefined) return "#8c998d";
    return p >= 80 ? "#6fcf7f" : p >= 50 ? "#f0b72f" : "#ff7b72";
  }

  /** Texto del avance: "Simulación 4 de 15 · 1 min 20 s". */
  function textoAvance(d) {
    const s = Math.max(0, Math.round(d.segundos || 0));
    const t = s >= 60 ? `${Math.floor(s / 60)} min ${s % 60} s` : `${s} s`;
    return `Simulación ${Math.min(d.hecho || 0, d.total || 0)} de ${d.total || 0} · ${t}`;
  }

  const api = { INDICADORES, filasComparacion, colorProb, textoAvance, num };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.PlanesLogica = api;
})(typeof window !== "undefined" ? window : globalThis);

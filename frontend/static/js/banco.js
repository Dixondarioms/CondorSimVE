/* Pagina del banco de pruebas de realismo (banco.html): lanza la prueba (POST /api/banco), sigue su avance y muestra
 * por bando la media y el rango de las perdidas, con la lectura por hora (ver backend/app/banco.py). */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  let sondeo = null;

  function aviso(texto) {
    $("aviso").hidden = !texto;
    $("aviso").textContent = texto || "";
  }

  async function pedir(url, opciones = {}) {
    const r = await fetch(url, { credentials: "same-origin", headers: { "Content-Type": "application/json" }, ...opciones });
    let datos = null;
    try { datos = await r.json(); } catch (_) { /* sin cuerpo */ }
    if (!r.ok) throw new Error((datos && datos.detail) || `Error ${r.status}`);
    return datos;
  }

  function el(tag, props = {}, ...hijos) {
    const e = document.createElement(tag);
    Object.assign(e, props);
    for (const h of hijos) if (h != null) e.append(h);
    return e;
  }

  const num = (v, dec = 0) => (v == null ? "—" : Number(v).toLocaleString("es-VE", { maximumFractionDigits: dec }));
  const NIVEL = { creible: "creíble", alto: "alto", "muy alto": "muy alto" };

  /** Fila: indicador, media y rango (min–max) de una clave del resumen. */
  function fila(resumen, clave, nombre, sufijo = "", dec = 1) {
    const x = resumen[clave];
    if (!x) return null;
    const rango = x.min === x.max ? "" : `${num(x.min, dec)}–${num(x.max, dec)}${sufijo}`;
    return el("tr", {}, el("td", { textContent: nombre }), el("td", { textContent: `${num(x.media, dec)}${sufijo}` }),
      el("td", { className: "rango", textContent: rango }));
  }

  function etiquetaNivel(lec) {
    return el("span", { className: `nivel ${lec.nivel.replace(" ", "-")}`, textContent: `${num(lec.por_hora, 1)} %/h · ${NIVEL[lec.nivel]}` });
  }

  function dibujar(datos) {
    const caja = $("bandos");
    caja.textContent = "";
    const r = datos.resumen || {};
    if (!Object.keys(r).length) return;
    for (const [b, nombre] of [["azul", "Bando azul"], ["rojo", "Bando rojo"]]) {
      const cuerpo = el("tbody");
      const filas = [
        fila(r, `${b}.aeronaves`, "Aeronaves al empezar", "", 0),
        fila(r, `${b}.aeronaves_perdidas`, "Aeronaves perdidas"),
        fila(r, `${b}.aeronaves_perdidas_pct`, "Aeronaves perdidas (% del total)", " %"),
        fila(r, `${b}.por_aire_aire`, "… en combate aire-aire"),
        fila(r, `${b}.por_antiaerea`, "… por la antiaérea"),
        fila(r, `${b}.grupos_destruidos`, "Grupos aéreos destruidos", "", 1),
        r[`${b}.tierra.unidades`] && r[`${b}.tierra.unidades`].media ? fila(r, `${b}.tierra.fuerza_perdida_pct`, "Tierra: fuerza perdida", " %") : null,
        r[`${b}.tierra.unidades`] && r[`${b}.tierra.unidades`].media ? fila(r, `${b}.tierra.destruidas`, "Tierra: unidades destruidas") : null,
        r[`${b}.naval.unidades`] && r[`${b}.naval.unidades`].media ? fila(r, `${b}.naval.fuerza_perdida_pct`, "Buques: fuerza perdida", " %") : null,
        r[`${b}.naval.unidades`] && r[`${b}.naval.unidades`].media ? fila(r, `${b}.naval.destruidas`, "Buques destruidos") : null,
        fila(r, `${b}.objetivos_cumplidos`, `Objetivos cumplidos (de ${num((r[`${b}.objetivos`] || {}).media)})`),
        fila(r, `${b}.puntos`, "Puntos del marcador"),
      ];
      for (const f of filas) if (f) cuerpo.append(f);
      const lec = (datos.lectura || {})[b] || {};
      const lectura = el("div", { className: "lectura" });
      for (const [tipo, titulo] of [["aeronaves", "Aeronaves"], ["tierra", "Tierra"], ["naval", "Buques"]]) {
        if (!lec[tipo]) continue;
        lectura.append(el("div", {}, `${titulo}: `, etiquetaNivel(lec[tipo]),
          lec[tipo].pocas ? el("span", { className: "rango", textContent: " · son pocas: una sola pérdida pesa mucho en el porcentaje" }) : null));
      }
      caja.append(el("section", { className: "tarjeta" },
        el("h2", { className: b, textContent: nombre }),
        el("table", {}, el("thead", {}, el("tr", {}, el("th", { textContent: "Indicador" }), el("th", { textContent: "Promedio" }),
          el("th", { textContent: "Rango" }))), cuerpo),
        lectura));
    }
  }

  function mostrar(datos) {
    const corriendo = datos.estado === "corriendo";
    $("btn-correr").disabled = corriendo;
    $("btn-cancelar").disabled = !corriendo;
    const p = datos.parametros || {};
    const titulo = p.nombre ? `«${p.nombre}» · ${num(p.horas, 2)} h · nivel ${p.nivel} · ${p.azar ? "con azar" : "sin azar"}` : "";
    const avance = $("avance");
    avance.hidden = datos.estado === "ninguna";
    avance.textContent = "";
    if (datos.estado === "corriendo") {
      const pct = datos.total ? (100 * datos.hecho) / datos.total : 0;
      avance.append(`Corriendo ${titulo}: ${datos.hecho} de ${datos.total} corridas listas (${Math.round((datos.segundos || 0) / 60)} min)…`,
        el("div", { className: "barra" }, el("span", { style: `width:${Math.max(4, pct)}%` })));
    } else if (datos.estado === "listo") {
      avance.textContent = `Resultado de ${titulo}: ${datos.hecho} corrida(s).`;
    } else if (datos.estado === "error") {
      avance.textContent = `La prueba no terminó: ${datos.error || "error"}`;
    }
    dibujar(datos);
    clearTimeout(sondeo);
    if (corriendo) sondeo = setTimeout(actualizar, 3000);
  }

  async function actualizar() {
    try {
      mostrar(await pedir("/api/banco"));
    } catch (e) {
      aviso(`No se pudo leer la prueba: ${e.message}`);
    }
  }

  async function correr() {
    aviso("");
    const [tipo, id] = $("origen").value.split(":");
    const cuerpo = { horas: Number($("horas").value), repeticiones: Number($("repeticiones").value), nivel: $("nivel").value,
      azar: $("azar").checked, ...(tipo === "p" ? { plantilla: id } : { escenario_id: Number(id) }) };
    try {
      await pedir("/api/banco", { method: "POST", body: JSON.stringify(cuerpo) });
      actualizar();
    } catch (e) {
      aviso(e.message);
    }
  }

  async function iniciar() {
    let plantillas = [], escenarios = [];
    try {
      [plantillas, escenarios] = await Promise.all([pedir("/api/plantillas").then((d) => d.plantillas),
        pedir("/api/escenarios").catch(() => [])]);
    } catch (e) {
      return aviso(`No se pudo cargar la lista: ${e.message}. Entre al Cóndor como instructor e intente de nuevo.`);
    }
    const sel = $("origen");
    const g1 = el("optgroup", { label: "Plantillas" });
    for (const p of plantillas.sort((a, b) => a.nombre.localeCompare(b.nombre, "es"))) g1.append(el("option", { value: `p:${p.id}`, textContent: p.nombre }));
    const g2 = el("optgroup", { label: "Ejercicios (tal como están ahora)" });
    for (const e of escenarios.sort((a, b) => b.id - a.id)) g2.append(el("option", { value: `e:${e.id}`, textContent: `${e.nombre} (n.º ${e.id})` }));
    sel.append(g1);
    if (escenarios.length) sel.append(g2);
    const q = new URLSearchParams(location.search);
    if (q.get("escenario")) sel.value = `e:${q.get("escenario")}`;
    $("btn-correr").addEventListener("click", correr);
    $("btn-cancelar").addEventListener("click", async () => {
      await pedir("/api/banco", { method: "DELETE" }).catch(() => null);
      actualizar();
    });
    actualizar();
  }

  iniciar();
})();

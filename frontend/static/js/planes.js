/* Pagina de prueba de planes (planes.html?escenario=ID&bando=azul): elige los planes del bando (el ejercicio y sus
 * ensayos de F/A), lanza la prueba (POST /api/planes), sigue su avance y muestra la comparacion, las recomendaciones y
 * el detalle de cada plan (ver backend/app/planes.py). Las cuentas estan en planes_logica.js. */
(function () {
  "use strict";
  const L = window.PlanesLogica;
  const $ = (id) => document.getElementById(id);
  const params = new URLSearchParams(location.search);
  const escenarioId = Number(params.get("escenario")) || null;
  let opciones = null;
  let sondeo = null;

  function aviso(texto) {
    $("aviso").hidden = !texto;
    $("aviso").textContent = texto || "";
  }

  async function pedir(url, opc = {}) {
    const r = await fetch(url, { credentials: "same-origin", headers: { "Content-Type": "application/json" }, ...opc });
    let datos = null;
    try { datos = await r.json(); } catch (_) { /* sin cuerpo */ }
    if (!r.ok) throw new Error((datos && datos.detail) || `Error ${r.status}`);
    return datos;
  }

  function el(tag, props = {}, ...hijos) {
    const e = document.createElement(tag);
    Object.assign(e, props);
    for (const h of hijos) if (h !== null && h !== undefined && h !== false) e.append(h);
    return e;
  }

  // ---------------------------------------------------------------- formulario
  function llenarPlanes() {
    const b = $("bando").value;
    const lista = (opciones && opciones.bandos[b]) || [];
    const caja = $("planes-elegir");
    caja.replaceChildren(el("span", { textContent: "Planes a probar (hasta 3)", style: "font-size:11px;letter-spacing:.12em;color:var(--texto-sec);text-transform:uppercase" }));
    lista.forEach((p, k) => {
      const chk = el("input", { type: "checkbox", value: String(p.id), checked: lista.length === 1 ? k === 0 : k >= 1 && k <= 3 });
      chk.addEventListener("change", limitar);
      caja.append(el("label", {}, chk, el("span", { textContent: p.fa ? `${p.fa}` : p.nombre, title: p.nombre })));
    });
    if (lista.length === 1) {
      caja.append(el("span", { className: "vacio", textContent: "Todavía no hay ensayos de F/A de este bando: créelos en la pestaña TIEM para comparar varios planes." }));
    }
    limitar();
  }

  function elegidos() {
    return [...$("planes-elegir").querySelectorAll("input:checked")].map((c) => Number(c.value));
  }

  function limitar() {
    const max = (opciones && opciones.limites.planes) || 3;
    const n = elegidos().length;
    for (const c of $("planes-elegir").querySelectorAll("input")) c.disabled = !c.checked && n >= max;
    $("btn-probar").disabled = n === 0 || !!sondeo;
  }

  async function cargarOpciones() {
    if (!escenarioId) {
      aviso("Abra esta página desde un ejercicio (botón «Probar planes»).");
      $("btn-probar").disabled = true;
      return;
    }
    opciones = await pedir(`/api/planes/opciones?escenario_id=${escenarioId}`);
    let nombre = "Cóndor";
    try { nombre = (await pedir("/api/perfil")).nombre || nombre; } catch (_) { /* nombre por defecto */ }
    $("titulo-escenario").textContent = `· ${opciones.escenario.nombre}`;
    document.title = `${nombre} · Planes · ${opciones.escenario.nombre}`;
    const bandos = Object.keys(opciones.bandos);
    if (!bandos.length) {
      aviso("Su puesto no puede probar planes: lo hacen el director y, de su bando, el Comandante, el JEM, la A-3, la A-3 D/A o la A-2.");
      $("btn-probar").disabled = true;
      return;
    }
    $("bando").replaceChildren(...bandos.map((b) => new Option(`Bando ${b}`, b)));
    const pedido = params.get("bando");
    if (pedido && bandos.includes(pedido)) $("bando").value = pedido;
    llenarPlanes();
  }

  // ---------------------------------------------------------------- resultados
  function tablaComparacion(d) {
    const rec = d.recomendacion || {};
    const filas = L.filasComparacion(d.planes);
    const cab = el("tr", {}, el("th", { textContent: "Indicador (promedio)" }),
      ...d.planes.map((p, k) => el("th", { textContent: p.nombre + (k === rec.mejor && d.planes.length > 1 ? " ★" : ""),
        className: k === rec.mejor && d.planes.length > 1 ? "recomendado" : "" })));
    const cuerpo = el("tbody", {}, ...filas.map((f) => el("tr", {}, el("td", { textContent: f.nombre }),
      ...f.celdas.map((c) => el("td", { className: `num${c.mejor ? " mejor" : ""}` },
        c.texto, c.rango ? el("span", { className: "rango", textContent: c.rango }) : null)))));
    return el("table", {}, el("thead", {}, cab), cuerpo);
  }

  function barraProb(nombre, p, extra) {
    const b = el("div", { className: "b" }, el("span", { style: `width:${Math.max(0, Math.min(100, p))}%;background:${L.colorProb(p)}` }));
    return el("div", { className: "prob", title: extra || "" }, el("span", { textContent: nombre }), b,
      el("span", { className: "p", textContent: `${p} %` }));
  }

  function tarjetaPlan(p, recs, recomendado) {
    const t = el("div", { className: "tarjeta plan" });
    t.append(el("h2", {}, el("span", { textContent: p.nombre }),
      recomendado ? el("span", { className: "marca", textContent: "Recomendado" }) : null));
    if (!p.corridas) {
      t.append(el("p", { className: "vacio", textContent: "Sin resultados." }));
      return t;
    }
    t.append(el("p", { className: "vacio",
      textContent: `${p.corridas} simulaciones · confianza ${p.confianza} · ${L.num(p.horas.media, 1)} h simuladas cada una` }));
    t.append(el("h3", { textContent: "Recomendaciones" }));
    const ul = el("ul", { className: "recs" });
    for (const r of recs || []) {
      ul.append(el("li", { className: r.nivel }, r.texto, r.por_que ? el("span", { className: "por-que", textContent: r.por_que }) : null));
    }
    if (!(recs || []).length) ul.append(el("li", { className: "bien", textContent: "Sin observaciones." }));
    t.append(ul);
    if (p.objetivos && p.objetivos.length) {
      t.append(el("h3", { textContent: "Probabilidad de lograr cada objetivo" }));
      for (const o of p.objetivos) t.append(barraProb(o.nombre, o.cumplido_pct,
        `Fallido en el ${o.fallido_pct} %${o.en_curso_pct ? ` · en curso al cierre en el ${o.en_curso_pct} %` : ""}`));
    }
    const pe = p.por_enemigo || {};
    if (Object.keys(pe).length > 1) {
      t.append(el("h3", { textContent: "Éxito según la conducta del enemigo" }));
      const nombres = { prudente: "Enemigo prudente", normal: "Enemigo normal", agresiva: "Enemigo agresivo" };
      for (const k of ["prudente", "normal", "agresiva"]) if (pe[k]) t.append(barraProb(`${nombres[k]} (${pe[k].corridas})`, pe[k].exito_pct));
    }
    if (p.amenazas && p.amenazas.length) {
      t.append(el("h3", { textContent: "Qué causó las pérdidas propias" }));
      t.append(el("table", {}, el("thead", {}, el("tr", {}, el("th", { textContent: "Amenaza enemiga" }),
        el("th", { textContent: "Aeronaves" }), el("th", { textContent: "Unidades" }), el("th", { textContent: "Parte" }))),
        el("tbody", {}, ...p.amenazas.map((a) => el("tr", {}, el("td", { textContent: a.nombre }),
          el("td", { className: "num", textContent: L.num(a.aeronaves, 1) }),
          el("td", { className: "num", textContent: L.num(a.unidades, 1) }),
          el("td", { className: "num", textContent: `${a.parte_pct} %` }))))));
    }
    if (p.misiones && p.misiones.length) {
      t.append(el("h3", { textContent: "Misiones aéreas del plan" }));
      t.append(el("table", {}, el("thead", {}, el("tr", {}, el("th", { textContent: "Misión" }),
        el("th", { textContent: "Cumplida" }), el("th", { textContent: "Aeronaves perdidas" }), el("th", { textContent: "Si falla" }))),
        el("tbody", {}, ...p.misiones.map((m) => el("tr", {}, el("td", { textContent: `${m.nombre} (${m.rol})` }),
          el("td", { className: "num", textContent: `${m.cumplida_pct} %` }),
          el("td", { className: "num", textContent: L.num(m.aeronaves_perdidas, 1) }),
          el("td", { textContent: m.motivo || "—" }))))));
    }
    return t;
  }

  function mostrar(d) {
    const caja = $("resultado");
    caja.replaceChildren();
    $("btn-imprimir").hidden = !(d.planes && d.planes.some((p) => p.corridas));
    if (d.errores && d.errores.length) aviso(`No se pudo terminar: ${d.errores.join(" · ")}`);
    if (!d.planes || !d.planes.some((p) => p.corridas)) return;
    const rec = d.recomendacion || { general: [], por_plan: [] };
    const listo = d.estado !== "corriendo";
    const par = d.parametros || {};
    const enemigo = { variado: "variada", prudente: "prudente", normal: "normal", agresiva: "agresiva" }[par.enemigo] || par.enemigo;
    const v = el("div", { className: "tarjeta veredicto" }, el("h2", { textContent: listo ? "Recomendación" : "Resultados parciales" }));
    rec.general.forEach((g, k) => v.append(el("p", { className: k === 0 ? "principal" : "", textContent: g })));
    v.append(el("p", { className: "vacio",
      textContent: `Bando ${par.bando} · ${L.num(par.horas, 2)} h simuladas · ${par.repeticiones} simulaciones por plan · conducta del enemigo ${enemigo}` }));
    caja.append(v);
    if (d.planes.length > 1) caja.append(el("div", { className: "tarjeta" }, el("h2", { textContent: "Comparación de los planes" }), tablaComparacion(d)));
    const grilla = el("div", { className: "planes" });
    d.planes.forEach((p, k) => grilla.append(tarjetaPlan(p, rec.por_plan[k], d.planes.length > 1 && k === rec.mejor && listo)));
    caja.append(grilla);
  }

  // ---------------------------------------------------------------- prueba
  function avance(d) {
    const corre = d.estado === "corriendo";
    $("avance").hidden = !corre;
    if (corre) {
      const pct = d.total ? Math.round((100 * (d.hecho || 0)) / d.total) : 0;
      $("avance").replaceChildren(el("span", { textContent: L.textoAvance(d) }),
        el("div", { className: "barra" }, el("span", { style: `width:${pct}%` })));
    }
    $("btn-cancelar").disabled = !corre;
    $("btn-probar").disabled = corre || !elegidos().length;
  }

  async function consultar() {
    try {
      const d = await pedir("/api/planes");
      if (d.estado === "ninguna") { detener(); avance(d); return; }
      if (opciones && d.parametros && d.parametros.escenario_id !== opciones.escenario.id) {
        if (d.estado === "corriendo") aviso(`Hay una prueba de planes de otro ejercicio en curso («${d.parametros.escenario}»): espere a que termine.`);
        avance(d);
        if (d.estado !== "corriendo") detener();
        return;
      }
      avance(d);
      mostrar(d);
      if (d.estado !== "corriendo") detener();
    } catch (e) {
      aviso(e.message);
      detener();
    }
  }

  function detener() {
    if (sondeo) clearInterval(sondeo);
    sondeo = null;
    limitar();
  }

  async function probar() {
    aviso("");
    try {
      const d = await pedir("/api/planes", { method: "POST", body: JSON.stringify({
        escenario_id: opciones.escenario.id, bando: $("bando").value, planes: elegidos(),
        horas: Number($("horas").value), repeticiones: Number($("repeticiones").value), enemigo: $("enemigo").value,
      }) });
      $("resultado").replaceChildren();
      avance(d);
      if (!sondeo) sondeo = setInterval(consultar, 2000);
    } catch (e) {
      aviso(e.message);
    }
  }

  $("bando").addEventListener("change", llenarPlanes);
  $("btn-probar").addEventListener("click", probar);
  $("btn-cancelar").addEventListener("click", async () => {
    try { await pedir("/api/planes", { method: "DELETE" }); } catch (e) { aviso(e.message); }
    consultar();
  });
  $("btn-imprimir").addEventListener("click", () => window.print());

  cargarOpciones().then(() => {
    consultar();
    sondeo = setInterval(consultar, 2000);
  }).catch((e) => aviso(e.message));
})();

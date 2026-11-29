/* Pagina «Comparar dos ejercicios» (comparar.html?a=ID&b=ID): pide /api/escenarios/{a}/aar/comparar/{b} y arma, por
 * bando, la tabla de indicadores con el cambio de A a B y la curva del marcador de los dos ejercicios. Las cuentas
 * estan en comparar_logica.js. */
(function () {
  "use strict";
  const C = window.CompararLogica;
  const $ = (id) => document.getElementById(id);
  const NS = "http://www.w3.org/2000/svg";
  const BANDOS = [["azul", "Bando azul", "#60a5fa"], ["rojo", "Bando rojo", "#f87171"]];
  const PERDIDAS = ["Aeronaves", "Buques", "Unidades de tierra", "Instalaciones"];

  function aviso(texto) {
    $("aviso").hidden = !texto;
    $("aviso").textContent = texto || "";
  }

  async function json(url) {
    const r = await fetch(url, { credentials: "same-origin" });
    if (!r.ok) {
      let d = "";
      try { d = (await r.json()).detail; } catch (_) { /* sin detalle */ }
      throw new Error(d || `Error ${r.status}`);
    }
    return r.json();
  }

  function el(tag, props = {}, ...hijos) {
    const e = document.createElement(tag);
    Object.assign(e, props);
    for (const h of hijos) if (h != null) e.append(h);
    return e;
  }
  function svg(tag, attrs = {}) {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
    return e;
  }

  // la flecha dice si la cifra subio o bajo; el color, si eso es bueno (verde) o malo (rojo) para el bando
  const flecha = (dif) => (dif > 0 ? "▲" : dif < 0 ? "▼" : "=");

  function tabla(filas) {
    const cuerpo = el("tbody");
    for (const f of filas) {
      const signo = f.dif > 0 ? "+" : "";
      cuerpo.append(el("tr", {},
        el("td", { textContent: f.nombre }),
        el("td", { textContent: C.formato(f.a) }),
        el("td", { textContent: C.formato(f.b) }),
        el("td", { className: f.veredicto, textContent: f.dif === null ? "—" : `${flecha(f.dif)} ${signo}${C.formato(f.dif)}`,
          title: { mejor: "Mejoró de A a B", peor: "Empeoró de A a B", igual: "Igual", neutro: "Informativo" }[f.veredicto] })));
    }
    return el("table", {},
      el("thead", {}, el("tr", {}, el("th", { textContent: "Indicador" }), el("th", { textContent: "A" }), el("th", { textContent: "B" }),
        el("th", { textContent: "Cambio" }))),
      cuerpo);
  }

  function curva(a, b, bando, color) {
    const W = 560, H = 240, M = 40;
    const { maxX, maxY } = C.escalaCurvas(a.curva, b.curva, bando);
    const s = svg("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": `Puntos del bando ${bando} a lo largo del ejercicio` });
    for (let k = 0; k <= 4; k++) {  // lineas guia
      const y = H - M - (k / 4) * (H - 2 * M);
      s.append(svg("line", { x1: M, x2: W - M, y1: y, y2: y, stroke: "#30363d" }));
      const t = svg("text", { x: M - 6, y: y + 4, fill: "#8b949e", "font-size": 11, "text-anchor": "end" });
      t.textContent = C.formato((maxY * k) / 4);
      s.append(t);
    }
    const unidad = a.escenario.tiempo_real && b.escenario.tiempo_real ? "min" : "turnos";
    const fin = svg("text", { x: W - M, y: H - M + 16, fill: "#8b949e", "font-size": 11, "text-anchor": "end" });
    fin.textContent = `${C.formato(maxX)} ${unidad}`;
    const ini = svg("text", { x: M, y: H - M + 16, fill: "#8b949e", "font-size": 11 });
    ini.textContent = "inicio";
    s.append(ini, fin);
    s.append(svg("polyline", { points: C.trazo(a.curva, bando, maxX, maxY, W, H, M), fill: "none", stroke: color, "stroke-width": 2.5 }));
    s.append(svg("polyline", { points: C.trazo(b.curva, bando, maxX, maxY, W, H, M), fill: "none", stroke: color, "stroke-width": 2.5, "stroke-dasharray": "7 5", opacity: 0.9 }));
    return s;
  }

  function perdidas(a, b, bando) {
    const pa = a.bandos[bando].perdidas || {}, pb = b.bandos[bando].perdidas || {};
    const partes = PERDIDAS.filter((k) => pa[k] || pb[k]).map((k) => `${k}: ${C.formato(pa[k] || 0)} → ${C.formato(pb[k] || 0)}`);
    return partes.length ? el("div", { className: "perdidas", textContent: `Pérdidas (A → B): ${partes.join(" · ")}` }) : null;
  }

  function dibujar(datos) {
    const caja = $("bandos");
    caja.textContent = "";
    const fin = (d) => (d.curva.length ? d.curva[d.curva.length - 1].x : 0);
    const [fa, fb] = [fin(datos.a), fin(datos.b)];
    const unidad = datos.a.escenario.tiempo_real && datos.b.escenario.tiempo_real ? "min" : "turnos";
    if (fa && fb && Math.abs(fa - fb) / Math.max(fa, fb) > 0.1) {
      aviso(`Atención: A duró ${C.formato(fa)} ${unidad} y B ${C.formato(fb)} ${unidad}. Las cifras totales dependen de la duración; compare también las curvas en el mismo momento.`);
    }
    for (const [bando, nombre, color] of BANDOS) {
      const filas = C.comparar(datos.a, datos.b, bando);
      const bal = C.balance(filas);
      caja.append(el("section", { className: "tarjeta" },
        el("h2", { className: bando, textContent: nombre }),
        el("div", { className: "balance", textContent: `De A a B: ${bal.mejor} indicador(es) mejoraron y ${bal.peor} empeoraron.` }),
        tabla(filas),
        perdidas(datos.a, datos.b, bando),
        curva(datos.a, datos.b, bando, color),
        el("div", { className: "leyenda", textContent: `Línea continua: A (${datos.a.escenario.nombre}) · punteada: B (${datos.b.escenario.nombre})` })));
    }
  }

  async function cargar() {
    const a = $("sel-a").value, b = $("sel-b").value;
    history.replaceState(null, "", `?a=${a}&b=${b}`);
    if (!a || !b) return aviso("Elija los dos ejercicios.");
    if (a === b) {
      $("bandos").textContent = "";
      return aviso("Elija dos ejercicios distintos.");
    }
    aviso("Calculando…");
    try {
      const datos = await json(`/api/escenarios/${a}/aar/comparar/${b}`);
      aviso("");
      dibujar(datos);
    } catch (e) {
      $("bandos").textContent = "";
      aviso(`No se pudo comparar: ${e.message}`);
    }
  }

  async function iniciar() {
    const q = new URLSearchParams(location.search);
    let lista;
    try {
      lista = await json("/api/escenarios");
    } catch (e) {
      return aviso(`No se pudo cargar la lista de ejercicios: ${e.message}. Entre al Cóndor e intente de nuevo.`);
    }
    lista.sort((x, y) => y.id - x.id);
    for (const sel of [$("sel-a"), $("sel-b")]) {
      sel.append(el("option", { value: "", textContent: "— elegir —" }));
      for (const e of lista) sel.append(el("option", { value: String(e.id), textContent: `${e.nombre} (n.º ${e.id}${e.estado === "finalizado" ? ", finalizado" : ""})` }));
    }
    const a = q.get("a") || "", b = q.get("b") || (lista.find((e) => String(e.id) !== a) || {}).id || "";
    $("sel-a").value = a;
    $("sel-b").value = String(b);
    $("sel-a").addEventListener("change", cargar);
    $("sel-b").addEventListener("change", cargar);
    $("btn-cambiar").addEventListener("click", () => {
      [$("sel-a").value, $("sel-b").value] = [$("sel-b").value, $("sel-a").value];
      cargar();
    });
    cargar();
  }

  iniciar();
})();

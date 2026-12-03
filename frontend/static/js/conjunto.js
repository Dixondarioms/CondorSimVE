/* Pestaña CONJUNTO: operaciones conjuntas de la FANB. Un cuadro de MANDO bajo la Comandancia en Jefe (tipo de operación,
 * intención, reglas y el cometido de cada componente: en conjunto o por su cuenta) y un apartado propio para cada
 * componente (Ejército, Armada, Aviación, Guardia Nacional y Milicia Bolivariana) con sus unidades agrupadas por familia.
 * Al mirar el bando rojo muestra la organización del adversario, que es otra (fuerzas terrestres, navales y aéreas
 * adversarias, irregulares y delincuencia organizada). El componente de cada unidad lo calcula el servidor
 * (backend/app/engine/componentes.py) y el plan, backend/app/engine/operaciones.py.
 * Funciones puras (se prueban con Node) y el dibujo de la pestaña, que app.js llama en cada estado nuevo. */
(function (raiz) {
  "use strict";

  const ESC = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ESC[c]);

  const FIJAS = new Set(["base", "infraestructura"]);
  const INFRA = ["termoelectrica", "hidroelectrica", "refineria", "centro_comunicaciones", "puente"];
  const UMBRAL_FUERZA = 40;
  const UMBRAL_LOGISTICA = 25;

  const media = (xs) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : null);
  const pct = (v) => (v === null || v === undefined ? "—" : `${Math.round(v)}%`);

  /** Resumen de las unidades de un componente (activas = en juego, sin destruidas ni replegadas). */
  function resumir(unidades) {
    const activas = unidades.filter((u) => u.estado === "activa");
    const moviles = activas.filter((u) => u.tipo !== "base");
    return {
      total: unidades.length,
      activas: activas.length,
      destruidas: unidades.filter((u) => u.estado === "destruida").length,
      fuerza: media(activas.map((u) => u.fuerza)),
      combustible: media(moviles.filter((u) => u.combustible != null).map((u) => u.combustible)),
      municion: media(moviles.filter((u) => u.municion != null).map((u) => u.municion)),
      personal: activas.reduce((s, u) => s + (u.personal_actual || 0), 0),
      aeronaves: activas.filter((u) => u.tipo === "aerea").reduce((s, u) => s + (u.aeronaves || 1), 0),
      aeronavesEnTierra: activas.filter((u) => u.tipo === "aerea" && u.en_tierra).reduce((s, u) => s + (u.aeronaves || 1), 0),
      alertas: alertasDe(activas),
    };
  }

  /** Unidades que piden atencion: poca fuerza, poco combustible o poca municion. */
  function alertasDe(activas) {
    const salida = [];
    for (const u of activas) {
      if (u.fuerza !== null && u.fuerza < UMBRAL_FUERZA) salida.push({ unidad: u, motivo: `fuerza ${Math.round(u.fuerza)}%` });
      if (u.tipo !== "base" && !u.en_tierra && u.combustible != null && u.combustible < UMBRAL_LOGISTICA) {
        salida.push({ unidad: u, motivo: `combustible ${Math.round(u.combustible)}%` });
      }
      if (u.tipo !== "base" && u.municion != null && u.municion < UMBRAL_LOGISTICA && u.clase !== "transporte") {
        salida.push({ unidad: u, motivo: `munición ${Math.round(u.municion)}%` });
      }
    }
    return salida;
  }

  /** Agrupa las unidades de un componente por familia, en el orden de la definicion. */
  function agruparPorFamilia(comp, unidades) {
    const grupos = (comp.familias || []).map((f) => ({
      id: f.id, nombre: f.nombre, unidades: unidades.filter((u) => f.clases.includes(u.clase)),
    }));
    const conocidas = new Set((comp.familias || []).flatMap((f) => f.clases));
    const otras = unidades.filter((u) => !conocidas.has(u.clase));
    if (otras.length) grupos.push({ id: "otras", nombre: "Otras unidades", unidades: otras });
    return grupos.filter((g) => g.unidades.length);
  }

  /** Datos propios de cada componente que se destacan en su apartado: [[titulo, valor]]. */
  function datosEspeciales(compId, unidades, r) {
    const activas = unidades.filter((u) => u.estado === "activa");
    const cuenta = (f) => activas.filter(f).length;
    const deClases = (...cs) => cuenta((u) => cs.includes(u.clase));
    switch (compId) {
      case "aviacion": case "adv_aereo":
        return [["Aeronaves", `${r.aeronaves} (${r.aeronavesEnTierra} en tierra)`],
          ["Bases aéreas", String(deClases("base_aerea", "punto_recobre"))],
          ["Grupos de combate", String(deClases("caza", "ataque"))]];
      case "codai":
        return [["Grupos de vigilancia y control", String(deClases("radar", "alerta_temprana"))],
          ["Brigadas y baterías antiaéreas", String(deClases("antiaerea", "antiaerea_portatil", "artilleria_antiaerea"))],
          ["Interceptores asignados", `${activas.filter((u) => u.tipo === "aerea" && ["caza", "ataque"].includes(u.clase)).reduce((s, u) => s + (u.aeronaves || 1), 0)}`]];
      case "armada": case "adv_naval":
        return [["Buques", String(cuenta((u) => u.tipo === "naval"))],
          ["Infantería de marina", String(cuenta((u) => u.tipo === "terrestre"))],
          ["Puertos", String(deClases("puerto"))]];
      case "ejercito": case "adv_terrestre":
        return [["Unidades de maniobra", String(deClases("infanteria", "blindado", "paracaidistas", "reconocimiento"))],
          ["Fuego y apoyo", String(deClases("artilleria", "ingenieros", "guerra_electronica", ...(compId === "adv_terrestre" ? ["antiaerea", "antiaerea_portatil"] : [])))],
          ["Logística", String(deClases("transporte", "deposito"))]];
      case "gnb": {
        const infra = activas.filter((u) => INFRA.includes(u.clase));
        return [["Unidades de seguridad", String(deClases("gnb_seguridad"))],
          ["Infraestructura resguardada", `${infra.length}`],
          ["Estado de la infraestructura", pct(media(infra.map((u) => u.fuerza)))]];
      }
      case "milicia":
        return [["Batallones y compañías", String(activas.length)], ["Localidades guarnecidas", String(activas.length)],
          ["Efectivos", r.personal ? String(r.personal) : "—"]];
      case "irregular":
        return [["Columnas y células", String(deClases("columna_irregular", "celula_urbana"))],
          ["Campamentos", String(deClases("campamento_irregular"))], ["Medios de abastecimiento", String(deClases("lancha_irregular", "avioneta_ilicita"))]];
      case "crimen":
        return [["Bandas", String(deClases("grupo_delictivo"))], ["Bloqueos y tomas", String(deClases("bloqueo_vial"))]];
      default:
        return [];
    }
  }

  /** Plan efectivo de una operacion: el del catalogo con los cambios de la Comandancia en Jefe (JSON del escenario). */
  function planEfectivo(operacion, cambiosJson) {
    const plan = {};
    for (const [id, c] of Object.entries((operacion && operacion.plan) || {})) plan[id] = { ...c, con: [...(c.con || [])] };
    let cambios = {};
    try { cambios = JSON.parse(cambiosJson || "{}") || {}; } catch (_) { cambios = {}; }
    for (const [id, c] of Object.entries(cambios)) {
      if (c && typeof c === "object") plan[id] = { rol: "apoyo", modo: "conjunto", cometido: "", con: [], ...(plan[id] || {}), ...c };
    }
    return plan;
  }

  /** Componentes con los que actua en conjunto uno que lo hace asi (los demas que tambien actuan en conjunto). */
  function coordinaCon(plan, id) {
    const yo = plan[id];
    if (!yo || yo.modo !== "conjunto") return [];
    return Object.keys(plan).filter((o) => o !== id && plan[o].modo === "conjunto" && plan[o].rol !== "reserva");
  }

  /** Nombre del aula de un alumno (igual que engine/componentes.py: nombre_aula): el Estado Mayor Conjunto del bando
   * (componente vacio) o el Estado Mayor de su componente. */
  function nombreAula(lista, componente, bando) {
    const c = (lista || []).find((x) => x.id === componente);
    if (c) return `Estado Mayor de ${c.nombre} (${c.siglas})`;
    return bando === "rojo" ? "Mando conjunto del adversario" : "Estado Mayor Conjunto (Comandancia en Jefe)";
  }

  /** El aula conduce la unidad: el Estado Mayor Conjunto (sin componente), todas las del bando; el de un componente,
   * solo las suyas (el servidor es quien decide; esto adapta la interfaz). */
  const delAula = (u, componente) => !componente || (!!u && u.componente === componente);

  /** Quien es el adversario y quien lo conduce (engine/perfil_adversario.py: perfil_de y nombre). `info` es
   * /api/componentes.perfil_adversario. */
  function resumenAdversario(esc, info) {
    esc = esc || {};
    info = info || {};
    let perfil = esc.perfil_rojo || "";
    if (!(info.perfiles || {})[perfil]) {
      perfil = esc.nacion_rojo === "ostrania" ? "imaginario"
        : (info.naciones_reales || []).some((n) => n.id === esc.nacion_rojo) ? "estado_real" : "";
    }
    const real = (info.naciones_reales || []).find((n) => n.id === esc.nacion_rojo);
    const nombre = perfil === "estado_real" ? (real ? real.nombre : "")
      : (esc.nombre_rojo || "").trim() || (info.nombre_por_defecto || {})[perfil] || "";
    const conduce = esc.ia_rojo ? `IA (${esc.ia_nivel || "normal"})` : esc.conduce_rojo === "instructor" ? "Instructor" : "Alumnos";
    return { perfil, nombrePerfil: (info.perfiles || {})[perfil] || "Sin definir", nombre, ia: !!esc.ia_rojo, conduce };
  }

  function crear(deps) {
    const estado = { fanb: [], adversario: [], operaciones: [], meta: {}, sub: "mando", bandoDirector: "azul", ultimo: null,
      aulaAbierta: false };
    const aula = () => (deps.aula ? deps.aula() : "") || "";
    const $ = (id) => document.getElementById(id);
    const todos = () => [...estado.fanb, ...estado.adversario];
    const colorDe = (id) => (todos().find((c) => c.id === id) || {}).color || "";
    const registro = (bando) => (bando === "rojo" ? estado.adversario : estado.fanb);
    const bandoActual = () => deps.bandoVista() || estado.bandoDirector;

    async function cargar() {
      if (estado.fanb.length) return;
      try {
        const c = await deps.api("GET", "/api/componentes", undefined, true);
        estado.fanb = c.componentes;
        estado.adversario = c.adversario || [];
        estado.cadena = c.cadena_de_mando || [];
        estado.redi = c.redi || [];
        estado.perfilAdv = c.perfil_adversario || {};
        const o = await deps.api("GET", "/api/operaciones", undefined, true);
        estado.operaciones = o.operaciones;
        estado.meta = o;
      } catch (_) { return; }
      // el aula de un componente abre en su propio apartado (una sola vez: despues navega libremente)
      if (!estado.aulaAbierta && aula() && registro(bandoActual()).some((c) => c.id === aula())) estado.sub = aula();
      estado.aulaAbierta = true;
      dibujarBarra();
      if (deps.alCargar) deps.alCargar(estado.fanb, estado.adversario);
      if (estado.ultimo) render(estado.ultimo);
    }

    function dibujarBarra() {
      const barra = $("conj-subpestanas");
      if (!barra) return;
      const lista = registro(bandoActual());
      if (estado.sub !== "mando" && !lista.some((c) => c.id === estado.sub)) estado.sub = "mando";
      barra.textContent = "";
      barra.style.setProperty("--n", String(lista.length + 1));
      const botones = [["mando", bandoActual() === "rojo" ? "ADV." : "MANDO", "#9C9CA3",
        bandoActual() === "rojo" ? "Cuadro del adversario" : "Cuadro de mando conjunto (Comandancia en Jefe)"],
      ...lista.map((c) => [c.id, c.siglas, c.color, c.nombre])];
      for (const [id, texto, color, titulo] of botones) {
        const b = document.createElement("button");
        b.type = "button";
        b.dataset.sub = id;
        b.textContent = texto;
        b.title = titulo;
        b.style.setProperty("--comp", color);
        const propia = aula() ? id === aula() : id === "mando" && !!deps.bandoVista() && !deps.esInstructor();
        b.className = "conj-sub" + (id === estado.sub ? " activa" : "") + (propia ? " propia" : "");
        if (propia) b.title = `${titulo} · su aula`;
        b.addEventListener("click", () => ir(id));
        barra.appendChild(b);
      }
    }

    function ir(id) {
      estado.sub = id;
      dibujarBarra();
      if (estado.ultimo) render(estado.ultimo, true);
    }

    function propias(data) {
      const bando = bandoActual();
      return { bando, unidades: data.unidades.filter((u) => u.bando === bando) };
    }

    function barraMini(valor) {
      if (valor === null || valor === undefined) return `<span class="conj-barra"><i style="width:0"></i></span>`;
      const clase = valor < 25 ? "bajo" : valor < 60 ? "medio" : "alto";
      return `<span class="conj-barra ${clase}" title="${Math.round(valor)}%"><i style="width:${Math.max(0, Math.min(100, valor))}%"></i></span>`;
    }

    function filaUnidad(u) {
      const li = document.createElement("li");
      const b = document.createElement("button");
      b.type = "button";
      b.className = "conj-unidad" + (u.estado !== "activa" ? " inactiva" : "") + (deps.seleccionada() === u.id ? " sel" : "");
      b.dataset.id = String(u.id);
      const logistica = u.tipo === "base"
        ? ""
        : `<span class="conj-mini" title="Combustible">⛽${barraMini(u.combustible)}</span><span class="conj-mini" title="Munición">●${barraMini(u.municion)}</span>`;
      const detalle = u.tipo === "aerea" ? (u.en_tierra ? "en tierra" : "en vuelo") : u.estado !== "activa" ? u.estado : "";
      b.innerHTML = `<span class="simbolo">${deps.simbolo(u.sidc, 18)}</span>`
        + `<span class="conj-nom">${esc(u.nombre)}${detalle ? `<small> · ${esc(detalle)}</small>` : ""}</span>`
        + `<span class="conj-mini" title="Fuerza">♥${barraMini(u.fuerza)}</span>${logistica}`;
      b.addEventListener("click", (e) => deps.elegir(u.id, e.ctrlKey || e.shiftKey));
      li.appendChild(b);
      return li;
    }

    function kpis(lista) {
      return `<div class="conj-kpis">${lista.map(([t, v]) => `<div class="conj-kpi"><b>${esc(v)}</b><span>${esc(t)}</span></div>`).join("")}</div>`;
    }

    const operacionActual = (data) => estado.operaciones.find((o) => o.id === (data.escenario || {}).tipo_operacion) || null;
    const nombreRol = (r) => (estado.meta.roles || {})[r] || r;
    const nombreModo = (m) => (estado.meta.modos || {})[m] || m;
    const siglas = (id) => (estado.fanb.find((c) => c.id === id) || {}).siglas || id;

    async function guardarPlan(cambios) {
      try { await deps.aplicarOperacion({ plan: cambios }); } catch (_) { /* toast ya mostrado */ }
    }

    /** Tarjeta de la operacion: tipo, intencion de la Comandancia en Jefe, adversario esperado y reglas. */
    function tarjetaOperacion(data, op, bando) {
      let html = `<div class="conj-operacion"><h3>${bando === "rojo" ? "Adversario" : esc(estado.meta.mando || "Comandancia en Jefe")}</h3>`;
      if (deps.esInstructor()) {
        html += `<label class="mini">Tipo de operación<select id="conj-tipo"><option value="">(sin tipo)</option>`
          + estado.operaciones.map((o) => `<option value="${esc(o.id)}"${op && op.id === o.id ? " selected" : ""}>${esc(o.nombre)}</option>`).join("")
          + `</select></label><button type="button" id="conj-aplicar-tipo" class="secundario" title="Fija el plan, las reglas de enfrentamiento y las fases del tipo elegido">Aplicar tipo</button>`;
      } else if (op) html += `<p class="conj-tipo">${esc(op.nombre)}</p>`;
      if (!op) return html + `<p class="vacio">El escenario no tiene un tipo de operación asignado.</p></div>`;
      html += `<p class="ayuda">${esc(op.descripcion)}</p>`;
      if (bando === "azul") html += `<p><b>Intención:</b> ${esc(op.intencion)}</p>`;
      if (bando === "azul" && estado.cadena && estado.cadena.length) {
        html += `<p class="conj-cadena" title="Cadena de mando de la FANB">${estado.cadena.map((n) => esc(n.nombre)).join(" → ")} → componentes</p>`;
      }
      html += `<p><b>Adversario esperado:</b> ${esc(op.adversario)}</p>`;
      if (bando === "azul") {
        const r = resumenAdversario(data.escenario, estado.perfilAdv);
        html += `<p class="conj-adv-linea"><b>Adversario del ejercicio:</b> ${esc(r.nombre || "sin nombre")} · ${esc(r.nombrePerfil)} · conduce: ${esc(r.conduce)}</p>`;
      }
      if (op.reglas.length) html += `<ul class="conj-capacidades">${op.reglas.map((r) => `<li>${esc(r)}</li>`).join("")}</ul>`;
      return html + `</div>`;
    }

    /** Despliegue por region de defensa integral: cuantas unidades activas de cada componente hay en cada REDI. */
    function tablaRedi(lista, unidades) {
      const activas = unidades.filter((u) => u.estado === "activa" && u.componente);
      const conUnidades = (estado.redi || []).map((r) => ({ r, uds: activas.filter((u) => u.redi === r.id) })).filter((x) => x.uds.length);
      if (!conUnidades.length) return "";
      let html = `<h4>Despliegue por región de defensa integral</h4><table class="conj-tabla conj-redi"><thead><tr><th>REDI</th>`
        + lista.map((c) => `<th title="${esc(c.nombre)}" style="border-bottom:2px solid ${esc(c.color)}">${esc(c.siglas)}</th>`).join("") + `</tr></thead><tbody>`;
      for (const { r, uds } of conUnidades) {
        html += `<tr><td>${esc(r.nombre.replace("REDI ", ""))}</td>`
          + lista.map((c) => { const n = uds.filter((u) => u.componente === c.id).length; return `<td>${n || "·"}</td>`; }).join("") + `</tr>`;
      }
      return html + `</tbody></table><p class="ayuda">Ubicación aproximada por cercanía a cada región; no son los límites oficiales.</p>`;
    }

    /** Quien es el adversario (Estado real, pais imaginario o actor no estatal), quien lo conduce y como conduce la IA
     * a cada componente; el director lo configura aqui. */
    function tarjetaAdversario(data, lista) {
      const info = estado.perfilAdv || {};
      const escn = data.escenario || {};
      const r = resumenAdversario(escn, info);
      let html = `<div class="conj-operacion conj-adversario"><h3>Adversario · ${esc(r.nombre || "sin definir")}</h3>`
        + `<p><b>${esc(r.nombrePerfil)}</b> · conduce: <b>${esc(r.conduce)}</b></p>`;
      if (deps.esInstructor()) {
        const perfiles = Object.entries(info.perfiles || {});
        const paises = (info.naciones_reales || []).filter((n) => n.id !== escn.nacion_azul);
        html += `<div class="conj-adv-form">`
          + `<label class="mini">Perfil<select id="conj-adv-perfil">${perfiles.map(([id, n]) => `<option value="${esc(id)}"${r.perfil === id ? " selected" : ""}>${esc(n)}</option>`).join("")}</select></label>`
          + `<label class="mini" id="conj-adv-pais-et">País real<select id="conj-adv-pais">${paises.map((n) => `<option value="${esc(n.id)}"${escn.nacion_rojo === n.id ? " selected" : ""}>${esc(n.nombre)}</option>`).join("")}</select></label>`
          + `<label class="mini" id="conj-adv-nombre-et">Nombre<input id="conj-adv-nombre" maxlength="80" value="${esc(r.perfil === "estado_real" ? "" : escn.nombre_rojo || "")}" placeholder="${esc((info.nombre_por_defecto || {})[r.perfil] || "País Rojo (ficticio)")}"></label>`
          + `<label class="mini"><input type="checkbox" id="conj-adv-ia"${r.ia ? " checked" : ""}> Conducido por la IA</label>`
          + `<label class="mini">Nivel<select id="conj-adv-nivel">${["prudente", "normal", "agresiva"].map((x) => `<option value="${x}"${(escn.ia_nivel || "normal") === x ? " selected" : ""}>${x}</option>`).join("")}</select></label>`
          + `<button type="button" id="conj-adv-guardar" class="secundario">Aplicar adversario</button></div>`;
      } else if (!r.ia) {
        html += `<p class="ayuda">El director aún no encendió el adversario automático.</p>`;
      }
      if (r.perfil === "estado_real") {
        html += `<p class="ayuda">Identidad de nombre y color: las unidades rojas son las del escenario, no el orden de batalla real de ese país.</p>`;
      }
      const conductas = info.conductas || {};
      const de = info.conducta_de || {};
      html += `<table class="conj-tabla"><thead><tr><th>Componente</th><th>Conducta de la IA</th></tr></thead><tbody>`
        + lista.map((c) => { const k = conductas[de[c.id] || "convencional"] || {}; return `<tr><td><i class="conj-punto" style="background:${esc(c.color)}"></i>${esc(c.siglas)}</td><td title="${esc(k.descripcion || "")}">${esc(k.nombre || "")}</td></tr>`; }).join("")
        + `</tbody></table>`;
      return html + `</div>`;
    }

    function conectarAdversario() {
      const perfil = $("conj-adv-perfil");
      if (!perfil) return;
      const ajustar = () => {
        const real = perfil.value === "estado_real";
        $("conj-adv-pais-et").hidden = !real;
        $("conj-adv-nombre-et").hidden = real;
        $("conj-adv-nombre").placeholder = ((estado.perfilAdv || {}).nombre_por_defecto || {})[perfil.value] || "";
      };
      perfil.addEventListener("change", ajustar);
      ajustar();
      $("conj-adv-guardar").addEventListener("click", async () => {
        const cuerpo = { perfil: perfil.value, ia: $("conj-adv-ia").checked, nivel: $("conj-adv-nivel").value };
        if (perfil.value === "estado_real") cuerpo.nacion = $("conj-adv-pais").value;
        else cuerpo.nombre = $("conj-adv-nombre").value.trim();
        try { await deps.aplicarAdversario(cuerpo); } catch (_) { /* toast ya mostrado */ }
      });
    }

    function renderMando(cont, data, unidades) {
      const op = operacionActual(data);
      const bando = bandoActual();
      const lista = registro(bando);
      const filas = lista.map((c) => ({ c, r: resumir(unidades.filter((u) => u.componente === c.id)) }));
      const total = resumir(unidades);
      let html = (bando === "rojo" ? tarjetaAdversario(data, lista) : "") + tarjetaOperacion(data, op, bando);
      html += kpis([["Unidades activas", `${total.activas}/${total.total}`], ["Fuerza media", pct(total.fuerza)],
        ["Combustible medio", pct(total.combustible)], ["Munición media", pct(total.municion)]]);
      const plan = bando === "azul" && op ? planEfectivo(op, data.escenario.plan_operacion_json) : null;
      const puede = plan && deps.puedeMandar();
      html += `<table class="conj-tabla"><thead><tr><th>Componente</th><th>Act.</th><th>Fuerza</th>`
        + (plan ? `<th>Rol</th><th>Actúa</th>` : `<th>Comb.</th><th>Mun.</th>`) + `<th>Alertas</th></tr></thead><tbody>`;
      for (const { c, r } of filas) {
        const p = plan && plan[c.id];
        html += `<tr data-sub="${esc(c.id)}" tabindex="0"><td><i class="conj-punto" style="background:${esc(c.color)}"></i>${esc(c.nombre)}</td>`
          + `<td>${r.activas}/${r.total}</td><td>${pct(r.fuerza)}</td>`;
        if (plan) {
          html += p && puede
            ? `<td><select class="conj-plan" data-comp="${esc(c.id)}" data-campo="rol" aria-label="Rol de ${esc(c.nombre)}">${["principal", "apoyo", "reserva"].map((x) => `<option value="${x}"${p.rol === x ? " selected" : ""}>${esc(nombreRol(x))}</option>`).join("")}</select></td>`
              + `<td><select class="conj-plan" data-comp="${esc(c.id)}" data-campo="modo" aria-label="Modo de ${esc(c.nombre)}">${["conjunto", "individual"].map((x) => `<option value="${x}"${p.modo === x ? " selected" : ""}>${esc(nombreModo(x))}</option>`).join("")}</select></td>`
            : `<td>${p ? esc(nombreRol(p.rol)) : "—"}</td><td>${p ? esc(nombreModo(p.modo)) : "—"}</td>`;
        } else html += `<td>${pct(r.combustible)}</td><td>${pct(r.municion)}</td>`;
        html += `<td class="${r.alertas.length ? "conj-alerta" : ""}">${r.alertas.length}</td></tr>`;
      }
      html += `</tbody></table>`;
      if (plan) html += `<p class="ayuda">${puede ? "Como Comandancia en Jefe puede cambiar el rol y el modo de cada componente (cambia en el acto para todos). " : ""}`
        + `En conjunto: coordinado con otros componentes en una misma maniobra. Individual: por su cuenta, en su ámbito y bajo su responsabilidad.</p>`;
      html += tablaRedi(lista, unidades);
      const alertas = filas.flatMap(({ c, r }) => r.alertas.map((a) => ({ ...a, c })));
      html += `<h4>Requieren atención</h4>`;
      if (!alertas.length) html += `<p class="vacio">Ninguna unidad por debajo de los umbrales.</p>`;
      else {
        html += `<ul class="conj-lista">${alertas.slice(0, 14).map((a) =>
          `<li><button type="button" class="conj-alerta-item" data-id="${a.unidad.id}"><i class="conj-punto" style="background:${esc(a.c.color)}"></i>`
          + `${esc(a.unidad.nombre)} <small>· ${esc(a.motivo)}</small></button></li>`).join("")}</ul>`;
        if (alertas.length > 14) html += `<p class="ayuda">…y ${alertas.length - 14} más.</p>`;
      }
      cont.innerHTML = html;
      cont.querySelectorAll("tr[data-sub]").forEach((tr) => {
        tr.addEventListener("click", (e) => { if (!e.target.closest("select")) ir(tr.dataset.sub); });
        tr.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.target.closest("select")) ir(tr.dataset.sub); });
      });
      cont.querySelectorAll(".conj-plan").forEach((s) => s.addEventListener("change", () =>
        guardarPlan({ [s.dataset.comp]: { [s.dataset.campo]: s.value } })));
      cont.querySelectorAll(".conj-alerta-item").forEach((b) => b.addEventListener("click", () => deps.elegir(parseInt(b.dataset.id, 10), false)));
      conectarAdversario();
      const aplicar = $("conj-aplicar-tipo");
      if (aplicar) aplicar.addEventListener("click", async () => {
        const tipo = $("conj-tipo").value;
        if (!tipo) return;
        if (!confirm("Se restablecen el plan de los componentes, las reglas de enfrentamiento del tipo y las fases del calendario. ¿Aplicar?")) return;
        try { await deps.aplicarOperacion({ tipo }); } catch (_) { /* toast ya mostrado */ }
      });
    }

    /** Cometido del componente en la operacion: rol, modo, con quien coordina y, para quien manda, su edicion. */
    function cajaCometido(data, comp) {
      const op = operacionActual(data);
      if (!op || comp.bando === "rojo") return "";
      const plan = planEfectivo(op, data.escenario.plan_operacion_json);
      const p = plan[comp.id];
      if (!p) return "";
      const con = coordinaCon(plan, comp.id);
      // la Comandancia en Jefe, o el Comandante y el JEM del aula del propio componente, precisan el cometido
      const puede = deps.puedeCometido ? deps.puedeCometido(comp.id) : deps.puedeMandar();
      let html = `<div class="conj-cometido"><h4>Cometido en esta operación · ${esc(nombreRol(p.rol))}</h4>`
        + `<p class="conj-modo ${esc(p.modo)}">${p.modo === "conjunto"
          ? `Actúa en conjunto${con.length ? " con " + con.map(siglas).join(", ") : ""}`
          : "Actúa por su cuenta, en su ámbito y bajo su responsabilidad; informa a la Comandancia en Jefe"}</p>`;
      html += puede
        ? `<textarea id="conj-cometido-texto" rows="3" maxlength="300" aria-label="Cometido de ${esc(comp.nombre)}">${esc(p.cometido)}</textarea>`
          + `<button type="button" id="conj-cometido-guardar" class="secundario">Guardar cometido</button>`
        : `<p>${esc(p.cometido)}</p>`;
      return html + `</div>`;
    }

    function renderComponente(cont, data, comp, unidades) {
      const mias = unidades.filter((u) => u.componente === comp.id);
      const r = resumir(mias);
      let html = `<div class="conj-cabecera" style="--comp:${esc(comp.color)}"><h3>${esc(comp.nombre)}</h3><p>${esc(comp.mision)}</p>`
        + `<ul class="conj-capacidades">${comp.capacidades.map((c) => `<li>${esc(c)}</li>`).join("")}</ul></div>`;
      if (deps.bandoVista() && !deps.esInstructor()) {
        const mia = !aula() || aula() === comp.id;
        html += `<p class="conj-aula ${mia ? "propia" : "ajena"}">${mia
          ? `Su aula (${esc(nombreAula(registro(comp.bando), aula(), comp.bando))}) conduce estas unidades, cada puesto en lo suyo.`
          : `Estas unidades las conduce el Estado Mayor de ${esc(comp.siglas)}. Usted integra el ${esc(nombreAula(registro(comp.bando), aula(), comp.bando))}: puede verlas y coordinar, no ordenarlas.`}</p>`;
      }
      html += cajaCometido(data, comp);
      if (comp.bando === "rojo") {
        const info = estado.perfilAdv || {};
        const k = (info.conductas || {})[(info.conducta_de || {})[comp.id] || "convencional"];
        const r = resumenAdversario(data.escenario, info);
        if (k) html += `<div class="conj-cometido"><h4>Conducta de la IA · ${esc(k.nombre)}</h4><p>${esc(k.descripcion)}</p>`
          + `<p class="ayuda">${r.ia ? `Lo conduce el adversario automático (${esc(r.conduce)}).` : "El adversario automático está apagado."}</p></div>`;
      }
      html += kpis([["Activas", `${r.activas}/${r.total}`], ["Fuerza media", pct(r.fuerza)], ["Combustible", pct(r.combustible)], ["Munición", pct(r.municion)]]);
      html += kpis(datosEspeciales(comp.id, mias, r));
      const moviles = mias.filter((u) => u.estado === "activa" && u.tipo !== "base" && !FIJAS.has(u.clase) && !INFRA.includes(u.clase));
      const puedeOrdenar = deps.puedeOrdenar(comp.bando, comp.id);
      html += `<div class="fila"><button type="button" class="primario" id="conj-elegir-todo"${moviles.length && puedeOrdenar ? "" : " disabled"}`
        + ` title="Elige todas las unidades móviles del componente para darles una orden en formación">Elegir todo el componente (${moviles.length})</button></div>`;
      cont.innerHTML = html;
      if (!mias.length) cont.insertAdjacentHTML("beforeend", `<p class="vacio">Este bando no tiene unidades de ${esc(comp.nombre)} en el escenario.</p>`);
      for (const g of agruparPorFamilia(comp, mias)) {
        const det = document.createElement("details");
        det.open = true;
        det.innerHTML = `<summary>${esc(g.nombre)}<span class="n">${g.unidades.length} un.</span></summary>`;
        const ul = document.createElement("ul");
        ul.className = "conj-lista";
        g.unidades.forEach((u) => ul.appendChild(filaUnidad(u)));
        det.appendChild(ul);
        cont.appendChild(det);
      }
      const boton = $("conj-elegir-todo");
      if (boton) boton.addEventListener("click", () => deps.elegirVarias(moviles.map((u) => u.id), comp.nombre));
      const guardar = $("conj-cometido-guardar");
      if (guardar) guardar.addEventListener("click", () => guardarPlan({ [comp.id]: { cometido: $("conj-cometido-texto").value } }));
    }

    /** `forzar`: redibuja aunque quien manda este editando (cambio de apartado); en los estados periodicos no. */
    function render(data, forzar = false) {
      estado.ultimo = data;
      const cont = $("conj-contenido");
      if (!cont || $("pest-conjunto").hidden) return;
      if (!estado.fanb.length) { cont.innerHTML = `<p class="vacio">Cargando componentes…</p>`; cargar(); return; }
      const activo = document.activeElement;
      if (!forzar && activo && cont.contains(activo) && /^(TEXTAREA|SELECT|INPUT)$/.test(activo.tagName)) return;
      const { bando, unidades } = propias(data);
      const selector = $("conj-bando");
      if (selector) {
        selector.hidden = !deps.esInstructor() || !!deps.bandoVista();
        selector.value = estado.bandoDirector;
      }
      const barra = $("conj-subpestanas");
      if (barra && barra.dataset.bando !== bando) { barra.dataset.bando = bando; dibujarBarra(); }
      $("conj-titulo").textContent = `Operaciones conjuntas · ${deps.nombreBando(bando)}`;
      if (estado.sub === "mando") return renderMando(cont, data, unidades);
      const comp = registro(bando).find((c) => c.id === estado.sub);
      if (comp) renderComponente(cont, data, comp, unidades);
    }

    function conectar() {
      const selector = $("conj-bando");
      if (selector) selector.addEventListener("change", () => {
        estado.bandoDirector = selector.value;
        dibujarBarra();
        if (estado.ultimo) render(estado.ultimo, true);
      });
    }

    return { cargar, render, conectar, color: colorDe, reiniciar: () => { estado.ultimo = null; } };
  }

  const api = { crear, resumir, alertasDe, agruparPorFamilia, datosEspeciales, planEfectivo, coordinaCon, nombreAula, delAula,
    resumenAdversario,
    UMBRAL_FUERZA, UMBRAL_LOGISTICA };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.Conjunto = api;
})(typeof window !== "undefined" ? window : globalThis);

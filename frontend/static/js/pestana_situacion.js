/* Pestaña SITUACION: cuadro radar (con el boton para difundirlo a la red del bando), personal, ciberdefensa e
 * infraestructura.
 * Separado de app.js: recibe lo que usa de la aplicacion al crearse (app, api, toast...). */
(function (raiz) {
  "use strict";

  function crear(dep) {
    const { app, api, claseDe, enviarWs, esAlumno, esBando, horaDelTurno, limpiar, nombreDeBando, puedeFuncion, renderTransmisiones, rutaEsc, seleccionar, soloLectura, toast } = dep;
    const $ = (id) => document.getElementById(id);
    /** Ciberdefensa (engine/ciber.py): estado, ataques, postura y restauracion (la C-E de cada bando). */
    function renderCiber(data, varios) {
      const caja = $("cuadro-ciber");
      limpiar(caja);
      const actua = esBando(app.usuario.rol) && puedeFuncion("guerra_electronica");
      const el = (tag, props) => Object.assign(document.createElement(tag), props || {});
      const boton = (texto, accion, valor, deshabilitado, titulo) => {
        const b = el("button", { type: "button", className: "mini secundario", textContent: texto, disabled: !!deshabilitado, title: titulo || "" });
        b.dataset.ciber = accion;
        b.dataset.valor = valor;
        return b;
      };
      for (const [b, c] of Object.entries(data.ciber || {})) {
        if (varios) caja.appendChild(el("h4", { className: b, textContent: nombreDeBando(b) }));
        const est = Logica.estadoCiber(c);
        for (const l of est.lineas) caja.appendChild(el("p", { className: "ayuda", textContent: l }));
        if (c.sufridos.length) {
          caja.appendChild(el("p", { className: "ayuda", textContent: "Sistemas afectados por ciberataques enemigos:" }));
          const ul = el("ul", { className: "lista-pcao" });
          for (const e of c.sufridos) {
            const li = el("li", { textContent: `${e.nombre}: le quedan ${e.resta_min} min ` });
            if (actua) li.appendChild(boton("Restaurar", "restaurar", e.id, c.restaurar_en_min > 0,
              c.restaurar_en_min > 0 ? `Los técnicos terminan la anterior en ${c.restaurar_en_min} min` : "Acorta a la mitad lo que le queda"));
            ul.appendChild(li);
          }
          caja.appendChild(ul);
        }
        if (actua) {
          const fila = el("div", { className: "fila" });
          fila.append(boton("Atacar su red de radares", "ataque", "radares", !est.puedeAtacar, est.motivo || "Los radares y la antiaérea enemigos detectan al 40 % durante 45 min"),
            boton("Atacar sus comunicaciones", "ataque", "comunicaciones", !est.puedeAtacar, est.motivo || "Sus unidades quedan sin comunicaciones 30 min"),
            boton(c.postura === "reforzada" ? "Volver a postura normal" : "Reforzar la ciberdefensa", "postura", c.postura === "reforzada" ? "normal" : "reforzada"));
          caja.appendChild(fila);
          if (est.motivo) caja.appendChild(el("p", { className: "ayuda", textContent: est.motivo }));
        }
        if (c.lanzados.length) {
          caja.appendChild(el("p", { className: "ayuda", textContent: "Últimos ataques: " + c.lanzados.map((a) => `${a.nombre} ${a.exito ? "✓" : "✗"} (hace ${a.hace_min} min)`).join(" · ") }));
        }
      }
    }
    $("cuadro-ciber").addEventListener("click", async (ev) => {
      const b = ev.target.closest("[data-ciber]");
      if (!b || b.disabled) return;
      const accion = b.dataset.ciber;
      const cuerpo = accion === "ataque" ? { tipo: b.dataset.valor } : accion === "postura" ? { postura: b.dataset.valor } : { efecto_id: parseInt(b.dataset.valor, 10) };
      try {
        const r = await api("POST", rutaEsc(`/ciber/${accion}`), cuerpo);
        toast(r.texto, accion !== "ataque" || r.exito);
      } catch (_) { /* el error ya se mostro */ }
    });

    function renderSituacion(data) {
      if ($("pest-situacion").hidden) return;
      const nombreClase = (id) => { const c = claseDe({ clase: id }); return c ? c.nombre : id; };
      const varios = !esBando(app.usuario.rol);
      // cuadro radar
      const cont = $("cuadro-radar");
      limpiar(cont);
      const sensores = data.sensores || [];
      $("radar-contador").textContent = String(new Set(sensores.flatMap((s) => s.contactos.map((c) => c.unidad_id))).size);
      if (!sensores.length) cont.appendChild(Object.assign(document.createElement("p"), { className: "vacio", textContent: "El bando no tiene radares ni sensores activos." }));
      for (const s of sensores) {
        const caja = document.createElement("div");
        caja.className = `sensor ${s.bando || ""}`;
        const tit = document.createElement("button");
        tit.type = "button";
        tit.className = "sensor-titulo";
        tit.textContent = `${varios ? `[${nombreDeBando(s.bando)}] ` : ""}${s.nombre}`;
        tit.title = "Seleccionar el sensor";
        tit.addEventListener("click", () => seleccionar(s.unidad_id, "lista"));
        const est = document.createElement("small");
        est.textContent = `${nombreClase(s.clase)} · ${Situacion.estadoSensor(s)}`;
        caja.append(tit, est);
        const ul = document.createElement("ul");
        if (!s.contactos.length) ul.appendChild(Object.assign(document.createElement("li"), { className: "vacio", textContent: "Sin contactos." }));
        for (const c of s.contactos) {
          const li = document.createElement("li");
          const b = document.createElement("button");
          b.type = "button";
          b.className = "contacto-radar";
          b.textContent = Situacion.lineaContacto(c, nombreClase(c.clase));
          b.addEventListener("click", () => {
            const u = app.porId.get(c.unidad_id);
            if (u) seleccionar(u.id, "lista");
          });
          li.appendChild(b);
          ul.appendChild(li);
        }
        caja.appendChild(ul);
        cont.appendChild(caja);
      }
      // personal
      const per = $("cuadro-personal");
      limpiar(per);
      for (const [b, r] of Object.entries(data.personal || {})) {
        if (!r.inicial) continue;
        if (varios) per.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        const t = document.createElement("table");
        t.className = "tabla-personal";
        t.innerHTML = "<thead><tr><th>Rama</th><th>Efectivos</th><th>Bajas</th><th>Operativo</th></tr></thead>";
        const tb = document.createElement("tbody");
        for (const f of [...r.ramas, { nombre: "Total", inicial: r.inicial, actual: r.actual, bajas: r.bajas, operativo_pct: r.operativo_pct, total: true }]) {
          const tr = document.createElement("tr");
          if (f.total) tr.className = "total";
          for (const v of [f.nombre, `${f.actual.toLocaleString("es-VE")} / ${f.inicial.toLocaleString("es-VE")}`, f.bajas.toLocaleString("es-VE"), `${f.operativo_pct} %`]) {
            tr.appendChild(Object.assign(document.createElement("td"), { textContent: v }));
          }
          tb.appendChild(tr);
        }
        t.appendChild(tb);
        per.appendChild(t);
      }
      if (!per.childNodes.length) per.appendChild(Object.assign(document.createElement("p"), { className: "vacio", textContent: "Sin unidades con personal." }));
      // parte de personal por unidad (plantilla, reservas y milicia)
      const toe = $("cuadro-toe");
      limpiar(toe);
      for (const [b, parte] of Object.entries(data.personal_toe || {})) {
        if (!parte.unidades.length) continue;
        if (varios) toe.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        toe.appendChild(Object.assign(document.createElement("p"), { className: "ayuda", textContent: Situacion.textoConfigPersonal(parte) }));
        const t = document.createElement("table");
        t.className = "tabla-personal tabla-toe";
        t.innerHTML = "<thead><tr><th>Unidad</th><th>Pilotos</th><th>Técnicos</th><th>Oficiales</th><th>Tropa y apoyo</th></tr></thead>";
        const tb = document.createElement("tbody");
        for (const f of Situacion.filasParte(parte)) {
          const tr = document.createElement("tr");
          if (f.total) tr.className = "total";
          if (f.deficit) tr.classList.add("con-deficit");
          for (const v of [f.nombre, ...f.celdas]) tr.appendChild(Object.assign(document.createElement("td"), { textContent: v }));
          tb.appendChild(tr);
        }
        t.appendChild(tb);
        toe.appendChild(t);
      }
      if (!toe.childNodes.length) toe.appendChild(Object.assign(document.createElement("p"), { className: "vacio", textContent: "Sin unidades con plantilla." }));
      // esfuerzo aereo y atricion
      const esf = $("cuadro-esfuerzo");
      limpiar(esf);
      for (const [b, e] of Object.entries(data.esfuerzo || {})) {
        if (varios) esf.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        const dl = document.createElement("dl");
        dl.className = "lista-esfuerzo";
        for (const [k, v] of Situacion.lineasEsfuerzo(e)) {
          dl.append(Object.assign(document.createElement("dt"), { textContent: k }), Object.assign(document.createElement("dd"), { textContent: v }));
        }
        esf.appendChild(dl);
      }
      renderTransmisiones(data, false);
      renderCiber(data, varios);
      // apresto operacional: grado, PCAO y calificacion de cada unidad
      const ap = $("cuadro-apresto");
      limpiar(ap);
      let puedeOrdenar = false;
      for (const [b, r] of Object.entries(data.apresto || {})) {
        if (varios) ap.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        ap.appendChild(Object.assign(document.createElement("p"), { className: "ayuda", textContent: Logica.textoGradoApresto(r) }));
        const ul = document.createElement("ul");
        ul.className = "lista-pcao";
        if (r.pcao.activa || (r.config.pcao_inicio !== null && r.config.pcao_inicio !== undefined)) {
          Logica.lineasPcao(r.pcao).forEach((t, i) => ul.appendChild(Object.assign(document.createElement("li"), { className: r.pcao.eventos[i].estado || "", textContent: t })));
          if (r.pcao.activa) ul.appendChild(Object.assign(document.createElement("li"), { className: "ayuda", textContent: `Faltan ${r.pcao.restan} turnos para el Completo Apresto Operacional.` }));
        } else if (r.config.grado !== "completo") {
          ul.appendChild(Object.assign(document.createElement("li"), { className: "ayuda", textContent: `Sin PCAO en marcha: plazo total previsto ${r.pcao.total} turnos.` }));
          puedeOrdenar = puedeOrdenar || esBando(b);
        }
        ap.appendChild(ul);
        const t = document.createElement("table");
        t.className = "tabla-personal tabla-toe tabla-apresto";
        t.innerHTML = "<thead><tr><th>Unidad</th><th title='Personal'>A</th><th title='Armamento y munición'>B</th><th title='Equipamiento'>C</th><th title='Adiestramiento'>D</th><th title='Comando, control y comunicaciones'>E</th><th title='¿Tiene Apresto Operacional?'>Apresto</th></tr></thead>";
        const tb = document.createElement("tbody");
        for (const f of r.unidades) {
          const tr = document.createElement("tr");
          tr.className = f.tiene ? "tiene" : "no-tiene";
          tr.title = [...f.motivos, ...f.observaciones].join("\n") || "Cumple todos los mínimos";
          for (const c of Logica.filaApresto(f, r.minimos)) {
            const td = document.createElement("td");
            if (typeof c === "string") td.textContent = c;
            else { td.textContent = c.texto; if (c.bajo) td.className = "bajo"; }
            tr.appendChild(td);
          }
          tb.appendChild(tr);
        }
        t.appendChild(tb);
        ap.appendChild(t);
      }
      $("btn-pcao").hidden = !(puedeOrdenar && esAlumno() && ["comandante", "jem"].includes((app.usuario && app.usuario.puesto) || "comandante"));
      // analisis de sistemas del enemigo: anillos de Warden
      const wd = $("cuadro-warden");
      limpiar(wd);
      for (const [b, filas] of Object.entries(data.warden || {})) {
        if (varios) wd.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: `${nombreDeBando(b)} (lo que sabe del enemigo)` }));
        const t = document.createElement("table");
        t.className = "tabla-personal tabla-toe";
        t.innerHTML = "<thead><tr><th>Anillo</th><th>Objetivos</th><th>Estado</th><th>Ejemplos</th></tr></thead>";
        const tb = document.createElement("tbody");
        for (const f of filas) {
          const tr = document.createElement("tr");
          tr.title = f.efecto;
          for (const v of Logica.filaWarden(f)) tr.appendChild(Object.assign(document.createElement("td"), { textContent: v }));
          tb.appendChild(tr);
        }
        t.appendChild(tb);
        wd.appendChild(t);
      }
      // inteligencia de imagenes
      const it = $("cuadro-inteligencia");
      limpiar(it);
      for (const [b, r] of Object.entries(data.inteligencia || {})) {
        const c = r.config || {};
        const p = document.createElement("p");
        p.className = "ayuda";
        p.textContent = `${varios ? nombreDeBando(b) + ": " : ""}${c.satelites ? `${c.satelites} satélite${c.satelites === 1 ? "" : "s"} ${c.tipo === "radar" ? "radar" : "óptico"}${c.satelites === 1 ? "" : "s"}, pasada cada ${r.revisita_turnos / Math.max(1, c.satelites)} turnos en promedio, ${r.procesamiento_turnos} turno de procesamiento` : "Sin satélites (los asigna el instructor)"}.`
          + (r.pendientes.length ? ` En proceso: imágenes del T${r.pendientes.map((x) => x.turno).join(", T")}.` : "")
          + (r.historial.length ? ` Últimas pasadas: ${r.historial.slice(-4).map((h) => `T${h.turno} (${h.vistas} unidades)`).join(", ")}.` : "");
        it.appendChild(p);
      }
      // recuperacion de personal (tripulaciones derribadas) y puntos de recobre operacional
      const res = $("cuadro-rescate");
      limpiar(res);
      for (const [b, r] of Object.entries(data.recuperacion || {})) {
        if (varios) res.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        res.appendChild(Object.assign(document.createElement("p"), { className: "ayuda",
          textContent: `Tripulantes aislados ${r.aislado} · rescatados ${r.rescatado} · capturados ${r.capturado} · perdidos ${r.perdido}.` }));
        const ul = document.createElement("ul");
        ul.className = "lista-derribados";
        for (const d of (data.derribados || []).filter((x) => x.bando === b)) {
          ul.appendChild(Object.assign(document.createElement("li"), { className: d.estado, textContent: Logica.textoDerribado(d) }));
        }
        if (ul.childNodes.length) res.appendChild(ul);
      }
      const pro = $("cuadro-pro");
      limpiar(pro);
      for (const [b, lista] of Object.entries(data.recobre || {})) {
        for (const p of lista) {
          const div = document.createElement("div");
          div.className = "ficha-pro";
          div.appendChild(Object.assign(document.createElement("b"), { textContent: `${varios ? nombreDeBando(b) + " · " : ""}${p.nombre}` }));
          div.appendChild(Object.assign(document.createElement("span"), {
            textContent: ` · ${p.pista_m ? `pista de ${p.pista_m} m${p.sitio ? ` (${p.sitio})` : ""}` : "sin pista"} · ${p.plazas} plazas · ${p.personal} efectivos · combustible ${p.combustible} · munición ${p.municion}` }));
          const ul = document.createElement("ul");
          for (const f of p.deficiencias) ul.appendChild(Object.assign(document.createElement("li"), { textContent: f }));
          if (!p.deficiencias.length) ul.appendChild(Object.assign(document.createElement("li"), { className: "ok", textContent: "Cumple los requisitos mínimos." }));
          div.appendChild(ul);
          pro.appendChild(div);
        }
      }
      // infraestructura
      const inf = $("cuadro-infra");
      limpiar(inf);
      for (const [b, filas] of Object.entries(data.infraestructura || {})) {
        if (!filas.length) continue;
        if (varios) inf.appendChild(Object.assign(document.createElement("h4"), { className: b, textContent: nombreDeBando(b) }));
        for (const f of filas) {
          const caja = document.createElement("div");
          caja.className = "infra-cat";
          const t = document.createElement("b");
          t.textContent = `${f.nombre}: ${Math.round(f.capacidad_pct)} %`;
          const barra = document.createElement("div");
          barra.className = "barra-avance";
          const i = document.createElement("i");
          i.style.width = `${f.capacidad_pct}%`;
          i.className = f.capacidad_pct < 50 ? "baja" : "";
          barra.appendChild(i);
          const e = document.createElement("small");
          e.textContent = f.efecto;
          const ul = document.createElement("ul");
          for (const x of f.instalaciones) {
            const li = document.createElement("li");
            const btn = document.createElement("button");
            btn.type = "button";
            btn.className = "contacto-radar";
            btn.textContent = `${x.nombre} · ${Math.round(x.fuerza)} %${x.estado === "cortado" ? " · CORTADO" : x.estado === "destruida" ? " · DESTRUIDA" : ""}`;
            btn.addEventListener("click", () => seleccionar(x.id, "lista"));
            li.appendChild(btn);
            ul.appendChild(li);
          }
          caja.append(t, barra, e, ul);
          inf.appendChild(caja);
        }
      }
      if (!inf.childNodes.length) {
        inf.appendChild(Object.assign(document.createElement("p"), { className: "vacio",
          textContent: "No hay infraestructura en el ejercicio. El instructor la coloca desde la capa Infraestructura del mapa." }));
      }
    }
    $("btn-difundir-radar").addEventListener("click", () => {
      if (!app.data) return;
      if (soloLectura()) return toast("Esta ventana está en solo lectura: no envía mensajes.");
      const esc = app.data.escenario;
      const texto = Situacion.mensajeRadar(app.data.sensores || [], esc.turno_actual, horaDelTurno(esc.turno_actual),
        (id) => { const c = claseDe({ clase: id }); return c ? c.nombre : id; });
      if (!enviarWs({ tipo: "chat", canal: app.usuario.rol, texto })) return toast("Sin conexión con el servidor: el mensaje no se envió.");
      toast("Cuadro radar enviado a la red del bando.", true);
    });

    return { renderCiber, renderSituacion };
  }

  raiz.PestanaSituacion = { crear };
})(typeof window !== "undefined" ? window : globalThis);

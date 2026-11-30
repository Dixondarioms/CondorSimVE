/* Primeros pasos para el alumno nuevo: una lista corta de tareas (elegir el ejercicio, seleccionar una unidad, darle
 * una orden, despegar aeronaves, mirar el cuadro radar y abrir la ayuda) que se marcan solas al cumplirlas. Aparece la
 * primera vez que entra un alumno, se achica a una pastilla «Primeros pasos 2/6» y se recuerda por cuenta (en el
 * navegador). Las cuentas son puras (pasoDeLlamada, marcar, pendientes) y se prueban en tests/primeros_pasos.test.js;
 * app.js avisa con eventos: condor:api (cada llamada al servidor que salio bien), condor:seleccion, condor:pestana. */
(function (raiz) {
  "use strict";

  const PASOS = [
    { id: "escenario", titulo: "Elegir su ejercicio", como: "En la lista Escenario (arriba a la izquierda)." },
    { id: "seleccion", titulo: "Seleccionar una de sus unidades", como: "Clic sobre ella en el mapa o en la lista FUERZAS." },
    { id: "orden", titulo: "Darle una orden", como: "FUERZAS → Nueva orden: elija Mover y haga clic en el mapa; después «Emitir orden»." },
    { id: "aviacion", titulo: "Despegar aeronaves", como: "FUERZAS → Aviación → Enviar aeronaves o drones (o planifique una misión)." },
    { id: "situacion", titulo: "Mirar el cuadro radar", como: "Pestaña SITUACIÓN: lo que su bando detecta del enemigo." },
    { id: "ayuda", titulo: "Abrir la ayuda", como: "Botón Ayuda (o la tecla F1): todo el Cóndor explicado, y el recorrido guiado." },
  ];

  const estadoVacio = () => ({ hechos: [], plegado: false, cerrado: false });

  /** El paso que cumple una llamada al servidor que salio bien (o null). */
  function pasoDeLlamada(metodo, ruta, cuerpo) {
    const r = String(ruta || "");
    if (metodo === "GET" && /^\/api\/escenarios\/\d+(\?|$)/.test(r)) return "escenario";
    if (metodo === "POST" && /\/misiones$/.test(r)) return "aviacion";
    if (metodo === "POST" && /\/ordenes$/.test(r)) return cuerpo && cuerpo.tipo === "despegar" ? "aviacion" : "orden";
    return null;
  }

  function marcar(estado, id) {
    if (!PASOS.some((p) => p.id === id) || estado.hechos.includes(id)) return estado;
    return { ...estado, hechos: [...estado.hechos, id] };
  }

  const pendientes = (estado) => PASOS.filter((p) => !estado.hechos.includes(p.id));
  const completo = (estado) => pendientes(estado).length === 0;

  // ---------------------------------------------------------------- en la pagina
  /** Pone la lista para el alumno `usuario`. `recorrido()` abre el recorrido guiado. Devuelve {mostrar()}. */
  function crear({ usuario, recorrido }) {
    const clave = `condor.primerosPasos.${usuario}`;
    let estado;
    try { estado = { ...estadoVacio(), ...JSON.parse(localStorage.getItem(clave) || "{}") }; } catch (_) { estado = estadoVacio(); }
    const guardar = () => { try { localStorage.setItem(clave, JSON.stringify(estado)); } catch (_) { /* sin almacenamiento */ } };

    const caja = document.createElement("aside");
    caja.className = "primeros-pasos";
    caja.setAttribute("aria-label", "Primeros pasos");
    document.body.appendChild(caja);

    function pintar() {
      caja.textContent = "";
      caja.hidden = estado.cerrado;
      if (estado.cerrado) return;
      const hechos = PASOS.length - pendientes(estado).length;
      if (estado.plegado) {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "pp-pastilla";
        b.textContent = `Primeros pasos ${hechos}/${PASOS.length}`;
        b.title = "Abrir la lista de primeros pasos";
        b.addEventListener("click", () => { estado = { ...estado, plegado: false }; guardar(); pintar(); });
        caja.appendChild(b);
        return;
      }
      const cab = document.createElement("div");
      cab.className = "pp-cabecera";
      const t = document.createElement("b");
      t.textContent = completo(estado) ? "¡Listo! Ya sabe lo básico" : `Primeros pasos · ${hechos} de ${PASOS.length}`;
      const plegar = document.createElement("button");
      plegar.type = "button";
      plegar.className = "pp-icono";
      plegar.title = "Achicar";
      plegar.setAttribute("aria-label", "Achicar la lista");
      plegar.textContent = "–";
      plegar.addEventListener("click", () => { estado = { ...estado, plegado: true }; guardar(); pintar(); });
      cab.append(t, plegar);
      caja.appendChild(cab);
      const lista = document.createElement("ol");
      for (const p of PASOS) {
        const li = document.createElement("li");
        const hecho = estado.hechos.includes(p.id);
        li.className = hecho ? "hecho" : "";
        const tit = document.createElement("span");
        tit.className = "pp-titulo";
        tit.textContent = `${hecho ? "✓" : "○"} ${p.titulo}`;
        li.appendChild(tit);
        if (!hecho) {
          const como = document.createElement("div");
          como.className = "pp-como";
          como.textContent = p.como;
          li.appendChild(como);
        }
        lista.appendChild(li);
      }
      caja.appendChild(lista);
      const pie = document.createElement("div");
      pie.className = "pp-pie";
      if (recorrido) {
        const r = document.createElement("button");
        r.type = "button";
        r.textContent = "Ver el recorrido guiado (10 min)";
        r.addEventListener("click", () => { estado = { ...estado, plegado: true }; guardar(); pintar(); recorrido(); });
        pie.appendChild(r);
      }
      const cerrar = document.createElement("button");
      cerrar.type = "button";
      cerrar.textContent = completo(estado) ? "Cerrar" : "No mostrar más";
      cerrar.addEventListener("click", () => { estado = { ...estado, cerrado: true }; guardar(); pintar(); });
      pie.appendChild(cerrar);
      caja.appendChild(pie);
    }

    function cumplir(id) {
      const nuevo = marcar(estado, id);
      if (nuevo === estado) return;
      estado = nuevo;
      if (completo(estado)) estado = { ...estado, plegado: false };  // al terminar se abre para felicitar
      guardar();
      pintar();
    }

    document.addEventListener("condor:api", (e) => {
      const d = e.detail || {};
      const paso = pasoDeLlamada(d.metodo, d.ruta, d.cuerpo);
      if (paso) cumplir(paso);
    });
    document.addEventListener("condor:escenario", () => cumplir("escenario"));
    document.addEventListener("condor:seleccion", (e) => { if (e.detail && e.detail.propia) cumplir("seleccion"); });
    document.addEventListener("condor:pestana", (e) => { if (e.detail && e.detail.nombre === "situacion") cumplir("situacion"); });
    const ayuda = document.getElementById("btn-ayuda");
    if (ayuda) ayuda.addEventListener("click", () => cumplir("ayuda"));
    document.addEventListener("keydown", (e) => { if (e.key === "F1") cumplir("ayuda"); });
    pintar();
    return {
      mostrar() { estado = { ...estado, cerrado: false, plegado: false }; guardar(); pintar(); },
      cumplir,
      estado: () => estado,
    };
  }

  const api = { PASOS, estadoVacio, pasoDeLlamada, marcar, pendientes, completo, crear };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else raiz.PrimerosPasos = api;
})(typeof window !== "undefined" ? window : globalThis);

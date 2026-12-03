/* Consola del instructor, panel Usuarios: solicitudes de cuenta (aprobar o rechazar), usuarios (rol, puesto, clave,
 * activar) y alumnos asignados al escenario.
 * Separado de app.js: recibe lo que usa de la aplicacion al crearse (app, api, toast...). */
(function (raiz) {
  "use strict";

  function crear(dep) {
    const { app, api, boton, enSilencio, esBando, limpiar, rutaEsc, toast, cargarComponentes, llenarAulas, siglaComponente } = dep;
    const $ = (id) => document.getElementById(id);
    function pedirClave(username) {
      return new Promise((resolve) => {
        const d = document.createElement("dialog");
        const f = document.createElement("form");
        f.method = "dialog";
        const p = document.createElement("p");
        p.textContent = `Nueva contraseña para ${username} (mín. 8 caracteres):`;
        const inp = document.createElement("input");
        inp.type = "password";
        inp.autocomplete = "new-password";
        const ok = document.createElement("button");
        ok.textContent = "Guardar";
        const no = boton("Cancelar", () => d.close(), "secundario");
        let guardar = false;
        f.append(p, inp, ok, no);
        d.appendChild(f);
        document.body.appendChild(d);
        f.addEventListener("submit", () => { guardar = true; });
        d.addEventListener("close", () => {
          resolve(guardar && inp.value ? inp.value : null);
          d.remove();
        });
        d.showModal();
        inp.focus();
      });
    }

    function selectRol(valor, etiqueta) {
      const sel = document.createElement("select");
      sel.setAttribute("aria-label", etiqueta);
      for (const r of ["instructor", "azul", "rojo", "observador"]) {
        const o = document.createElement("option");
        o.value = r; o.textContent = r; sel.appendChild(o);
      }
      sel.value = valor;
      return sel;
    }

    function selectPuesto(valor, etiqueta) {
      const sp = document.createElement("select");
      sp.title = "Repartición del TIEM dentro del bando";
      sp.setAttribute("aria-label", etiqueta);
      for (const p of Logica.PUESTOS) {
        const o = document.createElement("option");
        o.value = p.id; o.textContent = `${p.sigla} · ${p.nombre}`; sp.appendChild(o);
      }
      sp.value = Logica.puestoDe(valor).id;
      return sp;
    }

    /** Solicitudes de cuenta hechas desde la pantalla de acceso: el instructor las aprueba (con el rol y el puesto
     * pedidos o los que elija) o las rechaza. */
    function pintarSolicitudes(pendientes) {
      const previas = app.solicitudesVistas;
      app.solicitudesVistas = new Set(pendientes.map((u) => u.id));
      if (previas && pendientes.some((u) => !previas.has(u.id))) toast("Nueva solicitud de cuenta: revise el panel Usuarios", true);
      $("bloque-solicitudes").hidden = !pendientes.length;
      $("badge-solicitudes").hidden = !pendientes.length;
      $("badge-solicitudes").textContent = pendientes.length;
      const ul = $("lista-solicitudes");
      limpiar(ul);
      for (const u of pendientes) {
        const item = document.createElement("li");
        const et = document.createElement("span");
        et.textContent = `${u.username} · pide ${u.rol}${esBando(u.rol) ? ` (${Logica.PUESTOS.find((p) => p.id === u.puesto)?.sigla || "EM"})` : ""}`;
        item.appendChild(et);
        const sel = selectRol(u.rol, `Rol con que se aprueba a ${u.username}`);
        const sp = selectPuesto(u.puesto, `Puesto con que se aprueba a ${u.username}`);
        const ajustarPuesto = () => { sp.hidden = !esBando(sel.value); };
        sel.addEventListener("change", ajustarPuesto);
        ajustarPuesto();
        item.append(sel, sp);
        item.appendChild(boton("Aprobar", () => {
          // una cuenta de instructor maneja todo (usuarios, reloj, informes de ambos bandos): se confirma aparte
          if (sel.value === "instructor" && !confirm(`${u.username} tendrá cuenta de INSTRUCTOR, con control total del simulador. ¿Aprobar así?`)) return;
          api("POST", `/api/usuarios/${u.id}/aprobar`, { rol: sel.value, puesto: sp.value })
            .then(() => toast(`Cuenta de ${u.username} aprobada`, true)).catch(() => {}).finally(cargarUsuarios);
        }, "mini"));
        item.appendChild(boton("Rechazar", () => {
          if (!confirm(`¿Rechazar la solicitud de ${u.username}? Se borra y el nombre queda libre.`)) return;
          api("DELETE", `/api/usuarios/${u.id}/solicitud`).catch(() => {}).finally(cargarUsuarios);
        }));
        ul.appendChild(item);
      }
    }

    function selectAula(rol, valor, etiqueta) {
      const sp = document.createElement("select");
      sp.title = "Aula: el Estado Mayor Conjunto conduce todo el bando; el de un componente, solo sus unidades";
      sp.setAttribute("aria-label", etiqueta);
      llenarAulas(sp, rol, valor);
      return sp;
    }

    async function cargarUsuarios() {
      await cargarComponentes().catch(() => null);
      llenarAulas($("nu-componente"), $("nu-rol").value, $("nu-componente").value);
      const todos = await api("GET", "/api/usuarios", undefined, true);
      pintarSolicitudes(todos.filter((u) => u.aprobado === false));
      const usuarios = todos.filter((u) => u.aprobado !== false);
      app.usuariosLista = usuarios;
      const ul = $("lista-usuarios");
      limpiar(ul);
      for (const u of usuarios) {
        const item = document.createElement("li");
        if (!u.activo) item.className = "inactiva";
        const et = document.createElement("span");
        et.textContent = `${u.username}${u.activo ? "" : " (inactivo)"}`;
        if (u.debe_cambiar_clave) {
          et.textContent += " ·";
          const aviso = document.createElement("small");
          aviso.className = "sec";
          aviso.textContent = " contraseña provisional";
          aviso.title = "Deberá cambiarla al entrar";
          et.appendChild(aviso);
        }
        item.appendChild(et);
        const esYo = u.id === app.usuario.id;
        const sel = selectRol(u.rol, `Rol de ${u.username}`);
        sel.disabled = esYo;
        sel.addEventListener("change", () => api("PATCH", `/api/usuarios/${u.id}`, { rol: sel.value }).finally(cargarUsuarios));
        item.appendChild(sel);
        if (esBando(u.rol)) {
          const sp = selectPuesto(u.puesto, `Puesto de ${u.username}`);
          sp.addEventListener("change", () => api("PATCH", `/api/usuarios/${u.id}`, { puesto: sp.value }).finally(cargarUsuarios));
          item.appendChild(sp);
          const sa = selectAula(u.rol, u.componente || "", `Aula de ${u.username}`);
          sa.addEventListener("change", () => api("PATCH", `/api/usuarios/${u.id}`, { componente: sa.value }).finally(cargarUsuarios));
          item.appendChild(sa);
        }
        item.appendChild(boton("Clave", async () => {
          const clave = await pedirClave(u.username);
          // la contrasena puesta aqui es provisional: el usuario la cambia al entrar (salvo la propia)
          if (clave) enSilencio(api("PATCH", `/api/usuarios/${u.id}`, { password: clave }).then(() => { toast("Contraseña actualizada", true); cargarUsuarios(); }));
        }));
        if (!esYo) {
          item.appendChild(boton(u.activo ? "Desactivar" : "Activar", () => api("PATCH", `/api/usuarios/${u.id}`, { activo: !u.activo }).finally(cargarUsuarios)));
        }
        ul.appendChild(item);
      }
      if (app.escenarioId) enSilencio(cargarAsignados());
    }

    async function cargarAsignados() {
      const { usuario_ids } = await api("GET", rutaEsc("/usuarios"), undefined, true);
      const marcados = new Set(usuario_ids);
      const ul = $("lista-asignados");
      limpiar(ul);
      const candidatos = app.usuariosLista.filter((u) => u.rol !== "instructor" && u.activo);
      if (!candidatos.length) { const li = document.createElement("li"); li.className = "vacio"; li.textContent = "No hay alumnos ni observadores creados."; ul.appendChild(li); }
      for (const u of candidatos) {
        const item = document.createElement("li");
        const chk = document.createElement("input");
        chk.type = "checkbox";
        chk.checked = marcados.has(u.id);
        chk.dataset.id = String(u.id);
        chk.addEventListener("change", async () => {
          const ids = [...ul.querySelectorAll("input:checked")].map((c) => parseInt(c.dataset.id, 10));
          try { await api("PUT", rutaEsc("/usuarios"), { usuario_ids: ids }); } catch (_) { chk.checked = !chk.checked; }
        });
        const et = document.createElement("span");
        et.textContent = `${u.username} (${u.rol}${esBando(u.rol) ? " · " + (u.componente ? siglaComponente(u.rol, u.componente) + " " : "") + Logica.puestoDe(u.puesto).sigla : ""})`;
        item.append(chk, et);
        ul.appendChild(item);
      }
    }

    return { cargarUsuarios, cargarAsignados };
  }

  raiz.ConsolaUsuarios = { crear };
})(typeof window !== "undefined" ? window : globalThis);

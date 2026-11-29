/* Repeticion en 3D: la ficha de la unidad seguida (nombre, tipo, fuerza con su barra, estado, alcances, mision y
 * posicion). */
import { L, $ } from "./replay3d_base.js";

const ESTADOS = { activa: "Operativa", destruida: "Destruida", averiada: "Averiada", retirada: "Retirada" };
export function pintarFicha(u, fichas, misiones) {
  if (!u) return;
  const f = fichas[u.id] || {};
  $("ficha-nombre").textContent = u.nombre;
  $("ficha-nombre").style.color = u.bando === "azul" ? "#93c5fd" : u.bando === "rojo" ? "#fca5a5" : "#e6edf3";
  $("ficha-tipo").textContent = `${f.tipo_nombre || u.clase || u.tipo} · bando ${u.bando}`;
  const fuerza = Math.max(0, Math.min(100, Math.round(u.fuerza ?? 0)));
  const filas = [["Fuerza", `${fuerza} %`], ["Estado", ESTADOS[u.estado] || u.estado || "—"]];
  if (u.tipo === "aerea" && f.aeronaves > 1) filas.push(["Aeronaves", String(f.aeronaves)]);
  if (f.velocidad_kmh) filas.push(["Velocidad", `${f.velocidad_kmh} km/h`]);
  if (f.alcance_km) filas.push(["Alcance de armas", `${f.alcance_km} km`]);
  if (f.deteccion_km) filas.push(["Detección", `${f.deteccion_km} km`]);
  const ms = L.misionesDe(misiones, u.id);
  if (ms.length) filas.push(["Misión", ms.map((m) => `${m.rol_nombre}${m.nombre ? ` (${m.nombre})` : ""}`).join("; ")]);
  filas.push(["Posición", `${u.lat.toFixed(3)}, ${u.lon.toFixed(3)}`]);
  const dl = $("ficha-datos");
  dl.textContent = "";
  for (const [k, v] of filas) {
    const dt = document.createElement("dt"), dd = document.createElement("dd");
    dt.textContent = k;
    dd.textContent = v;
    if (k === "Fuerza") {
      const b = document.createElement("div"), sp = document.createElement("span");
      b.className = "barra-fuerza";
      sp.style.width = `${fuerza}%`;
      sp.style.background = fuerza > 60 ? "#3fb950" : fuerza > 30 ? "#d29922" : "#f85149";
      b.appendChild(sp);
      dd.appendChild(b);
    }
    dl.append(dt, dd);
  }
}

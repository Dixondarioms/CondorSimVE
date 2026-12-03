/* Repeticion en 3D: lo basico que usan las demas partes (constantes de la escena, avisos, pedidos al servidor, la foto
 * satelital del terreno y los rotulos con el nombre de cada unidad). */
import * as THREE from "../vendor/three/three.module.min.js";

export const L = window.Replay3DLogica;
export const $ = (id) => document.getElementById(id);
export const EXAGERA = 3;          // el relieve se dibuja 3 veces mas alto (si no, casi no se nota)
export const ALTURA_AVION_KM = 4;  // altura a la que se dibujan las aeronaves sobre el terreno
export const LARGO_ESTELA = 14;    // puntos de la estela de cada aeronave
const ANCHO_FOTO = 2048;
/** Retoque de la foto satelital: el mosaico Sentinel-2 sale apagado; un poco mas de color y contraste lo hace legible. */
const RETOQUE_FOTO = "saturate(1.22) contrast(1.08) brightness(1.04)";

export function aviso(texto) {
  $("aviso").hidden = !texto;
  $("aviso").textContent = texto || "";
}

export async function json(url) {
  const r = await fetch(url, { credentials: "same-origin" });
  if (!r.ok) {
    let d = "";
    try { d = (await r.json()).detail; } catch (_) { /* sin detalle */ }
    throw new Error(d || `Error ${r.status}`);
  }
  return r.json();
}

function cargarImagen(url) {
  return new Promise((ok) => {
    const im = new Image();
    im.onload = () => ok(im);
    im.onerror = () => ok(null);  // tesela que no existe: queda en negro
    im.src = url;
  });
}

/** Foto satelital (o el relieve) del rectangulo, en una imagen con las filas en latitud lineal (como el terreno). */
export async function textura(lim, mapas, tam, anchoFoto = ANCHO_FOTO) {
  const region = L.regionDeFoto(mapas, lim);
  if (!region) return null;
  const z = L.zoomPara(lim, anchoFoto, region.z_min, region.z_max);
  const t = L.teselas(lim, z);
  if (t.lista.length > 400) return null;
  const mosaico = document.createElement("canvas");
  mosaico.width = t.columnas * 256;
  mosaico.height = t.filas * 256;
  const cm = mosaico.getContext("2d");
  const pedir = L.teselasDeLaRegion(t.lista, region.bbox, z);  // fuera de la region no hay fotos descargadas
  const imagenes = await Promise.all(pedir.map((p) => cargarImagen(`/static/${region.carpeta}/${region.id}/${z}/${p.x}/${p.y}.jpg`)));
  pedir.forEach((p, i) => { if (imagenes[i]) cm.drawImage(imagenes[i], (p.x - t.x0) * 256, (p.y - t.y0) * 256); });
  const ancho = Math.min(anchoFoto, mosaico.width);
  const alto = Math.max(2, Math.round(ancho * tam.alto / tam.ancho));
  const salida = document.createElement("canvas");
  salida.width = ancho;
  salida.height = alto;
  const cs = salida.getContext("2d");
  cs.filter = RETOQUE_FOTO;  // donde el navegador no lo soporte, se ignora
  const sx = (L.lon2x(lim.w, z) - t.x0) * 256;
  const sw = (L.lon2x(lim.e, z) - L.lon2x(lim.w, z)) * 256;
  for (let j = 0; j < alto; j++) {  // fila a fila: de Mercator a latitud lineal
    const lat = lim.n - (lim.n - lim.s) * (j + 0.5) / alto;
    const sy = (L.lat2y(lat, z) - t.y0) * 256;
    cs.drawImage(mosaico, sx, sy, sw, 1, 0, j, ancho, 1);
  }
  const tex = new THREE.CanvasTexture(salida);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 16;  // el renderizador lo limita a lo que admite la placa
  tex.generateMipmaps = true;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  return { tex, fuente: region.carpeta === "tiles_sat" ? "Satélite: Sentinel-2 cloudless (EOX, CC BY 4.0)" : "Relieve del mapa del Cóndor" };
}

export function etiqueta(texto, color) {
  const c = document.createElement("canvas");
  const g = c.getContext("2d");
  g.font = "600 28px Segoe UI, sans-serif";
  c.width = Math.ceil(g.measureText(texto).width) + 20;
  c.height = 40;
  g.font = "600 28px Segoe UI, sans-serif";
  g.fillStyle = "rgba(13,17,23,.75)";
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = color;
  g.fillText(texto, 10, 29);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  // toneMapped: false: los rotulos conservan su color exacto (la escena usa el tono filmico)
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true, toneMapped: false, fog: false }));
  s.renderOrder = 10;  // los rotulos, siempre encima de todo
  s.userData.relacion = c.width / c.height;
  return s;
}

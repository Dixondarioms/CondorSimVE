/* Convierte los modelos 3D de modelos.json en archivos livianos (.c3d) para el visor 3D del Cóndor
 * (frontend/static/modelos3d/, los lee js/replay3d_mallas.js).
 *
 *   exportar.html                      todos los modelos que tienen `largo_real` en modelos.json
 *   exportar.html?modelo=f35           uno solo
 *   &triangulos=5000                   detalle de cada modelo (por defecto 5000 triangulos)
 *
 * Para cada modelo: junta sus partes, lo endereza como el render de imagenes (parametros de modelos.json: arriba, rotz,
 * nariz, color, pintar, sin, recorte), lo lleva a su largo real en metros, le baja el detalle, calcula normales con
 * aristas vivas y guarda un .c3d via POST /guardar. Las texturas no se guardan: cada material queda con su color medio.
 *
 * Formato .c3d (little endian): "CND3", uint32 vertices, uint32 indices, float32 metros por unidad de posicion,
 * float32 largo, envergadura y alto (m); int16 posiciones (x estribor, y arriba, -z proa); int8 normales;
 * uint8 colores sRGB; uint16 indices (uint32 con mas de 65535 vertices). Cada bloque empieza en multiplo de 4. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { STLLoader } from "three/addons/loaders/STLLoader.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { mergeGeometries, mergeVertices, toCreasedNormals } from "three/addons/utils/BufferGeometryUtils.js";
import { SimplifyModifier } from "three/addons/modifiers/SimplifyModifier.js";
import { quitarPiezas, recortar } from "./ajustes.mjs";

const q = new URLSearchParams(location.search);
const TRIANGULOS = Number(q.get("triangulos") || 5000);
const ARISTA = (35 * Math.PI) / 180;  // pliegues de mas de 35 grados quedan vivos (bordes de alas, cabina)
const estado = document.getElementById("estado");
const vistas = document.getElementById("vistas");
const log = (t) => { estado.textContent += `\n${t}`; };

/** Color medio de una textura (sRGB -> lineal), o blanco si no se puede leer. */
function colorMedio(tex) {
  const img = tex && tex.image;
  if (!img || !img.width) return new THREE.Color(1, 1, 1);
  const c = document.createElement("canvas");
  c.width = c.height = 16;
  const ctx = c.getContext("2d");
  ctx.drawImage(img, 0, 0, 16, 16);
  const d = ctx.getImageData(0, 0, 16, 16).data;
  let r = 0, g = 0, b = 0, n = 0;
  for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 20) { r += d[i]; g += d[i + 1]; b += d[i + 2]; n++; }
  if (!n) return new THREE.Color(1, 1, 1);
  return new THREE.Color().setRGB(r / n / 255, g / n / 255, b / n / 255, THREE.SRGBColorSpace);
}

async function cargarParte({ url, ext }) {
  if (ext === "stl") {
    const m = new THREE.Mesh(await new STLLoader().loadAsync(url));
    m.userData.sinPintura = true;
    return m;
  }
  if (ext === "obj") {
    const obj = await new OBJLoader().loadAsync(url);
    obj.traverse((o) => { o.userData.sinPintura = true; });
    return obj;
  }
  return (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url)).scene;
}

/** Una sola geometria (posicion + color por vertice, sin indices) con todo el modelo en coordenadas del mundo. */
function juntar(modelo, pintura, pintarTodo, soloOpacos = false) {
  modelo.updateMatrixWorld(true);
  const geos = [];
  modelo.traverse((o) => {
    if (!o.isMesh) return;
    // ?opacos=1: sin las piezas casi transparentes (discos de rotor "en movimiento"), que el .c3d dibujaria solidas
    if (soloOpacos && [].concat(o.material).every((m) => m.transparent && m.opacity < 0.5)) return;
    const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone();
    const n = g.attributes.position.count;
    // los glb comprimidos guardan las posiciones en enteros normalizados (se recortarian al moverlas): primero a float
    const pos = new Float32Array(n * 3);
    // las mallas con esqueleto (p. ej. palas de rotor animadas) van donde las ponen sus huesos, no donde quedan sin ellos
    const huesos = o.isSkinnedMesh && o.geometry.attributes.skinIndex && o.geometry.attributes.skinWeight;
    const v = new THREE.Vector3();
    for (let i = 0; i < n; i++) {
      v.fromBufferAttribute(g.attributes.position, i);
      // applyBoneTransform lee el esqueleto de la malla original (indexada): su numero de vertice
      if (huesos) o.applyBoneTransform(o.geometry.index ? o.geometry.index.getX(i) : i, v);
      pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z;
    }
    const col = new Float32Array(n * 3);
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const tono = (m) => {
      if (pintarTodo || o.userData.sinPintura || !m) return pintura.clone();
      const c = (m.color ? m.color.clone() : new THREE.Color(1, 1, 1));
      return m.map ? c.multiply(colorMedio(m.map)) : c;
    };
    const rangos = Array.isArray(o.material) && g.groups.length
      ? g.groups.map((gr) => [gr.start, gr.start + gr.count, mats[gr.materialIndex]])
      : [[0, n, mats[0]]];
    const previo = g.attributes.color;
    for (const [a, b, m] of rangos) {
      const c = tono(m);
      for (let i = a; i < Math.min(b, n); i++) {
        const k = previo && m && m.vertexColors ? [previo.getX(i), previo.getY(i), previo.getZ(i)] : [1, 1, 1];
        col[i * 3] = c.r * k[0]; col[i * 3 + 1] = c.g * k[1]; col[i * 3 + 2] = c.b * k[2];
      }
    }
    const limpia = new THREE.BufferGeometry();
    limpia.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    limpia.applyMatrix4(o.matrixWorld);
    limpia.setAttribute("color", new THREE.BufferAttribute(col, 3));
    geos.push(limpia);
  });
  return mergeGeometries(geos, false);
}

function codificar(geo, medidas) {
  const pos = geo.attributes.position, nor = geo.attributes.normal, col = geo.attributes.color, idx = geo.index;
  const nv = pos.count, ni = idx.count;
  let maxAbs = 1e-6;
  for (let i = 0; i < nv * 3; i++) maxAbs = Math.max(maxAbs, Math.abs(pos.array[i]));
  const escala = maxAbs / 32767;
  const al4 = (x) => (x + 3) & ~3;
  const oPos = 28, oNor = al4(oPos + nv * 6), oCol = al4(oNor + nv * 3), oIdx = al4(oCol + nv * 3);
  const anchoIdx = nv > 65535 ? 4 : 2;
  const buf = new ArrayBuffer(oIdx + ni * anchoIdx);
  const dv = new DataView(buf);
  "CND3".split("").forEach((ch, i) => dv.setUint8(i, ch.charCodeAt(0)));
  dv.setUint32(4, nv, true); dv.setUint32(8, ni, true); dv.setFloat32(12, escala, true);
  dv.setFloat32(16, medidas.largo, true); dv.setFloat32(20, medidas.envergadura, true); dv.setFloat32(24, medidas.alto, true);
  const P = new Int16Array(buf, oPos, nv * 3), N = new Int8Array(buf, oNor, nv * 3), C = new Uint8Array(buf, oCol, nv * 3);
  const c = new THREE.Color();
  for (let i = 0; i < nv; i++) {
    for (let k = 0; k < 3; k++) {
      P[i * 3 + k] = Math.round(pos.array[i * 3 + k] / escala);
      N[i * 3 + k] = Math.round(nor.array[i * 3 + k] * 127);
    }
    c.setRGB(col.getX(i), col.getY(i), col.getZ(i)).convertLinearToSRGB();
    C[i * 3] = Math.round(Math.min(1, c.r) * 255); C[i * 3 + 1] = Math.round(Math.min(1, c.g) * 255); C[i * 3 + 2] = Math.round(Math.min(1, c.b) * 255);
  }
  const I = anchoIdx === 4 ? new Uint32Array(buf, oIdx, ni) : new Uint16Array(buf, oIdx, ni);
  I.set(idx.array);
  return buf;
}

/** Cuatro vistas del resultado (arriba, costado, frente y tres cuartos) para revisarlo a ojo. */
function mostrar(id, geo, medidas) {
  const px = 220;
  const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  r.setSize(px, px);
  r.outputColorSpace = THREE.SRGBColorSpace;
  const escena = new THREE.Scene();
  escena.add(new THREE.HemisphereLight(0xe3ecff, 0x59636f, 1.4));
  const sol = new THREE.DirectionalLight(0xffffff, 2.2);
  sol.position.set(-0.4, 1, 0.5);
  escena.add(sol);
  escena.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, metalness: 0.15 })));
  const m = Math.max(medidas.largo, medidas.envergadura) * 0.6;
  const cam = new THREE.OrthographicCamera(-m, m, m, -m, 0.1, 1000);
  const fig = document.createElement("div");
  fig.innerHTML = `<b>${id}</b> ${geo.index.count / 3} triangulos · largo ${medidas.largo.toFixed(1)} m · envergadura ${medidas.envergadura.toFixed(1)} m · alto ${medidas.alto.toFixed(1)} m<br>`;
  for (const [p, up] of [[[0, 100, 0], [0, 0, -1]], [[100, 0, 0], [0, 1, 0]], [[0, 0, -100], [0, 1, 0]], [[60, 45, 60], [0, 1, 0]]]) {
    cam.position.set(...p); cam.up.set(...up); cam.lookAt(0, 0, 0);
    r.render(escena, cam);
    const c = document.createElement("canvas");
    c.width = c.height = px;
    c.getContext("2d").drawImage(r.domElement, 0, 0);
    fig.appendChild(c);
  }
  vistas.appendChild(fig);
  r.dispose();
}

async function exportar(id, datos) {
  const t0 = performance.now();
  const p = new URLSearchParams(datos.parametros);
  const pintura = new THREE.Color(`#${p.get("color") || "8e99a6"}`);
  const partes = await (await fetch(`/partes/${id}`)).json();
  if (!partes.length) throw new Error("sin partes (falta --modelo en servidor.py)");
  const modelo = new THREE.Group();
  for (const parte of partes) modelo.add(await cargarParte(parte));
  if (p.get("arriba") === "z") modelo.rotation.x = -Math.PI / 2;
  if (p.get("rotz")) modelo.rotation.z = (Number(p.get("rotz")) * Math.PI) / 180;
  if (p.get("roty")) modelo.rotation.y = (Number(p.get("roty")) * Math.PI) / 180;  // los que vienen girados en planta
  quitarPiezas(modelo, p.get("sin"));
  recortar(modelo, p.get("recorte"));
  let geo = juntar(modelo, pintura, !!p.get("pintar"), !!p.get("opacos"));
  const antes = geo.attributes.position.count / 3;

  // proa hacia -z, largo real en metros, centrado en el origen
  // en los parametros "+z" llega como " z" (el + de una direccion es un espacio)
  const nariz = (p.get("nariz") || "-z").trim().replace(/^([xz])$/, "+$1");
  const eje = new THREE.Vector3(...{ "+x": [1, 0, 0], "-x": [-1, 0, 0], "+z": [0, 0, 1], "-z": [0, 0, -1] }[nariz]);
  geo.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(eje, new THREE.Vector3(0, 0, -1)));
  geo.computeBoundingBox();
  const tam0 = geo.boundingBox.getSize(new THREE.Vector3());
  const centro = geo.boundingBox.getCenter(new THREE.Vector3());
  geo.translate(-centro.x, -centro.y, -centro.z);
  geo.scale(datos.largo_real / tam0.z, datos.largo_real / tam0.z, datos.largo_real / tam0.z);

  // menos detalle: se unen los vertices repetidos y se quitan hasta quedar cerca de TRIANGULOS
  geo = mergeVertices(geo, 1e-4 * datos.largo_real);
  const sobran = geo.attributes.position.count - Math.round(TRIANGULOS / 2);
  if (sobran > 0) geo = new SimplifyModifier().modify(geo, sobran);
  geo.deleteAttribute("normal");
  geo = mergeVertices(toCreasedNormals(geo, ARISTA), 1e-5);

  geo.computeBoundingBox();
  const t = geo.boundingBox.getSize(new THREE.Vector3());
  const medidas = { largo: t.z, envergadura: t.x, alto: t.y };
  const buf = codificar(geo, medidas);
  const resp = await fetch(`/guardar?nombre=${id}.c3d`, { method: "POST", body: buf });
  if (!resp.ok) throw new Error(`no se pudo guardar (${resp.status})`);
  mostrar(id, geo, medidas);
  log(`${id}: ${Math.round(antes)} -> ${geo.index.count / 3} triangulos, ${(buf.byteLength / 1024).toFixed(0)} KB, `
    + `${medidas.largo.toFixed(1)} x ${medidas.envergadura.toFixed(1)} x ${medidas.alto.toFixed(1)} m, ${((performance.now() - t0) / 1000).toFixed(1)} s`);
}

const catalogo = await (await fetch("/modelos.json")).json();
const ids = q.get("modelo") ? [q.get("modelo")] : Object.keys(catalogo).filter((k) => catalogo[k].largo_real);
estado.textContent = `Exportando ${ids.length} modelos con ~${TRIANGULOS} triangulos…`;
let errores = 0;
for (const id of ids) {
  try { await exportar(id, catalogo[id]); } catch (e) { errores++; log(`ERROR ${id}: ${e.message}`); }
}
document.title = errores ? `ERRORES ${errores}` : `LISTO ${ids.length}`;
log(errores ? `Terminado con ${errores} errores.` : "Terminado.");

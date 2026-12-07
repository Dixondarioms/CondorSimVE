/* Renderiza un modelo .glb de aeronave a imagenes (sprites) para el mapa del simulador.
 *
 *   ?modelo=f16&modo=inspeccion          vistas superior, lateral y frontal (para elegir el eje de la proa)
 *   ?modelo=f16&modo=render&nariz=-z&largo=14.5&marco=13&pasos=24&px=256
 *                                        genera un PNG por rumbo (0, 15, ... 345) y los guarda via POST /guardar
 *   ?modelo=f16&modo=ficha&nariz=-z      la imagen de la ficha (ficha_<id>.png, fondo transparente): 3/4 desde
 *                                        adelante a la izquierda (?azimut=50&elevacion=18); la usa fichas.py
 *
 * Camara ortografica inclinada 42 grados y vista desde el sur, igual que el modelo procedural (modelo3d.js):
 * la proa apunta al "norte" de la imagen cuando el rumbo es 0 y gira en sentido horario. El tamaño es real
 * (`largo` en metros y `marco` = semilado del cuadro en metros), asi que un Su-33 se ve mayor que un F-16. */
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { STLLoader } from "three/addons/loaders/STLLoader.js";
import { OBJLoader } from "three/addons/loaders/OBJLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const q = new URLSearchParams(location.search);
const id = q.get("modelo") || "f16";
const modo = q.get("modo") || "inspeccion";
const px = Number(q.get("px") || 256);
const pasos = Number(q.get("pasos") || 24);
const estado = document.getElementById("estado");
const vistas = document.getElementById("vistas");
const log = (t) => { estado.textContent += `\n${t}`; };
const PITCH = (42 * Math.PI) / 180;

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(px, px);
renderer.setClearColor(0x000000, 0);
renderer.outputColorSpace = THREE.SRGBColorSpace;

const escena = new THREE.Scene();
escena.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
escena.environmentIntensity = 0.55;
const sol = new THREE.DirectionalLight(0xffffff, 2.4);
sol.position.set(-0.45, 0.84, 0.3).multiplyScalar(40); // arriba, desde el oeste y algo hacia la camara (sur = +z)
escena.add(sol);
escena.add(new THREE.HemisphereLight(0xe3ecff, 0x59636f, 0.7));

// Las partes del modelo (glb con su pintura; STL u OBJ sin ella: se pintan de un solo tono, ?color=rrggbb).
const pintura = new THREE.MeshStandardMaterial({ color: new THREE.Color(`#${q.get("color") || "8e99a6"}`), roughness: 0.62, metalness: 0.18 });
async function cargarParte({ url, ext }) {
  if (ext === "stl") {
    const geo = await new STLLoader().loadAsync(url);
    geo.computeVertexNormals();
    return new THREE.Mesh(geo, pintura);
  }
  if (ext === "obj") {
    const obj = await new OBJLoader().loadAsync(url);
    obj.traverse((o) => { if (o.isMesh) { o.geometry.computeVertexNormals(); o.material = pintura; } });
    return obj;
  }
  return (await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url)).scene; // glb comprimidos (glTF-Transform)
}
log(`Cargando las partes de ${id} ...`);
const partes = await (await fetch(`/partes/${id}`)).json();
const modelo = new THREE.Group();
for (const p of partes) modelo.add(await cargarParte(p));
// los STL suelen venir con Z hacia arriba (impresion 3D): ?arriba=z los endereza (Y arriba, como glTF); ?rotz=90 gira
// sobre Z los que vienen acostados de costado
if (q.get("arriba") === "z") modelo.rotation.x = -Math.PI / 2;
if (q.get("rotz")) modelo.rotation.z = (Number(q.get("rotz")) * Math.PI) / 180;
if (q.get("roty")) modelo.rotation.y = (Number(q.get("roty")) * Math.PI) / 180;  // los que vienen girados en planta
// ?pintar=1: un solo tono tambien para los glb (p. ej. para quitar escarapelas o libreas ajenas)
if (q.get("pintar")) modelo.traverse((o) => { if (o.isMesh) o.material = pintura; });
// ?normales=1: recalcula las normales desde las caras (modelos con normales invertidas, que se ven oscuros con luz)
if (q.get("normales")) modelo.traverse((o) => { if (o.isMesh) o.geometry.computeVertexNormals(); });
// ?dobles=1: caras visibles por ambos lados (modelos con partes de caras invertidas, p. ej. un ala que no se ve desde arriba)
if (q.get("dobles")) modelo.traverse((o) => { if (o.isMesh) for (const m of [].concat(o.material)) m.side = THREE.DoubleSide; });
// ?sin=Object_2,Object_7: quita piezas (o lineas) por nombre (p. ej. el disco de suelo que traen algunos vehiculos)
if (q.get("sin")) {
  const fuera = new Set(q.get("sin").split(","));
  const quitar = [];
  modelo.traverse((o) => { if ((o.isMesh || o.isLine || o.isPoints) && fuera.has(o.name)) quitar.push(o); });
  for (const o of quitar) o.removeFromParent();
}
// ?recorte=z,-1e9,0: deja solo las caras (y lineas) que caen enteras entre esos valores del eje (coordenadas del
// archivo, ya enderezado); para los archivos que traen dos copias del mismo modelo dentro de las mismas piezas
if (q.get("recorte")) {
  const [eje, a, b] = q.get("recorte").split(",");
  const k = { x: 0, y: 1, z: 2 }[eje], lo = Number(a), hi = Number(b);
  const v = new THREE.Vector3();
  modelo.updateMatrixWorld(true);
  modelo.traverse((o) => {
    const lado = o.isMesh ? 3 : o.isLineSegments ? 2 : o.isPoints ? 1 : 0;  // vertices por cara, segmento o punto
    if (!lado) return;
    const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry;
    const pos = g.attributes.position, quedan = [];
    for (let t = 0; t < pos.count; t += lado) {
      let dentro = true;
      for (let s = 0; s < lado; s++) {
        const c = v.fromBufferAttribute(pos, t + s).applyMatrix4(o.matrixWorld).getComponent(k);
        if (c < lo || c > hi) dentro = false;
      }
      if (dentro) quedan.push(t);
    }
    const nueva = new THREE.BufferGeometry();
    for (const [nombre, at] of Object.entries(g.attributes)) {
      const n = at.itemSize, arr = new Float32Array(quedan.length * lado * n);
      quedan.forEach((t, i) => { for (let s = 0; s < lado; s++) for (let c = 0; c < n; c++) arr[(i * lado + s) * n + c] = at.getComponent(t + s, c); });
      nueva.setAttribute(nombre, new THREE.BufferAttribute(arr, n));
    }
    o.geometry = nueva;
  });
}
escena.add(modelo);
modelo.updateMatrixWorld(true);
const caja = new THREE.Box3().setFromObject(modelo);
const tam = caja.getSize(new THREE.Vector3());
const centro = caja.getCenter(new THREE.Vector3());
let triangulos = 0;
modelo.traverse((o) => { if (o.isMesh) { triangulos += (o.geometry.index ? o.geometry.index.count : o.geometry.attributes.position.count) / 3; } });
log(`Modelo ${id}: caja ${tam.x.toFixed(2)} x ${tam.y.toFixed(2)} x ${tam.z.toFixed(2)} (x,y,z), ${Math.round(triangulos)} triangulos.`);
modelo.position.sub(centro); // centrado en el origen

function camara(marco) {
  return new THREE.OrthographicCamera(-marco, marco, marco, -marco, 0.1, 400);
}

if (modo === "inspeccion") {
  const marco = Math.max(tam.x, tam.y, tam.z) * 0.62;
  const cam = camara(marco);
  const vista = (nombre, pos, arriba) => {
    cam.position.set(...pos);
    cam.up.set(...arriba);
    cam.lookAt(0, 0, 0);
    renderer.render(escena, cam);
    const c = document.createElement("canvas");
    c.width = c.height = px / 2;
    c.getContext("2d").drawImage(renderer.domElement, 0, 0, px / 2, px / 2);
    const fig = document.createElement("figure");
    fig.style.margin = "2px";
    fig.append(c, Object.assign(document.createElement("figcaption"), { textContent: nombre }));
    vistas.appendChild(fig);
  };
  vista("desde +y (arriba): x a la derecha, -z hacia arriba", [0, 100, 0], [0, 0, -1]);
  vista("desde +x (costado): -z a la izquierda", [100, 0, 0], [0, 1, 0]);
  vista("desde +z (frente/atras): x a la derecha", [0, 0, 100], [0, 1, 0]);
  log("Listo. Elija el eje de la proa (nariz=+x|-x|+z|-z) mirando la vista superior.");
} else if (modo === "ficha") {
  // ---- imagen de la ficha de la aeronave: la misma pose para todas (3/4 desde adelante a la izquierda y algo
  // arriba), fondo transparente y solo el cuadro del avion; fichas.py la pone sobre el fondo comun de las fotos
  const nariz = q.get("nariz") || "-z";
  const eje = { "+x": [1, 0, 0], "-x": [-1, 0, 0], "+z": [0, 0, 1], "-z": [0, 0, -1] }[nariz];
  const alineador = new THREE.Group();
  escena.remove(modelo);
  alineador.add(modelo);
  escena.add(alineador);
  alineador.quaternion.setFromUnitVectors(new THREE.Vector3(...eje), new THREE.Vector3(0, 0, -1)); // proa a -z, ala izquierda a -x
  alineador.updateMatrixWorld(true);
  const esfera = new THREE.Box3().setFromObject(alineador).getBoundingSphere(new THREE.Sphere());
  alineador.position.sub(esfera.center);
  const grados = (g) => (g * Math.PI) / 180;
  const az = grados(Number(q.get("azimut") ?? 50));     // desde la proa hacia la izquierda
  const el = grados(Number(q.get("elevacion") ?? 18));  // sobre el horizonte
  const fov = 20;
  const dist = esfera.radius / Math.sin(grados(fov / 2)) * 1.03;
  const cam = new THREE.PerspectiveCamera(fov, 16 / 10, dist * 0.02, dist * 4);
  cam.position.set(-Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).multiplyScalar(dist);
  cam.lookAt(0, 0, 0);
  // luz principal desde arriba, del lado de la camara y algo por detras de las alas (modela la nariz y el fuselaje);
  // ?sol=x,y,z, ?isol= y ?amb= la cambian (para probar; las imagenes de las fichas usan los valores por defecto)
  sol.position.set(...(q.get("sol") || "-0.45,1,0.25").split(",").map(Number)).multiplyScalar(dist);
  sol.intensity = Number(q.get("isol") || 2.6);
  escena.environmentIntensity = Number(q.get("amb") || 0.3);
  // 1) borrador chico para medir donde cae el avion en el cuadro
  const [bw, bh] = [960, 600];
  renderer.setSize(bw, bh);
  renderer.render(escena, cam);
  const lienzo = Object.assign(document.createElement("canvas"), { width: bw, height: bh });
  const ctx = lienzo.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(renderer.domElement, 0, 0);
  const pix = ctx.getImageData(0, 0, bw, bh).data;
  let [x0, y0, x1, y1] = [bw, bh, -1, -1];
  for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) {
    if (pix[(y * bw + x) * 4 + 3] > 4) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
  }
  if (x1 < 0) { log("ERROR: el modelo no se ve"); document.title = `ERROR ${id}`; throw new Error("vacio"); }
  // 2) solo esa parte del cuadro (con un margen), a buena resolucion: el lado mayor mide ?lado= px (1800)
  const margen = 4;
  [x0, y0, x1, y1] = [Math.max(0, x0 - margen), Math.max(0, y0 - margen), Math.min(bw, x1 + 1 + margen), Math.min(bh, y1 + 1 + margen)];
  const k = Number(q.get("lado") || 1800) / Math.max(x1 - x0, y1 - y0);
  const [ancho, alto] = [Math.round((x1 - x0) * k), Math.round((y1 - y0) * k)];
  cam.setViewOffset(bw * k, bh * k, x0 * k, y0 * k, ancho, alto);
  renderer.setSize(ancho, alto);
  renderer.render(escena, cam);
  const blob = await new Promise((r) => renderer.domElement.toBlob(r, "image/png"));
  const nombre = `ficha_${id}.png`;
  const resp = await fetch(`/guardar?nombre=${nombre}`, { method: "POST", body: blob });
  const c = document.createElement("canvas");
  c.width = ancho / 4;
  c.height = alto / 4;
  c.getContext("2d").drawImage(renderer.domElement, 0, 0, c.width, c.height);
  vistas.appendChild(c);
  log(resp.ok ? `Imagen de la ficha de ${id} guardada (${nombre}).` : `ERROR guardando ${nombre}: ${resp.status}`);
  document.title = resp.ok ? `LISTO ${id}` : `ERROR ${id}`;
} else {
  // ---- render de sprites
  const nariz = q.get("nariz") || "-z";
  const largo = Number(q.get("largo") || 15);
  const marcoPedido = q.get("marco") || "13";
  const eje = { "+x": [1, 0, 0], "-x": [-1, 0, 0], "+z": [0, 0, 1], "-z": [0, 0, -1] }[nariz];
  const alineador = new THREE.Group();
  escena.remove(modelo);
  alineador.add(modelo);
  const giro = new THREE.Group();
  giro.add(alineador);
  escena.add(giro);
  alineador.quaternion.setFromUnitVectors(new THREE.Vector3(...eje), new THREE.Vector3(0, 0, -1)); // proa al norte (-z)
  const largoModelo = Math.abs(eje[0]) ? tam.x : tam.z;
  alineador.scale.setScalar(largo / largoModelo);
  // marco=auto: el cuadro justo para que el modelo quepa en cualquier rumbo (radio horizontal + algo de su altura)
  giro.updateMatrixWorld(true);
  const caja2 = new THREE.Box3().setFromObject(giro).getSize(new THREE.Vector3());
  const marco = marcoPedido === "auto"
    ? Math.round((1.04 * Math.hypot(caja2.x / 2, caja2.z / 2) + 0.35 * caja2.y) * 100) / 100
    : Number(marcoPedido);
  const cam = camara(marco);
  cam.position.set(0, Math.sin(PITCH) * 100, Math.cos(PITCH) * 100);
  cam.lookAt(0, 0, 0);
  log(`Render de ${id}: nariz ${nariz}, largo ${largo} m (escala ${(largo / largoModelo).toFixed(4)}), marco ±${marco} m, ${pasos} rumbos.`);
  for (let i = 0; i < pasos; i++) {
    const rumbo = (360 / pasos) * i;
    giro.rotation.y = -(rumbo * Math.PI) / 180; // rumbo horario visto desde arriba
    renderer.render(escena, cam);
    const blob = await new Promise((r) => renderer.domElement.toBlob(r, "image/png"));
    const nombre = `${id}_${String(Math.round(rumbo)).padStart(3, "0")}.png`;
    const resp = await fetch(`/guardar?nombre=${nombre}`, { method: "POST", body: blob });
    const c = document.createElement("canvas");
    c.width = c.height = 64;
    c.getContext("2d").drawImage(renderer.domElement, 0, 0, 64, 64);
    vistas.appendChild(c);
    if (!resp.ok) { log(`ERROR guardando ${nombre}: ${resp.status}`); break; }
  }
  log(`Terminado: ${pasos} imagenes de ${id} guardadas.`);
  document.title = `LISTO ${id} marco=${marco}`;
}

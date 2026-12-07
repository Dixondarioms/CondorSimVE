/* Visor 3D de la ficha de una unidad: el modelo real (static/modelos3d/<id>.c3d, los mismos de la vista 3D) en lugar
 * de su imagen, para girarlo con el raton (o el dedo) y acercarlo con la rueda. Lo abre js/visor3d_enlace.js. Hay un
 * solo visor abierto a la vez (cada uno es un contexto WebGL); se libera solo cuando su ficha sale de la pagina. */
import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";
import "./replay3d_logica.js";  // window.Replay3DLogica.leerC3d

const modelos = new Map();  // id -> promesa de los datos del .c3d (se baja una vez)
let abierto = null;

function cargar(id) {
  if (!modelos.has(id)) {
    modelos.set(id, fetch(`/static/modelos3d/${encodeURIComponent(id)}.c3d`)
      .then((r) => (r.ok ? r.arrayBuffer() : null))
      .then((b) => (b ? window.Replay3DLogica.leerC3d(b) : null))
      .catch(() => null));
  }
  return modelos.get(id);
}

/** Abre el visor del modelo `id` dentro de `marco` (un elemento con position: relative). Devuelve {cerrar} o null si
 *  el modelo no se pudo leer. `alCerrar`: se llama al cerrarlo (por el boton, por otro visor o al salir de la pagina). */
export async function abrir(marco, id, { alCerrar } = {}) {
  const d = await cargar(id);
  if (!d || !marco.isConnected) return null;
  if (abierto) abierto.cerrar();

  const ancho = Math.max(120, marco.clientWidth), alto = Math.max(100, marco.clientHeight);
  const render = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  render.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  render.setSize(ancho, alto);
  render.toneMapping = THREE.ACESFilmicToneMapping;
  render.toneMappingExposure = 1.15;
  const lienzo = render.domElement;
  lienzo.className = "visor3d-lienzo";
  lienzo.setAttribute("aria-label", "Modelo 3D: arrastre para girarlo y use la rueda para acercarlo");
  marco.appendChild(lienzo);

  const escena = new THREE.Scene();
  escena.add(new THREE.HemisphereLight(0xdde8ff, 0x6b7484, 1.7));  // el suelo devuelve algo de luz: de abajo no queda negro
  const sol = new THREE.DirectionalLight(0xffffff, 2.2);
  sol.position.set(-3, 5, -2);
  escena.add(sol);
  const contra = new THREE.DirectionalLight(0x9fb4d8, 0.8);  // luz de atras: separa el contorno del fondo
  contra.position.set(3, 2, 4);
  escena.add(contra);
  const abajo = new THREE.DirectionalLight(0xc8d2e0, 0.6);
  abajo.position.set(0, -4, 1);
  escena.add(abajo);

  // el modelo: x estribor, y arriba, -z proa, en metros; centrado en su caja
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(d.posiciones, 3));
  g.setAttribute("normal", new THREE.BufferAttribute(d.normales, 3));
  g.setAttribute("color", new THREE.BufferAttribute(d.colores, 3));
  g.setIndex(new THREE.BufferAttribute(d.indices, 1));
  g.computeBoundingBox();
  const centro = g.boundingBox.getCenter(new THREE.Vector3());
  g.translate(-centro.x, -centro.y, -centro.z);
  g.computeBoundingSphere();
  const radio = g.boundingSphere.radius || 1;
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.5, metalness: 0.25, side: THREE.DoubleSide });
  const malla = new THREE.Mesh(g, material);
  escena.add(malla);
  // sombra suave en el piso, para que no flote en el vacio
  const sombra = new THREE.Mesh(new THREE.CircleGeometry(radio * 0.9, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.22, depthWrite: false }));
  sombra.position.y = g.boundingBox.min.y - radio * 0.02;
  escena.add(sombra);

  // la misma pose de la imagen de la ficha: 3/4 desde adelante a la izquierda y un poco arriba
  const camara = new THREE.PerspectiveCamera(32, ancho / alto, radio / 100, radio * 40);
  const distancia = radio / Math.sin(THREE.MathUtils.degToRad(32 / 2)) * (ancho / alto < 1.3 ? 1.25 : 1.02);
  camara.position.copy(new THREE.Vector3(-0.75, 0.38, -0.95).normalize().multiplyScalar(distancia));
  const controles = new OrbitControls(camara, lienzo);
  controles.enableDamping = true;
  controles.enablePan = false;
  controles.minDistance = radio * 1.3;
  controles.maxDistance = distancia * 2.5;
  controles.autoRotate = true;  // gira solo hasta que se lo toca
  controles.autoRotateSpeed = 1.2;
  controles.addEventListener("start", () => { controles.autoRotate = false; });
  // que el arrastre no seleccione la tarjeta ni mueva lo que hay detras
  for (const ev of ["pointerdown", "click", "wheel"]) lienzo.addEventListener(ev, (e) => e.stopPropagation());

  let vivo = true;
  function cuadro() {
    if (!vivo) return;
    if (!lienzo.isConnected) { cerrar(); return; }  // la ficha se redibujo sin el
    const w = marco.clientWidth, h = marco.clientHeight;
    if (w && h && (w !== render.domElement.width / render.getPixelRatio() || h !== render.domElement.height / render.getPixelRatio())) {
      render.setSize(w, h);
      camara.aspect = w / h;
      camara.updateProjectionMatrix();
    }
    controles.update();
    render.render(escena, camara);
    requestAnimationFrame(cuadro);
  }
  function cerrar() {
    if (!vivo) return;
    vivo = false;
    controles.dispose();
    g.dispose();
    material.dispose();
    sombra.geometry.dispose();
    sombra.material.dispose();
    render.dispose();
    render.forceContextLoss();
    lienzo.remove();
    if (abierto && abierto.cerrar === cerrar) abierto = null;
    if (alCerrar) alCerrar();
  }
  requestAnimationFrame(cuadro);
  abierto = { cerrar };
  return abierto;
}

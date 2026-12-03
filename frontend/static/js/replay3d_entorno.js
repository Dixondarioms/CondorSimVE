/* Repeticion en 3D: el entorno de la escena. Cielo en degradado con estrellas de noche, el mar (un plano de agua que
 * refleja el sol y tapa los parches de distinto tono que tiene el mar en la foto satelital) y la malla del relieve,
 * tanto la del area del ejercicio como la del terreno de contexto que la rodea hasta el horizonte. */
import * as THREE from "../vendor/three/three.module.min.js";
import { EXAGERA } from "./replay3d_base.js";

/** Profundidad (km de escena) a la que se hunde el fondo del mar bajo el plano del agua: lo justo para que la costa
 *  quede limpia sin que el agua tape las playas. */
const FONDO_MAR_KM = 0.06;

/** Malla del relieve con la foto encima. `alt`: {ancho, alto, alturas} (m, fila a fila de norte a sur). Lo que esta a
 *  nivel del mar se hunde un poco para que lo cubra el agua. `hueco` (opcional, en km de escena: {x0, x1, z0, z1})
 *  quita los triangulos que caen enteros adentro: alli va la malla detallada del area del ejercicio. */
export function crearRelieve(alt, tam, mapa, { hueco = null, bajar = 0 } = {}) {
  const geo = new THREE.PlaneGeometry(tam.ancho, tam.alto, alt.ancho - 1, alt.alto - 1);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let k = 0; k < pos.count; k++) {
    const h = alt.alturas[k] || 0;
    pos.setY(k, (h <= 0 ? -FONDO_MAR_KM : (h / 1000) * EXAGERA) - bajar);
  }
  if (hueco) {
    const dentro = (i) => {
      const x = pos.getX(i), z = pos.getZ(i);
      return x > hueco.x0 && x < hueco.x1 && z > hueco.z0 && z < hueco.z1;
    };
    const idx = geo.index.array, quedan = [];
    for (let t = 0; t < idx.length; t += 3) {
      if (!(dentro(idx[t]) && dentro(idx[t + 1]) && dentro(idx[t + 2]))) quedan.push(idx[t], idx[t + 1], idx[t + 2]);
    }
    geo.setIndex(quedan);
  }
  geo.computeVertexNormals();
  const material = new THREE.MeshStandardMaterial(mapa ? { map: mapa, roughness: 0.95, metalness: 0 } : { color: 0x6f8f5a, roughness: 1 });
  const malla = new THREE.Mesh(geo, material);
  malla.receiveShadow = true;
  malla.castShadow = true;
  return malla;
}

/** Textura de olas: ruido suave en un canvas, como mapa de normales que se desliza para que el agua se mueva. */
function texturaOlas() {
  const n = 256;
  const c = document.createElement("canvas");
  c.width = c.height = n;
  const g = c.getContext("2d");
  const img = g.createImageData(n, n);
  // suma de ondas en varias direcciones (periodicas en el cuadro: la textura se repite sin costuras)
  const ondas = [[1, 2, 0.9], [3, -1, 0.6], [-2, 3, 0.5], [5, 4, 0.3], [-6, 1, 0.25], [7, -5, 0.2], [2, 9, 0.15]];
  const altura = (x, y) => ondas.reduce((s, [a, b, w], k) => s + w * Math.sin((2 * Math.PI * (a * x + b * y)) / n + k * 1.7), 0);
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const dx = altura(x + 1, y) - altura(x - 1, y), dy = altura(x, y + 1) - altura(x, y - 1);
      const i = (y * n + x) * 4;
      img.data[i] = 128 + Math.max(-127, Math.min(127, -dx * 90));
      img.data[i + 1] = 128 + Math.max(-127, Math.min(127, -dy * 90));
      img.data[i + 2] = 255;
      img.data[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

/** El mar: un plano de agua grande a nivel cero que llega hasta el horizonte. */
export class Mar {
  constructor(escena, lado) {
    this.olas = texturaOlas();
    const tamano = lado * 14;
    this.olas.repeat.set(tamano / (lado * 0.06), tamano / (lado * 0.06));
    this.material = new THREE.MeshStandardMaterial({
      color: 0x1c5478, roughness: 0.16, metalness: 0.1, normalMap: this.olas, normalScale: new THREE.Vector2(0.35, 0.35),
      transparent: true, opacity: 0.93,
    });
    const geo = new THREE.PlaneGeometry(tamano, tamano);
    geo.rotateX(-Math.PI / 2);
    this.malla = new THREE.Mesh(geo, this.material);
    this.malla.receiveShadow = true;
    // primero entre lo transparente: rutas, cupulas, estelas y rotulos se dibujan despues, encima del agua
    this.malla.renderOrder = -1;
    escena.add(this.malla);
  }

  aplicar(luz) {
    this.material.color.setHex(luz.agua);
    this.material.roughness = luz.noche ? 0.3 : 0.16 + 0.25 * luz.nubes;
  }

  /** Las olas se deslizan despacio (ahora: milisegundos). */
  actualizar(ahora) {
    this.olas.offset.set((ahora / 90000) % 1, (ahora / 130000) % 1);
  }
}

/** Cielo: cupula con el degradado del horizonte (color de la niebla) al cenit, y estrellas de noche. Sigue a la camara
 *  para que nunca se llegue a su borde. */
export class Cielo {
  constructor(escena, lado) {
    const radio = lado * 4;
    this.material = new THREE.ShaderMaterial({
      uniforms: { cenit: { value: new THREE.Color(0x3e78c4) }, horizonte: { value: new THREE.Color(0x9cc3e6) } },
      vertexShader: `varying vec3 vDir;
        void main() { vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
      fragmentShader: `uniform vec3 cenit; uniform vec3 horizonte; varying vec3 vDir;
        void main() {
          float h = clamp(vDir.y, 0.0, 1.0);
          // cerca del horizonte se queda en el color de la bruma (sin linea dura con el mar lejano) y sube suave al cenit
          gl_FragColor = vec4(mix(horizonte, cenit, smoothstep(0.0, 0.55, h)), 1.0);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
      side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false,
    });
    this.cupula = new THREE.Mesh(new THREE.SphereGeometry(radio, 32, 16), this.material);
    this.cupula.renderOrder = -10;
    this.cupula.frustumCulled = false;
    escena.add(this.cupula);

    // estrellas: puntos al azar en la mitad de arriba de la cupula (semilla fija: siempre el mismo cielo)
    let semilla = 7;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
    const cuantas = 1400, p = new Float32Array(cuantas * 3), col = new Float32Array(cuantas * 3);
    for (let k = 0; k < cuantas; k++) {
      const a = azar() * Math.PI * 2, y = 0.06 + azar() * 0.94, r = Math.sqrt(1 - y * y);
      p.set([Math.cos(a) * r * radio * 0.95, y * radio * 0.95, Math.sin(a) * r * radio * 0.95], k * 3);
      const brillo = 0.45 + azar() * 0.55;
      col.set([brillo, brillo, brillo * (0.9 + azar() * 0.2)], k * 3);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(p, 3));
    geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
    this.matEstrellas = new THREE.PointsMaterial({ size: 2.2, sizeAttenuation: false, vertexColors: true, transparent: true, opacity: 0,
      depthWrite: false, fog: false });  // con prueba de profundidad: las montanas tapan las estrellas
    this.estrellas = new THREE.Points(geo, this.matEstrellas);
    this.estrellas.renderOrder = -9;
    this.estrellas.frustumCulled = false;
    escena.add(this.estrellas);
  }

  aplicar(luz) {
    this.material.uniforms.cenit.value.setHex(luz.cenit);
    this.material.uniforms.horizonte.value.setHex(luz.cielo);
    this.matEstrellas.opacity = luz.estrellas || 0;
    this.estrellas.visible = this.matEstrellas.opacity > 0.01;
  }

  /** La cupula y las estrellas van centradas en la camara. */
  seguir(camara) {
    this.cupula.position.copy(camara.position);
    this.estrellas.position.copy(camara.position);
  }
}

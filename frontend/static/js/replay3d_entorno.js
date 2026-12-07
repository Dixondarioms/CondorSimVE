/* Repeticion en 3D: el entorno de la escena. Cielo en degradado con estrellas de noche, el mar (un plano de agua que
 * refleja el sol y tapa los parches de distinto tono que tiene el mar en la foto satelital) y la malla del relieve,
 * tanto la del area del ejercicio como la del terreno de contexto que la rodea hasta el horizonte. */
import * as THREE from "../vendor/three/three.module.min.js";
import { EXAGERA, L } from "./replay3d_base.js";

/** Profundidad (km de escena) a la que se hunde el fondo del mar bajo el plano del agua: lo justo para que la costa
 *  quede limpia sin que el agua tape las playas. */
export const FONDO_MAR_KM = 0.06;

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

/** Foto satelital detallada del sector que mira la camara, mezclada en el material del relieve (sin otra malla
 *  encima: no hay parpadeo entre dos superficies). Fuera del sector, o donde la foto no tiene teselas (alfa 0), se ve
 *  la foto general; el borde se funde suave. */
export class FotoDetalle {
  constructor() {
    this.uniforms = {
      detalleMapa: { value: null },
      detalleRect: { value: new THREE.Vector4(0, 0, 1, 1) },  // x0, z0, x1, z1 en km de escena
      detalleMezcla: { value: 0 },
      // rectangulo (x0, z0, x1, z1) donde la malla general no se dibuja: alli va el relieve fino (RelieveFino)
      relieveHueco: { value: new THREE.Vector4(0, 0, 0, 0) },
    };
    this.objetivo = 0;
  }

  /** Agrega la mezcla al material (MeshStandardMaterial) de una malla de relieve. `hueco`: la malla general del
   *  area, que deja de dibujarse donde esta el relieve fino. */
  aplicarA(material, { hueco = false } = {}) {
    const u = this.uniforms;
    material.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, u);
      sh.vertexShader = "varying vec2 vPisoXZ;\n" + sh.vertexShader.replace("#include <begin_vertex>",
        "#include <begin_vertex>\n  vPisoXZ = (modelMatrix * vec4(transformed, 1.0)).xz;");
      sh.fragmentShader = "uniform sampler2D detalleMapa; uniform vec4 detalleRect; uniform float detalleMezcla; uniform vec4 relieveHueco; varying vec2 vPisoXZ;\n" +
        sh.fragmentShader.replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>${hueco ? `
  if (vPisoXZ.x > relieveHueco.x && vPisoXZ.x < relieveHueco.z && vPisoXZ.y > relieveHueco.y && vPisoXZ.y < relieveHueco.w) discard;` : ""}`)
        .replace("#include <map_fragment>", `#include <map_fragment>
  {
    vec2 uvD = (vPisoXZ - detalleRect.xy) / (detalleRect.zw - detalleRect.xy);
    // se lee siempre (fuera de un if: los mipmaps necesitan las derivadas de los pixeles vecinos)
    vec4 fotoD = texture2D(detalleMapa, vec2(clamp(uvD.x, 0.0, 1.0), 1.0 - clamp(uvD.y, 0.0, 1.0)));
    float borde = smoothstep(0.0, 0.08, min(min(uvD.x, uvD.y), min(1.0 - uvD.x, 1.0 - uvD.y)));
    diffuseColor.rgb = mix(diffuseColor.rgb, diffuse * fotoD.rgb, detalleMezcla * borde * fotoD.a);
  }`);
    };
    material.customProgramCacheKey = () => (hueco ? "foto-detalle-hueco" : "foto-detalle");
    material.needsUpdate = true;
  }

  /** Pone la foto nueva del sector (la anterior se libera). */
  poner(tex, rect) {
    const viejo = this.uniforms.detalleMapa.value;
    this.uniforms.detalleMapa.value = tex;
    this.uniforms.detalleRect.value.set(rect.x0, rect.z0, rect.x1, rect.z1);
    if (viejo && viejo !== tex) viejo.dispose();
    this.objetivo = 1;
  }

  /** Aparece y desaparece suave (dt en segundos). */
  actualizar(dt) {
    const m = this.uniforms.detalleMezcla;
    if (!this.uniforms.detalleMapa.value) { m.value = 0; return; }
    m.value += Math.sign(this.objetivo - m.value) * Math.min(Math.abs(this.objetivo - m.value), dt * 2.5);
  }
}

/** Relieve fino del sector que mira la camara: una malla mas densa (alturas interpoladas del servidor) en lugar de la
 *  general, que alli no se dibuja (FotoDetalle: hueco). En el borde coincide con la general (sin costura) y al
 *  aparecer, cambiar o irse se transforma de a poco desde lo que se veia. */
export class RelieveFino {
  /** `base`: {hKm, ancho, alto, rect} de la malla general; `material`: el de la malla fina (con la foto general y la
   *  detallada); `detalle`: la FotoDetalle (su hueco). */
  constructor(escena, base, material, detalle) {
    Object.assign(this, { escena, base, material, detalle });
    this.actual = null;  // {malla, rect, n, hIni, hFin, hVer, t}
    this.saliendo = null;
    this.escalaY = 1;  // exageracion elegida respecto de la de las alturas (EXAGERA): se aplica a la malla, no a los datos
  }

  /** Cambia la exageracion de las mallas (las alturas guardadas no cambian). */
  escalar(k) {
    this.escalaY = k;
    for (const a of [this.actual, this.saliendo]) if (a) a.malla.scale.y = k;
  }

  /** Altura (km de escena) que se ve en (x, z) segun la malla fina, o null fuera de ella. */
  altura(x, z) {
    const a = this.actual;
    return a ? L.alturaEnGrilla(a.hVer, a.n, a.n, a.rect, x, z) : null;
  }

  /** Altura de la malla general en (x, z) (en el borde del area si cae afuera). */
  alturaGeneral(x, z) {
    const b = this.base, r = b.rect;
    return L.alturaEnGrilla(b.hKm, b.ancho, b.alto, r, Math.max(r.x0, Math.min(r.x1, x)), Math.max(r.z0, Math.min(r.z1, z)));
  }

  /** Pone el relieve fino de `rect` ({x0, x1, z0, z1}, n x n vertices) con las alturas finales `hFin` (km). */
  poner(rect, n, hFin) {
    const geo = new THREE.PlaneGeometry(rect.x1 - rect.x0, rect.z1 - rect.z0, n - 1, n - 1);
    geo.rotateX(-Math.PI / 2);
    geo.translate((rect.x0 + rect.x1) / 2, 0, (rect.z0 + rect.z1) / 2);
    const pos = geo.attributes.position, uv = geo.attributes.uv, b = this.base.rect;
    const hIni = new Float32Array(n * n);
    for (let k = 0; k < pos.count; k++) {
      const x = pos.getX(k), z = pos.getZ(k);
      // la misma foto general que la malla del area (u de oeste a este, v = 1 al norte)
      uv.setXY(k, (x - b.x0) / (b.x1 - b.x0), 1 - (z - b.z0) / (b.z1 - b.z0));
      // parte de lo que se veia: la malla fina anterior donde la habia, si no la general
      const h = this.altura(x, z);
      hIni[k] = h ?? this.alturaGeneral(x, z);
      pos.setY(k, hIni[k]);
    }
    geo.computeVertexNormals();
    const malla = new THREE.Mesh(geo, this.material);
    malla.scale.y = this.escalaY;
    malla.receiveShadow = malla.castShadow = true;
    this.escena.add(malla);
    if (this.actual) this.quitar(this.actual);
    if (this.saliendo) { this.quitar(this.saliendo); this.saliendo = null; }
    this.actual = { malla, rect, n, hIni, hFin, hVer: hIni.slice(), t: 0 };
    this.detalle.uniforms.relieveHueco.value.set(rect.x0, rect.z0, rect.x1, rect.z1);
  }

  /** Vuelve de a poco al relieve general y despues se quita. */
  retirar() {
    const a = this.actual;
    if (!a) return;
    const pos = a.malla.geometry.attributes.position;
    const hFin = new Float32Array(a.n * a.n);
    for (let k = 0; k < pos.count; k++) hFin[k] = this.alturaGeneral(pos.getX(k), pos.getZ(k));
    this.saliendo = { ...a, hIni: a.hVer.slice(), hFin, t: 0 };
    this.actual = null;
  }

  quitar(a) {
    this.escena.remove(a.malla);
    a.malla.geometry.dispose();
  }

  /** Avanza la transformacion (dt en segundos). Devuelve true el cuadro en que termina (las unidades se reacomodan). */
  actualizar(dt) {
    let termino = false;
    for (const a of [this.actual, this.saliendo]) {
      if (!a || a.t >= 1) continue;
      a.t = Math.min(1, a.t + dt / 0.7);
      const k = a.t * a.t * (3 - 2 * a.t);
      const pos = a.malla.geometry.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        a.hVer[i] = a.hIni[i] + (a.hFin[i] - a.hIni[i]) * k;
        pos.setY(i, a.hVer[i]);
      }
      pos.needsUpdate = true;
      a.malla.geometry.computeVertexNormals();
      if (a.t >= 1) termino = true;
    }
    if (this.saliendo && this.saliendo.t >= 1) {
      this.quitar(this.saliendo);
      this.saliendo = null;
      if (!this.actual) this.detalle.uniforms.relieveHueco.value.set(0, 0, 0, 0);
    }
    return termino;
  }
}

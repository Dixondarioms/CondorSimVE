/* Efectos de la repeticion en 3D (los usa replay3d.js): disparos (misil con su humo, obus en arco o trazadora) que siguen a su
 * blanco y terminan en una explosion; cupulas de alcance de las defensas antiaereas y de los radares (con su barrido);
 * nubes y lluvia segun el clima. Las cuentas puras (trayectorias, luz, alcances) estan en replay3d_logica.js. */
import * as THREE from "../vendor/three/three.module.min.js";

const L = window.Replay3DLogica;

/** Textura de un brillo redondo (centro blanco, borde transparente), para el fuego y la cabeza de los misiles. */
function texturaBrillo() {
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  const r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, "rgba(255,255,255,1)");
  r.addColorStop(0.25, "rgba(255,220,150,.9)");
  r.addColorStop(0.6, "rgba(255,120,40,.35)");
  r.addColorStop(1, "rgba(255,80,0,0)");
  g.fillStyle = r;
  g.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(c);
}

/** Textura de una nube: varios circulos difusos superpuestos. */
function texturaNube() {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 128;
  const g = c.getContext("2d");
  let semilla = 7;
  const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < 22; k++) {
    const x = 50 + azar() * 156, y = 50 + azar() * 34, r = 22 + azar() * 30;
    const d = g.createRadialGradient(x, y, 0, x, y, r);
    d.addColorStop(0, "rgba(255,255,255,.55)");
    d.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = d;
    g.fillRect(0, 0, 256, 128);
  }
  return new THREE.CanvasTexture(c);
}

/** Pone los puntos de una linea que cambia de largo (estelas) en un buffer fijo de `max` puntos: three.js no deja
 * agrandar un buffer ya creado con setFromPoints. */
export function ponerPuntos(geo, puntos, max) {
  let attr = geo.getAttribute("position");
  if (!attr || attr.count < max) {
    attr = new THREE.BufferAttribute(new Float32Array(max * 3), 3);
    attr.setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute("position", attr);
  }
  const n = Math.min(max, puntos.length);
  for (let k = 0; k < n; k++) attr.setXYZ(k, puntos[k].x, puntos[k].y, puntos[k].z);
  attr.needsUpdate = true;
  geo.setDrawRange(0, n);
  geo.computeBoundingSphere();
}

let BRILLO = null;
const brillo = () => BRILLO || (BRILLO = texturaBrillo());

/** Textura de una bocanada de humo: manchas difusas encimadas (no un circulo liso), para que el humo tenga cuerpo. */
let HUMO = null;
function texturaHumo() {
  if (HUMO) return HUMO;
  const c = document.createElement("canvas");
  c.width = c.height = 64;
  const g = c.getContext("2d");
  let semilla = 5;
  const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
  for (let k = 0; k < 14; k++) {
    const a = azar() * Math.PI * 2, d = azar() * 12;
    const x = 32 + Math.cos(a) * d, y = 32 + Math.sin(a) * d, r = 12 + azar() * 10;
    const m = g.createRadialGradient(x, y, 0, x, y, r);
    m.addColorStop(0, "rgba(255,255,255,.45)");
    m.addColorStop(1, "rgba(255,255,255,0)");
    g.fillStyle = m;
    g.fillRect(0, 0, 64, 64);
  }
  HUMO = new THREE.CanvasTexture(c);
  return HUMO;
}

// ---------------------------------------------------------------------------------------------------- particulas
const VERT_PARTICULA = `
attribute vec4 aVel;     // velocidad (km/s de escena) y gravedad
attribute vec2 aVida;    // nace (s desde el inicio) y dura (s)
attribute vec3 aTam;     // diametro al nacer, al morir (km) y giro inicial
attribute vec4 aColor0;
attribute vec4 aColor1;
uniform float uAhora;
uniform float uAlto;     // alto del lienzo en pixeles
varying vec4 vColor;
varying float vGiro;
#include <common>
#include <logdepthbuf_pars_vertex>
void main() {
  float edad = uAhora - aVida.x;
  float k = edad / aVida.y;
  if (k < 0.0 || k > 1.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); gl_PointSize = 0.0; return; }
  vec3 p = position + aVel.xyz * edad - vec3(0.0, 0.5 * aVel.w * edad * edad, 0.0);
  vec4 mv = modelViewMatrix * vec4(p, 1.0);
  gl_Position = projectionMatrix * mv;
  float tam = mix(aTam.x, aTam.y, sqrt(k));
  gl_PointSize = clamp(tam * projectionMatrix[1][1] * uAlto * 0.5 / max(0.001, -mv.z), 1.0, 512.0);
  vColor = mix(aColor0, aColor1, k);
  vColor.a *= smoothstep(0.0, 0.06, k);
  vGiro = aTam.z + edad * 0.4;
  #include <logdepthbuf_vertex>
}`;
const FRAG_PARTICULA = `
uniform sampler2D uMapa;
varying vec4 vColor;
varying float vGiro;
#include <common>
#include <logdepthbuf_pars_fragment>
void main() {
  #include <logdepthbuf_fragment>
  vec2 c = gl_PointCoord - 0.5;
  float s = sin(vGiro), co = cos(vGiro);
  vec2 uv = vec2(co * c.x - s * c.y, s * c.x + co * c.y) + 0.5;
  float a = texture2D(uMapa, uv).a * vColor.a;
  if (a < 0.004) discard;
  float luz = mix(1.12, 0.82, gl_PointCoord.y);  // arriba mas claro: el humo parece tener volumen
  gl_FragColor = vec4(vColor.rgb * luz, a);
}`;

const hexRGB = (h, a) => [((h >> 16) & 255) / 255, ((h >> 8) & 255) / 255, (h & 255) / 255, a];

/**
 * Sistema de particulas (humo o fuego) en un solo objeto: cada particula nace con posicion, velocidad, vida, tamaño y
 * color, y la GPU calcula donde esta y como se ve en cada cuadro (en la CPU solo se escriben las nuevas, en un anillo
 * de `max` lugares: las mas viejas se reemplazan). `aditivo`: suma luz (fuego, chispas); si no, tapa (humo).
 */
export class Particulas {
  constructor(escena, max, aditivo) {
    this.max = max;
    this.i = 0;
    this.t0 = performance.now();
    this.desde = Infinity;
    this.hasta = -1;
    const geo = new THREE.BufferGeometry();
    const attr = (n) => new THREE.BufferAttribute(new Float32Array(max * n), n).setUsage(THREE.DynamicDrawUsage);
    geo.setAttribute("position", attr(3));
    geo.setAttribute("aVel", attr(4));
    geo.setAttribute("aVida", attr(2));
    geo.setAttribute("aTam", attr(3));
    geo.setAttribute("aColor0", attr(4));
    geo.setAttribute("aColor1", attr(4));
    this.attrs = ["position", "aVel", "aVida", "aTam", "aColor0", "aColor1"].map((n) => geo.getAttribute(n));
    this.limpiar();
    this.uniformes = { uAhora: { value: 0 }, uAlto: { value: 800 }, uMapa: { value: aditivo ? brillo() : texturaHumo() } };
    this.puntos = new THREE.Points(geo, new THREE.ShaderMaterial({
      uniforms: this.uniformes, vertexShader: VERT_PARTICULA, fragmentShader: FRAG_PARTICULA,
      transparent: true, depthWrite: false, blending: aditivo ? THREE.AdditiveBlending : THREE.NormalBlending,
    }));
    this.puntos.frustumCulled = false;
    this.puntos.renderOrder = aditivo ? 3 : 2;
    const v = new THREE.Vector2();
    this.puntos.onBeforeRender = (r) => { r.getDrawingBufferSize(v); this.uniformes.uAlto.value = v.y; };
    escena.add(this.puntos);
  }

  /** Una particula en `p` (Vector3). `vel`: [x, y, z] km/s; `grav`: km/s²; `tam`: [al nacer, al morir] km;
   * `c0`/`c1`: [r, g, b, a] al nacer y al morir. */
  emitir(p, { vel = [0, 0, 0], grav = 0, vida = 1, tam = [1, 1], c0 = [1, 1, 1, 1], c1 = [1, 1, 1, 0] }) {
    const i = this.i;
    this.i = (i + 1) % this.max;
    const [pos, av, vi, ta, co0, co1] = this.attrs;
    pos.setXYZ(i, p.x, p.y, p.z);
    av.setXYZW(i, vel[0], vel[1], vel[2], grav);
    vi.setXY(i, (performance.now() - this.t0) / 1000, vida);
    ta.setXYZ(i, tam[0], tam[1], Math.random() * 6.283);
    co0.setXYZW(i, c0[0], c0[1], c0[2], c0[3]);
    co1.setXYZW(i, c1[0], c1[1], c1[2], c1[3]);
    this.desde = Math.min(this.desde, i);
    this.hasta = Math.max(this.hasta, i);
  }

  actualizar(ahora) {
    this.uniformes.uAhora.value = (ahora - this.t0) / 1000;
    if (this.hasta < 0) return;
    for (const a of this.attrs) {  // solo se sube a la GPU el tramo escrito en este cuadro
      a.clearUpdateRanges();
      a.addUpdateRange(this.desde * a.itemSize, (this.hasta - this.desde + 1) * a.itemSize);
      a.needsUpdate = true;
    }
    this.desde = Infinity;
    this.hasta = -1;
  }

  /** Apaga todas (al saltar a otro momento). */
  limpiar() {
    const vida = this.attrs[2];
    for (let k = 0; k < this.max; k++) vida.setXY(k, -1e6, 1);
    this.desde = 0;
    this.hasta = this.max - 1;
  }
}

const azar = (a, b) => a + Math.random() * (b - a);
/** Vector al azar de largo `v` hacia arriba (elevacion entre `e0` y `e1` radianes). */
function haciaArriba(v, e0 = 0, e1 = Math.PI / 2) {
  const a = Math.random() * Math.PI * 2, e = azar(e0, e1);
  return [Math.cos(a) * Math.cos(e) * v, Math.sin(e) * v, Math.sin(a) * Math.cos(e) * v];
}
const HUMO_CLARO = [hexRGB(0xe7e5e4, 0.6), hexRGB(0x9ca3af, 0)];
const HUMO_NEGRO = [hexRGB(0x332e2b, 0.8), hexRGB(0x78716c, 0)];
const LLAMA = [hexRGB(0xfff1c2, 1), hexRGB(0xff4a0a, 0)];

// ---------------------------------------------------------------------------------------------------- disparos
const GEO_MISIL = new THREE.CylinderGeometry(0.05, 0.06, 0.8, 8).translate(0, -0.1, 0)
  .rotateX(Math.PI / 2);  // el cuerpo hacia +z (lookAt)
const GEO_OJIVA = new THREE.ConeGeometry(0.05, 0.22, 8).translate(0, 0.41, 0).rotateX(Math.PI / 2);
const GEO_ALETAS = new THREE.BoxGeometry(0.26, 0.01, 0.14).translate(0, 0, -0.42);
const GEO_OBUS = new THREE.SphereGeometry(0.16, 8, 6);
const GEO_ANILLO = new THREE.RingGeometry(0.85, 1, 48).rotateX(-Math.PI / 2);

/**
 * Disparos en vuelo y explosiones. `tamano(pos)` devuelve el radio base (km de escena) de una explosion vista
 * desde la camara actual, para que se vean igual de lejos que de cerca. El humo y el fuego son particulas (ver
 * Particulas); las mismas sirven para las unidades dañadas (`humo`, `fuego`).
 */
export class Disparos {
  constructor(escena, tamano) {
    this.escena = escena;
    this.tamano = tamano;
    this.vivos = [];
    this.humo = new Particulas(escena, 16000, false);
    this.fuego = new Particulas(escena, 5000, true);
  }

  /** `desde`: Vector3; `blanco()`: Vector3 actual del defensor (el disparo lo sigue); `rapidez`: velocidad de la
   * repeticion (a mas rapidez, vuelos mas cortos); `fuerte`: el blanco quedo destruido (explosion mayor);
   * `alImpacto()`: se llama al llegar. */
  lanzar({ desde, blanco, tipo, color, rapidez = 1, fuerte = false, alImpacto = null }) {
    const b0 = blanco();
    const dist = Math.hypot(b0.x - desde.x, b0.z - desde.z);
    const dur = (L.vueloDisparo(dist) * 1000) / Math.max(1, rapidez / 2);
    const g = new THREE.Group();
    let cabeza = null, llama = null;
    if (tipo === "misil") {
      const mat = new THREE.MeshBasicMaterial({ color: 0xf1f5f9 });
      cabeza = new THREE.Mesh(GEO_MISIL, mat);
      cabeza.add(new THREE.Mesh(GEO_OJIVA, mat), new THREE.Mesh(GEO_ALETAS, mat));
      llama = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xffc070, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      llama.position.z = -0.62;  // la tobera
      cabeza.add(llama);
    } else if (tipo === "obus") {
      cabeza = new THREE.Mesh(GEO_OBUS, new THREE.MeshBasicMaterial({ color: 0xffa040 }));
    } else {
      cabeza = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xfff080, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
      cabeza.scale.setScalar(0.5);
    }
    g.add(cabeza);
    const estela = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color, transparent: true, opacity: 1 }));
    estela.visible = tipo === "trazadora";  // misiles y obuses dejan humo (particulas)
    this.escena.add(g, estela);
    this.vivos.push({ g, cabeza, llama, estela, puntos: [], tipo, desde: desde.clone(), blanco, inicio: performance.now(), dur, fuerte,
      explosion: null, previa: desde.clone(), alImpacto });
    if (tipo !== "trazadora") this.salida(desde, tipo === "misil");
  }

  /** Fogonazo y nube de polvo en el lanzador. */
  salida(pos, misil) {
    const T = this.tamano(pos) * (misil ? 0.6 : 0.35);
    for (let k = 0; k < (misil ? 14 : 6); k++) {
      const v = haciaArriba(T * azar(0.4, 1.1), 0, 0.6);
      this.humo.emitir(pos, { vel: v, vida: azar(1.5, 3), tam: [T * 0.6, T * 2.2], c0: hexRGB(0xd6d3d1, 0.5), c1: HUMO_CLARO[1] });
    }
    for (let k = 0; k < 6; k++) {
      this.fuego.emitir(pos, { vel: haciaArriba(T * 1.5, 0.2, 1.2), vida: azar(0.12, 0.3), tam: [T * 1.2, T * 0.3], c0: LLAMA[0], c1: LLAMA[1] });
    }
  }

  /** Humo y fuego del motor entre la posicion previa y la actual (bocanadas cada medio tamaño: rastro continuo). */
  rastro(d, pos, atras) {
    const misil = d.tipo === "misil";
    const T = this.tamano(pos) * (misil ? 0.42 : 0.22);
    const largo = d.previa.distanceTo(pos);
    const n = Math.min(14, Math.max(1, Math.round(largo / (T * 0.35))));
    const q = new THREE.Vector3();
    for (let k = 0; k < n; k++) {
      q.lerpVectors(d.previa, pos, (k + 1) / n).addScaledVector(atras, T * 0.8);
      const deriva = [azar(-0.08, 0.08) * T, azar(0.02, 0.12) * T, azar(-0.08, 0.08) * T];
      this.humo.emitir(q, misil
        ? { vel: deriva, vida: azar(2.6, 4), tam: [T * 0.5, T * 2.6], c0: HUMO_CLARO[0], c1: HUMO_CLARO[1] }
        : { vel: deriva, vida: azar(0.6, 1), tam: [T * 0.4, T * 1.2], c0: hexRGB(0xa8a29e, 0.35), c1: HUMO_CLARO[1] });
    }
    if (misil) {
      this.fuego.emitir(q, { vel: [atras.x * T * 3, atras.y * T * 3, atras.z * T * 3], vida: 0.14, tam: [T * 0.9, T * 0.2], c0: LLAMA[0], c1: LLAMA[1] });
    }
    d.previa.copy(pos);
  }

  actualizar(ahora) {
    const atras = new THREE.Vector3();
    for (let i = this.vivos.length - 1; i >= 0; i--) {
      const d = this.vivos[i];
      const k = (ahora - d.inicio) / d.dur;
      if (k < 1) {
        const b = d.blanco();
        const p = L.puntoDisparo(d.desde, b, k, d.tipo);
        const q = L.puntoDisparo(d.desde, b, Math.min(1, k + 0.03), d.tipo);
        d.g.position.set(p.x, p.y, p.z);
        d.g.lookAt(q.x, q.y, q.z);
        d.g.scale.setScalar(this.tamano(d.g.position) * 1.1);
        if (d.llama) d.llama.scale.setScalar(azar(0.55, 0.95));  // la llama del motor titila
        if (d.tipo === "trazadora") {
          d.puntos.push(d.g.position.clone());
          while (d.puntos.length > 4) d.puntos.shift();
          ponerPuntos(d.estela.geometry, d.puntos, 4);
        } else {
          atras.set(p.x - q.x, p.y - q.y, p.z - q.z).normalize();
          this.rastro(d, d.g.position, atras);
        }
        continue;
      }
      if (!d.explosion) {
        d.g.visible = false;
        d.explosion = this.explotar(d.blanco(), d.fuerte || d.tipo !== "trazadora", d.fuerte);
        d.finEstela = ahora;
        if (d.alImpacto) d.alImpacto();
      }
      const edadEstela = (ahora - d.finEstela) / 400;
      d.estela.material.opacity = Math.max(0, 1 - edadEstela);
      const sigue = d.explosion.actualizar(ahora);
      if (!sigue && edadEstela >= 1) {
        this.quitar(d);
        this.vivos.splice(i, 1);
      }
    }
    this.humo.actualizar(ahora);
    this.fuego.actualizar(ahora);
  }

  /** Explosion: destello, onda expansiva en el suelo y particulas: bola de fuego, esquirlas que caen y una columna
   * de humo negro que sube y se abre. Devuelve {actualizar(ahora)} (las particulas siguen solas). */
  explotar(pos, grande, fuerte) {
    const R = this.tamano(pos) * (fuerte ? 1.8 : grande ? 1.1 : 0.5);
    // bola de fuego: llamas que se abren y se apagan del blanco amarillento al rojo
    for (let k = 0; k < (fuerte ? 34 : grande ? 20 : 8); k++) {
      this.fuego.emitir(pos, { vel: haciaArriba(R * azar(0.8, 2.4), -0.2, 1.5), grav: -R * 0.6, vida: azar(0.45, fuerte ? 1.3 : 0.9),
        tam: [R * azar(0.7, 1.1), R * azar(1.6, 2.4)], c0: hexRGB(0xfff0b0, 1), c1: hexRGB(0xff3d00, 0) });
    }
    // esquirlas: chispas que salen disparadas y caen
    for (let k = 0; k < (fuerte ? 44 : grande ? 24 : 10); k++) {
      this.fuego.emitir(pos, { vel: haciaArriba(R * azar(2.5, 6), 0.15, 1.3), grav: R * 7, vida: azar(0.7, 1.6),
        tam: [R * 0.22, R * 0.08], c0: hexRGB(0xffe08a, 1), c1: hexRGB(0xff6a00, 0) });
    }
    // humo: primero oscuro y denso, sube y se aclara mientras se abre
    if (grande) {
      for (let k = 0; k < (fuerte ? 30 : 14); k++) {
        const p = pos.clone().add(new THREE.Vector3(azar(-0.5, 0.5) * R, azar(0, 0.6) * R, azar(-0.5, 0.5) * R));
        const v = haciaArriba(R * azar(0.2, 0.5), 0.3, 1.4);
        v[1] += R * azar(0.35, fuerte ? 0.9 : 0.6);
        this.humo.emitir(p, { vel: v, vida: azar(3, fuerte ? 8 : 5.5), tam: [R * 1.1, R * azar(3, 4.5)],
          c0: hexRGB(0x292524, 0.85), c1: hexRGB(0x78716c, 0) });
      }
    }
    const g = new THREE.Group();
    g.position.copy(pos);
    const destello = new THREE.Sprite(new THREE.SpriteMaterial({ map: brillo(), color: 0xfff2c0, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
    const onda = new THREE.Mesh(GEO_ANILLO, new THREE.MeshBasicMaterial({ color: 0xffe0a0, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false }));
    g.add(onda, destello);
    this.escena.add(g);
    const inicio = performance.now();
    const DUR = 900;
    return {
      actualizar: (ahora) => {
        const s = (ahora - inicio) / 1000;
        if (s * 1000 >= DUR) {
          this.escena.remove(g);
          destello.material.dispose();
          onda.material.dispose();
          return false;
        }
        const ease = 1 - Math.pow(1 - Math.min(1, s / 0.3), 3);
        destello.scale.setScalar(R * (1.5 + 4 * ease));
        destello.material.opacity = Math.max(0, 1 - s / 0.35);
        onda.scale.setScalar(R * (0.5 + (fuerte ? 5 : 3.5) * Math.min(1, s / 0.8)));
        onda.material.opacity = Math.max(0, 0.7 * (1 - s / 0.8));
        return true;
      },
    };
  }

  quitar(d) {
    this.escena.remove(d.g, d.estela);
    d.estela.geometry.dispose();
    d.estela.material.dispose();
    d.cabeza.material.dispose();
    if (d.llama) d.llama.material.dispose();
  }

  /** Borra todo (al saltar a otro momento con la barra). */
  limpiar() {
    for (const d of this.vivos) {
      this.quitar(d);
      if (d.explosion) d.explosion.actualizar(Infinity);
    }
    this.vivos = [];
    this.humo.limpiar();
    this.fuego.limpiar();
  }
}

/**
 * Humo y fuego de las unidades dañadas: cada cuadro, segun el aspecto del daño (Replay3DLogica.aspectoDanio), echa
 * bocanadas de humo (gris si esta tocada, negro si arde) y llamas. `o.acumHumo`/`o.acumFuego` guardan la fraccion.
 */
export function humear(disparos, o, danio, pos, T, dt) {
  o.acumHumo = (o.acumHumo || 0) + danio.humo * dt;
  o.acumFuego = (o.acumFuego || 0) + danio.fuego * dt;
  const negro = danio.nivel >= 2;
  const [c0, c1] = negro ? HUMO_NEGRO : HUMO_CLARO;
  for (; o.acumHumo >= 1; o.acumHumo--) {
    const v = [T * azar(0.15, 0.35), T * azar(1.1, 1.7), T * azar(-0.1, 0.1)];  // columna que sube y el viento inclina
    disparos.humo.emitir(pos, { vel: v, vida: azar(3.5, 5.5), tam: [T * 0.35, T * (negro ? 2.2 : 1.7)], c0, c1 });
  }
  for (; o.acumFuego >= 1; o.acumFuego--) {
    const p = pos.clone().add(new THREE.Vector3(azar(-0.25, 0.25) * T, 0, azar(-0.25, 0.25) * T));
    disparos.fuego.emitir(p, { vel: [0, T * azar(0.6, 1.2), 0], vida: azar(0.35, 0.7), tam: [T * 0.7, T * 0.15], c0: LLAMA[0], c1: LLAMA[1] });
  }
}

// ---------------------------------------------------------------------------------------------------- cupulas
const GEO_CUPULA = new THREE.SphereGeometry(1, 48, 12, 0, Math.PI * 2, 0, Math.PI / 2);
const AZIMUTS = 180;

/** Abanico del alcance en el suelo (centro + un punto por azimut a la distancia `radios[k]`) y su contorno. */
function geometriasAlcance(radios) {
  const n = radios.length;
  const pos = new Float32Array((n + 1) * 3), borde = new Float32Array(n * 3);
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2, x = Math.cos(a) * radios[k], z = Math.sin(a) * radios[k];
    pos.set([x, 0, z], (k + 1) * 3);
    borde.set([x, 0, z], k * 3);
  }
  const idx = [];
  for (let k = 0; k < n; k++) {
    if (radios[k] > 0 || radios[(k + 1) % n] > 0) idx.push(0, ((k + 1) % n) + 1, k + 1);  // cara hacia arriba
  }
  const abanico = new THREE.BufferGeometry();
  abanico.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  abanico.setIndex(idx);
  const contorno = new THREE.BufferGeometry();
  contorno.setAttribute("position", new THREE.BufferAttribute(borde, 3));
  return { abanico, contorno };
}

/**
 * Cupula de alcance: semiesfera transparente del color del bando con su contorno en el suelo. Las defensas
 * antiaereas llevan una cupula alta; los radares una mas baja con el barrido girando (un haz brillante con su estela
 * que se apaga). El contorno y el barrido se recortan con el relieve (`recortar(radios)`, ver
 * Replay3DLogica.alcanceRadial): detras de una montaña no se dibujan. Devuelve {g, radio, recortar, actualizar}.
 */
export function crearCupula(tipo, radioKm, color) {
  const g = new THREE.Group();
  const alto = tipo === "defensa" ? Math.min(radioKm * 0.35, 30) : Math.min(radioKm * 0.12, 18);
  const cupula = new THREE.Mesh(GEO_CUPULA, new THREE.MeshBasicMaterial({
    color, transparent: true, opacity: tipo === "defensa" ? 0.06 : 0.035, depthWrite: false, side: THREE.FrontSide,  // desde adentro no tiñe la vista
  }));
  cupula.scale.set(radioKm, alto, radioKm);
  g.add(cupula);
  const borde = new THREE.LineLoop(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.6 }));
  borde.position.y = 0.15;
  g.add(borde);
  let barrido = null;
  const angulo = { value: 0 };
  if (tipo === "radar") {
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0.3, depthWrite: false, side: THREE.DoubleSide });
    mat.onBeforeCompile = (sh) => {  // brillo segun el angulo detras del haz: el haz y una estela que se apaga
      sh.uniforms.uAngulo = angulo;
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec2 vLocal;")
        .replace("#include <begin_vertex>", "#include <begin_vertex>\nvLocal = position.xz;");
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec2 vLocal;\nuniform float uAngulo;")
        .replace("#include <color_fragment>", `#include <color_fragment>
          float atrasHaz = mod(uAngulo - atan(vLocal.y, vLocal.x), 6.2831853);
          diffuseColor.a *= 0.12 + 0.88 * exp(-atrasHaz * 2.2);`);
    };
    barrido = new THREE.Mesh(new THREE.BufferGeometry(), mat);
    barrido.position.y = 0.2;
    g.add(barrido);
  }
  function recortar(radios) {
    const { abanico, contorno } = geometriasAlcance(radios);
    borde.geometry.dispose();
    borde.geometry = contorno;
    if (barrido) {
      barrido.geometry.dispose();
      barrido.geometry = abanico;
    } else abanico.dispose();
  }
  recortar(new Float32Array(AZIMUTS).fill(radioKm));
  const fase = Math.random() * Math.PI * 2;
  const opacidad = cupula.material.opacity;
  return {
    g,
    radio: radioKm,
    azimuts: AZIMUTS,
    recortar,
    /** `cerca`: 0 con la camara muy cerca del suelo, 1 en la vista general (de cerca el relleno casi no se ve, para
     * que las cupulas que se superponen no tiñan todo; el borde queda). */
    actualizar(ahora, cerca = 1) {
      angulo.value = (fase + (ahora / 1000) * 1.2) % (Math.PI * 2);  // una vuelta cada ~5 s
      cupula.material.opacity = opacidad * (0.15 + 0.85 * cerca);
    },
  };
}

// ---------------------------------------------------------------------------------------------------- clima
/** Nubes y lluvia sobre el area del ejercicio. `tam`: {ancho, alto} en km; las nubes van entre 9 y 12 km. */
export class Clima {
  constructor(escena, tam) {
    this.escena = escena;
    this.nubes = new THREE.Group();
    const tex = texturaNube();
    let semilla = 11;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);
    const lado = Math.max(tam.ancho, tam.alto);
    const cuantas = 70;
    this.materialesNube = [];
    for (let k = 0; k < cuantas; k++) {
      const mat = new THREE.SpriteMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, color: 0xffffff });
      this.materialesNube.push(mat);
      const s = new THREE.Sprite(mat);
      const ancho = lado * (0.06 + azar() * 0.1);
      s.scale.set(ancho, ancho * 0.5, 1);
      s.position.set((azar() - 0.5) * tam.ancho, 9 + azar() * 3, (azar() - 0.5) * tam.alto);
      this.nubes.add(s);
    }
    this.nubes.visible = false;
    escena.add(this.nubes);
    // lluvia: segmentos que caen alrededor del punto que mira la camara
    this.gotas = 1600;
    const pos = new Float32Array(this.gotas * 6);
    this.geoLluvia = new THREE.BufferGeometry();
    this.geoLluvia.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    this.semillas = Array.from({ length: this.gotas }, () => [Math.random(), Math.random(), Math.random()]);
    this.lluvia = new THREE.LineSegments(this.geoLluvia, new THREE.LineBasicMaterial({ color: 0xc8d4e3, transparent: true, opacity: 0.45 }));
    this.lluvia.frustumCulled = false;
    this.lluvia.visible = false;
    escena.add(this.lluvia);
    this.relampago = 0;
  }

  /** Aplica la luz y el clima del momento (ver Replay3DLogica.luzPara). */
  aplicar(luz) {
    this.nubes.visible = luz.nubes > 0;
    const gris = luz.nubes >= 1 ? 0x8a8f98 : luz.nubes > 0.7 ? 0xb8bec6 : 0xffffff;
    for (const m of this.materialesNube) {
      m.opacity = 0.8 * luz.nubes;
      m.color.setHex(luz.noche ? 0x4b5563 : gris);
    }
    this.lluvia.visible = luz.lluvia;
    this.tormenta = luz.nubes >= 1;
  }

  /** Mueve la lluvia (alrededor de `centro`, en una caja de `caja` km) y devuelve el brillo extra de un relampago. */
  actualizar(ahora, centro, caja) {
    if (this.lluvia.visible) {
      const p = this.geoLluvia.attributes.position;
      const alto = caja * 0.8, largo = caja * 0.025;
      for (let k = 0; k < this.gotas; k++) {
        const [a, b, c] = this.semillas[k];
        const y = centro.y + alto - ((c * alto + (ahora / 1000) * caja * 0.6) % alto);
        const x = centro.x + (a - 0.5) * caja, z = centro.z + (b - 0.5) * caja;
        p.setXYZ(2 * k, x, y, z);
        p.setXYZ(2 * k + 1, x + largo * 0.15, y - largo, z);
      }
      p.needsUpdate = true;
    }
    if (!this.tormenta) return 0;
    if (this.relampago <= 0 && Math.random() < 0.004) this.relampago = 1;
    if (this.relampago > 0) this.relampago = Math.max(0, this.relampago - 0.08);
    return this.relampago > 0.5 ? 2.5 * this.relampago : 0;
  }
}

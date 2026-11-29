/* Repeticion del ejercicio en 3D (Cóndor): relieve del terreno (exagerado) con la foto satelital, unidades que se
 * mueven entre los cuadros del informe (uno cada 5 min simulados), aeronaves en altura con su estela y combates con
 * lineas y destellos. three.js 0.170 (MIT) en /static/vendor/three/. Las cuentas puras: replay3d_logica.js. */
import * as THREE from "../vendor/three/three.module.min.js";
import { OrbitControls } from "../vendor/three/OrbitControls.js";

const L = window.Replay3DLogica;
const $ = (id) => document.getElementById(id);
const EXAGERA = 3;          // el relieve se dibuja 3 veces mas alto (si no, casi no se nota)
const ALTURA_AVION_KM = 4;  // altura a la que se dibujan las aeronaves sobre el terreno
const LARGO_ESTELA = 14;    // puntos de la estela de cada aeronave
const ANCHO_FOTO = 2048;

function aviso(texto) {
  $("aviso").hidden = !texto;
  $("aviso").textContent = texto || "";
}

async function json(url) {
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
async function textura(lim, mapas, tam) {
  const region = L.regionDeFoto(mapas, lim);
  if (!region) return null;
  const z = L.zoomPara(lim, ANCHO_FOTO, region.z_min, region.z_max);
  const t = L.teselas(lim, z);
  if (t.lista.length > 400) return null;
  const mosaico = document.createElement("canvas");
  mosaico.width = t.columnas * 256;
  mosaico.height = t.filas * 256;
  const cm = mosaico.getContext("2d");
  const imagenes = await Promise.all(t.lista.map((p) => cargarImagen(`/static/${region.carpeta}/${region.id}/${z}/${p.x}/${p.y}.jpg`)));
  t.lista.forEach((p, i) => { if (imagenes[i]) cm.drawImage(imagenes[i], (p.x - t.x0) * 256, (p.y - t.y0) * 256); });
  const ancho = Math.min(ANCHO_FOTO, mosaico.width);
  const alto = Math.max(2, Math.round(ancho * tam.alto / tam.ancho));
  const salida = document.createElement("canvas");
  salida.width = ancho;
  salida.height = alto;
  const cs = salida.getContext("2d");
  const sx = (L.lon2x(lim.w, z) - t.x0) * 256;
  const sw = (L.lon2x(lim.e, z) - L.lon2x(lim.w, z)) * 256;
  for (let j = 0; j < alto; j++) {  // fila a fila: de Mercator a latitud lineal
    const lat = lim.n - (lim.n - lim.s) * (j + 0.5) / alto;
    const sy = (L.lat2y(lat, z) - t.y0) * 256;
    cs.drawImage(mosaico, sx, sy, sw, 1, 0, j, ancho, 1);
  }
  const tex = new THREE.CanvasTexture(salida);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return { tex, fuente: region.carpeta === "tiles_sat" ? "Satélite: Sentinel-2 cloudless (EOX, CC BY 4.0)" : "Relieve del mapa del Cóndor" };
}

function etiqueta(texto, color) {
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
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, depthTest: false, transparent: true }));
  s.userData.relacion = c.width / c.height;
  return s;
}

async function iniciar() {
  const id = new URLSearchParams(location.search).get("escenario");
  if (!id) return aviso("Falta el número de escenario en la dirección (?escenario=…).");
  aviso("Cargando la repetición…");
  const rep = await json(`/api/escenarios/${id}/aar/replay`);
  const cuadros = rep.turnos || [];
  if (cuadros.length < 2) return aviso("Todavía no hay suficiente ejercicio para repetirlo (hace falta al menos 10 min simulados).");
  $("titulo").textContent = rep.escenario.nombre;
  const lim = L.limites(cuadros);
  const tam = L.tamanoKm(lim);
  const lado = Math.max(tam.ancho, tam.alto);
  aviso("Armando el relieve y la foto satelital…");
  const celdas = Math.round(Math.min(200, Math.max(60, lado / 1.5)));
  const [alt, mapas] = await Promise.all([
    json(`/api/terreno/alturas?s=${lim.s}&w=${lim.w}&n=${lim.n}&e=${lim.e}&ancho=${celdas}&alto=${celdas}`),
    json("/api/terreno/mapas").then((d) => d.mapas).catch(() => []),
  ]);

  // ---------------------------------------------------------------- escena
  const cont = $("escena");
  const render = new THREE.WebGLRenderer({ antialias: true });
  render.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
  render.setSize(cont.clientWidth, cont.clientHeight);
  cont.appendChild(render.domElement);
  const escena = new THREE.Scene();
  escena.background = new THREE.Color(0x9cc3e6);
  escena.fog = new THREE.Fog(0x9cc3e6, lado * 1.2, lado * 3.5);
  const camara = new THREE.PerspectiveCamera(50, cont.clientWidth / cont.clientHeight, 0.5, lado * 10);
  const controles = new OrbitControls(camara, render.domElement);
  controles.zoomToCursor = true;  // la rueda acerca hacia donde apunta el raton
  controles.maxPolarAngle = Math.PI * 0.47;
  controles.enableDamping = true;
  const vistaGeneral = () => {
    camara.position.set(0, lado * 0.75, lado * 0.85);
    controles.target.set(0, 0, 0);
    controles.update();
  };
  vistaGeneral();
  escena.add(new THREE.HemisphereLight(0xffffff, 0x445566, 1.6));
  const sol = new THREE.DirectionalLight(0xffffff, 1.6);
  sol.position.set(-lado, lado * 1.2, lado * 0.6);
  escena.add(sol);

  // relieve
  const geo = new THREE.PlaneGeometry(tam.ancho, tam.alto, alt.ancho - 1, alt.alto - 1);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let k = 0; k < pos.count; k++) pos.setY(k, (alt.alturas[k] || 0) / 1000 * EXAGERA);
  geo.computeVertexNormals();
  const foto = await textura(lim, mapas, tam);
  const terreno = new THREE.Mesh(geo, new THREE.MeshStandardMaterial(foto ? { map: foto.tex, roughness: 1 } : { color: 0x6f8f5a, roughness: 1 }));
  escena.add(terreno);
  $("atribucion").textContent = `${foto ? foto.fuente + " · " : ""}Relieve: SRTM/GMTED (exagerado ×${EXAGERA})`;

  /** Altura del terreno (km de escena) en (lat, lon), interpolada en la grilla. */
  function alturaKm(lat, lon) {
    const fx = (lon - lim.w) / (lim.e - lim.w) * (alt.ancho - 1);
    const fy = (lim.n - lat) / (lim.n - lim.s) * (alt.alto - 1);
    const i = Math.max(0, Math.min(alt.ancho - 2, Math.floor(fx))), j = Math.max(0, Math.min(alt.alto - 2, Math.floor(fy)));
    const dx = Math.min(1, Math.max(0, fx - i)), dy = Math.min(1, Math.max(0, fy - j));
    const h = (a, b) => alt.alturas[b * alt.ancho + a] || 0;
    const v = h(i, j) * (1 - dx) * (1 - dy) + h(i + 1, j) * dx * (1 - dy) + h(i, j + 1) * (1 - dx) * dy + h(i + 1, j + 1) * dx * dy;
    return v / 1000 * EXAGERA;
  }

  // ---------------------------------------------------------------- unidades
  const escala = Math.max(0.6, lado / 140);
  const formas = {
    aerea: new THREE.ConeGeometry(0.9 * escala, 2.6 * escala, 4).rotateX(Math.PI / 2),
    naval: new THREE.BoxGeometry(2.6 * escala, 0.8 * escala, 0.9 * escala),
    base: new THREE.CylinderGeometry(1.6 * escala, 1.6 * escala, 0.4 * escala, 6),
    terrestre: new THREE.BoxGeometry(1.4 * escala, 0.9 * escala, 1.4 * escala),
  };
  // Las miniaturas de cada unidad (js/modelo3d.js + js/miniaturas.js, las mismas del mapa) pasadas a three.js.
  // Ejes de la malla: x estribor, y proa, z arriba -> three: x, -z, y (la proa queda hacia -z, el norte).
  const M3 = window.Modelo3d;
  const TAM_MALLA = 1.5 * escala;  // radio en planta de un caza (tam 1), en km de escena
  const geometrias = new Map();
  function geometriaDe(id, bando) {
    const clave = `${id}|${bando}`;
    if (geometrias.has(clave)) return geometrias.get(clave);
    const m = M3 && M3.piezas3d(id);
    let res = null;
    if (m && m.piezas.length) {
      const capas = { opaca: { pos: [], col: [] }, clara: { pos: [], col: [], alfa: 0.3 } };
      let radio = 0, zMin = Infinity;
      for (const p of m.piezas) for (const f of p.caras) for (const [x, y, z] of f) {
        radio = Math.max(radio, Math.hypot(x, y));
        zMin = Math.min(zMin, z);
      }
      const k = TAM_MALLA * (m.tam || 1) / (radio || 1);
      const z0 = m.suelo ? zMin : 0;  // lo que va en tierra o en el agua se apoya sobre su base
      for (const p of m.piezas) {
        const base = p.tono === "deriva" || p.tono === "bando" ? M3.COLOR[bando] || M3.COLOR.neutro : M3.COLOR[p.tono] || M3.COLOR.cuerpo;
        const capa = base.length > 3 ? capas.clara : capas.opaca;
        if (base.length > 3) capa.alfa = base[3];
        const c = [base[0] / 255, base[1] / 255, base[2] / 255];
        for (const f of p.caras) {
          const v = f.map(([x, y, z]) => [x * k, (z - z0) * k, -y * k]);
          for (let i = 1; i < v.length - 1; i++) {  // abanico de triangulos (las caras son convexas)
            for (const q of [v[0], v[i], v[i + 1]]) { capa.pos.push(...q); capa.col.push(...c); }
          }
        }
      }
      const hacer = (capa) => {
        if (!capa.pos.length) return null;
        const g = new THREE.BufferGeometry();
        g.setAttribute("position", new THREE.Float32BufferAttribute(capa.pos, 3));
        g.setAttribute("color", new THREE.Float32BufferAttribute(capa.col, 3));
        g.computeVertexNormals();
        return g;
      };
      res = { opaca: hacer(capas.opaca), clara: hacer(capas.clara), alfa: capas.clara.alfa,
        alto: TAM_MALLA * (m.tam || 1), rumbo: m.rumbo, suelo: !!m.suelo };
    }
    geometrias.set(clave, res);
    return res;
  }

  /** Malla 3D de la unidad (su modelo o su clase) o, si no tiene, una figura simple. */
  function cuerpoDe(u) {
    const id = M3 ? M3.mallaPara(u) : null;
    const geo = id ? geometriaDe(id, u.bando) : null;
    const g = new THREE.Group();
    const materiales = [];
    if (geo) {
      if (geo.opaca) {
        const mat = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.75, metalness: 0.1 });
        materiales.push(mat);
        g.add(new THREE.Mesh(geo.opaca, mat));
      }
      if (geo.clara) {
        const mat = new THREE.MeshStandardMaterial({ vertexColors: true, transparent: true, opacity: geo.alfa, depthWrite: false, side: THREE.DoubleSide });
        materiales.push(mat);
        g.add(new THREE.Mesh(geo.clara, mat));
      }
      if (geo.rumbo != null) g.rotation.y = -geo.rumbo * Math.PI / 180;
      return { g, materiales, alto: geo.alto, giraFijo: geo.rumbo != null, modelo3d: true };
    }
    const color = L.colorBando(u.bando);
    const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.25 });
    g.add(new THREE.Mesh(formas[u.tipo] || formas.terrestre, mat));
    return { g, materiales: [mat], alto: 1.2 * escala, giraFijo: false, modelo3d: false, colorBase: color };
  }

  const objetos = new Map();
  const grupoUnidades = new THREE.Group();
  escena.add(grupoUnidades);

  function objetoDe(u) {
    let o = objetos.get(u.id);
    if (o) return o;
    const color = L.colorBando(u.bando);
    const malla = cuerpoDe(u);
    const g = new THREE.Group();
    g.add(malla.g);
    const rotulo = etiqueta(u.nombre, u.bando === "azul" ? "#93c5fd" : u.bando === "rojo" ? "#fca5a5" : "#e5e7eb");
    rotulo.scale.set(rotulo.userData.relacion * 1.1 * escala, 1.1 * escala, 1);
    rotulo.position.y = malla.alto + 1.2 * escala;
    g.add(rotulo);
    let poste = null, estela = null;
    if (u.tipo === "aerea") {
      poste = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, -1, 0)]),
        new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.35 }));
      g.add(poste);
      estela = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color, transparent: true, opacity: 0.7 }));
      escena.add(estela);
    }
    grupoUnidades.add(g);
    o = { g, malla, rotulo, poste, estela, puntos: [], u };
    objetos.set(u.id, o);
    return o;
  }

  // ---------------------------------------------------------------- combates
  const destellos = [];
  function combate(c, porId) {
    const a = porId.get(c.atacante_id), d = porId.get(c.defensor_id);
    const pd = d ? posicion(d) : (() => { const p = L.proyectar(c.lat, c.lon, lim); return new THREE.Vector3(p.x, alturaKm(c.lat, c.lon) + 0.5, p.z); })();
    const objetos3d = [];
    if (a) {
      const linea = new THREE.Line(new THREE.BufferGeometry().setFromPoints([posicion(a), pd]),
        new THREE.LineBasicMaterial({ color: L.colorBando(c.atacante_bando), transparent: true, opacity: 1 }));
      escena.add(linea);
      objetos3d.push(linea);
    }
    const bola = new THREE.Mesh(new THREE.SphereGeometry(1.2 * escala, 12, 8),
      new THREE.MeshBasicMaterial({ color: 0xffb020, transparent: true, opacity: 0.9 }));
    bola.position.copy(pd);
    escena.add(bola);
    objetos3d.push(bola);
    destellos.push({ objetos3d, inicio: performance.now() });
  }

  /** Gira la unidad hacia donde se mueve (la proa de la malla mira a -z). */
  function orientar(o, p) {
    if (o.malla.giraFijo) return;
    const previa = o.previa;
    o.previa = p.clone();
    if (!previa) return;
    const dx = p.x - previa.x, dz = p.z - previa.z;
    if (Math.hypot(dx, dz) < 0.02) return;  // detenida o casi: conserva el rumbo
    const rumbo = Math.atan2(dx, -dz);
    if (o.malla.modelo3d) o.malla.g.rotation.y = -rumbo;
    else if (o.u.tipo === "aerea") o.malla.g.rotation.y = Math.PI - rumbo;  // el cono simple apunta a +z
  }

  function posicion(u) {
    const p = L.proyectar(u.lat, u.lon, lim);
    const suelo = alturaKm(u.lat, u.lon);
    const y = u.tipo === "aerea" ? suelo + ALTURA_AVION_KM : u.tipo === "naval" ? 0.05 : suelo + 0.05;
    return new THREE.Vector3(p.x, y, p.z);
  }

  // ---------------------------------------------------------------- reproduccion
  let t = 0, jugando = false, cuadroPrevio = -1, ultimo = performance.now();
  const barra = $("barra");
  barra.max = String(cuadros.length - 1);
  const duracion = (rep.escenario.duracion_cuadro_ms || 500) / 1000;

  function mostrarNovedades(i) {
    const c = cuadros[i];
    const lineas = [...(c.combates || []).map((x) => `⚔ ${x.atacante} contra ${x.defensor}: pierde ${x.perdida_defensor} pts`),
      ...(c.eventos || []).map((e) => e.descripcion)];
    if (!lineas.length) return;
    const caja = $("lista-novedades");
    if (caja.querySelector(".ayuda")) caja.textContent = "";
    for (const l of lineas.slice(0, 8)) {
      const p = document.createElement("p");
      p.textContent = `${c.hora} · ${l}`;
      caja.prepend(p);
    }
    while (caja.children.length > 60) caja.lastChild.remove();
  }

  function actualizar() {
    const unidades = L.unidadesEn(cuadros, t);
    const porId = new Map(unidades.map((u) => [u.id, u]));
    const vivos = new Set();
    for (const u of unidades) {
      const o = objetoDe(u);
      vivos.add(u.id);
      const p = posicion(u);
      o.g.position.copy(p);
      o.g.visible = true;
      const destruida = u.estado === "destruida";
      if (o.destruida !== destruida) {  // los restos quedan en gris oscuro
        o.destruida = destruida;
        for (const mat of o.malla.materiales) {
          mat.color.setHex(destruida ? 0x3f3f46 : o.malla.modelo3d ? 0xffffff : o.malla.colorBase);
          if (!o.malla.modelo3d) mat.emissiveIntensity = destruida ? 0 : 0.25;
        }
      }
      o.rotulo.visible = $("nombres").checked && !destruida;
      if (o.poste) {
        o.poste.geometry.setFromPoints([new THREE.Vector3(), new THREE.Vector3(0, alturaKm(u.lat, u.lon) - p.y, 0)]);
        o.poste.visible = !destruida;
      }
      if (o.estela) {
        const ultimoP = o.puntos[o.puntos.length - 1];
        if (!ultimoP || ultimoP.distanceTo(p) > 0.3) o.puntos.push(p.clone());
        while (o.puntos.length > LARGO_ESTELA) o.puntos.shift();
        o.estela.geometry.setFromPoints(o.puntos);
        o.estela.visible = !destruida && o.puntos.length > 1;
      }
      orientar(o, p);
    }
    for (const [uid, o] of objetos) {
      if (!vivos.has(uid)) { o.g.visible = false; if (o.estela) o.estela.visible = false; }
    }
    const i = Math.min(cuadros.length - 1, Math.floor(t));
    if (i !== cuadroPrevio) {
      if (i === cuadroPrevio + 1) {
        for (const c of cuadros[i].combates || []) combate(c, porId);
        mostrarNovedades(i);
      }
      cuadroPrevio = i;
      $("hora").textContent = cuadros[i].hora;
      const m = cuadros[i].marcador || {};
      $("pts-azul").textContent = (m.azul || {}).total ?? 0;
      $("pts-rojo").textContent = (m.rojo || {}).total ?? 0;
    }
    barra.value = String(t);
  }

  /** Las unidades y sus nombres se achican al acercar la camara (como los iconos de un mapa): de lejos se ven, de
   * cerca no tapan todo. 1 = tamaño en la vista general. */
  function ajustarTamanos() {
    for (const o of objetos.values()) {
      if (!o.g.visible) continue;
      const d = camara.position.distanceTo(o.g.position);
      const f = Math.min(1, Math.max(0.12, Math.sqrt(d / (lado * 1.1))));
      o.malla.g.scale.setScalar(f);
      const h = d * 0.022;  // el nombre conserva su tamaño en pantalla (unos 11 px de alto)
      o.rotulo.scale.set(o.rotulo.userData.relacion * h, h, 1);
      o.rotulo.position.y = o.malla.alto * f + h * 0.7;
    }
  }

  function cuadroAnimado(ahora) {
    const dt = (ahora - ultimo) / 1000;
    ultimo = ahora;
    if (jugando) {
      t = Math.min(cuadros.length - 1, t + dt * Number($("velocidad").value) / duracion);
      if (t >= cuadros.length - 1) { jugando = false; $("btn-play").textContent = "▶ Reproducir"; }
      actualizar();
    }
    for (let k = destellos.length - 1; k >= 0; k--) {
      const d = destellos[k];
      const edad = (ahora - d.inicio) / 1500;
      for (const o of d.objetos3d) o.material.opacity = Math.max(0, 1 - edad);
      if (edad >= 1) {
        for (const o of d.objetos3d) { escena.remove(o); o.geometry.dispose(); o.material.dispose(); }
        destellos.splice(k, 1);
      }
    }
    controles.update();
    ajustarTamanos();
    render.render(escena, camara);
    requestAnimationFrame(cuadroAnimado);
  }

  $("btn-play").addEventListener("click", () => {
    if (t >= cuadros.length - 1) { t = 0; cuadroPrevio = -1; }
    jugando = !jugando;
    $("btn-play").textContent = jugando ? "⏸ Pausa" : "▶ Reproducir";
  });
  barra.addEventListener("input", () => {
    t = Number(barra.value);
    cuadroPrevio = Math.floor(t) - 1;  // al soltar en otro lugar no se repiten todos los combates del medio
    for (const o of objetos.values()) o.puntos = [];
    actualizar();
  });
  $("nombres").addEventListener("change", actualizar);
  $("btn-vista").addEventListener("click", vistaGeneral);
  $("btn-novedades").addEventListener("click", () => document.body.classList.toggle("con-novedades"));
  window.addEventListener("resize", () => {
    camara.aspect = cont.clientWidth / cont.clientHeight;
    camara.updateProjectionMatrix();
    render.setSize(cont.clientWidth, cont.clientHeight);
  });
  actualizar();
  aviso("");
  window.__replay3d = { cuadros: cuadros.length, unidades: objetos.size, foto: !!foto, celdas,
    mirar(lat, lon, km, aire = false) {  // para las pruebas: acerca la camara a un punto (o a la altura de vuelo)
      const q = L.proyectar(lat, lon, lim), y = alturaKm(lat, lon) + (aire ? ALTURA_AVION_KM : 0);
      controles.target.set(q.x, y, q.z);
      camara.position.set(q.x + km * 0.6, y + km * 0.7, q.z + km * 0.8);
      controles.update();
    } };  // para las pruebas
  requestAnimationFrame(cuadroAnimado);
}

iniciar().catch((e) => aviso(`No se pudo abrir la repetición en 3D: ${e.message}`));

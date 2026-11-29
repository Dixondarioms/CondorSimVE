const test = require("node:test");
const assert = require("node:assert/strict");
const I = require("../static/js/interfaz.js");

test("cada alerta cae en su filtro", () => {
  assert.equal(I.grupoAlerta({ causa: "ataque" }), "ataques");
  assert.equal(I.grupoAlerta({ causa: "contacto" }), "contactos");
  assert.equal(I.grupoAlerta({ causa: "evento" }), "director");
  assert.equal(I.grupoAlerta({}), "otras");
  assert.ok(I.pasaFiltro({ causa: "zona" }, "contactos") && !I.pasaFiltro({ causa: "zona" }, "ataques"));
  assert.ok(I.pasaFiltro({ causa: "zona" }, "todas") && I.pasaFiltro({}, undefined));
});

test("los atajos no se disparan al escribir ni con una ventana abierta, y el reloj es del director", () => {
  const tecla = (key, tag = "DIV", extra = {}) => ({ key, target: { tagName: tag }, ...extra });
  assert.equal(I.accionDeTecla(tecla("m"), false, false), "mover");
  assert.equal(I.accionDeTecla(tecla("I"), false, false), "interceptar");
  assert.equal(I.accionDeTecla(tecla("m", "INPUT"), false, false), null);
  assert.equal(I.accionDeTecla(tecla("m"), false, true), null);
  assert.equal(I.accionDeTecla(tecla("m", "DIV", { ctrlKey: true }), false, false), null);
  assert.equal(I.accionDeTecla(tecla(" "), false, false), null);
  assert.equal(I.accionDeTecla(tecla(" "), true, false), "marcha");
  assert.equal(I.accionDeTecla(tecla("3"), true, false), "vel-60");
  assert.ok(I.ATAJOS.length >= 8 && I.FILTROS[0][0] === "todas");
});

test("las señales del icono muestran lo urgente de una unidad propia y nada del enemigo", () => {
  const L = require("../static/js/logica.js");
  const propia = { estado: "activa", tipo: "aerea", combustible: 20, municion: 0, enlace: false,
    apresto: { minutos: 15, despega_en_min: 7 }, sistemas: { radar: { nombre: "Radar", fuera: true } } };
  assert.deepEqual(L.senalesUnidad(propia).map((s) => s.clase), ["despega", "combustible", "municion", "enlace", "averia"]);
  assert.deepEqual(L.senalesUnidad({ estado: "activa", tipo: "terrestre", combustible: 80, municion: 60 }), []);
  assert.deepEqual(L.senalesUnidad({ estado: "activa", tipo: "terrestre", combustible: null, municion: null }), []);  // enemiga
});

test("la ruta estima cuando llega y con cuanto combustible a cada punto, con la velocidad de cada tramo", () => {
  const L = require("../static/js/logica.js");
  const caza = { tipo: "aerea", lat: 0, lon: 0, velocidad_kmh: 900, autonomia_km: 1800, combustible: 100 };
  const pts = [[0, 1], [0, 2]];  // unos 111 km cada tramo
  const [a, b] = L.estimarRuta(caza, pts, []);
  assert.ok(Math.abs(a.minutos - 7) <= 1 && Math.abs(b.minutos - 15) <= 1);
  assert.ok(Math.abs(a.combustible - 94) <= 1);
  const [, rapido] = L.estimarRuta(caza, pts, [{}, { velocidad: "maxima" }]);
  assert.ok(rapido.minutos < b.minutos && rapido.combustible < b.combustible);
  assert.match(L.textoPuntoRuta(1, b), /^W2 · en \d+ min · combustible \d+ %/);
  assert.deepEqual(L.estimarRuta({ ...caza, velocidad_kmh: 0 }, pts), []);
});

test("de los nombres que se pisan se ve uno solo, el de la unidad elegida si esta", () => {
  const L = require("../static/js/logica.js");
  const tapados = L.rotulosTapados([{ id: 1, x: 100, y: 100 }, { id: 2, x: 110, y: 105, prioridad: 2 }, { id: 3, x: 400, y: 100 }]);
  assert.deepEqual([...tapados], [1]);
});

test("los anillos de alcance de cada arma: antiaerea, carga, torpedo, defensa de punto y balistico", () => {
  const L = require("../static/js/logica.js");
  const cat = {
    sistemas_da: { s300vm: { armas: [{ nombre: "9M83", alcance_max_km: 75 }, { nombre: "9M82", alcance_max_km: 200 }] } },
    armas: { M120: { nombre: "AIM-120", alcance_km: 70 }, M9X: { nombre: "AIM-9X", alcance_km: 18 } },
    asw: { aviones: [], helos: [], torpedo_km: { fragata: 10 } }, defensa_punto: { fragata: { canales: 2, km: 8, pk: 0.45 } },
  };
  assert.deepEqual(L.anillosArmas({ estado: "activa", modelo: "s300vm" }, cat).map((a) => a.km), [200, 75]);
  assert.deepEqual(L.anillosArmas({ estado: "activa", tipo: "aerea", armamento: { quedan: { M120: 4, M9X: 0 } } }, cat).map((a) => a.nombre), ["AIM-120"]);
  assert.deepEqual(L.anillosArmas({ estado: "activa", tipo: "naval", clase: "fragata" }, cat).map((a) => a.nombre), ["Torpedo", "Defensa de punto"]);
  assert.equal(L.anillosArmas({ estado: "activa", clase: "lanzador_balistico" }, cat)[0].km, 500);
});

test("de lejos las aeronaves se achican mas y el grupo muestra menos siluetas", () => {
  const L = require("../static/js/logica.js");
  for (const z of [10, 11, 14]) assert.equal(L.escalaAeronave(z), L.escalaUnidad(z));  // de cerca, igual que antes
  assert.ok(L.escalaAeronave(8) < L.escalaUnidad(8) && L.escalaAeronave(7) < L.escalaAeronave(8));
  assert.equal(L.escalaAeronave(3), 0.28);
  assert.equal(L.siluetasGrupo(4, 9), 4);
  assert.equal(L.siluetasGrupo(4, 8), 2);
  assert.equal(L.siluetasGrupo(4, 6), 1);
  assert.equal(L.siluetasGrupo(undefined, 6), 1);
});

// ---------- informes de inteligencia: los que se tocan en pantalla se agrupan ----------
const Lg = require("../static/js/logica.js");

test("los informes muy juntos se agrupan en uno y los lejanos quedan solos", () => {
  const g = Lg.agruparCercanos([{ x: 0, y: 0 }, { x: 10, y: 5 }, { x: 200, y: 0 }, { x: 30, y: -20 }], 46);
  assert.equal(g.length, 2);
  assert.deepEqual(g[0].miembros, [0, 1, 3]);
  assert.deepEqual(g[1].miembros, [2]);
  assert.ok(Math.abs(g[0].x - 40 / 3) < 1e-9 && Math.abs(g[0].y - (-15 / 3)) < 1e-9);  // el centro del grupo
  assert.deepEqual(Lg.agruparCercanos([], 46), []);
});

test("al acercar el mapa los informes se separan", () => {
  const lejos = [{ x: 0, y: 0 }, { x: 40, y: 0 }];
  assert.equal(Lg.agruparCercanos(lejos, 46).length, 1);
  assert.equal(Lg.agruparCercanos(lejos.map((p) => ({ x: p.x * 2, y: p.y })), 46).length, 2);
});


// ---------- mantenimiento de las aeronaves (engine/mantenimiento.py) ----------
test("la ficha cuenta las horas de vuelo, el taller del grupo y el de la base", () => {
  assert.match(Lg.textoMantenimiento({ horas: 3.5, intervalo: 15, en_taller: false })[0], /Horas de vuelo: 3,5 de 15 h/);
  assert.match(Lg.textoMantenimiento({ en_taller: true, en_cola: true, motivo: "falla técnica" })[0], /cola del taller \(falla técnica\)/);
  assert.match(Lg.textoMantenimiento({ en_taller: true, en_cola: false, motivo: "inspección programada", listo_en_min: 130 })[0],
    /disponible en 2 h 10 min/);
  const base = Lg.textoMantenimiento({ equipos: 4, ocupados: 3, taller: [
    { nombre: "F-16", n: 3, motivo: "falla técnica", en_cola: false, listo_en_min: 45 },
    { nombre: "Halcón", n: 2, motivo: "inspección programada", en_cola: true }] });
  assert.equal(base[0], "Taller: 3 de 4 equipos de mantenimiento ocupados.");
  assert.match(base[1], /F-16 ×3 · falla técnica · lista en 45 min/);
  assert.match(base[2], /Halcón ×2 · inspección programada · en cola/);
  assert.deepEqual(Lg.textoMantenimiento(null), []);
});

test("en el orden de batalla el grupo en el taller se ve como tal", () => {
  const g = { id: 1, tipo: "aerea", clase: "caza", estado: "activa", fuerza: 100, en_tierra: true, espera_restante: 0 };
  assert.equal(Lg.estadoUnidad({ ...g, mantenimiento: { en_taller: true, en_cola: false } }).texto, "En taller");
  assert.equal(Lg.estadoUnidad({ ...g, mantenimiento: { en_taller: true, en_cola: true } }).texto, "Taller · en cola");
  assert.equal(Lg.estadoUnidad({ ...g, mantenimiento: { en_taller: false } }).texto, "En base · lista");
});

// ---------- ciberdefensa (engine/ciber.py) ----------
test("la C-E solo ataca con célula, en postura normal y cumplida la espera", () => {
  const base = { celula: true, postura: "normal", ataque_en_min: 0, sufridos: [], lanzados: [] };
  assert.equal(Lg.estadoCiber(base).puedeAtacar, true);
  assert.match(Lg.estadoCiber({ ...base, celula: false }).motivo, /Sin célula/);
  assert.match(Lg.estadoCiber({ ...base, postura: "reforzada" }).motivo, /defendiendo/);
  assert.equal(Lg.estadoCiber({ ...base, ataque_en_min: 12 }).motivo, "Próximo ataque en 12 min.");
  assert.match(Lg.estadoCiber(base).lineas[0], /en servicio/);
  assert.deepEqual(Lg.estadoCiber(null).lineas, []);
});

test("los nombres de las ciudades entran al despeje con su caja y pesan menos que las unidades", () => {
  const L = require("../static/js/logica.js");
  const ciudad = L.cajaLugar("Ciudad Bolívar", 100, 100, 2);
  assert.ok(ciudad.x > 100 && ciudad.w > 80 && ciudad.prioridad === -2);
  // una unidad encima del nombre de la ciudad: se ve la unidad, se esconde la ciudad
  const tapados = L.rotulosTapados([{ id: "c", ...ciudad }, { id: "u", x: ciudad.x, y: 100 }]);
  assert.deepEqual([...tapados], ["c"]);
  // dos ciudades que se enciman: queda la mas grande (nivel 1)
  const t2 = L.rotulosTapados([{ id: "chica", ...L.cajaLugar("Pueblo", 100, 100, 4) }, { id: "grande", ...L.cajaLugar("Caracas", 102, 104, 1) }]);
  assert.deepEqual([...t2], ["chica"]);
  // lejos, las dos se ven
  assert.equal(L.rotulosTapados([{ id: "a", ...L.cajaLugar("A", 0, 0, 3) }, { id: "b", ...L.cajaLugar("B", 0, 200, 3) }]).size, 0);
});

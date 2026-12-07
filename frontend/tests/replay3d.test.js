const test = require("node:test");
const assert = require("node:assert/strict");
const R = require("../static/js/replay3d_logica.js");

const cuadros = [
  { unidades: [{ id: 1, clase: "caza", lat: 10, lon: -67, bando: "azul" }, { id: 2, clase: "radar", lat: 9, lon: -66, bando: "rojo" },
    { id: 3, clase: "misil_crucero", lat: 20, lon: -80, bando: "rojo" }] },
  { unidades: [{ id: 1, clase: "caza", lat: 10.4, lon: -66.6, bando: "azul" }, { id: 2, clase: "radar", lat: 9, lon: -66, bando: "rojo" }] },
];

test("el área cubre a todas las unidades con margen y deja afuera los misiles", () => {
  const l = R.limites(cuadros, 0.1);
  assert.ok(l.s < 9 && l.n > 10.4 && l.w < -67 && l.e > -66);
  assert.ok(l.n < 12 && l.w > -70);  // el misil en (20, -80) no estira el área
  assert.equal(R.limites([]), null);
  const chico = R.limites([{ unidades: [{ id: 1, clase: "caza", lat: 5, lon: 5 }] }], 0, 0.3);
  assert.ok(Math.abs((chico.n - chico.s) - 0.3) < 1e-9);  // un tamaño mínimo aunque haya una sola unidad
});

test("proyecta a kilómetros desde el centro (este = x, norte = -z)", () => {
  const l = { s: 9, n: 11, w: -68, e: -66 };
  const c = R.proyectar(10, -67, l);
  assert.ok(Math.abs(c.x) < 1e-9 && Math.abs(c.z) < 1e-9);
  const p = R.proyectar(11, -66, l);
  assert.ok(p.x > 100 && p.z < -100);
  assert.ok(Math.abs(R.tamanoKm(l).alto - 2 * R.KM_GRADO) < 1e-9);
});

test("entre dos cuadros las posiciones se interpolan", () => {
  const u = R.unidadesEn(cuadros, 0.5);
  const caza = u.find((x) => x.id === 1);
  assert.ok(Math.abs(caza.lat - 10.2) < 1e-9 && Math.abs(caza.lon + 66.8) < 1e-9);
  assert.equal(u.some((x) => x.clase === "misil_crucero"), false);
  assert.equal(R.unidadesEn(cuadros, 5).find((x) => x.id === 1).lat, 10.4);  // pasado el final, el ultimo cuadro
});

test("el rumbo sale del recorrido, no del salto en pantalla", () => {
  const c = (lat, lon) => ({ unidades: [{ id: 7, clase: "caza", lat, lon }] });
  const vuelo = [c(10, -67), c(10.1, -67), c(10.2, -67), c(10.2, -67), c(10.2, -66.9)];
  assert.ok(R.avanceEn(vuelo, 0.5, 7).dLat > 0);  // va al norte
  assert.ok(R.avanceEn(vuelo, 0, 7).dLat > 0);    // al volver al principio sigue mirando al norte
  const quieto = R.avanceEn(vuelo, 2.5, 7);       // detenido: el rumbo con que llego
  assert.ok(quieto.dLat > 0 && quieto.dLon === 0);
  const final = R.avanceEn(vuelo, 4, 7);          // pasado el ultimo tramo: el ultimo avance (al este)
  assert.ok(final.dLon > 0 && Math.abs(final.dLat) < 1e-9);
  assert.equal(R.avanceEn([c(10, -67), c(10, -67)], 0.5, 7), null);
  assert.equal(R.avanceEn(vuelo, 1, 99), null);
});

test("elige la foto satelital más detallada que cubre el área y su zoom", () => {
  const mapas = [{ id: "mundo", bbox: [-180, -85, 180, 85], z: 5, satelite: { z_min: 2, z_max: 6 } },
    { id: "venezuela", bbox: [-74, 0, -59, 13], z: 9, satelite: { z_min: 5, z_max: 13 } },
    { id: "relieve", bbox: [-70, 8, -60, 12], z: 11, satelite: null }];
  const l = { s: 9, n: 11, w: -68, e: -66 };
  assert.deepEqual(R.regionDeFoto(mapas, l), { id: "venezuela", carpeta: "tiles_sat", z_min: 5, z_max: 13, bbox: [-74, 0, -59, 13] });
  const z = R.zoomPara(l, 2048, 5, 13);
  assert.ok((R.lon2x(l.e, z) - R.lon2x(l.w, z)) * 256 <= 2048 && z >= 5);
  const t = R.teselas(l, z);
  assert.equal(t.lista.length, t.columnas * t.filas);
  assert.equal(R.regionDeFoto(mapas, { s: 50, n: 51, w: 10, e: 11 }).id, "mundo");
});

test("solo se piden las teselas satelitales dentro del recuadro de la región", () => {
  const l = { s: 9, n: 11, w: -61, e: -57 };  // pasa del borde este de la region
  const z = 8;
  const todas = R.teselas(l, z).lista;
  const dentro = R.teselasDeLaRegion(todas, [-74, 0, -59, 13], z);
  assert.ok(dentro.length > 0 && dentro.length < todas.length);
  assert.ok(dentro.every((p) => p.x <= Math.floor(R.lon2x(-59, z))));
  assert.equal(R.teselasDeLaRegion(todas, undefined, z).length, todas.length);  // sin recuadro, todas
});

test("cada disparo se dibuja según quién tira: misil, obús en arco o trazadora", () => {
  assert.equal(R.tipoDisparo({ tipo: "aerea", clase: "caza" }, 3), "misil");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "antiaerea" }, 3), "misil");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "artilleria" }, 20), "obus");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "blindado" }, 2), "trazadora");
  assert.equal(R.tipoDisparo({ tipo: "terrestre", clase: "blindado" }, 30), "misil");
  assert.equal(R.tipoDisparo(null, 2), "misil");
  assert.ok(R.vueloDisparo(1) >= 0.6 && R.vueloDisparo(500) <= 2.2);
  const a = { x: 0, y: 0, z: 0 }, b = { x: 40, y: 0, z: 0 };
  assert.deepEqual(R.puntoDisparo(a, b, 0, "obus"), a);
  assert.deepEqual(R.puntoDisparo(a, b, 1, "obus"), b);
  assert.ok(R.puntoDisparo(a, b, 0.5, "obus").y > R.puntoDisparo(a, b, 0.5, "misil").y);
  assert.equal(R.puntoDisparo(a, b, 0.5, "trazadora").y, 0);
});

test("cúpulas de alcance: antiaéreas por su arma, radares de tierra por su detección, el resto nada", () => {
  const f = { alcance_km: 150, deteccion_km: 300 };
  assert.deepEqual(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea" }, f), { tipo: "defensa", radioKm: 150 });
  assert.deepEqual(R.cupulaDe({ tipo: "terrestre", clase: "radar" }, f), { tipo: "radar", radioKm: 300 });
  assert.equal(R.cupulaDe({ tipo: "aerea", clase: "alerta_temprana" }, f), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "infanteria" }, f), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea" }, null), null);
  assert.equal(R.cupulaDe({ tipo: "terrestre", clase: "antiaerea_portatil" }, { alcance_km: 0.5 }).radioKm, 2);
});

test("la luz sigue la hora (noche, amanecer, mediodía) y el clima la apaga y agrega nubes", () => {
  const noche = R.luzPara("00:30", "despejado"), alba = R.luzPara("06:20", "despejado"), dia = R.luzPara("12:00", "despejado");
  assert.ok(noche.noche && noche.sol === 0 && noche.elevacion < 0);
  assert.ok(!dia.noche && dia.sol > alba.sol && dia.elevacion > 80);
  assert.ok(alba.colorSol !== dia.colorSol);  // luz dorada al amanecer
  assert.ok(dia.azimut > 170 && dia.azimut < 190);
  const tormenta = R.luzPara("12:00", "tormenta");
  assert.ok(tormenta.sol < dia.sol && tormenta.nubes === 1 && tormenta.lluvia && tormenta.niebla > 0);
  assert.equal(R.luzPara("12:00", "nublado").lluvia, false);
  assert.equal(R.minutosDe("07:45"), 465);
  assert.equal(R.minutosDe(""), 720);
});

test("recorrido real de una unidad y sus misiones", () => {
  const c = [{ unidades: [{ id: 1, lat: 10, lon: -67 }] }, { unidades: [{ id: 1, lat: 10, lon: -67 }] }, { unidades: [{ id: 1, lat: 10.2, lon: -66.9 }] }];
  assert.deepEqual(R.trayectoria(c, 1), [[10, -67], [10.2, -66.9]]);
  assert.deepEqual(R.trayectoria(c, 9), []);
  assert.deepEqual(R.misionesDe([{ unidad_id: 1, id: 5 }, { unidad_id: 2, id: 6 }], 1).map((m) => m.id), [5]);
});

test("marcas de la barra: combate intenso, unidades destruidas y objetivos cumplidos", () => {
  const u = (id, estado, bando = "rojo") => ({ id, nombre: `U${id}`, bando, clase: "caza", estado });
  const m = (c) => ({ azul: { cumplidos: c }, rojo: { cumplidos: 0 } });
  const cuadros = [
    { hora: "06:00", unidades: [u(1, "activa"), u(2, "activa")], combates: [], marcador: m(0) },
    { hora: "06:05", unidades: [u(1, "activa"), u(2, "activa")], combates: [{ perdida_defensor: 5 }], marcador: m(0) },
    { hora: "06:10", unidades: [u(1, "destruida"), u(2, "activa")], combates: [{ perdida_defensor: 60 }, { perdida_defensor: 30 }], marcador: m(1) },
    { hora: "06:15", unidades: [u(1, "destruida"), u(2, "activa")], combates: [], marcador: m(1) },
  ];
  const marcas = R.marcasDeTiempo(cuadros);
  assert.deepEqual(marcas.map((x) => [x.t, x.tipo]), [[2, "combate"], [2, "baja"], [2, "objetivo"]]);
  assert.equal(marcas[1].bando, "rojo");
  assert.match(marcas[1].texto, /U1/);
  assert.equal(marcas[2].bando, "azul");
  assert.deepEqual(R.marcasDeTiempo([cuadros[0]]), []);
});

test("los combates cercanos se agrupan y el más dañino va primero (para el modo presentación)", () => {
  const g = R.agruparCombates([
    { lat: 7, lon: -63, perdida_defensor: 5, atacante_id: 1, defensor_id: 2 },
    { lat: 7.1, lon: -63.1, perdida_defensor: 5, atacante_id: 3, defensor_id: 2 },
    { lat: 9, lon: -66, perdida_defensor: 50, atacante_id: 4, defensor_id: 5 },
  ]);
  assert.equal(g.length, 2);
  assert.equal(g[0].n, 1);  // el lejano, con mas daño
  assert.equal(g[1].n, 2);
  assert.deepEqual(g[1].ids.sort(), [1, 2, 3]);
  assert.ok(g[1].extensionKm > 0 && g[1].extensionKm < 15);
  assert.deepEqual(R.agruparCombates([]), []);
});

test("detecciones: radares enemigos con la aeronave dentro de su alcance, los más cercanos", () => {
  const unidades = [
    { id: 1, bando: "rojo", tipo: "terrestre", clase: "radar", lat: 7, lon: -63, estado: "activa" },
    { id: 2, bando: "rojo", tipo: "terrestre", clase: "radar", lat: 9, lon: -63, estado: "activa" },
    { id: 3, bando: "azul", tipo: "aerea", clase: "caza", lat: 7.5, lon: -63, estado: "activa" },
    { id: 4, bando: "rojo", tipo: "aerea", clase: "caza", lat: 7.2, lon: -63, estado: "activa" },  // propio: no
    { id: 5, bando: "azul", tipo: "aerea", clase: "caza", lat: 7.1, lon: -63, estado: "destruida" },
  ];
  const fichas = { 1: { deteccion_km: 100 }, 2: { deteccion_km: 100 } };
  const d = R.detecciones(unidades, fichas);
  assert.deepEqual(d.map((p) => [p.sensor.id, p.blanco.id]), [[1, 3]]);  // el radar 2 esta a ~167 km
  assert.ok(Math.abs(d[0].km - 55.7) < 1);
});

test("estado de un objetivo en cada cuadro, calidad inicial y bajada automática de calidad", () => {
  const o = { estado: "cumplido", turno_resuelto: 2 };
  assert.equal(R.estadoObjetivo(o, { turno: 1 }), "pendiente");
  assert.equal(R.estadoObjetivo(o, { turno: 2 }), "cumplido");
  assert.equal(R.estadoObjetivo({ estado: "pendiente" }, { turno: 9 }), "pendiente");
  assert.equal(R.estadoObjetivo({ estado: "fallido", turno_resuelto: null }, { turno: 1 }), "fallido");
  assert.equal(R.calidadInicial("Mozilla/5.0 (Linux; Android 14; Redmi Pad 2)", 8), "media");
  assert.equal(R.calidadInicial("Mozilla/5.0 (Windows NT 10.0; Win64; x64)", 12), "alta");
  assert.equal(R.calidadSegun(15, "alta"), "media");
  assert.equal(R.calidadSegun(15, "baja"), "baja");
  assert.equal(R.calidadSegun(3, "alta"), "alta");  // pagina oculta: no cuenta
  assert.equal(R.calidadSegun(60, "media"), "media");  // nunca sube sola
  assert.equal(R.resolucionPara("alta", 3), 2);
  assert.equal(R.resolucionPara("baja", 2), 0.7);
});

test("detecciones reales del cuadro: pares sensor-blanco enemigos y vivos; null si el cuadro no las trae", () => {
  const u = (id, bando, extra = {}) => ({ id, bando, clase: "caza", estado: "activa", ...extra });
  const porId = new Map([u(1, "azul"), u(2, "rojo"), u(3, "rojo", { estado: "destruida" }), u(4, "neutral"), u(5, "azul")].map((x) => [x.id, x]));
  const pares = R.deteccionesDelCuadro({ detecciones: [[1, 2], [1, 3], [1, 4], [0, 2], [2, 1], [1, 5], [9, 2]] }, porId);
  assert.deepEqual(pares.map((p) => [p.sensor.id, p.blanco.id]), [[1, 2], [2, 1]]);
  assert.equal(R.deteccionesDelCuadro({}, porId), null);
  assert.deepEqual(R.deteccionesDelCuadro({ detecciones: [] }, porId), []);
});

test("rótulos 3D: se esconden los que se enciman, primero los de menos prioridad", () => {
  const c = (id, x, y, prioridad = 0) => ({ id, x, y, w: 80, h: 12, prioridad });
  const t = R.rotulosTapados([c("a", 100, 100), c("b", 120, 105, 1), c("c", 400, 100), c("d", 100, 140)]);
  assert.deepEqual([...t], ["a"]);  // b (aeronave, mas prioridad) tapa a; c y d no chocan con nadie
});

test("el área de la escena no es una tira angosta y el contexto la rodea", () => {
  const tira = { s: 9, n: 11, w: -67.1, e: -66.9 };  // 2 grados de alto y 0,2 de ancho
  const r = R.encuadrar(tira, 1.4);
  const t = R.tamanoKm(r);
  assert.ok(t.alto / t.ancho <= 1.4 + 1e-9 && t.alto / t.ancho > 1.39);
  assert.ok(r.s === 9 && r.n === 11 && r.w < -67.1 && r.e > -66.9);  // solo se estira el lado corto
  const cuadrado = { s: 9, n: 10, w: -67.5, e: -66.5 };
  assert.deepEqual(R.encuadrar(cuadrado, 1.4), R.encuadrar(R.encuadrar(cuadrado, 1.4), 1.4));
  assert.equal(R.encuadrar(null), null);
  const g = R.ampliar(cuadrado, 3);
  assert.ok(Math.abs((g.n - g.s) - 3) < 1e-9 && Math.abs((g.s + g.n) / 2 - 9.5) < 1e-9);
});

test("el cielo va del horizonte al cenit, el mar cambia con la luz y de noche hay estrellas", () => {
  const dia = R.luzPara("12:00", "despejado"), noche = R.luzPara("00:30", "despejado");
  assert.ok(dia.cenit !== dia.cielo && noche.agua < dia.agua);
  assert.ok(noche.estrellas === 1 && dia.estrellas === 0);
  assert.equal(R.luzPara("00:30", "tormenta").estrellas, 0);  // con nubes no se ven
});

test("para el contexto se prefiere la foto que cubre todo el rectángulo", () => {
  const mapas = [{ id: "america", bbox: [-170, -56, -30, 72], z: 7, satelite: { z_min: 3, z_max: 8 } },
    { id: "venezuela", bbox: [-73.5, 0.5, -59.5, 12.5], z: 9, satelite: { z_min: 5, z_max: 12 } }];
  assert.equal(R.regionDeFoto(mapas, { s: 9, n: 11, w: -68, e: -66 }).id, "venezuela");
  assert.equal(R.regionDeFoto(mapas, { s: 7, n: 14, w: -71, e: -63 }).id, "america");  // se sale de Venezuela por el norte
});

test("la velocidad dice cuántos minutos del ejercicio pasan por segundo", () => {
  assert.equal(R.cuadrosPorSegundo(2, 120), 1);       // cuadros cada 2 min: a 2 min/s, un cuadro por segundo
  assert.equal(R.cuadrosPorSegundo(1, 300), 0.2);     // cuadros cada 5 min: a 1 min/s, uno cada 5 s
  assert.ok(Math.abs(R.cuadrosPorSegundo(1 / 60, 120) - 1 / 120) < 1e-12);  // tiempo real
  assert.equal(R.cuadrosPorSegundo(0, 120), 0);
  assert.equal(R.cuadrosPorSegundo(2, 0), 0);
});

test("las unidades se ven de lejos y se achican hasta su tamaño real al acercarse", () => {
  const p = { radioVista: 1.5, radioReal: 0.0075, lado: 140, minRad: 0.016 };
  assert.equal(R.radioVisible(154, p), 1.5);  // vista general: como siempre
  assert.ok(R.radioVisible(30, p) < 1.5 && R.radioVisible(30, p) > R.radioVisible(5, p));  // se achica al acercarse
  assert.ok(Math.abs(R.radioVisible(2, p) - 2 * 0.016) < 1e-9);  // de cerca: pixeles fijos en pantalla
  assert.equal(R.radioVisible(0.3, p), 0.0075);  // muy cerca: su tamaño real, nunca menos
  assert.equal(R.radioVisible(0, p), 0.0075);
  assert.ok(R.radioRealKm("naval", 2) > R.radioRealKm("aerea") && R.radioRealKm("aerea") > R.radioRealKm("terrestre"));
});

test("lee los modelos 3D reales (.c3d) y rechaza archivos que no lo son", () => {
  // un triangulo: 3 vertices, 3 indices
  const nv = 3, ni = 3, al4 = (x) => (x + 3) & ~3;
  const oNor = al4(28 + nv * 6), oCol = al4(oNor + nv * 3), oIdx = al4(oCol + nv * 3);
  const buf = new ArrayBuffer(oIdx + ni * 2), dv = new DataView(buf);
  "CND3".split("").forEach((c, i) => dv.setUint8(i, c.charCodeAt(0)));
  dv.setUint32(4, nv, true); dv.setUint32(8, ni, true); dv.setFloat32(12, 0.001, true);
  dv.setFloat32(16, 15, true); dv.setFloat32(20, 10, true); dv.setFloat32(24, 4, true);
  new Int16Array(buf, 28, 9).set([0, 0, -7500, 5000, 0, 0, -5000, 0, 0]);
  new Int8Array(buf, oNor, 9).set([0, 127, 0, 0, 127, 0, 0, 127, 0]);
  new Uint8Array(buf, oCol, 9).set([255, 255, 255, 0, 0, 0, 188, 188, 188]);
  new Uint16Array(buf, oIdx, 3).set([0, 1, 2]);
  const m = R.leerC3d(buf);
  assert.deepEqual([m.largo, m.envergadura, m.alto], [15, 10, 4]);
  assert.ok(Math.abs(m.posiciones[2] + 7.5) < 1e-6);  // la proa, 7,5 m hacia -z
  assert.equal(m.normales[1], 1);
  assert.equal(m.colores[0], 1);
  assert.ok(Math.abs(m.colores[6] - 0.5) < 0.01);  // 188 en sRGB es la mitad en lineal
  assert.deepEqual([...m.indices], [0, 1, 2]);
  assert.equal(R.leerC3d(new ArrayBuffer(40)), null);
  assert.equal(R.leerC3d(buf.slice(0, oIdx)), null);  // cortado
});

test("cada modelo 3D real de la lista tiene su archivo, y no sobra ninguno", () => {
  const fs = require("node:fs"), path = require("node:path");
  const fuente = fs.readFileSync(path.join(__dirname, "../static/js/replay3d_mallas.js"), "utf8");
  const lista = JSON.parse(fuente.match(/MODELOS_3D = (\[[^\]]*\])/)[1]);
  const carpeta = path.join(__dirname, "../static/modelos3d");
  const archivos = fs.readdirSync(carpeta).filter((f) => f.endsWith(".c3d")).map((f) => f.slice(0, -4));
  assert.deepEqual([...archivos].sort(), [...lista].sort());
  const M = require("../static/js/modelo3d.js");
  for (const id of lista) {
    assert.ok(M.tieneSprite(id), `${id} no es un modelo del mapa`);
    assert.ok(R.leerC3d(new Uint8Array(fs.readFileSync(path.join(carpeta, `${id}.c3d`))).buffer), `${id}.c3d no se puede leer`);
  }
});

test("foto detallada: el sector crece con la distancia y solo se pide si gana nitidez", () => {
  const base = { mppBase: 150, mppMin: R.mppTesela(12, 8) };
  assert.ok(Math.abs(base.mppMin - 37.85) < 0.1);  // zoom 12 a 8° de latitud: unos 38 m por pixel
  const cerca = R.sectorDetalle({ x: 10, z: -4 }, 20, base);
  assert.equal(cerca.lado, 50);
  assert.equal(cerca.x0, -15);
  assert.equal(cerca.z1, 21);
  assert.equal(cerca.mpp, base.mppMin);  // no mas fino que la tesela mas detallada
  assert.equal(R.sectorDetalle({ x: 0, z: 0 }, 200, base), null);  // de lejos la foto general ya alcanza
  assert.equal(R.sectorDetalle({ x: 0, z: 0 }, 0.1, base).lado, 3);  // un minimo aunque la camara este encima
});

test("foto detallada: se renueva al correrse o al cambiar mucho la distancia", () => {
  const a = R.sectorDetalle({ x: 0, z: 0 }, 10, { mppBase: 150, mppMin: 30 });
  assert.equal(R.renovarDetalle(null, a), true);
  assert.equal(R.renovarDetalle(a, null), false);
  assert.equal(R.renovarDetalle(a, R.sectorDetalle({ x: 2, z: 1 }, 11, { mppBase: 150, mppMin: 30 })), false);
  assert.equal(R.renovarDetalle(a, R.sectorDetalle({ x: 6, z: 0 }, 10, { mppBase: 150, mppMin: 30 })), true);
  assert.equal(R.renovarDetalle(a, R.sectorDetalle({ x: 0, z: 0 }, 4, { mppBase: 150, mppMin: 30 })), true);
});

test("limitesDe es la inversa de proyectar", () => {
  const lim = { s: 8, n: 11, w: -68, e: -64 };
  const l = R.limitesDe({ x0: -20, x1: 30, z0: -10, z1: 40 }, lim);
  const no = R.proyectar(l.n, l.w, lim), se = R.proyectar(l.s, l.e, lim);
  assert.ok(Math.abs(no.x + 20) < 1e-9 && Math.abs(no.z + 10) < 1e-9);
  assert.ok(Math.abs(se.x - 30) < 1e-9 && Math.abs(se.z - 40) < 1e-9);
});

test("alturaEnGrilla da la altura exacta de los triangulos de la malla", () => {
  // 3 x 2 vertices sobre x 0..20, z 0..10: fila de arriba (norte) 0, 10, 20; fila de abajo 30, 40, 50
  const h = [0, 10, 20, 30, 40, 50], rect = { x0: 0, x1: 20, z0: 0, z1: 10 };
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, 0, 0), 0);
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, 20, 10), 50);
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, 5, 0), 5);       // a mitad del borde norte
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, 0, 5), 15);      // a mitad del borde oeste
  // en la diagonal de la celda (b-d) las dos mitades coinciden
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, 5, 5), 20);
  assert.ok(Math.abs(R.alturaEnGrilla(h, 3, 2, rect, 4.99, 5) - R.alturaEnGrilla(h, 3, 2, rect, 5.01, 5)) < 0.1);
  assert.equal(R.alturaEnGrilla(h, 3, 2, rect, -1, 5), null);
});

test("sector del relieve fino: dentro del area, no mas fino que los datos y solo si gana detalle", () => {
  const area = { ancho: 1000, alto: 800 };
  const s = R.sectorRelieve({ x: 0, z: 0 }, 20, { celdaBase: 5, celdaMin: 0.3, area });
  assert.equal(s.lado, 50);
  assert.equal(s.celdas, 161);
  assert.ok(Math.abs(s.celda - 50 / 160) < 1e-9);
  // datos de 4,8 km: pocas celdas (no inventa detalle) y, si no mejora al relieve general, nada
  const grueso = R.sectorRelieve({ x: 0, z: 0 }, 20, { celdaBase: 40, celdaMin: 4.8, area });
  assert.ok(grueso.celdas <= 12 && grueso.celda >= 4.8 * 0.9);
  assert.equal(R.sectorRelieve({ x: 0, z: 0 }, 20, { celdaBase: 5, celdaMin: 4.8, area }), null);
  // cerca del borde del area se corre hacia adentro
  const borde = R.sectorRelieve({ x: 495, z: -399 }, 20, { celdaBase: 5, celdaMin: 0.3, area });
  assert.equal(borde.x1, 500);
  assert.equal(borde.z0, -400);
  assert.equal(R.sectorRelieve({ x: 0, z: 0 }, 400, { celdaBase: 5, celdaMin: 0.3, area }), null);  // mas grande que el area
});

test("el relieve fino se funde con el general en el borde", () => {
  assert.equal(R.pesoBorde(0, 50, 101, 8), 0);
  assert.equal(R.pesoBorde(100, 50, 101, 8), 0);
  assert.equal(R.pesoBorde(50, 50, 101, 8), 1);
  assert.equal(R.pesoBorde(4, 50, 101, 8), 0.5);
});

test("la exageracion del relieve guardada solo vale si es 1, 2 o 3", () => {
  assert.equal(R.exageracionValida("1"), 1);
  assert.equal(R.exageracionValida("2"), 2);
  assert.equal(R.exageracionValida(3), 3);
  assert.equal(R.exageracionValida(null), 3);
  assert.equal(R.exageracionValida(""), 3);
  assert.equal(R.exageracionValida("7"), 3);
  assert.equal(R.exageracionValida("x", 2), 2);
});

test("tecla N: las unidades se recorren azul, rojo y el resto, por nombre, dando la vuelta", () => {
  const ids = R.ordenUnidades([
    { id: 1, bando: "rojo", nombre: "Zeta" }, { id: 2, bando: "azul", nombre: "Bravo" },
    { id: 3, bando: "neutral", nombre: "Alfa" }, { id: 4, bando: "azul", nombre: "Águila" }, { id: 5, bando: "rojo", nombre: "Eco" },
  ]);
  assert.deepEqual(ids, [4, 2, 5, 1, 3]);
  assert.equal(R.siguienteEnCiclo(ids, null), 4);
  assert.equal(R.siguienteEnCiclo(ids, null, -1), 3);
  assert.equal(R.siguienteEnCiclo(ids, 2), 5);
  assert.equal(R.siguienteEnCiclo(ids, 3), 4);       // da la vuelta
  assert.equal(R.siguienteEnCiclo(ids, 4, -1), 3);
  assert.equal(R.siguienteEnCiclo([], 1), null);
});

test("tecla M: el momento clave siguiente o anterior (el combate primero si coinciden)", () => {
  const marcas = [{ t: 5, tipo: "baja" }, { t: 2, tipo: "objetivo" }, { t: 5, tipo: "combate" }, { t: 9, tipo: "baja" }];
  assert.deepEqual(R.marcaSiguiente(marcas, 0), { t: 2, tipo: "objetivo" });
  assert.deepEqual(R.marcaSiguiente(marcas, 2), { t: 5, tipo: "combate" });
  assert.deepEqual(R.marcaSiguiente(marcas, 5.5, -1), { t: 5, tipo: "combate" });
  assert.equal(R.marcaSiguiente(marcas, 9), null);
  assert.equal(R.marcaSiguiente(marcas, 2, -1), null);
});

test("foco de un momento clave: el combate con mas daño o donde cayeron las unidades", () => {
  const cuadros = [
    { unidades: [{ id: 1, lat: 10, lon: -66, estado: "operativa" }, { id: 2, lat: 10.2, lon: -66, estado: "operativa" }] },
    { unidades: [{ id: 1, lat: 10, lon: -66, estado: "destruida" }, { id: 2, lat: 10.2, lon: -66, estado: "operativa" }],
      combates: [{ lat: 10.1, lon: -66, atacante_id: 2, defensor_id: 1, perdida_defensor: 100 }] },
    { unidades: [{ id: 2, lat: 10.2, lon: -66, estado: "operativa" }] },
  ];
  const combate = R.focoDeMarca(cuadros, { t: 1, tipo: "combate" });
  assert.equal(combate.lat, 10.1);
  assert.deepEqual(combate.ids, [2, 1]);
  assert.ok(combate.distKm >= 35 && combate.distKm <= 140);
  const baja = R.focoDeMarca(cuadros, { t: 1, tipo: "baja" });
  assert.equal(baja.lat, 10);  // donde cayo la unidad 1
  assert.deepEqual(baja.ids, [1]);
  assert.equal(R.focoDeMarca(cuadros, { t: 2, tipo: "objetivo" }), null);
});

test("alcance del radar por azimut: se corta en la primera cresta mas alta que la antena", () => {
  // una sierra de 2 de alto a lo largo de x = 10 (de z = -3 a 3); el radar en el origen con la antena a 0.5
  const altura = (x, z) => (x >= 10 && x <= 11 && Math.abs(z) <= 3 ? 2 : 0);
  const r = R.alcanceRadial(altura, 0, 0, 0.5, 30, 8, 60);
  assert.equal(r.length, 8);
  assert.ok(r[0] >= 9.4 && r[0] <= 10, `hacia +x se corta en la sierra (${r[0]})`);
  assert.equal(r[2], 30);  // hacia +z no hay nada
  assert.equal(r[4], 30);  // hacia -x tampoco
  // una antena mas alta que la sierra ve por encima
  assert.equal(R.alcanceRadial(altura, 0, 0, 2.5, 30, 8, 60)[0], 30);
});

test("aspecto del daño: sana no cambia; dañada humea; muy dañada y destruida arden", () => {
  assert.deepEqual(R.aspectoDanio(100, "activa"), { oscuro: 0, humo: 0, fuego: 0, nivel: 0 });
  assert.equal(R.aspectoDanio(90, "activa").nivel, 0);
  const media = R.aspectoDanio(60, "activa");
  assert.equal(media.nivel, 1);
  assert.ok(media.humo > 0 && media.fuego === 0 && media.oscuro > 0);
  const grave = R.aspectoDanio(20, "activa");
  assert.equal(grave.nivel, 2);
  assert.ok(grave.fuego > 0 && grave.humo > media.humo && grave.oscuro > media.oscuro);
  assert.equal(R.aspectoDanio(100, "averiada").nivel, 1);  // averiada humea aunque conserve fuerza
  assert.equal(R.aspectoDanio(0, "destruida").nivel, 3);
});

const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../static/js/comparar_logica.js");

const A = { bandos: { azul: { puntos: 100, destruidas: 10, fuego_amigo: 2, misiles: 50, cumplidos_pct: 40 } } };
const B = { bandos: { azul: { puntos: 140, destruidas: 12, fuego_amigo: 2, misiles: 70, cumplidos_pct: null } } };

test("cada indicador dice si de A a B el bando mejoró, empeoró o quedó igual", () => {
  const f = Object.fromEntries(C.comparar(A, B, "azul").map((x) => [x.clave, x]));
  assert.deepEqual([f.puntos.dif, f.puntos.veredicto], [40, "mejor"]);
  assert.deepEqual([f.destruidas.dif, f.destruidas.veredicto], [2, "peor"]);  // perder más unidades es peor
  assert.equal(f.fuego_amigo.veredicto, "igual");
  assert.equal(f.misiles.veredicto, "neutro");  // informativo
  assert.equal(f.cumplidos_pct.dif, null);  // falta en B
  assert.equal(f.cumplidos_pct.veredicto, "neutro");
  assert.deepEqual(C.balance(C.comparar(A, B, "azul")), { mejor: 1, peor: 1 });
  assert.equal(C.comparar(A, B, "rojo").every((x) => x.a === null), true);
});

test("formato de números y trazos de la curva en una escala común", () => {
  assert.equal(C.formato(null), "—");
  assert.equal(C.formato(1234.56), (1234.6).toLocaleString("es-VE", { maximumFractionDigits: 1 }));
  const ca = [{ x: 0, azul: 0 }, { x: 60, azul: 90 }], cb = [{ x: 0, azul: 0 }, { x: 120, azul: 130 }];
  const e = C.escalaCurvas(ca, cb, "azul");
  assert.deepEqual(e, { maxX: 120, maxY: 200 });
  const t = C.trazo(ca, "azul", e.maxX, e.maxY, 440, 240, 40).split(" ");
  assert.deepEqual(t[0], "40.0,200.0");  // origen abajo a la izquierda
  assert.equal(t[1], "220.0,128.0");  // mitad del tiempo, 90 de 200 puntos
  assert.equal(C.trazo([], "azul", 1, 1, 10, 10), "");
});

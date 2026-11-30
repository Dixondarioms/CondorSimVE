// Cuentas de la pagina de prueba de planes (static/js/planes_logica.js).
const test = require("node:test");
const assert = require("node:assert/strict");
const L = require("../static/js/planes_logica.js");

const plan = (exito, perdidas, puntos) => ({
  corridas: 5, exito_pct: exito, fuego_amigo_pct: 0,
  puntos: { media: puntos, min: puntos - 2, max: puntos + 2 }, puntos_enemigo: { media: 4, min: 4, max: 4 },
  aeronaves_perdidas: { media: perdidas, min: perdidas, max: perdidas },
  unidades_destruidas: { media: 0, min: 0, max: 0 },
  enemigo_aeronaves_perdidas: { media: 1, min: 0, max: 2 }, enemigo_unidades_destruidas: { media: 0, min: 0, max: 0 },
});

test("la comparacion marca el mejor valor de cada fila segun si conviene mas o menos", () => {
  const filas = L.filasComparacion([plan(40, 3, 10), plan(80, 1, 8)]);
  const fila = (n) => filas.find((f) => f.nombre === n);
  assert.deepEqual(fila("Éxito (todos los objetivos)").celdas.map((c) => c.mejor), [false, true]);
  assert.equal(fila("Éxito (todos los objetivos)").celdas[1].texto, "80 %");
  assert.deepEqual(fila("Aeronaves propias perdidas").celdas.map((c) => c.mejor), [false, true]);
  assert.deepEqual(fila("Puntos propios").celdas.map((c) => c.mejor), [true, false]);
  assert.equal(fila("Puntos propios").celdas[0].rango, "8–12");
  // si todos empatan no se marca ninguno
  assert.deepEqual(fila("Puntos del enemigo").celdas.map((c) => c.mejor), [false, false]);
});

test("con un solo plan no se marca ninguno y sin objetivos no hay fila de exito", () => {
  const filas = L.filasComparacion([plan(null, 1, 5)]);
  assert.ok(!filas.some((f) => f.nombre.startsWith("Éxito")));
  assert.ok(filas.every((f) => f.celdas.every((c) => !c.mejor)));
});

test("color de la probabilidad y texto del avance", () => {
  assert.equal(L.colorProb(90), "#6fcf7f");
  assert.equal(L.colorProb(60), "#f0b72f");
  assert.equal(L.colorProb(10), "#ff7b72");
  assert.equal(L.textoAvance({ hecho: 4, total: 15, segundos: 80 }), "Simulación 4 de 15 · 1 min 20 s");
});

const test = require("node:test");
const assert = require("node:assert/strict");
const P = require("../static/js/primeros_pasos.js");

test("cada llamada al servidor cumple su paso: elegir ejercicio, dar una orden, despegar o planificar una misión", () => {
  assert.equal(P.pasoDeLlamada("GET", "/api/escenarios/12", undefined), "escenario");
  assert.equal(P.pasoDeLlamada("GET", "/api/escenarios/12?vista=azul", undefined), "escenario");
  assert.equal(P.pasoDeLlamada("GET", "/api/escenarios", undefined), null);  // la lista no es elegir
  assert.equal(P.pasoDeLlamada("GET", "/api/escenarios/12/aar", undefined), null);
  assert.equal(P.pasoDeLlamada("POST", "/api/escenarios/12/ordenes", { tipo: "mover" }), "orden");
  assert.equal(P.pasoDeLlamada("POST", "/api/escenarios/12/ordenes", { tipo: "despegar" }), "aviacion");
  assert.equal(P.pasoDeLlamada("POST", "/api/escenarios/12/misiones", {}), "aviacion");
  assert.equal(P.pasoDeLlamada("DELETE", "/api/escenarios/12/ordenes", {}), null);
});

test("marcar no repite ni acepta pasos desconocidos; al cumplir los seis la lista está completa", () => {
  let e = P.estadoVacio();
  assert.equal(P.pendientes(e).length, 6);
  e = P.marcar(e, "orden");
  assert.equal(P.marcar(e, "orden"), e);
  assert.equal(P.marcar(e, "no_existe"), e);
  assert.deepEqual(P.pendientes(e).map((p) => p.id), ["escenario", "seleccion", "aviacion", "situacion", "ayuda"]);
  for (const p of P.PASOS) e = P.marcar(e, p.id);
  assert.ok(P.completo(e));
});

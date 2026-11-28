const test = require("node:test");
const assert = require("node:assert/strict");
const K = require("../static/js/kml.js");

const KML = `<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Ejercicio</name>
  <Placemark><name>Sector &amp; Norte</name><Polygon><outerBoundaryIs><LinearRing><coordinates>
    -67.6,10.2,0 -67.5,10.2,0 -67.5,10.3,0 -67.6,10.3,0 -67.6,10.2,0
  </coordinates></LinearRing></outerBoundaryIs><innerBoundaryIs><LinearRing><coordinates>-67.58,10.22 -67.57,10.22 -67.57,10.23</coordinates></LinearRing></innerBoundaryIs></Polygon></Placemark>
  <Placemark><name><![CDATA[LF Alfa]]></name><LineString><coordinates>-67.6,10.0 -67.4,10.1</coordinates></LineString></Placemark>
  <Placemark><name>PC 1</name><Point><coordinates>-67.45,10.05,120</coordinates></Point></Placemark>
  <Placemark><name>Varias</name><MultiGeometry><Point><coordinates>-66,9</coordinates></Point><Point><coordinates>-65,8</coordinates></Point></MultiGeometry></Placemark>
</Document></kml>`;

test("lee polígonos, líneas y puntos con su nombre (lat, lon) y sin el anillo cerrado", () => {
  const f = K.leerKml(KML);
  assert.deepEqual(f.map((x) => x.tipo), ["poligono", "linea", "punto", "punto", "punto"]);
  assert.equal(f[0].nombre, "Sector & Norte");
  assert.deepEqual(f[0].puntos, [[10.2, -67.6], [10.2, -67.5], [10.3, -67.5], [10.3, -67.6]]);  // solo el anillo exterior
  assert.equal(f[1].nombre, "LF Alfa");
  assert.deepEqual(f[2].puntos, [[10.05, -67.45]]);
  assert.equal(K.resumen(f), "1 zona, 1 línea de fase y 3 puntos de control");
});

test("un polígono con muchos vértices se simplifica al tope de una zona", () => {
  const coords = Array.from({ length: 300 }, (_, i) => `${-67 + Math.cos(i / 300 * 6.28) * 0.1},${10 + Math.sin(i / 300 * 6.28) * 0.1}`).join(" ");
  const f = K.leerKml(`<kml><Placemark><name>Grande</name><Polygon><outerBoundaryIs><LinearRing><coordinates>${coords}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark></kml>`);
  assert.equal(f[0].puntos.length, K.MAX_VERTICES);
});

test("descarta coordenadas inválidas y archivos sin figuras", () => {
  assert.deepEqual(K.coordenadas("abc -67,10 999,999"), [[10, -67]]);
  assert.deepEqual(K.leerKml("<html>no es un kml</html>"), []);
  assert.equal(K.resumen([]), "ninguna figura");
});

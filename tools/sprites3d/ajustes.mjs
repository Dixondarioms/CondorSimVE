/* Arreglos de un modelo que usan igual las imagenes (render.mjs) y los modelos de la vista 3D (exportar.mjs),
 * para que los dos salgan del mismo modelo limpio. */
import * as THREE from "three";

/** ?sin=Object_2,Object_7: quita piezas (o lineas) por nombre (p. ej. el disco de suelo que traen algunos vehiculos). */
export function quitarPiezas(modelo, lista) {
  if (!lista) return;
  const fuera = new Set(lista.split(","));
  const quitar = [];
  modelo.traverse((o) => { if ((o.isMesh || o.isLine || o.isPoints) && fuera.has(o.name)) quitar.push(o); });
  for (const o of quitar) o.removeFromParent();
}

/** ?recorte=z,-1e9,0: deja solo las caras (y lineas) que caen enteras entre esos valores del eje (coordenadas del
 * archivo, ya enderezado); para los archivos que traen dos copias del mismo modelo dentro de las mismas piezas. */
export function recortar(modelo, recorte) {
  if (!recorte) return;
  const [eje, a, b] = recorte.split(",");
  const k = { x: 0, y: 1, z: 2 }[eje], lo = Number(a), hi = Number(b);
  const v = new THREE.Vector3();
  modelo.updateMatrixWorld(true);
  modelo.traverse((o) => {
    const lado = o.isMesh ? 3 : o.isLineSegments ? 2 : o.isPoints ? 1 : 0;  // vertices por cara, segmento o punto
    if (!lado) return;
    const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry;
    const pos = g.attributes.position, quedan = [];
    for (let t = 0; t < pos.count; t += lado) {
      let dentro = true;
      for (let s = 0; s < lado; s++) {
        const c = v.fromBufferAttribute(pos, t + s).applyMatrix4(o.matrixWorld).getComponent(k);
        if (c < lo || c > hi) dentro = false;
      }
      if (dentro) quedan.push(t);
    }
    const nueva = new THREE.BufferGeometry();
    for (const [nombre, at] of Object.entries(g.attributes)) {
      const n = at.itemSize, arr = new Float32Array(quedan.length * lado * n);
      quedan.forEach((t, i) => { for (let s = 0; s < lado; s++) for (let c = 0; c < n; c++) arr[(i * lado + s) * n + c] = at.getComponent(t + s, c); });
      nueva.setAttribute(nombre, new THREE.BufferAttribute(arr, n));
    }
    o.geometry = nueva;
  });
}

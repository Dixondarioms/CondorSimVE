# Renderizador de sprites 3D

Convierte modelos `.glb` de aeronaves en las imágenes que se dibujan en el mapa (`frontend/static/aeronaves/`).
Solo hace falta al preparar o cambiar las imágenes; el simulador no lo usa al ejecutarse.

```
cd tools/sprites3d
npm install
python servidor.py --modelo f16=C:\ruta\f16a.glb --modelo su30=C:\ruta\su33.glb --salida salida
```

Con el servidor en marcha, abra en el navegador (necesita WebGL):

1. **Inspección** (para elegir el eje de la proa): `http://127.0.0.1:8766/render.html?modelo=f16&modo=inspeccion&px=760`
2. **Render** de 24 rumbos:
   `http://127.0.0.1:8766/render.html?modelo=f16&modo=render&nariz=-z&largo=14.5&marco=9.6&pasos=24&px=256`
   `http://127.0.0.1:8766/render.html?modelo=su30&modo=render&nariz=-x&largo=21.2&marco=14&pasos=24&px=256`

   `nariz`: eje del modelo hacia donde apunta la proa; `largo`: largo real en metros; `marco`: semilado del cuadro en
   metros. Los PNG salen en `salida/` (256 px); se reducen a 160 px con Pillow y se copian a
   `frontend/static/aeronaves/` con el nombre `<modelo>_<rumbo de 3 cifras>.png`.

Si cambia el `marco` de un modelo, actualice `SPRITES` en `frontend/static/js/modelo3d.js`.
Los `.glb` **no se versionan**: están en `.gitignore`. Use solo modelos con licencia CC BY o CC0 (`modelos.json`).

## Modelos con licencia libre (STL, OBJ y glb comprimidos)

`servidor.py` acepta varias partes por modelo (`--modelo t72=casco.stl;torre.stl`) y `render.mjs` lee glb (también
comprimidos con meshopt), STL y OBJ. Parámetros extra del render:

- `arriba=z`: endereza los STL de impresión 3D (Z arriba); `rotz=90`: gira los que vienen de costado; `roty=52`: endereza
  en planta los que vienen girados;
- `color=rrggbb`: tono de los modelos sin pintura; `pintar=1`: ese tono también para un glb (quita libreas ajenas);
- `dobles=1`: caras visibles por ambos lados, para modelos con partes de caras invertidas (un ala que desde arriba no
  se ve); la vista 3D ya dibuja todos los modelos así;
- `marco=auto`: el cuadro justo para que el modelo quepa en cualquier rumbo (el título de la página dice cuál fue).

Los parámetros, autor, licencia y origen de cada modelo están en `modelos.json`; los modelos descargados quedan fuera
del repositorio (en esta PC, `Documents\Modelos3D_Condor`). El `marco` y el tamaño en pantalla (`tam`) de cada uno van
en `SPRITES` (`frontend/static/js/modelo3d.js`).

## Modelos para la vista 3D (`exportar.html`)

Los mismos modelos con licencia libre se convierten también en modelos livianos para la repetición y la vista en vivo
en 3D (`frontend/static/modelos3d/<id>.c3d`, unos 5.000 triángulos y 100 KB cada uno, a su tamaño real):

    python servidor.py --salida ..\..\frontend\static\modelos3d --modelo a29=C:\ruta\a29.stl ...

Abra `http://127.0.0.1:8766/exportar.html?modelo=a29` y agregue los mismos parámetros de orientación de `modelos.json`
(`arriba`, `nariz`, `rotz`, `color`, `pintar`). El largo real sale de `largo_real` en `modelos.json`; `triangulos=`
cambia el detalle. La página muestra cuatro vistas para revisar y guarda el `.c3d`. Si agrega un modelo, súmelo a
`MODELOS_3D` en `frontend/static/js/replay3d_mallas.js`. Los modelos sin licencia anotada o con licencia Sketchfab
Standard **no** se exportan (el `.c3d` se versiona y se redistribuye con el programa).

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
- `sin=Object_2,Object_7` (solo `render.html`): quita piezas (o líneas) por nombre, como el disco de suelo que traen
  algunos vehículos;
- `recorte=z,0,1e9` (solo `render.html`): deja solo lo que cae entero entre esos valores del eje, para los archivos que
  traen dos copias del modelo dentro de las mismas piezas (el ferry);
- `opacos=1` (solo `exportar.html`): deja fuera las piezas casi transparentes, como los discos de rotor «en
  movimiento», que en el `.c3d` saldrían sólidos;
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

## Imágenes de la ficha de las aeronaves (`fichas.py`)

Las aeronaves con modelo 3D propio muestran en su ficha (panel de la unidad y selector de modelos) una imagen dibujada
desde ese modelo, todas en la misma pose (3/4 desde adelante a la izquierda y un poco arriba), con la misma luz y sobre
el mismo fondo que las fotos de referencia. Reemplazan a la foto de Wikimedia. Con `npm install` hecho, un solo comando
las dibuja (Chrome o Edge sin ventana), las compone y actualiza todo:

    python tools/sprites3d/fichas.py               # todas las aeronaves con modelo 3D
    python tools/sprites3d/fichas.py mig29 c130    # solo esas (por ejemplo, un modelo nuevo)
    python tools/sprites3d/fichas.py --componer    # rehace las JPG desde los PNG ya dibujados (sin navegador)

- Toma la orientación de `modelos.json` (los mismos parámetros que los sprites) y los originales de
  `Documents\Modelos3D_Condor\<id>` (o `<id>_cc`; otra carpeta con `--modelos`).
- Deja `frontend/static/fotos/3d_<id>.jpg` (960 × 540, el formato de las fotos de referencia) y la anota en
  `frontend/static/fotos/imagenes3d.json` con el crédito del modelo 3D («Imagen: modelo 3D de <autor> (Sketchfab),
  CC BY 4.0»); el servidor la aplica al arrancar (`catalogo.aplicar_imagenes_3d`).
- Quita la foto de Wikimedia que reemplaza (archivo, original y entrada de `referencias.json`) y rehace las tablas de
  `frontend/static/fotos/CREDITOS.md`; `tools/fotos/fotos_referencia.py` ya no busca foto para esas aeronaves.
- Solo van las aeronaves del catálogo: los buques y terrestres conservan su foto. Si el id del modelo 3D no es un
  modelo del catálogo, la imagen va a los que son ese mismo avión (`MISMO_AVION` en `fichas.py`, p. ej. `c130` →
  `c130h`); los parecidos de la familia (Su-35, Super Hornet...) conservan su foto. `SIN_IMAGEN` excluye los modelos
  que no sirven para la ficha (el Mi-17 no trae las palas del rotor).
- Revise siempre la hoja de contactos `tools/sprites3d/salida/fichas_contactos.jpg` (ninguna al revés, cortada o
  negra). Para probar otra pose o luz a mano: `render.html?modelo=<id>&modo=ficha&azimut=50&elevacion=18`
  (más `sol=x,y,z`, `isol=` y `amb=`) con los parámetros de `modelos.json`; el PNG queda en la salida del servidor.

Al agregar un modelo nuevo: súmelo a `modelos.json`, haga sus sprites y su `.c3d`, y luego
`python tools/sprites3d/fichas.py <id>`; reinicie el servidor del simulador.

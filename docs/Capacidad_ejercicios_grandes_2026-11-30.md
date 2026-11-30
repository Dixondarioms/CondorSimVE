# Cóndor — Prueba con ejercicios muy grandes (30-11-2026)

Se armaron ejercicios más grandes que cualquier plantilla, copiando las unidades de «Guri 2026» (las bases quedan
iguales) y desplazándolas unos kilómetros: **110, 196 y 368 unidades**. Se midió el motor solo y con alumnos
conectados, con la IA apagada y con la IA conduciendo los dos bandos.

Equipo de prueba: computadora portátil con Intel Core i3-1215U (bajo consumo). **Importante:** durante las pruebas el
procesador trabajó entre el 62 % y el 77 % de su velocidad nominal y se frenaba más con el esfuerzo sostenido; ayer
rendía unas 3 veces más. Los tiempos absolutos dependen mucho del estado del equipo: hay que leerlos como orden de
magnitud y compararlos entre sí.

## 1. El motor solo (sin pantallas conectadas)

Cuánto tarda en calcular cada segundo del reloj a 60× (60 s simulados); por debajo de 1 s el reloj mantiene el ritmo.

| Unidades | Sin IA | Con IA (promedio) | Con IA (peor momento) |
|---|---|---|---|
| 110 | 0,06 s | 0,3 s | 2,6 s |
| 196 | 0,13 s | 0,7 s | 4,3 s |
| 368 | 0,35 s | 1,7 s | 9,7 s |

(medido con el equipo en mejor estado). **Sin IA el motor aguanta 368 unidades a 60×.** Con IA el costo se
multiplica por 5: el adversario automático piensa cada 5 minutos simulados y traza decenas de rutas por carretera
para sus unidades de tierra; esos son los «picos».

## 2. Con alumnos conectados

Lo que más pesa con alumnos no es el motor sino **armar el mapa completo** de cada bando y del director: con 368
unidades cuesta 0,5 a 1 s cada uno. Resultados (ritmo de aula: cada alumno refresca cada 15 s y da una orden cada 30 s):

| Ejercicio | Alumnos | Velocidad | Resultado |
|---|---|---|---|
| 54 unidades + IA (Ataque 3 de enero) | 30 | 60× | Bien: órdenes en 0,6–0,9 s, el reloj casi al ritmo |
| 110 unidades + IA (Guri) | 30 | 60× | Al límite: órdenes en 1–2 s, el mapa en vivo cada 4–9 s, el reloj se atrasa |
| 191 unidades sin IA | 30 | 60× | Con el equipo fresco, bien (respuesta 1 s, el reloj al 98 %); con el equipo frenado, se atrasa a la mitad |
| 191 unidades + IA | 10 | 10× | Al límite: el reloj al 50–90 %, el mapa en vivo cada 7–14 s |
| 357 unidades sin IA | 10 | 60× | No da abasto: el reloj al 25–45 %, el mapa cada 8–15 s |
| 357 unidades sin IA | 30 | 10× | No da abasto: respuestas de 10–17 s y algunos pedidos fallidos |
| 357 unidades + IA | 10 | 10× | No da abasto: el mapa en vivo cada 30–40 s |

No hubo errores del servidor (ninguna caída ni error interno) en ninguna prueba, salvo pedidos que vencieron su
tiempo de espera con 357 unidades y 30 alumnos.

## 3. Qué se mejoró en esta prueba

- **Rutas de la IA más rápidas:** el adversario busca la ruta «dirigida» (1,6 veces más rápida; en 20 rutas de
  Venezuela, el mismo tiempo de viaje que la mejor, la peor un 0,7 % más lenta). El botón «Ruta por carretera» de los
  alumnos sigue buscando la mejor.
- **Defensa aérea:** cada batería y cada patrulla revisaba todas las unidades del ejercicio en cada paso; ahora solo
  lo que está en vuelo. Verificado: con la misma semilla, el resultado es **idéntico** en todos los datos de las 206
  unidades después de una hora simulada.
- Con las dos cosas, en la misma partida (comparación alternada): las peores pausas del reloj bajaron de 13 s a 6,6 s
  (110 unidades), de 17 s a 11–14 s (196) y de 43 s a 29 s (368); el promedio con 368 unidades, de 5,0 a 4,0 s
  (equipo frenado).
- **El mapa completo se reenvía según lo que cuesta:** el servidor mide cuánto tarda en armarlo y lo manda con la
  frecuencia que le permite no gastar más de un cuarto del tiempo en eso (con ejercicios chicos, cada 2 s como antes;
  las posiciones en vivo siguen llegando cada segundo).
- **Quien solo mira recibe el último mapa armado** si es reciente y nadie dio órdenes ni hizo cambios desde entonces
  (antes cada refresco lo rearmaba, porque el reloj guarda cada segundo). Las órdenes y cambios siempre fuerzan un
  mapa nuevo.

## 4. Recomendaciones para el aula

1. **El equipo servidor:** enchufado, en modo de energía «Mejor rendimiento» y bien ventilado. Un portátil de bajo
   consumo se frena con el esfuerzo sostenido; una PC de escritorio rinde mucho más.
2. **Tamaños con este equipo:**
   - hasta ~60 unidades con IA, o ~120 sin IA: 30 alumnos a 60×;
   - ~120 unidades con IA: mejor 10× o menos pantallas;
   - ~200 unidades: sin IA y a 10×, o con IA y pocos puestos;
   - más de 300 unidades: no recomendado con alumnos conectados en este equipo.
3. Para ejercicios aún más grandes con toda la clase haría falta separar el motor en otro programa que use otro
   núcleo del procesador (Python usa uno solo por programa). Es un cambio grande (el estado en memoria del motor
   pasaría a la base de datos) y no se hizo.

## 5. Otros hallazgos de esta prueba

- Una búsqueda de archivos por todo el disco (`find /`), lanzada por una herramienta y sin el programa que la inició,
  llevaba desde el 29-11 a las 15:38 ocupando casi un núcleo del procesador. Se detuvo. Pudo haber restado
  rendimiento a las mediciones de las pruebas finales del 29-11.
- Dos partidas del mismo ejercicio pueden terminar distintas aunque el azar esté apagado: cada ejercicio nuevo
  recibe su propia semilla (con ella se sortea, por ejemplo, qué sistema daña un impacto). Con la misma semilla el
  resultado es idéntico. Es lo esperado; para comparar dos grupos con exactamente las mismas condiciones haría falta
  que «Duplicar» copie también la semilla.

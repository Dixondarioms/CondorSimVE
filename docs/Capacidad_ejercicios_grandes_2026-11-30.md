# Cóndor — Prueba con ejercicios muy grandes (30-11-2026)

Se armaron ejercicios más grandes que cualquier plantilla, copiando las unidades de «Guri 2026» (las bases quedan
iguales) y desplazándolas unos kilómetros: **110, 196 y 368 unidades**. Se midió el motor solo y con alumnos
conectados, con la IA apagada y con la IA conduciendo los dos bandos.

Equipo de prueba: computadora portátil con Intel Core i3-1215U (bajo consumo). **Importante:** las secciones 1 a 3 se
midieron con Windows en modo de ahorro de energía (el procesador al 62–77 % de su velocidad nominal); la sección 4,
ya en «Mejor rendimiento». Los tiempos dependen mucho del estado del equipo: hay que leerlos como orden de magnitud.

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

## 4. Con el equipo en «Mejor rendimiento»

Windows estaba en el modo de energía **«Mejor eficiencia energética»** (el más lento) también enchufado: el procesador
rendía al 62 % de su velocidad nominal. Con el usuario de acuerdo, se pasó a **«Mejor rendimiento» cuando está
enchufado** (con batería quedó como estaba): con esfuerzo rinde ahora al 172–184 % (casi 3 veces más). Para volver
atrás: Configuración → Sistema → Energía y batería → Modo de energía.

Con alumnos conectados (cada uno refresca cada 15 s y da una orden cada 30 s), 2 minutos reales por prueba:

| Ejercicio | Alumnos | Velocidad | Respuesta típica | El reloj llega al | Mapa en vivo |
|---|---|---|---|---|---|
| 61 unidades + IA (Ataque 3 de enero) | 30 | 60× | 0,7 s | 90 % | cada 4–5 s |
| 110 unidades + IA (Guri) | 30 | 60× | 0,8 s | 87 % | cada 5–6 s |
| 191 unidades sin IA | 30 | 60× | 1,1 s | 77 % | cada 8–10 s |
| 191 unidades + IA | 10 | 10× | 0,7 s | 98 % | cada 6–7 s |
| 357 unidades sin IA | 10 | 60× | 1,8 s | 68 % | cada 7–8 s |
| 357 unidades sin IA | 30 | 10× | 5,6 s | 28 % | cada 12–15 s |
| 357 unidades + IA | 10 | 10× | 2,2 s | 54 % | cada 22 s |

Cero errores en todas. (Con el modo lento, Guri con IA y 30 alumnos respondía en 14 s.)

## 5. Recomendaciones para el aula

1. **El equipo servidor:** enchufado y en modo de energía **«Mejor rendimiento»** (ya quedó así en esta
   computadora), bien ventilado. Revisarlo también en la otra PC y en la tablet.
2. **Tamaños con este equipo:**
   - hasta ~110 unidades, con o sin IA: 30 alumnos a 60×;
   - ~200 unidades: sin IA, 30 alumnos a 60× (el mapa en vivo se actualiza cada 8–10 s); con IA, 10 alumnos a 10×;
   - más de 300 unidades: solo con pocos puestos y sin IA; con toda la clase, no.
3. Para ejercicios aún más grandes con toda la clase haría falta separar el motor en otro programa que use otro
   núcleo del procesador (Python usa uno solo por programa). Es un cambio grande (el estado en memoria del motor
   pasaría a la base de datos) y no se hizo.

## 6. Otros hallazgos de esta prueba

- Una búsqueda de archivos por todo el disco (`find /`), lanzada por una herramienta y sin el programa que la inició,
  llevaba desde el 29-11 a las 15:38 ocupando casi un núcleo del procesador. Se detuvo. Pudo haber restado
  rendimiento a las mediciones de las pruebas finales del 29-11.
- Dos partidas del mismo ejercicio pueden terminar distintas aunque el azar esté apagado: cada ejercicio nuevo
  recibe su propia semilla (con ella se sortea, por ejemplo, qué sistema daña un impacto). Con la misma semilla el
  resultado es idéntico. Es lo esperado; para comparar dos grupos con exactamente las mismas condiciones haría falta
  que «Duplicar» copie también la semilla.

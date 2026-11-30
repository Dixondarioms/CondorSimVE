# Cóndor — Pruebas finales (29-11-2026)

Se probó el simulador completo, como si estuviera en uso en el aula, y se revisó el código. Este informe dice qué se
probó, qué fallas aparecieron, cuáles se corrigieron y qué conviene mejorar más adelante.

## 1. Qué se probó

| Prueba | Cómo | Resultado final |
|---|---|---|
| Pruebas automáticas del servidor (SQLite) | 889 pruebas (13 más, del modo por turnos, se omiten) | Todas aprobadas |
| Las mismas pruebas en PostgreSQL | 881 pruebas en un servidor PostgreSQL real | Todas aprobadas |
| Pruebas de la pantalla (navegador) | 286 pruebas | Todas aprobadas |
| Clase simulada completa | Servidor real, director + 9 alumnos + observador, 427 pasos | 0 fallas, 0 errores del servidor |
| Corte de luz a mitad de la clase | Se apagó y se volvió a encender el servidor | El ejercicio siguió donde estaba; las pantallas se reconectaron solas |
| Aula llena | 30 alumnos a la vez durante 2 minutos (2 horas simuladas) | 0 errores; el reloj llevó el ritmo exacto |
| Prueba larga | 10 alumnos durante 6 horas simuladas | 0 errores; la memoria no crece |
| Seguridad | 69 casos (permisos, ejercicios ajenos, niebla de guerra, contraseñas, conexión en vivo, documentos) | Todos bien (ver 3) |
| Interfaz por puesto | Director, comandante azul y observador en el navegador | Bien, con 3 detalles corregidos |

La clase simulada hizo todo lo que se hace en un aula: crear las cuentas (con cambio de la clave provisional),
pedir y aprobar una cuenta, crear el ejercicio desde el Tutorial, asignar alumnos, preparar (clima, eventos, PMO), el
trabajo de Estado Mayor (formas de acción, apreciación, decisión, documentos en Word), doctrina, transmisiones,
gráficos, pedidos de inteligencia, órdenes de tierra, mar y aire, misiones aéreas, ciberdefensa, pausar, adelantar
una hora, corte de luz, finalizar y bajar todos los informes (informe final, repetición, rúbrica, línea de tiempo,
diapositivas, legajo, OTA), duplicar y comparar, guardar como plantilla, archivar y salir.

## 2. Fallas encontradas y corregidas

1. **Con el aula llena el servidor se trababa.** Con 11 personas conectadas aparecían errores y el mapa tardaba hasta
   13 segundos en actualizarse: cada conexión en vivo se quedaba con un acceso a la base de datos. Ahora lo suelta
   después de cada uso. Además, cuando varios alumnos del mismo bando piden el mapa a la vez, se calcula una sola vez
   y se reparte. **Resultado: en la clase simulada el mapa pasó de 3,2 s a 0,08 s (promedio), y los picos de 13 s a 0,3 s.**
2. **"Duplicar ejercicio" no copiaba casi nada de la preparación.** La copia perdía la doctrina del bando (en el
   Tutorial, las armas antiaéreas "restringidas" pasaban a "libres" y la antiaérea azul **derribaba aviones
   comerciales** en los primeros minutos), el adversario automático, el tráfico civil (quedaba como unidades quietas),
   los eventos automáticos, la carga de la logística, los aviones estacionados en su base, las zonas y los campos
   minados. Ahora la copia sale igual al original, y las copias se numeran ("copia 2", "copia 3"…).
3. **Con PostgreSQL el motor se detenía al reabastecer en vuelo o en el mar** (un texto no cabía en su columna).
   Corregido, y se agregó un control a las pruebas para que esto no vuelva a pasar con ningún texto.
4. **El observador podía recibir datos que son solo del director** (sugerencias del asistente, comunicaciones
   simuladas) si el director se conectaba primero. Corregido.
5. **La ruta de una orden "Mover" mostraba "undefined° · undefined NM"**: dos funciones de la pantalla se llamaban
   igual y una tapaba a la otra. Corregido (se revisó todo el código y no hay otro caso).
6. **El primer alumno que abría el mapa esperaba unos 5 segundos** mientras el servidor leía 1.278 planos de
   aeródromos (y los leía dos veces). Ahora se leen una sola vez, al encender.
7. **La documentación técnica de la API se podía ver sin iniciar sesión** (el mapa de todas las rutas). Cerrada.
8. **Aprobar una cuenta pedida como "Instructor" era un solo clic.** Ahora pide confirmación, porque esa cuenta tiene
   control total.
9. La guía de primeros pasos decía "Enviar" y el botón se llama "Emitir orden". Corregido.
10. Una prueba de PostgreSQL fallaba solo al correr todas juntas (contaba escenarios de otras pruebas). Corregida.

## 3. Seguridad: lo que se comprobó

- El alumno solo ve los ejercicios que tiene asignados, y no ve las unidades enemigas que su bando no detectó (ni la
  fuerza ni la munición de las que sí ve).
- El alumno no puede ordenar unidades enemigas, editar o borrar unidades, exportar, duplicar, crear usuarios ni
  subirse a instructor; un puesto sin esa función no firma la decisión; el observador no da órdenes ni habla en el
  chat de un bando.
- El alumno no lee ni escribe el trabajo de Estado Mayor del otro bando.
- Los textos que escriben los alumnos no pueden "inyectar" código en los informes y documentos que se descargan.
- Contraseñas: la clave inicial obliga a cambiarla; tras varios intentos fallidos la cuenta se bloquea unos minutos
  (aun con la clave correcta); no se revela si un usuario existe.
- Conexión en vivo: se rechaza desde otra página web, sin sesión o a un ejercicio ajeno; al desactivar a un alumno
  se le corta en el acto.
- No se puede salir de la carpeta de la página ni descargar la base de datos.

## 4. Rendimiento medido

| Situación | Demora típica del mapa | Picos | Errores |
|---|---|---|---|
| Clase simulada (11 personas) | 0,08 s | 0,3 s | 0 |
| 10 alumnos, 6 horas simuladas | 0,12 s | 0,5 s | 0 |
| 30 alumnos a la vez (prueba de esfuerzo) | 0,34 s | 2,0 s | 0 |

El servidor tarda unos 10 segundos en encender. Usaba unos 850 MB de memoria (casi todo, el terreno); tras la
mejora 3, unos 220 MB en reposo y 256 MB con 30 alumnos. La memoria no crece con el uso.

## 5. Lo que conviene mejorar (no se cambió: necesita su decisión)

1. ~~**Aviones comerciales.**~~ **Hecho (29-11-2026).** El avión civil con transpondedor (o el buque con AIS) se
   reconoce como civil en cuanto un radar propio lo detecta, y la defensa con armas libres ya no le dispara. En el
   Tutorial con armas libres durante 2 horas: 0 disparos a 23 aviones comerciales (antes, 9 en 18 minutos). Para
   conservar la enseñanza de las reglas de enfrentamiento, el director puede apagar el transpondedor de un avión o el
   AIS de un buque civil (un vuelo ilícito, un pesquero que no quiere ser visto) desde su ficha: así vuelve a ser un
   contacto desconocido al que se le puede disparar por error.
2. ~~**Ejercicios de práctica (como el Tutorial).**~~ **Hecho (29-11-2026).** El reloj (poner en marcha, detener,
   velocidad y adelantar una hora) lo manejan el director y el Comandante o el JEM de cada bando; las demás
   reparticiones ya no ven esos controles ni pueden usarlos. Un alumno solo con cuenta de Comandante sigue
   practicando como antes.
3. ~~**Memoria (tablet).**~~ **Hecho (29-11-2026).** El mapa de clases de terreno y de carreteras se guarda en
   bloques: los que son todo mar o todo "sin carretera" ocupan un solo número y el resto va comprimido; solo se abren
   los que se consultan. El servidor en reposo pasó de 843 MB a 219 MB, y con 30 alumnos de 880 MB a 256 MB, con la
   misma velocidad. Se comprobó que cada celda vale exactamente lo mismo que antes y que las rutas calculadas no
   cambian.
4. **Ejercicios muy grandes.** **Hecho en parte (30-11-2026).**
   - El cálculo del reloj corre en un hilo aparte: mientras la IA piensa, el servidor sigue atendiendo. Las
     órdenes, el chat y los cambios esperan a que termine el paso en curso, así nunca se mezclan con un paso a medias.
     Esto además corrigió algunas acciones (ciberataque, archivar, duplicar…) que antes podían cruzarse con el reloj.
   - Después de una orden, el mapa se reenvía al instante solo al bando que la dio; al resto le llega con el reloj
     (menos de 2 s).
   - Las consultas del terreno para calcular rutas son más rápidas (sin cambiar ninguna ruta).
   - Medido con Ataque 3 de enero (54 unidades, IA en los dos bandos, 30 alumnos, 60×): las órdenes responden 3 a 4
     veces más rápido (0,6–0,9 s en lugar de 1,9–3,2 s; picos de 3–4 s en lugar de 12–15 s) y el reloj va igual.
   - **Límite que queda:** con 120 unidades (Guri 2026), IA en los dos bandos y 30 alumnos, el servidor usa todo un
     núcleo del procesador aun a 10×; el mapa en vivo se actualiza cada 4 a 8 s. Para ese tamaño conviene 10× y menos
     pantallas, o separar el cálculo en otro programa que use otro núcleo. Esto último es un cambio grande (el
     estado en memoria del motor tendría que pasar a la base de datos) y no se hizo.
5. ~~**Capas de mapa que no existen.**~~ **Hecho (30-11-2026).** El servidor dice qué capas tiene cada región
   (fronteras, ríos, carreteras, infraestructura…) y la pantalla pide solo esas; la repetición 3D pide solo las fotos
   satelitales que están dentro de la región. La consola del navegador quedó sin errores (antes, unos 70 avisos al
   abrir la repetición 3D).
6. ~~Cuentas de instructor pedidas desde la pantalla de acceso.~~ **Hecho (30-11-2026).** El formulario para pedir
   cuenta ofrece solo alumno azul, alumno rojo u observador, y el servidor rechaza un pedido de instructor. Las cuentas
   de instructor las crea el director desde su consola (y al aprobar una solicitud puede darle ese rol, con
   confirmación).

## 6. Revisión del código

- Se quitaron importaciones y variables sin uso en el servidor, las pruebas y las herramientas; el análisis de
  estilo queda limpio.
- Se agregaron 7 pruebas nuevas para todo lo corregido (archivo `backend/tests/test_aula_llena.py`) y una de pantalla.
- Las pruebas automáticas recorren el 91 % del código del servidor.
- Las pruebas dejaban conexiones a la base abiertas al terminar; corregido.
- Nueva migración `0068` (amplía la columna de la causa logística).

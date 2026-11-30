/* Temas de la ayuda del Cóndor (ayuda.js): cómo funciona el simulador, en lenguaje llano. Cada tema: id, sección,
 * título, palabras clave (lo que alguien escribiría al preguntar) y el texto (HTML propio, sin datos de usuarios).
 * "director: true" = solo lo ve el director del ejercicio. Al cambiar el simulador, actualizar el tema que corresponda. */
(function (raiz) {
  "use strict";

  const SECCIONES = [
    "Primeros pasos", "El reloj y las alertas", "Órdenes", "Aviación", "Defensa aérea y doctrina",
    "Inteligencia y contactos", "Logística, ingenieros y transporte", "Guerra electrónica", "El mapa",
    "Estado Mayor (TIEM)", "Informe y repetición", "Dirección del ejercicio", "Problemas frecuentes",
  ];

  const TEMAS = [
    // ------------------------------------------------------------------ primeros pasos
    {
      id: "que-es", seccion: "Primeros pasos", titulo: "Qué es el Cóndor",
      claves: "simulador tiempo real que es para que sirve bandos azul rojo director ejercicio juego de guerra",
      texto: `<p>El Cóndor es un simulador de entrenamiento táctico y estratégico <b>en tiempo real</b>: las unidades se mueven,
        detectan y combaten mientras corre el reloj, y las órdenes se cumplen en el acto (no hay que esperar al fin de un turno).</p>
        <p>Se enfrentan dos bandos (Azul y Rojo). Cada bando es un Estado Mayor: cada persona entra con la cuenta de su
        <b>repartición</b> (Comandante, JEM, A-1, A-2, A-3, A-3 D/A, A-4, C-E) y ordena solo las unidades que le corresponden.
        El <b>director del ejercicio</b> prepara el escenario, maneja el reloj y ve los dos bandos.</p>`,
    },
    {
      id: "entrar", seccion: "Primeros pasos", titulo: "Entrar y elegir el ejercicio",
      claves: "entrar iniciar sesion login usuario contraseña clave escenario elegir lista cambiar contraseña cerrar sesion salir cuenta",
      texto: `<ol><li>Abra en Chrome o Edge la dirección que le dio el director (termina en <b>:8001</b>).</li>
        <li>Escriba su usuario y contraseña tal como figuran en su tarjeta (respetando mayúsculas y guiones).</li>
        <li>Arriba, en la lista <b>Escenario</b>, elija el ejercicio (una cuenta puede tener más de uno).</li></ol>
        <p>Para cambiar la contraseña o salir: botón del usuario (arriba a la derecha) → <b>Cambiar contraseña</b> o
        <b>Cerrar sesión</b>. Use una cuenta por vez en cada navegador.</p>`,
    },
    {
      id: "pantalla", seccion: "Primeros pasos", titulo: "Las partes de la pantalla",
      claves: "pantalla zoom acercar alejar centrar mira paneles pestañas esconder ocultar plegar fuerzas situacion tiem consola mapa derecha izquierda estado del escenario objetivos capas comunicaciones alertas abajo reloj",
      texto: `<ul><li><b>Izquierda</b>, en pestañas: <b>FUERZAS</b> (orden de batalla, doctrina, aviación, misiones aéreas,
        nueva orden y cola de órdenes), <b>SITUACIÓN</b> (cuadro radar, personal, apresto, infraestructura…), <b>TIEM</b>
        (trabajo de Estado Mayor) y, para el director, <b>CONSOLA</b>.</li>
        <li><b>Centro</b>: el mapa con las unidades, rutas, zonas y contactos.</li>
        <li><b>Derecha</b>: estado del escenario (hora, clima, reloj), objetivos y puntaje, capas del mapa, comunicaciones y alertas.</li>
        <li><b>Abajo</b>: al elegir una unidad, sus datos (foto, misión, estado, capacidades y armamento); y el reloj del
        ejercicio y quién conduce cada bando.</li></ul>
        <p>Las pestañitas <b>◀</b> y <b>▶</b> en los bordes del mapa esconden el panel de la izquierda o las tarjetas de
        la derecha, para ver el mapa más grande; con un clic vuelven a aparecer.</p>
        <p>Junto al borde derecho del mapa están <b>+</b> y <b>−</b> para acercar y alejar, y el botón <b>Centrar</b> (la mira):
        lleva el mapa a la unidad seleccionada o, sin selección, encuadra todas las unidades de su bando. También se acerca
        con la rueda del ratón o las teclas + y −.</p>`,
    },
    {
      id: "atajos", seccion: "Primeros pasos", titulo: "Atajos de teclado y comodidades de la pantalla",
      claves: "atajos teclado tecla teclas rapido plegar tarjeta esconder capas grupos filtro alertas filtrar clic derecho menu",
      texto: `<p><b>Atajos</b> (no funcionan mientras escribe en un campo):</p>
        <table><tr><td><b>M</b> / <b>A</b> / <b>I</b> / <b>P</b></td><td>Orden Mover, Atacar, Interceptar o Patrullar (de la unidad elegida)</td></tr>
        <tr><td><b>C</b></td><td>Centrar el mapa</td></tr>
        <tr><td><b>Esc</b></td><td>Cancelar el dibujo, el menú o la ventana</td></tr>
        <tr><td><b>V</b> · <b>F1</b></td><td>Videowall · Ayuda</td></tr>
        <tr><td><b>+</b> / <b>−</b></td><td>Acercar o alejar</td></tr>
        <tr><td><b>Espacio</b> · <b>1</b> <b>2</b> <b>3</b></td><td>Director: poner en marcha o detener el reloj · velocidad 1×, 10×, 60×</td></tr></table>
        <p><b>Clic derecho</b> sobre el mapa o una unidad abre un menú con las órdenes más usadas.</p>
        <p>Las tarjetas del panel derecho se <b>pliegan</b> con un clic en su título, y las capas están agrupadas (Mapa,
        Unidades, Inteligencia, Planeamiento, Clima): la pantalla recuerda cómo las dejó. En <b>Alertas</b>, los botones
        filtran por tipo (ataques, contactos, mensajes del director); los mensajes del director se ven en amarillo.</p>`,
    },
    {
      id: "reparticiones", seccion: "Primeros pasos", titulo: "Qué ordena cada repartición",
      claves: "reparticion puesto comandante jem a1 a2 a3 a3da a4 ce personal inteligencia operaciones defensa aerea logistica comunicaciones electronica quien ordena permisos funciones corresponde",
      texto: `<table><tr><th>Repartición</th><th>Qué conduce</th></tr>
        <tr><td>Comandante y JEM</td><td>Todo: reúnen las funciones de todas las reparticiones y fijan la doctrina del bando.</td></tr>
        <tr><td>A-1 Personal</td><td>Sigue efectivos, bajas y moral. No ordena unidades.</td></tr>
        <tr><td>A-2 Inteligencia</td><td>Sigue al enemigo y conduce el reconocimiento (unidades y drones de reconocimiento).</td></tr>
        <tr><td>A-3 Operaciones</td><td>La maniobra: despegues, caza, ataque, helicópteros, drones armados, cisternas, fuerzas de superficie y lanzadores de misiles.</td></tr>
        <tr><td>A-3 D/A Defensa Aérea</td><td>Radares, antiaérea, alerta temprana y la caza de intercepción con sus despegues.</td></tr>
        <tr><td>A-4 Logística</td><td>Convoyes, depósitos e ingenieros (puentes y vados).</td></tr>
        <tr><td>C-E Comunicaciones y Electrónica</td><td>Guerra electrónica: escucha e interferencia desde tierra y aviones de guerra electrónica.</td></tr></table>
        <p>Si una orden «corresponde a otra repartición», pídasela a quien la conduce (o al Comandante o al JEM).</p>`,
    },
    {
      id: "catalogo", seccion: "Primeros pasos", titulo: "El catálogo: aeronaves, vehículos y buques",
      claves: "catalogo ficha modelo aeronave avion helicoptero dron tanque blindado artilleria buque fragata submarino portaaviones foto pais fabricante tucano entrenador sf-260 marchetti bombardero agregar unidad elegir buque elegir modelo",
      texto: `<p>Cada unidad puede ser un <b>modelo real</b> con su ficha: foto de referencia, fabricante, país, función,
        armamento, velocidad, alcance, detección y efectividad contra aire, tierra y mar. El catálogo trae más de 330 modelos
        de las fuerzas armadas del mundo: cazas (F-16, Su-30, Rafale, Gripen, Kfir, J-20, Su-30MKI…), ataque y entrenamiento
        (A-29 Super Tucano, AT-27 Tucano, K-8W, SF-260, Hawk, T-6, PC-7…), bombarderos, patrulla marítima, alerta temprana,
        cisternas, transporte, helicópteros, drones, misiles, tanques, artillería, defensa antiaérea, radares y buques.</p>
        <p>La ficha se ve al pasar el cursor sobre una unidad en el mapa y en <b>Unidad seleccionada</b>. Al despegar aeronaves o
        al agregar una unidad, el buscador encuentra el modelo por nombre, país o fabricante.</p>
        <p>En CONSOLA → <b>Agregar unidad</b>, después de elegir la clase, el botón <b>Elegir aeronave…</b>, <b>Elegir
        buque…</b> o <b>Elegir modelo…</b> abre el catálogo con fotos: cada tarjeta trae la ficha del modelo (velocidad,
        alcance de armas, detección, autonomía, efectividad, armamento con la foto de cada arma) y se puede filtrar por clase
        o buscar. Al elegir un modelo de otra clase, la unidad cambia a esa clase; <b>Sin modelo</b> vuelve a los valores de
        la clase. Las cifras son didácticas:
        sirven para comparar plataformas entre sí, no son datos oficiales.</p>`,
    },
    {
      id: "tutorial", seccion: "Primeros pasos", titulo: "Practicar solo: el Tutorial del Cóndor",
      claves: "tutorial practicar practica solo aprender empezar primera vez ejercicio de practica entrenamiento guia guiado paso a paso mensajes del director",
      texto: `<p>El ejercicio <b>«Tutorial del Cóndor»</b> enseña todo el simulador a una sola persona: usted conduce el
        <b>Azul</b> y la computadora el <b>Rojo</b>. El director lo crea desde <b>CONSOLA → Desde plantilla…</b>, le da acceso a
        su cuenta. Es un <b>ejercicio de práctica</b>: el reloj lo maneja usted si su cuenta es de Comandante o JEM (abajo, PONER EN
        MARCHA y la velocidad; deténgalo cuando necesite pensar). Si lo hace toda la clase, el reloj lo manejan el
        Comandante y el JEM de cada bando; las demás reparticiones no lo tocan.</p>
        <p>Los <b>mensajes automáticos del director</b> (en Comunicaciones y en Alertas) le dicen qué hacer en cada momento y
        lo felicitan al cumplir. Las prácticas, en orden:</p>
        <ol><li>Leer los mensajes y contestar.</li><li>Doctrina: «solo identificados» contra aeronaves (hay vuelos civiles).</li>
        <li>Mover la brigada de infantería al Cruce central.</li><li>Patrullar con los cazas el Área de patrulla Norte, con
        carga Aire-aire.</li><li>Interceptar el dron enemigo con los cazas de alerta.</li><li>Atacar a la brigada blindada
        roja y mirar el daño por sistemas.</li><li>Guerra antisubmarina: sonar del NH90 o sonoboyas del P-8A, y torpedo.</li>
        <li>Barrer el campo de minas de la entrada de Puerto Albán con el cazaminas.</li><li>Salva de misiles de la fragata
        contra la corbeta roja (defensa de punto).</li><li>Misil balístico: ver la defensa antimisil ante los balísticos rojos y lanzarle
        el propio al lanzador rojo.</li>
        <li>Mirar la zona de no vuelo y dibujar un área propia.</li><li>Ocupar el Cruce central y mirar la pestaña TIEM.</li>
        <li>Abrir el Informe y la repetición.</li></ol>
        <p>Antes de empezar, haga el <b>recorrido guiado</b> (Ayuda → Recorrido guiado paso a paso).</p>`,
    },
    // ------------------------------------------------------------------ reloj y alertas
    {
      id: "reloj", seccion: "El reloj y las alertas", titulo: "El reloj: tiempo real y velocidades",
      claves: "reloj tiempo real velocidad 1x 10x 60x poner en marcha detener pausa hora simulada hora del ejercicio adelantar +1 h acelerar",
      texto: `<p>El ejercicio corre en tiempo simulado. La velocidad puede ser <b>1×</b> (igual que la realidad), <b>10×</b> o
        <b>60×</b> (un minuto simulado por segundo). El reloj lo pone en marcha y lo detiene el director (en el ensayo de una
        forma de acción, el Comandante y el JEM); el botón <b>+1 h</b> adelanta una hora de golpe.</p>
        <p>Arriba se ve la <b>hora simulada</b> y la <b>hora del ejercicio</b> (la primera hora es la 1). Con el reloj detenido
        se pueden dar órdenes: se cumplen al ponerlo en marcha.</p>`,
    },
    {
      id: "pausa-auto", seccion: "El reloj y las alertas", titulo: "Pausa automática y alertas",
      claves: "pausa automatica alerta aviso se detuvo solo contacto nuevo ataque unidad perdida combustible critico mision terminada reanudar ver en el mapa banner",
      texto: `<p>Las <b>alertas</b> avisan al instante lo importante para su bando: contacto nuevo, ataque a una unidad propia,
        unidad perdida, combustible crítico, misión terminada, fase de una interceptación, intrusión en una zona y daño
        colateral. Aparecen como aviso sobre el mapa y quedan en el panel
        <b>Alertas</b> (derecha); con un clic en el lugar, el mapa va hasta allí.</p>
        <p>El director elige en CONSOLA → <b>Reloj y configuración</b> qué causas <b>detienen el reloj solas</b>. Cuando eso pasa,
        arriba aparece la franja roja <b>PAUSA AUTOMÁTICA</b> con el motivo, <b>Ver en el mapa</b> y (para el director)
        <b>Reanudar</b>.</p>`,
    },
    {
      id: "eventos-auto", seccion: "Dirección del ejercicio", titulo: "Eventos automáticos (disparadores y acciones)",
      claves: "eventos automaticos disparador disparadores accion acciones regla reglas cuando entonces guion inyeccion automatica aparecer refuerzos mensaje programado hora lanzar misiles ataque programado balistico retirar retirada terminar finalizar fin automatico",
      director: true,
      texto: `<p>En CONSOLA → <b>Eventos automáticos</b> el director arma reglas que el simulador cumple solo:</p>
        <ul><li><b>Cuando</b>: una unidad entra a un área (una zona dibujada en «Áreas y zonas»; de un bando o una unidad
        concreta), llega una hora del ejercicio, se destruye una unidad, o se cumple o falla un objetivo.</li>
        <li><b>Entonces</b> (una o varias): enviar un mensaje a un bando o a todos, hacer aparecer unidades (elija bando,
        clase, cantidad y el punto en el mapa), cambiar el clima, dar o quitar puntos, pausar el reloj, o <b>lanzar
        misiles</b>: un lanzador (batería, buque o lanzador balístico) tira una salva contra la unidad elegida, aunque su
        bando no la vea (un ataque programado; debe tenerla a su alcance). También <b>retirar un bando</b> (deja de atacar,
        se apaga su piloto automático, sus aeronaves vuelven a la base más cercana y sus objetivos pendientes se cierran: los
        de proteger se cumplen si la unidad sigue viva, los demás fallan) y <b>terminar el ejercicio</b> (el reloj se detiene
        y los alumnos ven el informe, como con «Finalizar»).</li></ul>
        <p>Cada regla se dispara una vez, salvo que marque <b>Repetir</b>. En la lista se activan, se desactivan y se borran, y
        se ve cuántas veces se dispararon. Se guardan con el escenario y con las plantillas (las unidades y los objetivos se
        nombran por su nombre).</p>`,
    },
    {
      id: "trafico", seccion: "Dirección del ejercicio", titulo: "Tráfico civil, neutrales y daño colateral",
      claves: "trafico civil neutral neutrales avion comercial aerolinea aerovia mercante buque pesquero colateral daño colateral penalizacion pais ajeno",
      texto: `<p>El director genera tráfico civil en CONSOLA → <b>Tráfico civil y neutral</b>: cuántos aviones comerciales,
        buques mercantes y pesqueros, en la zona que se ve en el mapa. Los aviones vuelan por <b>aerovías</b> (líneas verdes
        punteadas), los mercantes cruzan por el mar y los pesqueros van de un caladero a otro. El que sale de la zona se
        retira y entra otro.</p>
        <p>Para cada bando son <b>contactos desconocidos</b> hasta que los clasifica (o los identifica a la vista). Con las
        armas <i>libres</i> se les puede tirar por error mientras sean desconocidos; con las armas <i>restringidas</i>, nunca.
        Tirarle a una unidad neutral es <b>daño colateral</b>: alerta al bando, penaliza su puntaje (10 puntos por unidad y uno
        más cada 5 de fuerza) y figura en el informe.</p>
        <p>Para las fuerzas de un país que no participa, el director agrega unidades con el bando <b>Neutral</b>.</p>`,
    },
    // ------------------------------------------------------------------ órdenes
    {
      id: "dar-orden", seccion: "Órdenes", titulo: "Cómo dar una orden",
      claves: "dar orden ordenar seleccionar unidad nueva orden enviar waypoints puntos clic mapa cola detener cancelar reemplazar varias unidades ctrl formacion",
      texto: `<ol><li>Elija la unidad en el <b>orden de batalla</b> (izquierda) o con un clic en el mapa.</li>
        <li>En <b>Nueva orden</b>, elija el tipo (Mover, Atacar, Apoyar…). Solo aparecen los que esa unidad puede cumplir.</li>
        <li>Complete lo que pide: puntos de la ruta (clic en el mapa), el blanco o el lugar.</li>
        <li>Envíela. La unidad empieza en el acto.</li></ol>
        <p>Una orden nueva <b>reemplaza</b> a la que estaba cumpliendo (una aeronave en vuelo se desvía al momento). En la
        <b>Cola de órdenes</b>, el botón ■ detiene una orden. Con <b>Ctrl+clic</b> se suman varias unidades propias: la orden va a
        todas y, con formación, cada una conserva su lugar.</p>`,
    },
    {
      id: "tipos-orden", seccion: "Órdenes", titulo: "Los tipos de orden",
      claves: "tipos de orden mover atacar apoyar construir patrullar aterrizar rumbo interceptar interferir lanzar misiles embarcar desembarcar que hace cada orden",
      texto: `<table><tr><th>Orden</th><th>Qué hace</th></tr>
        <tr><td>Mover</td><td>Va por los puntos marcados (por carretera cuando conviene).</td></tr>
        <tr><td>Atacar</td><td>Ataca a un enemigo detectado; si hace falta, se acerca hasta tenerlo a su alcance.</td></tr>
        <tr><td>Apoyar</td><td>Acompaña y apoya con fuego a otra unidad propia.</td></tr>
        <tr><td>Construir</td><td>Ingenieros: puente o vado sobre un río.</td></tr>
        <tr><td>Patrullar</td><td>Aeronaves: orbitan sobre una zona e interceptan lo que entre.</td></tr>
        <tr><td>Aterrizar</td><td>Aeronaves en vuelo: vuelven a una base.</td></tr>
        <tr><td>Rumbo</td><td>Aeronaves en vuelo: viran unos grados a un lado o toman un rumbo y lo mantienen.</td></tr>
        <tr><td>Torpedo, Sonoboyas, Sonar de inmersión</td><td>Guerra antisubmarina (ver «Guerra antisubmarina»).</td></tr>
        <tr><td>Minar, Barrer minas</td><td>Minas navales (ver «Minas navales»).</td></tr>
        <tr><td>Interceptar</td><td>Aeronaves (también en tierra, en alerta) y buques: salen al encuentro de una aeronave o un buque enemigo para seguirlo o neutralizarlo.</td></tr>
        <tr><td>Interferir</td><td>Guerra electrónica: degrada al enemigo en una zona.</td></tr>
        <tr><td>Lanzar misiles</td><td>Buques y baterías con misiles de crucero.</td></tr>
        <tr><td>Embarcar / Desembarcar</td><td>Tropas a bordo de un buque de desembarco o un helicóptero de transporte.</td></tr></table>`,
    },
    {
      id: "grupos", seccion: "Órdenes", titulo: "Grupos de tarea",
      claves: "grupo grupos de tarea agrupar formacion fuerza de tarea grupo naval escuadrilla varias unidades juntas lote",
      texto: `<p>Elija varias unidades propias con <b>Ctrl+clic</b> (en el orden de batalla o en el mapa) y, en la Nueva orden,
        pulse <b>Guardar como grupo de tarea…</b> y escriba un nombre (por ejemplo «Grupo Naval 1»).</p>
        <p>El grupo aparece arriba en el <b>orden de batalla</b>, en «Grupos de tarea». Con un clic en su nombre quedan elegidas
        todas sus unidades: la orden que dé (Mover, Patrullar, Atacar…) se emite a todas y, con «Mantener la formación»,
        cada una conserva su lugar. <b>Disolver</b> borra el grupo sin tocar las unidades. Las unidades perdidas salen solas
        del grupo.</p>`,
    },
    {
      id: "mover", seccion: "Órdenes", titulo: "Mover: terreno, ríos y combustible",
      claves: "mover marcha desplazar ruta camino carretera terreno rio cruzar puente velocidad lento no avanza varada combustible se detuvo llegar",
      texto: `<p>La velocidad depende del tipo de unidad, del <b>terreno</b> y del <b>clima</b>. Las unidades de tierra aprovechan las
        carreteras. Los <b>vehículos pesados solo cruzan los ríos por un puente o un vado</b> (obra de ingenieros); si no hay paso,
        la unidad busca otro camino y, si no lo encuentra, se detiene y avisa.</p>
        <p>Moverse gasta combustible: sin combustible la unidad no avanza hasta que la reabastezcan (ver «Logística»).</p>`,
    },
    {
      id: "atacar", seccion: "Órdenes", titulo: "Atacar y el combate",
      claves: "atacar ataque combate disparar fuego blanco objetivo enemigo daño fuerza municion alcance no aparece el blanco fuego continuo bajas",
      texto: `<p>Solo se puede atacar a un enemigo <b>detectado</b> por su bando. La unidad se acerca hasta tenerlo a su alcance y
        combate mientras dure la orden: el daño se reparte poco a poco y depende de las armas, la defensa, el terreno, el clima
        y el azar. Cada ataque gasta munición; una unidad con poca fuerza queda casi sin capacidad de combate.</p>
        <p>Entre unidades de tierra el desgaste es el de la experiencia real: a fuerzas parejas, cada una pierde cerca de
        4,5 % por hora de combate continuo (un día entero, cerca de un tercio). Con superioridad clara el defensor pierde
        mucho más rápido. La aviación, los buques y los misiles contra la tierra pegan más fuerte.</p>
        <p>Además, según la <b>doctrina</b>, las unidades pueden tirar solas contra lo que tengan a su alcance (ver «Doctrina y
        reglas de enfrentamiento»).</p>`,
    },
    // ------------------------------------------------------------------ aviación
    {
      id: "despegar", seccion: "Aviación", titulo: "Despegar aviones y drones",
      claves: "despegar despegue avion aeronave caza dron drones enviar aeronaves base aerea tope cuantos aviones grupo",
      texto: `<p>En la pestaña FUERZAS, panel <b>Aviación</b> → <b>Enviar aeronaves o drones…</b>: elija el tipo (caza, ataque,
        dron, avión de guerra electrónica…), cuántas y la base de la que despegan. Los despegues los ordenan A-3 y A-3 D/A
        (y el Comandante o el JEM).</p>
        <p>Cada bando tiene un <b>tope</b> de aeronaves y de drones (lo muestra el panel). Una aeronave en tierra que acaba de
        aterrizar necesita tiempo para reabastecer y rearmar antes de volver a salir.</p>`,
    },
    {
      id: "velocidad", seccion: "Aviación", titulo: "Velocidad y altura de cada tramo",
      claves: "velocidad economica crucero maxima postcombustion acelerador rapido lento consumo combustible altura perfil alto medio rasante tramo waypoint ruta por tramo buque maquina",
      texto: `<p>Las aeronaves y los buques eligen su <b>velocidad</b> en el panel de abajo (rige de inmediato):</p>
        <ul><li><b>Económica</b>: 75 % de la velocidad; rinde más kilómetros y dura más en el aire o en el mar.</li>
        <li><b>Crucero</b>: la normal.</li>
        <li><b>Máxima</b> (postcombustión en los aviones): 30 % más rápido, pero gasta más del doble de combustible por
        kilómetro. Úsela para llegar a tiempo a una interceptación, no para todo el vuelo.</li></ul>
        <p>La <b>altura</b> (perfil alto, medio o rasante) también se elige abajo: rasante se esconde del radar detrás del
        relieve pero gasta más y queda expuesto a la antiaérea portátil.</p>
        <p><b>Por tramo</b>: en la orden <b>Mover</b> de una aeronave o un buque, elija «Velocidad del tramo» y «Altura del
        tramo» <b>antes</b> de marcar cada punto en el mapa. Al pasar cada punto, la unidad toma la velocidad y la altura
        del tramo siguiente (por ejemplo: crucero y alto hasta la costa, máxima y rasante hasta el blanco).</p>`,
    },
    {
      id: "apresto", seccion: "Aviación", titulo: "Apresto: alerta en tierra y rearme",
      claves: "apresto alerta en tierra alerta 5 15 30 60 minutos mantenimiento cuanto tarda en despegar carreteo rearme rearmar reabastecer tiempo en tierra disponibilidad",
      texto: `<p>Cada aeronave tiene su <b>apresto</b>: cuánto tarda en despegar desde que recibe una orden de vuelo estando en
        tierra. Selecciónela y elija abajo, en el panel de la unidad: <b>Alerta 5</b>, <b>15</b>, <b>30</b> o <b>60</b>
        minutos, o <b>Mantenimiento</b> (no despega). Si no se cambia, es alerta 5. Mientras carretea, el panel dice en
        cuánto despega; si detiene la orden, se queda en tierra.</p>
        <p>Después de aterrizar, el <b>reabastecimiento y rearme</b> depende de la carga: aire-aire 45 min, reconocimiento
        30 min, antibuque, SEAD o antisubmarina 1 h 30 y ataque (bombas) 2 h. En un punto de recobre (PRO), la mitad.</p>
        <p>Consejo: deje en alerta 5 solo los cazas de defensa aérea que deben salir ya; el resto, en alerta 15 o 30.</p>`,
    },
    {
      id: "mantenimiento", seccion: "Aviación", titulo: "Mantenimiento y disponibilidad de las aeronaves",
      claves: "mantenimiento taller disponibilidad fallas inspeccion horas de vuelo equipos tecnicos averia reparacion a-4 logistica",
      texto: `<p>Con <b>Disponibilidad, fallas y mantenimiento</b> encendida (CONSOLA → Dirección):</p>
        <ul><li>Cada grupo suma <b>horas de vuelo</b>. Al cumplir las de su tipo (cazas 15 h, ataque 20 h, helicópteros 10 h,
        drones 25 h), la próxima vez que aterriza entra a <b>inspección programada</b>.</li>
        <li>En vuelo una aeronave puede tener una <b>falla técnica</b>: deja su grupo y va al taller de la base más cercana.
        Si fallan todas, el grupo regresa solo.</li>
        <li>Al despegar desde una base, las que <b>no están listas</b> quedan en el taller en lugar de salir.</li>
        <li>Cada base tiene <b>4 equipos de mantenimiento</b> (un portaaviones, 2; una base muy dañada, la mitad): si hay
        más aeronaves que equipos, esperan en cola. Al terminar vuelven a estar listas en la base.</li>
        <li>Las del taller cuentan para el tope de aeronaves del bando y ocupan plazas de la base.</li></ul>
        <p>La ficha de cada grupo muestra sus horas y, si está en el taller, cuándo queda disponible; la ficha de la base
        muestra su taller y la cola. La A-4 planifica las salidas con las aeronaves que realmente están listas.</p>`,
    },
    {
      id: "rescate", seccion: "Aviación", titulo: "Búsqueda y rescate en combate (CSAR)",
      claves: "rescate csar sar eyeccion eyectado piloto derribado tripulacion aislada capturado helicoptero paracaidas",
      texto: `<p>Cuando un grupo en vuelo pierde aeronaves, sus tripulantes se eyectan y quedan <b>aislados</b> en el lugar
        del derribo: el mapa los marca con <b>⛑</b> y la pestaña SITUACIÓN los lista.</p>
        <ul><li>Un <b>helicóptero propio</b> en vuelo a 5 km o menos los rescata (hasta su capacidad). Lleve al helicóptero
        con una orden de mover o patrullar sobre el lugar, mejor con cazas que cubran la zona.</li>
        <li>Si hay tropas enemigas a 10 km o menos pueden <b>capturarlos</b> (menos probable con cazas propios cerca).</li>
        <li>Pasado su tiempo de supervivencia (en el agua, mucho menor) se dan por perdidos.</li></ul>`,
    },
    {
      id: "cargas", seccion: "Aviación", titulo: "Cargas de armamento y existencias de armas",
      claves: "carga cargas armamento misiles bombas aire-aire ataque antibuque sead reconocimiento existencias pañol rearmar municion armas pk probabilidad alcance arma",
      texto: `<p>Al despegar se elige la <b>carga de armamento</b> según el modelo: <i>aire-aire</i>, <i>ataque</i>,
        <i>antibuque</i>, <i>SEAD</i> (misiles antirradiación) o <i>reconocimiento</i>. Cada carga lleva una cantidad real de
        misiles y bombas por aeronave. También se elige en el planificador de misiones y, para una aeronave en tierra, en la
        Nueva orden («Carga de armamento al despegar»).</p>
        <ul><li>Cada pasada gasta armas reales: un misil por aeronave, o la mitad de las bombas o los cohetes. La munición en %
        se calcula con lo que queda.</li>
        <li>Se tira con el arma que sirve contra ese blanco y desde su alcance: los misiles aire-aire contra aviones, los
        antibuque contra buques, los antirradiación contra radares que emiten. Las bombas se sueltan casi encima del blanco.</li>
        <li>Contra una <b>unidad de tierra</b>, arma por arma: cada bomba, misil o cohete tiene su probabilidad de impacto
        (en combate, la mitad de la de polígono), que baja con la cobertura del terreno (bosque, ciudad, montaña) y, para
        las armas no guiadas, con el mal tiempo. Cada impacto destruye más o menos un elemento de la unidad (un batallón
        tiene unos 40; una compañía, 12; una batería, sus vehículos). La aeronave no pierde fuerza por atacar: lo que la
        amenaza es la antiaérea. Contra bases e instalaciones sigue la tabla de combate.</li>
        <li><b>Aire-aire</b>, misil por misil: tiran las aeronaves que le quedan al grupo, a lo sumo dos misiles por cada
        aeronave enemiga. Cada misil tiene su probabilidad de impacto, que baja en combate real (la mitad de la de polígono),
        lejos del tiro seguro (más allá de la mitad del alcance el blanco puede escapar), con la maniobra evasiva, las
        bengalas y el chaff, la firma radar reducida y contra un blanco a muy baja altura. Cada aeronave derribada resta su
        parte de la fuerza del grupo; quien tira no pierde fuerza por tirar.</li>
        <li>Un grupo aéreo que en combate queda con la mitad de sus aeronaves o menos (una pareja que pierde una) se
        <b>retira</b> a su base.</li>
        <li>Los <b>misiles antirradiación</b> van al radar que emite: cada uno que pega le hace 80 % de daño a los sensores.
        Con el radar fuera de servicio (75 % o más) la batería ya no guía misiles por radar (le quedan los cañones y los
        infrarrojos) hasta que lo reparen; dañado, alcanza menos.</li></ul>
        <p>En el panel de abajo se ven la carga (con alcance y probabilidad de impacto de cada arma) y, en las bases y los
        portaaviones, las <b>existencias de armas</b>: despegar y rearmar las toma de ahí. Son abundantes; el director las
        puede cambiar y guardar.</p>`,
    },
    {
      id: "fichas-armas", seccion: "Aviación", titulo: "Fotos y fichas de las armas",
      claves: "foto fotos ficha fichas arma armas misil misiles bomba bombas cohetes cañon cañones torpedo tanque artilleria obus ametralladora hellfire amraam sidewinder igla stinger caracteristicas datos alcance peso ojiva guia fabricante pais wikimedia",
      texto: `<p>En el panel de abajo, en <b>«Armamento y notas»</b>, cada equipo muestra la <b>foto chica de sus armas</b>:
        <ul><li>una aeronave, las de su <b>carga</b> (o, si no tiene carga, las que puede llevar su modelo);</li>
        <li>una batería antiaérea, los misiles y cañones de su sistema;</li>
        <li>un buque, un submarino o una batería costera, el misil que lanza, sus cañones, sus misiles antiaéreos y su torpedo;</li>
        <li>un tanque, un vehículo o una pieza de artillería, su cañón, sus misiles, sus ametralladoras o sus cohetes;</li>
        <li>un torpedo o un misil balístico en vuelo, el suyo.</li></ul>
        <p>Haga <b>clic en una foto</b> para abrir la <b>ficha</b> del arma: foto grande, tipo, país y fabricante, guía,
        alcance, velocidad, ojiva o calibre, peso y una descripción breve. Al despegar un grupo (y en la Nueva orden de una
        aeronave en tierra), debajo de la carga elegida aparecen también las fotos de sus armas.</p>
        <p>Las fotos son reales, de Wikimedia Commons con licencia libre (el autor figura al pie). Los datos son públicos y de
        referencia: en el juego valen el alcance y la probabilidad de impacto de la tabla del panel. Las armas que se repiten
        (por ejemplo el AIM-120 de un caza y el del NASAMS) tienen la misma ficha.</p>`,
    },
    {
      id: "patrulla", seccion: "Aviación", titulo: "Patrullar, aterrizar y el combustible",
      claves: "patrulla permanente relevo relevar patrulla patrullar cap orbitar interceptar aterrizar regreso base combustible bingo winchester reabastecer rearmar 2 horas plazas",
      texto: `<p><b>Patrullar</b>: la aeronave vuela a la zona, orbita (gasta cerca de 8 % de combustible por hora) e intercepta a
        los aviones enemigos que detecte a su alcance.</p>
        <p><b>Aterrizar</b>: vuelve a la base elegida. En tierra tarda unas <b>2 horas</b> en reabastecer y rearmar; después,
        cualquier orden de vuelo es el despegue. Cada base tiene un número de plazas.</p>
        <p>Con poco combustible (por defecto 25 %) o sin armamento, la aeronave <b>regresa sola</b> a la base más cercana; esos
        valores se cambian en la doctrina.</p>
        <p><b>Patrulla permanente</b>: marque «Patrulla permanente» al dar la orden Patrullar. Cuando a la aeronave le quede
        poco combustible (20 puntos antes del de regreso), sale de una base propia otra aeronave de la misma clase, lista y
        sin orden, con la misma patrulla; y así sucesivamente, mientras haya aeronaves. Si no hay ninguna lista, avisa.
        Tenga aeronaves en alerta y descansadas para sostenerla.</p>`,
    },
    {
      id: "desviar", seccion: "Aviación", titulo: "Desviar una aeronave: waypoints o rumbo",
      claves: "desviar desvio redirigir cambiar rumbo virar viraje derecha izquierda grados rumbo control de transito aereo vectorear vector",
      texto: `<p>Una orden nueva reemplaza en el acto a la que cumplía la aeronave, así que hay dos formas de desviarla:</p>
        <ul><li><b>Mover</b> con waypoints: clic en el mapa en cada punto de la nueva ruta; la aeronave gira enseguida hacia el primero.</li>
        <li><b>Rumbo</b>, como el control de tránsito aéreo: <i>Virar … grados</i> a la derecha o a la izquierda («vire a la
        derecha 25 grados»), o <i>Tomar el rumbo …</i> (de 0 a 360) por el lado que diga o por el más corto («tome rumbo 270»).
        El mapa muestra en amarillo la recta que seguirá. La aeronave vira 3° por segundo y mantiene el rumbo hasta otra
        orden; con combustible crítico regresa sola.</li></ul>`,
    },
    {
      id: "interceptar", seccion: "Aviación", titulo: "Interceptar una aeronave o un buque",
      claves: "interceptar interceptacion interceptor alerta en tierra scramble punteria adelantada punto de encuentro identificar seguir neutralizar sombra vectoreo contacto identificacion seguimiento estima busqueda buque",
      texto: `<p>Elija la aeronave (en vuelo o lista en tierra) o el buque, pulse <b>Interceptar</b>, elija el <b>blanco</b> (una
        aeronave en vuelo o un buque enemigo detectado; también con un clic en el mapa) y <b>qué hacer</b>:</p>
        <ul><li><b>Identificar y seguir</b>: lo identifica a la vista y lo sigue a unos kilómetros, sin tirar; el bando lo ve mientras tanto.</li>
        <li><b>Identificar y neutralizar</b>: lo identifica y lo ataca.</li>
        <li><b>Neutralizar sin esperar la identificación</b>: lo ataca apenas lo tiene a su alcance. Si la doctrina tiene las armas
        <i>restringidas</i>, igual lo identifica antes de tirar.</li></ul>
        <p>Antes de emitir, el panel dice si lo alcanza, en cuánto tiempo y a qué hora, con cuánto combustible llega y cuánto le
        quedaría para volver a la base; el mapa dibuja en amarillo el curso al <b>punto de encuentro</b>: el interceptor no va
        hacia donde está el blanco sino hacia donde estará (puntería adelantada).</p>
        <p>Cada fase llega como alerta: vectoreo, contacto (sus sensores lo detectan), identificación, seguimiento o ataque. Si
        se pierde el contacto, sigue la estima del rumbo y la velocidad del blanco, después busca sobre el último punto y, si no
        lo encuentra, aborta. Una aeronave en tierra <b>despega en 5 minutos</b> (alerta en tierra). Un buque solo intercepta
        buques. En el planificador de misiones está también el rol <b>Interceptación</b>.</p>`,
    },
    {
      id: "misiones", seccion: "Aviación", titulo: "Misiones aéreas planificadas",
      claves: "mision misiones aereas planificar paquete ota cronograma flow sheet escolta ataque hora sobre el blanco tot",
      texto: `<p>El panel <b>Misiones aéreas</b> arma misiones completas: qué aeronaves, la ruta, el blanco, la escolta y la hora.
        Al llegar la hora, las aeronaves despegan y cumplen la misión solas; al terminar llega la alerta «misión terminada».
        El <b>cronograma</b> (flow sheet) muestra todas las misiones en el tiempo.</p>`,
    },
    // ------------------------------------------------------------------ defensa aérea y doctrina
    {
      id: "doctrina", seccion: "Defensa aérea y doctrina", titulo: "Doctrina y reglas de enfrentamiento",
      claves: "doctrina reglas de enfrentamiento roe libre restringido retenido solo identificados solo con orden misiles por blanco distancia abre fuego disparar solas combustible de regreso sin armamento",
      texto: `<p>En FUERZAS → <b>Doctrina y reglas de enfrentamiento</b> se decide cómo actúan las unidades por su cuenta:</p>
        <ul><li><b>Contra aeronaves</b> y <b>contra superficie</b>: <i>Libre</i> (tiran contra cualquier enemigo detectado),
        <i>Solo identificados</i> o <i>Solo con orden</i>.</li>
        <li><b>Misiles por blanco</b> de la defensa aérea y <b>a qué distancia abren fuego</b> (100, 75 o 50 % del alcance:
        más cerca, más probable el impacto).</li>
        <li>Aeronaves: con qué <b>combustible regresan</b> y si vuelven al quedarse <b>sin armamento</b>.</li></ul>
        <p>La del bando la fijan el Comandante y el JEM (y el director). Cada unidad puede tener la suya: lo que deje en «Del
        bando» lo toma de la doctrina del bando. Por defecto: contra aeronaves libre, contra superficie solo con orden.</p>`,
    },
    {
      id: "emcon", seccion: "Defensa aérea y doctrina", titulo: "Control de emisiones de los radares (EMCON)",
      claves: "emcon control de emisiones silencio radar radares apagados limitado pasivo activo escucha antirradiacion sead supresion alerta temprana",
      texto: `<p>En la doctrina, <b>Radares (control de emisiones)</b> decide cuándo emiten los radares del bando o de una unidad:</p>
        <ul><li><b>Activos</b>: emiten siempre (lo de siempre).</li>
        <li><b>Limitados</b>: quedan en silencio hasta que el bando ve una aeronave enemiga (o una desconocida) cerca de su
        alcance; entonces se encienden y siguen emitiendo 5 minutos después de la última alerta.</li>
        <li><b>En silencio</b>: apagados.</li></ul>
        <p>Un radar en silencio <b>no lo encuentra la escucha enemiga ni lo puede buscar un misil antirradiación</b>, pero él
        mismo solo ve a ojo. Es la decisión de la defensa aérea frente a la supresión de defensas: esconder las baterías y
        encenderlas cuando la alerta temprana avisa. Con «Limitados», deje al menos un radar de alerta temprana o un avión
        AEW <b>activo</b>: si todos callan, nadie da la alerta. La ficha de la unidad muestra «Radar en silencio (EMCON)».</p>`,
    },
    {
      id: "enlace-dron", seccion: "Aviación", titulo: "Enlace de datos de los drones",
      claves: "dron drones enlace datos perdida de enlace lost link alcance estacion de control satelital radio interferencia regresar espera continuar",
      texto: `<p>Un dron en vuelo recibe órdenes por su <b>enlace de datos</b>. La ficha muestra cuál tiene:</p>
        <ul><li><b>Satelital</b> (MQ-9, Heron, Akıncı, Wing Loong II…): sin límite de alcance.</li>
        <li><b>Por radio</b> (TB2, Hermes 450, ScanEagle, Orlan-10…): llega hasta su alcance nominal y, además, hasta el
        horizonte de radio a su altura: alto llega lejos; <b>a ras del suelo se pierde a pocas decenas de km</b>. Se mide a
        la estación de control propia más cercana (su base, otra base o un buque).</li>
        <li>Los de un solo uso con ruta programada (Shahed-136) no usan enlace.</li></ul>
        <p>Lo pierde por <b>interferencia enemiga</b>, por quedar <b>fuera de alcance</b> o si cae su estación. Entonces hace lo
        que dice la doctrina, <b>Drones sin enlace</b>: <i>vuelven a su base</i> por su cuenta (lo habitual), <i>quedan en
        espera</i> donde están o <i>siguen por su cuenta</i> con su tarea. Mientras no lo recupere no recibe órdenes; al
        volver bien adentro del alcance lo recupera y llega el aviso.</p>`,
    },
    {
      id: "gps", seccion: "Defensa aérea y doctrina", titulo: "Interferencia de GPS",
      claves: "gps interferencia inhibidor jamming jdam jsow storm shadow scalp jassm kh-101 cj-20 precision bombas guiadas guerra electronica zona",
      texto: `<p>En la tarjeta <b>Áreas y zonas</b>, el tipo <b>Interferencia de GPS</b>: dentro de la zona, las armas guiadas
        por GPS <b>del enemigo</b> pierden precisión.</p>
        <ul><li><b>Solo GPS</b> (bombas JDAM y JSOW): quedan al 30 % de su probabilidad de impacto.</li>
        <li><b>GPS con buscador final</b> (Storm Shadow/SCALP, JASSM, Kh-101, CJ-20): al 70 %; el buscador corrige al final.</li>
        <li>Las guiadas por láser, TV o radar y los antirradiación no se afectan.</li></ul>
        <p>Un bando la emite con una <b>unidad propia de guerra electrónica</b> (terrestre o avión): selecciónela y use
        «Círculo alrededor de la unidad» (hasta 150 km). La zona acompaña a esa unidad y se apaga si la unidad cae. El
        director la dibuja donde quiera. El bando atacado no ve la zona: lo nota en el registro del ataque («GPS
        interferido»).</p>`,
    },
    {
      id: "wra", seccion: "Defensa aérea y doctrina", titulo: "Autorización de armas por tipo de blanco",
      claves: "autorizacion de armas tipo de blanco wra misiles por salva drones helicopteros misiles de crucero apoyo no tirar distancia abre fuego",
      texto: `<p>En la doctrina, <b>Autorización por tipo de blanco aéreo</b> fija, para cada tipo (cazas y ataque, helicópteros,
        drones, misiles de crucero y aviones de apoyo), <b>cuántos misiles por salva</b> tira la defensa aérea y <b>a qué
        distancia abre fuego</b>.</p>
        <p>«<b>No tirar</b>» deja ese tipo solo para las órdenes de ataque: por ejemplo, no gastar misiles caros en drones
        baratos y guardarlos para los cazas. «<b>Lo general</b>» usa los misiles por blanco y la distancia de la doctrina.</p>`,
    },
    {
      id: "balisticos", seccion: "Defensa aérea y doctrina", titulo: "Misiles balísticos y defensa antimisil",
      claves: "balistico balisticos iskander misil balistico antimisil defensa antimisil interceptor s-300 s-400 patriot hq-9 sm-3 alerta temprana trayectoria apogeo",
      texto: `<p>El <b>lanzador de misiles balísticos</b> (tipo Iskander) usa la orden <b>Lanzar misiles</b> contra un blanco de
        superficie detectado a 500 km o menos. Cada misil vuela por separado con trayectoria alta (unos 6 minutos) y cae
        <b>donde estaba el blanco al lanzar</b>: si el blanco se movió, no le pega. El mapa muestra en naranja la trayectoria
        y el punto de impacto de los propios; el bando del blanco recibe la <b>alerta temprana</b> con la hora del impacto.</p>
        <p>La antiaérea común, las patrullas y la defensa de punto no pueden con ellos. Solo los <b>sistemas antimisil</b>
        (S-300VM, S-400, Patriot, HQ-9 y los destructores Arleigh Burke y Ticonderoga) los derriban en su <b>fase final</b>,
        con el radar encendido y a su alcance; cada interceptor gasta un misil de la batería.</p>
        <p>El <b>adversario automático</b> también los usa: su lanzador tira solo contra lo que su bando ve a su alcance,
        primero las instalaciones fijas (bases, depósitos), y vuelve a tirar cuando termina de recargar (30 minutos).
        Busque el lanzador y destrúyalo pronto.</p>`,
    },
    {
      id: "iff", seccion: "Defensa aérea y doctrina", titulo: "Fuego amigo e IFF",
      claves: "fuego amigo fratricidio iff identificacion amigo enemigo transpondedor apagar iff propia derribada por la propia",
      texto: `<p>Si el director enciende <b>Fuego amigo e IFF</b> (CONSOLA → Dirección del ejercicio), cada aeronave tiene su
        <b>IFF</b> (identificación amigo-enemigo), que se enciende o apaga abajo, en el panel de la unidad:</p>
        <ul><li><b>Encendido</b>: la escucha electrónica enemiga la oye de lejos.</li>
        <li><b>Apagado</b>: el enemigo no la oye, pero la antiaérea y las patrullas propias con las armas aire
        <b>libres</b> no la distinguen de un enemigo y le tiran (<b>fuego amigo</b>). Con las armas restringidas (solo
        identificados) no le tiran.</li></ul>
        <p>Si apaga el IFF de una misión, avise a su defensa aérea y restrinja sus armas mientras esa aeronave pase. El
        fuego amigo queda en las alertas y en el informe.</p>`,
    },
    {
      id: "contramedidas", seccion: "Defensa aérea y doctrina", titulo: "Contramedidas: bengalas, chaff y señuelos",
      claves: "contramedidas bengalas chaff señuelos senuelos evadir misil engañar misil maniobra evasiva antirradiacion apagar radar sead",
      texto: `<p>Las aeronaves tripuladas llevan <b>bengalas y chaff</b> (4 por avión del grupo) y los buques <b>señuelos</b>
        (fragata 8, destructor y portaaviones 12, patrullero 4…). Cuando a la aeronave le tiran un misil antiaéreo o
        aire-aire, o al buque le llega un misil, suelta una sola: ese misil tiene 30 % menos de probabilidad de pegar.
        Se gastan; las aeronaves las reponen al rearmar en tierra y los buques al reabastecerse (de un buque logístico o
        en puerto). Cuántas le quedan se ve abajo, en el panel de la unidad, y lo gastado figura en el informe.</p>
        <p>Los <b>misiles antirradiación</b> (carga SEAD) solo sirven contra radares encendidos: un radar que se apaga a
        tiempo (botón <b>Emisión</b> del panel de abajo) no puede ser atacado con ellos, pero mientras está apagado tampoco
        ve.</p>`,
    },
    {
      id: "minas", seccion: "Defensa aérea y doctrina", titulo: "Minas navales: sembrar, cruzar y barrer",
      claves: "minas mina minar sembrar campo de minas barrer barrido cazaminas minador minado",
      texto: `<ul><li><b>Minar</b>: patrulleros, fragatas, submarinos, buques de desembarco y aviones de ataque van al punto y
        siembran un campo de 20 minas en 3 km (el buque tarda media hora; el avión, una pasada). Gasta 25 % de munición.</li>
        <li>Todo buque que navega dentro de un campo (también los propios: las minas no distinguen bandos) puede
        <b>chocar una mina</b>: el riesgo crece con lo que navega adentro y las minas que quedan.</li>
        <li>Quien sembró el campo lo ve en el mapa (círculo rojo punteado); el otro bando, recién cuando choca una mina o un
        <b>cazaminas</b> lo detecta a 5 km.</li>
        <li><b>Barrer minas</b>: el cazaminas va al campo y lo limpia (unas 5 minas por hora), con poco riesgo.</li></ul>`,
    },
    {
      id: "salvas", seccion: "Defensa aérea y doctrina", titulo: "Salvas de misiles y defensa de punto de los buques",
      claves: "salva salvas misil misiles crucero antibuque harpoon exocet kalibr defensa de punto ciws saturacion saturar impacto probabilidad",
      texto: `<p>Cada misil de una salva (de crucero, antibuque o los antibuque que tiran los aviones con la carga
        «antibuque») <b>vuela por separado</b> y se ve en el mapa. Al llegar impacta con su probabilidad (Harpoon, Exocet y
        Kh-35 0,8; Tomahawk, Kalibr y NSM 0,85) y hace su parte del daño de la salva completa.</p>
        <p>Los buques tienen <b>defensa de punto</b> (cañones y misiles de corto alcance) que tira sola contra los misiles
        enemigos a su alcance: destructores 4 canales a 12 km, fragatas 2 a 8 km, portaaviones 2 a 6 km, patrulleros y
        buques de desembarco 1 a 4 km (se ve en el panel de abajo del buque). Cada canal tira una vez cada 10 segundos:
        una <b>salva grande satura</b> los canales y pasan más misiles. La antiaérea y las patrullas también los derriban.</p>`,
    },
    {
      id: "asw", seccion: "Defensa aérea y doctrina", titulo: "Guerra antisubmarina: sonar, sonoboyas y torpedos",
      claves: "antisubmarina submarino sonar sonoboya sonoboyas torpedo profundidad periscopica periscopio inmersion helicoptero p-3 p-8 orion poseidon nh90",
      texto: `<p>Un submarino sumergido no se ve con radar ni a ojo: se lo detecta con <b>sonar</b>.</p>
        <ul><li><b>Profundidad</b> (panel de abajo del submarino): a <i>cota periscópica</i> un radar o un vigía lo ven a menos
        de 8 km y puede lanzar misiles; a <i>profundidad</i> solo lo oye el sonar, al 60 % de su alcance.</li>
        <li><b>Sonar de casco</b>: fragatas (25 km), destructores (30 km) y submarinos (35 km).</li>
        <li><b>Sonoboyas</b>: un P-3 o P-8 con la orden <b>Sonoboyas</b> vuela al punto y deja 4 boyas que escuchan a 10 km
        durante 4 horas (se ven en el mapa en celeste).</li>
        <li><b>Sonar de inmersión</b>: un helicóptero antisubmarino (NH90) con la orden <b>Sonar de inmersión</b> va al punto,
        queda en vuelo estacionario y escucha a 12 km mientras mantenga la orden.</li>
        <li><b>Torpedos</b>: orden <b>Torpedo</b> de submarinos (30 km), fragatas y destructores (10 km) y aeronaves
        antisubmarinas (8 km; carga «antisubmarina») contra un buque o submarino detectado. El torpedo navega a unos 40 nudos
        y golpea al llegar.</li></ul>
        <p>Al atacar (fuego, misiles o torpedos) el submarino se <b>delata</b> unos 10 minutos: se lo ve como a un buque.</p>`,
    },
    {
      id: "sistemas", seccion: "Defensa aérea y doctrina", titulo: "Daño por sistemas y control de averías",
      claves: "sistemas daño averia averias control de averias sensores radar sonar armas propulsion movilidad comunicaciones fuera de servicio reparar puerto",
      texto: `<p>Los buques y las unidades de tierra tienen cuatro sistemas que se dañan por separado; se ven en el panel de
        abajo, en <b>Sistemas</b>:</p>
        <ul><li><b>Sensores</b> (radar y sonar): con daño detecta menos; sin ellos, solo a ojo.</li>
        <li><b>Armas</b>: su fuego (y la defensa aérea) pierde efecto en proporción.</li>
        <li><b>Propulsión</b> (o movilidad): va más lento; fuera de servicio, queda inmóvil.</li>
        <li><b>Comunicaciones</b>: sus órdenes tardan más en llegar.</li></ul>
        <p>Cada punto de fuerza que pierde puede causar un impacto crítico en un sistema (perder unos 25 puntos daña uno en
        promedio). Un sistema al 75 % de daño queda <b>fuera de servicio</b> y llega una alerta. El <b>control de averías</b>
        repara unos 10 puntos por hora; las averías graves (más del 40 %) solo se terminan de reparar junto a un puerto,
        depósito o base propia.</p>`,
    },
    {
      id: "zonas", seccion: "Defensa aérea y doctrina", titulo: "Áreas de patrulla y zonas de exclusión o de no vuelo",
      claves: "kml google earth importar zona zonas area areas de patrulla exclusion no vuelo poligono dibujar intrusion intruso armas libres sector referencia acompañe acompaña unidad circulo radio alrededor burbuja se mueve con la unidad",
      texto: `<p>En la tarjeta <b>Áreas y zonas</b> (panel derecho) elija el tipo, escriba un nombre y pulse <b>Dibujar en el
        mapa</b>: clic en cada vértice y, para terminar, clic en el primero. El director las dibuja para todos o para un
        bando; cada bando, las suyas (el otro bando no las ve).</p>
        <ul><li><b>Área de patrulla</b>: elija una unidad (aeronave, buque o tropa), orden <b>Patrullar</b> y, en «Dónde», el
        área. La unidad la recorre de vértice en vértice y ataca a los enemigos que entran en ella si su doctrina lo permite.</li>
        <li><b>Zona de exclusión</b>: nadie ajeno debe entrar (aeronaves, buques ni tropas). <b>Zona de no vuelo</b>: ninguna
        aeronave ajena debe volar sobre ella.</li></ul>
        <p>Quien cruza una zona de exclusión o de no vuelo dispara una alerta (al dueño de la zona si lo ve; en las de la
        dirección, al bando del intruso), y la pausa automática si el director la eligió. Con <b>«Las armas propias tiran
        contra quien entre»</b>, la antiaérea, las patrullas y las unidades al alcance le tiran aunque la doctrina tenga las
        armas restringidas o retenidas (también a los vuelos civiles que la crucen: úselo con cuidado).</p>
        <p><b>Zonas que acompañan a una unidad</b>: seleccione una unidad propia y marque <b>Que acompañe a la unidad
        seleccionada</b> antes de dibujar, o escriba un <b>Radio</b> y pulse <b>Círculo alrededor de la unidad</b> (por
        ejemplo, una zona de exclusión de 20 km alrededor de una fragata o un área de patrulla sobre un grupo naval). La zona
        se mueve con la unidad; si la unidad se pierde, queda donde estaba.</p>
        <p><b>Importar de Google Earth (KML)…</b> trae lo ya dibujado en Google Earth: los polígonos quedan como zonas del
        tipo elegido, las líneas como líneas de fase y los puntos como puntos de control, con su nombre. En Google Earth:
        clic derecho sobre el lugar o la carpeta → «Guardar lugar como…» → tipo KML.</p>`,
    },
    {
      id: "defensa-aerea", seccion: "Defensa aérea y doctrina", titulo: "Radares y defensa antiaérea",
      claves: "defensa aerea antiaerea misiles radar alerta temprana derribar interceptar salva alcance techo relieve fuego libre sistema",
      texto: `<p>Los <b>radares</b> y la antiaérea guiada detectan aeronaves según su alcance, el relieve (las montañas tapan) y la
        altura a la que vuelan. La antiaérea dispara sola contra las aeronaves enemigas que tenga a su alcance, según la doctrina
        (misiles por salva y distancia de apertura de fuego). Los conduce A-3 D/A.</p>
        <p>En SITUACIÓN → <b>Cuadro radar</b> se ve qué detecta ahora cada sensor del bando.</p>`,
    },
    // ------------------------------------------------------------------ inteligencia
    {
      id: "contactos", seccion: "Inteligencia y contactos", titulo: "Contactos: desconocido, clasificado e identificado",
      claves: "contacto contactos enemigo desconocido clasificado identificado circulo amarillo incertidumbre posicion dudosa donde esta niebla de guerra",
      texto: `<p>Un enemigo recién detectado aparece como <b>desconocido</b> (solo se sabe si está en el aire o en superficie). Mientras
        se lo sigue, pasa a <b>clasificado</b> (se sabe qué clase de unidad es) y luego a <b>identificado</b> (se sabe cuál es). Es
        más rápido de cerca y con radar; solo por escucha electrónica es lento y no pasa de clasificado. A menos de 8 km se
        identifica a ojo; las bases se conocen de antemano.</p>
        <p>El <b>círculo amarillo</b> muestra dónde puede estar en realidad. Si se pierde el contacto, queda su último lugar
        conocido y el círculo crece con lo que pudo moverse. Las armas en <i>Solo identificados</i> no tiran contra desconocidos.</p>`,
    },
    {
      id: "enlace", seccion: "Inteligencia y contactos", titulo: "Imagen común por enlace de datos",
      claves: "enlace de datos link 16 imagen comun red datalink sin enlace no comparte contacto aislada interferida comunicaciones",
      texto: `<p>Si el director enciende <b>Imagen común por enlace de datos</b> (CONSOLA → Dirección del ejercicio), lo que
        detecta una unidad solo aparece en la pantalla de su bando si está <b>en la red</b>. La red nace en las bases, puertos,
        depósitos, centros de comunicaciones, radares, aviones de alerta temprana, portaaviones y destructores, y se extiende
        de unidad en unidad: un avión enlaza hasta 350 km, un buque 250 km, una base 150 km y una tropa 60 km.</p>
        <p>Queda <b>sin enlace</b> la unidad lejos de la red, dentro de una interferencia enemiga o con las comunicaciones
        destruidas. Se sigue defendiendo con sus sensores, pero su bando no ve lo que ella detecta y no puede tirarle a eso
        desde otra unidad. En el panel de abajo de cada unidad propia dice si está en la red. Use aviones o buques como
        <b>repetidores</b> para llevar la red lejos, y proteja los centros de comunicaciones.</p>`,
    },
    {
      id: "pmi", seccion: "Inteligencia y contactos", titulo: "Puntos medios de impacto (PMI) sobre las pistas",
      claves: "pmi punto medio de impacto dmpi pdi pista atacar base aerea inteligencia operaciones a2 a3 cortes pedir entregar blanco",
      texto: `<p>Para dejar fuera de servicio una pista hay que cortarla en tramos más cortos de lo que necesita un caza para
        despegar. Esos cortes son los <b>puntos medios de impacto (PMI)</b>, y los prepara Inteligencia.</p>
        <ol><li><b>A-3</b> (o el Comandante o el JEM), en FUERZAS → <b>Puntos medios de impacto</b>: elige la base aérea enemiga
        y pulsa <b>Pedir a Inteligencia</b>.</li>
        <li><b>A-2</b> ve el pedido y pulsa <b>Preparar los PMI…</b>: el sistema propone los cortes sobre el eje de la pista real
        (con sus coordenadas). Puede arrastrar cada punto en el mapa para correrlo.</li>
        <li><b>Entregar a Operaciones</b>: desde ese momento el ataque a la pista de esa base hace <b>todo su daño</b>.</li></ol>
        <p>Sin los PMI, las bombas caen dispersas y el ataque a la pista hace <b>la mitad</b> del daño. La orden Atacar avisa si
        los tiene o no. Los PMI entregados se ven en el mapa al acercarse a la base.</p>`,
    },
    {
      id: "no-veo", seccion: "Inteligencia y contactos", titulo: "Por qué no veo al enemigo",
      claves: "no veo enemigo no aparece invisible deteccion detectar reconocimiento niebla de guerra radar alcance ocultamiento clima noche",
      texto: `<p>Cada bando ve solo lo que detectan sus unidades (<b>niebla de guerra</b>). La detección depende del alcance de cada
        sensor, del terreno (bosques y ciudades ocultan), del relieve, del clima y de la noche. Para ver más: acerque unidades de
        reconocimiento o drones (A-2), use radares y patrullas, o la escucha electrónica (C-E).</p>`,
    },
    // ------------------------------------------------------------------ logística
    {
      id: "logistica", seccion: "Logística, ingenieros y transporte", titulo: "Combustible, munición y abastecimiento",
      claves: "logistica combustible municion abastecer reabastecer deposito convoy cisterna base sin combustible stock suministro reabastecimiento en el mar buque logistico petrolero puerto",
      texto: `<p>Las unidades gastan combustible al moverse y munición al combatir. Se reabastecen solas, poco a poco, cerca de
        las <b>bases</b>, los <b>depósitos</b> y los <b>convoyes</b> propios (que llevan su carga a donde se los mande). Las
        aeronaves pueden reabastecer en vuelo junto a un <b>avión cisterna</b>. Conduce A-4.</p>
        <p><b>Reabastecimiento en el mar</b>: el <b>buque logístico</b> (petrolero de flota) es el convoy de la flota. Llévelo
        con la orden Mover a 5 km o menos de los buques que necesitan combustible o munición: les da +40 % por hora y les
        repone los señuelos. Se recarga junto a un <b>puerto</b> propio. Tiene armas débiles: escóltelo.</p>`,
    },
    {
      id: "ingenieros", seccion: "Logística, ingenieros y transporte", titulo: "Ingenieros: puentes y vados",
      claves: "ingenieros construir puente vado obra rio cruzar",
      texto: `<p>Elija la unidad de ingenieros → orden <b>Construir</b> → clic sobre un río a menos de 5 km. La obra tarda un
        tiempo; cuando está lista, los vehículos pesados pueden cruzar por allí.</p>`,
    },
    {
      id: "embarcar", seccion: "Logística, ingenieros y transporte", titulo: "Embarcar y desembarcar tropas",
      claves: "embarcar desembarcar transporte buque helicoptero tropas asalto aereo anfibio a bordo",
      texto: `<p><b>Embarcar</b>: la unidad sube a un buque de desembarco o a un helicóptero de transporte propio que esté a menos
        de 3 km. A bordo viaja con el transporte, no se la ve ni ataca por separado y sufre la mitad del daño que reciba el
        transporte (se pierde si lo hunden o derriban).</p>
        <p><b>Desembarcar</b>: elija el transporte y marque la ruta; el último punto es el lugar de desembarco, en tierra firme.</p>`,
    },
    {
      id: "operaciones-historicas", seccion: "Dirección del ejercicio", titulo: "Operaciones históricas (reproducción)",
      claves: "operaciones historicas reproduccion reconstruccion malvinas sheffield opera osirak el dorado canyon libia tormenta del desierto irak 1982 1981 1986 1991 historia",
      texto: `<p>En <b>Desde plantilla…</b>, al final, el grupo <b>Operaciones históricas</b>: el ataque al HMS Sheffield
        (Malvinas, 1982), la Operación Ópera contra el reactor de Osirak (1981), El Dorado Canyon contra Libia (1986) y la
        primera noche de Tormenta del Desierto (1991). Cada una trae las unidades que se usaron, sus posiciones y sus blancos,
        sacados de fuentes abiertas.</p>
        <p>Es una <b>reproducción</b>: nadie da órdenes. Las unidades siguen solas la cronología real, hora por hora, y los
        mensajes del director explican cada fase; las defensas reaccionan solas. El director pone en marcha el reloj y elige
        la velocidad. A la hora en que terminó la operación real, el ejercicio termina solo.</p>
        <p>El <b>Informe</b> muestra «Lo que pasó en la realidad»: el resultado y las pérdidas reales junto a lo que resultó en
        el simulador, los datos aproximados o discutidos y las fuentes. El simulador calcula cada ataque y cada defensa: las
        diferencias con lo real son material de análisis.</p>`,
    },
    {
      id: "paracaidistas", seccion: "Logística, ingenieros y transporte", titulo: "Paracaidistas (tropas aerotransportadas)",
      claves: "paracaidistas paracaidas aerotransportadas avion transporte c-130 hercules salto lanzamiento zona aerotransportado",
      texto: `<p><b>1. Embarcar</b>: el avión de transporte (C-130, Y-8…) debe estar <b>en tierra</b>, en una base. Elija la
        unidad de paracaidistas, a menos de 3 km del avión → orden <b>Embarcar</b>. Cada avión lleva 2 unidades (C-130, Y-8,
        C-390); los medianos y chicos (C-295, CN-235, C-27J, An-26, An-32, C-212, BT-67, Twin Otter, Caravan, Bandeirante),
        1; el Il-76 y el A400M, 3. También puede llevar otras tropas ligeras, pero esas no saltan: bajan al aterrizar.</p>
        <p><b>2. Lanzar</b>: elija el avión → <b>Lanzar paracaidistas</b> → clic en la zona de lanzamiento, en tierra firme (o
        clic derecho en el mapa → «Lanzar paracaidistas aquí»). El avión despega, vuela hasta allí y saltan a menos de 2 km.</p>
        <p><b>3. En tierra</b>: caen dispersos (hasta 1,5 km del punto), pierden un poco de fuerza en el salto y tardan
        <b>20 minutos</b> en reagruparse antes de poder disparar. El avión vuelve solo a la base más cercana.</p>
        <p><b>Cuidado</b>: el avión es grande, lento y sin armas. Si lo derriban, las tropas a bordo se pierden: escóltelo con
        cazas y evite la antiaérea enemiga. Con <b>tormenta</b> sobre la zona no se salta. El enemigo que vea el avión recibe
        la alerta del salto.</p>`,
    },
    {
      id: "misiles-crucero", seccion: "Logística, ingenieros y transporte", titulo: "Misiles de crucero",
      claves: "misil misiles crucero antibuque lanzar salva lanzador bateria buque corbeta otomat moskit kalibr exocet yj-18 tomahawk",
      texto: `<p>Buques y baterías con misiles de crucero: orden <b>Lanzar misiles</b> sobre un blanco. La salva vuela sola
        hacia donde estaba el blanco; la antiaérea y las patrullas enemigas pueden derribarla antes. Cada misil
        gasta el 25 % de la munición del lanzador.</p>
        <p>Cada buque lanza <b>su misil real</b>, con su alcance y su velocidad: la fragata Lupo (Mariscal Sucre) el Otomat,
        las Grigorovich y las Buyan-M el Kalibr, el Sovremenny y la corbeta Tarantul el Moskit, el Tipo 052D el YJ-18, la
        Tipo 054A el YJ-83, las FREMM, Tamandaré y Scorpène el Exocet, el Kuznetsov el Granit y los buques de Estados Unidos
        el Tomahawk. Los que en la realidad no tienen misiles antibuque (Type 42, Rothesay, submarinos Tipo 209 y 212A) no
        pueden lanzar: usan sus cañones o sus torpedos. El misil de cada uno se ve en «Armamento y notas».</p>`,
    },
    {
      id: "tablet", seccion: "Primeros pasos", titulo: "Cóndor en una tablet Android",
      claves: "tablet android instalar celular movil termux sin pc sin internet app pantalla de inicio tactil",
      texto: `<p>El Cóndor completo (servidor, mapas, satélite y base de datos) puede funcionar dentro de una
        <b>tablet Android</b>, sin la PC y sin internet. En la PC se arma el paquete con
        <code>tools\empaquetar_android.py</code> (lleva una copia de la base: los mismos ejercicios y cuentas) y en la
        tablet se instala una vez con la aplicación gratuita <b>Termux</b>; los pasos están en
        <code>android/LEEME_ANDROID.md</code>.</p>
        <p>Después, el widget <b>Condor</b> de la pantalla de inicio arranca el simulador y lo abre en el navegador; con
        «Agregar a la pantalla de inicio» queda como una aplicación a pantalla completa. La pantalla se adapta al tacto:
        botones más grandes, más mapa y el panel de abajo completo. La tablet también puede ser el servidor del aula por
        wifi (<code>CONDOR_RED=1 condor</code>).</p>`,
    },
    // ------------------------------------------------------------------ guerra electrónica
    {
      id: "ge", seccion: "Guerra electrónica", titulo: "Interferencia y escucha",
      claves: "guerra electronica interferir interferencia escucha esm jammer radar apagado enlace drones emisor localizado",
      texto: `<p><b>Interferir</b>: con la unidad o el avión de guerra electrónica, clic en el centro de la zona (dentro de su
        alcance). Mientras dure la orden, allí el enemigo detecta mucho menos, su antiaérea guiada por radar pierde efecto y sus
        drones pierden el enlace. Pero al emitir, <b>el enemigo localiza al interferidor</b>.</p>
        <p>La <b>escucha</b> electrónica localiza de lejos a los radares enemigos encendidos. Un radar apagado no se oye, pero
        tampoco ve. Conduce C-E.</p>`,
    },
    // ------------------------------------------------------------------ mapa
    {
      id: "capas", seccion: "El mapa", titulo: "Capas, estelas y símbolos",
      claves: "capas mapa estela estelas rastro donde estuvo simbolos app-6 miniaturas cobertura niebla alcances relieve satelite zoom informes rombos amarillos inteligencia",
      texto: `<p>En la tarjeta <b>Capas</b> (derecha) se enciende o apaga lo que muestra el mapa: terreno, cobertura de detección,
        niebla de guerra, unidades, alcances (al acercarse), últimos contactos, gráficos tácticos, objetivos, infraestructura,
        guerra electrónica, meteorología y misiones.</p>
        <ul><li><b>Estelas de movimiento</b>: la línea por donde pasó cada unidad, más tenue cuanto más vieja. Puede elegir su
        largo (de 10 minutos a 3 horas simuladas).</li>
        <li><b>Símbolos militares (APP-6)</b> en lugar de las miniaturas.</li>
        <li><b>Informes de inteligencia</b>: los rombos amarillos. Los que quedan muy juntos se muestran como uno solo
        («5 informes»); pase el cursor para leerlos todos, o acerque el mapa para separarlos.</li></ul>`,
    },
    {
      id: "clima", seccion: "El mapa", titulo: "Clima, lluvia, tormentas y noche",
      claves: "clima meteorologia lluvia tormenta nublado zona deriva se mueve satelite meteorologico radio noche dia crepusculo visibilidad estado del mar mar gruesa oleaje olas",
      texto: `<p>Además del clima general, el director puede poner <b>zonas</b> de nubosidad, lluvia o tormenta, que se desplazan
        de forma continua. Dentro de ellas se detecta menos, se avanza más lento y el ataque aéreo pierde efecto. De noche
        también se detecta menos.</p>
        <p>En Capas → <b>Vista del clima</b>: <i>Solo el radio</i> (el círculo con su rótulo y la flecha de hacia dónde va) o
        <i>Satélite meteorológico</i> (las nubes como en una imagen de satélite).</p>
        <p><b>Estado del mar</b> (lo fija el director; se ve en «Estado del escenario»): con mar <b>grueso</b> o <b>muy
        grueso</b> los helicópteros no calan el sonar, las sonoboyas oyen menos (las que se siembran desde entonces), los
        sonares de los buques oyen menos, los buques chicos (patrulleros, cazaminas, pesqueros) van más lentos y se
        suspende el reabastecimiento en el mar. Con muy grueso, también los buques grandes van algo más lentos.</p>`,
    },
    {
      id: "graficos", seccion: "El mapa", titulo: "Gráficos tácticos y herramientas",
      claves: "graficos tacticos linea de fase eje de avance zona de reunion punto de control dibujar regla medir distancia convertir coordenadas que se ve desde aqui visibilidad linea de vista sombra relieve donde poner radar",
      texto: `<p>En el panel <b>Gráficos tácticos</b> (sobre el mapa) se dibujan líneas de fase, ejes de avance, zonas de reunión y
        puntos de control, visibles para todos o solo para su bando. Con <b>▲ Esconder</b> el cuadro queda reducido a su
        título (<b>▼ Mostrar</b> lo vuelve a abrir). La <b>Regla</b> mide distancias y <b>Convertir</b> pasa
        coordenadas de un formato a otro.</p>
        <p><b>¿Qué se ve?</b>: elija la altura del observador (tropa, radar o torre) y hasta dónde mirar, y haga clic en el
        mapa. Se pinta hasta dónde vería desde ese punto según el relieve y la curvatura de la tierra: en verde un avión a
        cota media, en naranja uno rasante y en rojo lo que está en tierra. Fuera del color, no se ve. Sirve para elegir
        dónde poner un radar o por dónde entrar sin ser visto. <b>Quitar</b> lo borra.</p>`,
    },
    {
      id: "videowall", seccion: "El mapa", titulo: "Videowall (pantalla completa)",
      claves: "videowall pantalla completa proyector centro de operaciones tecla v",
      texto: `<p>El botón <b>Videowall</b> (o la tecla <b>V</b>) muestra el mapa a pantalla completa, sin paneles, para un proyector o
        un centro de operaciones. Con <b>Esc</b> se vuelve.</p>`,
    },
    {
      id: "pantallas", seccion: "El mapa", titulo: "Pantallas por repartición (PC del director)",
      claves: "pantallas ventana nueva reparticion comandante jem a1 a2 a3 a4 ce solo lectura director varias pantallas",
      texto: `<p>El botón <b>Pantallas…</b> de la cabecera (solo el director) abre en una <b>ventana nueva</b> la pantalla de una
        repartición de Azul o Rojo, o la vista completa. Cada ventana muestra lo que ve esa repartición, con la niebla de
        guerra de su bando; se pueden tener varias abiertas a la vez.</p>
        <p>En <b>solo lectura</b> la ventana no cambia nada del ejercicio: no da órdenes, no maneja el reloj ni envía
        mensajes. Si marca que <b>puede emitir órdenes</b>, la ventana ordena como esa repartición; para eso el bando debe
        estar a cargo del instructor en <b>CONSOLA → Dirección</b>.</p>`,
    },
    // ------------------------------------------------------------------ TIEM
    {
      id: "tiem", seccion: "Estado Mayor (TIEM)", titulo: "Trabajo de Estado Mayor (pestaña TIEM)",
      claves: "tiem estado mayor problema militar operativo pmo apreciacion orden de operaciones supervision evaluacion legajo forma de accion ensayo juego de guerra calendario fases",
      texto: `<p>La pestaña <b>TIEM</b> guía el trabajo del Estado Mayor: el <b>Problema Militar Operativo</b> de su bando, las
        apreciaciones de cada repartición, las formas de acción y su <b>ensayo</b> (juego de guerra), la <b>Orden de
        Operaciones</b>, la <b>supervisión</b> de la ejecución y la <b>evaluación</b>. El calendario muestra el día D, la hora H
        y las fases de la operación.</p>`,
    },
    {
      id: "planificacion", seccion: "Estado Mayor (TIEM)", titulo: "Planificación: probar los planes",
      claves: "planificacion planes probar plan operacion real recomendacion recomendaciones forma de accion ensayo simulaciones probabilidad exito amenaza comparar",
      texto: `<p>Sirve para probar un plan antes de ejecutarlo. Cada plan es el ejercicio tal como está o un <b>ensayo de
        F/A</b> (pestaña TIEM, «Juego de guerra»).</p>
        <ul><li>Abra el ensayo y, con el reloj detenido, dé las órdenes y programe las misiones de su bando.</li>
        <li>Pulse <b>Probar los planes…</b> (en la pestaña TIEM o, el director, en la barra superior). Elija hasta 3 planes,
        el tiempo a simular, cuántas simulaciones y la conducta del enemigo (prudente, normal, agresiva o variada).</li>
        <li>Cóndor corre cada plan muchas veces, aparte (no toca el ejercicio), con la IA conduciendo al enemigo y otra
        suerte en cada corrida. Su bando solo cumple las órdenes que ya tiene.</li></ul>
        <p>El resultado muestra el <b>plan recomendado</b>, la probabilidad de lograr cada objetivo, qué unidad enemiga causó
        las pérdidas propias, cómo terminó cada misión aérea y las <b>recomendaciones</b> (suprimir una antiaérea, agregar
        escolta o reabastecimiento, proteger una unidad muy expuesta…). Se puede imprimir.</p>
        <p>Son estimaciones: valen lo que valen los datos cargados. Corra al menos 5 simulaciones por plan (mejor 10).</p>`,
    },
    {
      id: "comunicaciones", seccion: "Estado Mayor (TIEM)", titulo: "Comunicaciones del bando",
      claves: "comunicaciones chat mensajes hablar escribir bando compañeros",
      texto: `<p>En la tarjeta <b>Comunicaciones</b> (derecha) se escriben mensajes al resto del bando. Las comunicaciones pueden
        tener demoras o pérdidas si el director las simula.</p>`,
    },
    {
      id: "voz", seccion: "Estado Mayor (TIEM)", titulo: "Avisos por voz",
      claves: "voz avisos hablar radio audio sonido parlante leer alertas en voz alta helena locutor",
      texto: `<p>En el menú de su usuario (arriba a la derecha) → <b>Avisos por voz…</b> puede hacer que las alertas de su
        bando se lean en voz alta, como por radio, con un tono antes de cada aviso. Elija si quiere oír <b>solo las
        críticas</b> (pérdidas, ataques, intrusiones) o <b>todas</b>, la voz y la velocidad, y pruébelo con
        <b>Probar</b>.</p>
        <p>Usa las voces en español que trae el equipo, así que funciona sin internet; cada puesto elige lo suyo y oye solo
        lo de su bando. Si el equipo no tiene voces en español, se pueden agregar en Windows: Configuración → Hora e
        idioma → Voz.</p>`,
    },
    {
      id: "ciber", seccion: "Estado Mayor (TIEM)", titulo: "Ciberdefensa (C-E)",
      claves: "ciber ciberdefensa ciberataque hackeo red radares comunicaciones c-e celula postura reforzada restaurar",
      texto: `<p>En la pestaña <b>SITUACIÓN → Ciberdefensa</b>, la C-E (y el Comandante y el JEM) conduce la guerra en el
        ciberespacio. Hace falta una <b>célula ciber</b>: una unidad de guerra electrónica o un centro de comunicaciones
        activo.</p>
        <ul><li><b>Atacar su red de radares</b>: los radares y la antiaérea enemigos detectan al 40 % durante 45 min.</li>
        <li><b>Atacar sus comunicaciones</b>: sus unidades quedan 30 min sin comunicaciones (salen del enlace de datos y
        sus órdenes se demoran).</li>
        <li>Cada ataque puede fallar (60 % de éxito) y después hay que esperar 30 min para el siguiente.</li>
        <li><b>Reforzar la ciberdefensa</b>: los ataques enemigos tienen la mitad de éxito y se sabe cuándo se rechazó uno,
        pero la célula, ocupada en defender, no puede atacar.</li>
        <li><b>Restaurar</b> un sistema afectado acorta a la mitad lo que le queda (una vez cada 30 min).</li></ul>`,
    },
    {
      id: "asistente", seccion: "Estado Mayor (TIEM)", titulo: "Asistente del director",
      claves: "asistente director sugerencias consejos ejercicio frio desequilibrio sin ordenes rescate final",
      texto: `<p>En CONSOLA, la tarjeta <b>Asistente del director</b> sugiere qué mirar según cómo va el ejercicio: un bando
        de alumnos que lleva un rato sin dar órdenes, un largo tiempo sin combates, un desequilibrio grande de pérdidas,
        muchas unidades con combustible o munición crítica, muchas aeronaves en el taller, tripulaciones esperando
        rescate o el final planificado cerca.</p>
        <p>No decide nada. Cada sugerencia puede llevar a la herramienta que corresponde (eventos automáticos, detener el
        reloj, finalizar) y se puede <b>descartar</b>.</p>`,
    },
    // ------------------------------------------------------------------ informe
    {
      id: "informe", seccion: "Informe y repetición", titulo: "Informe, repetición y rúbrica",
      claves: "informe resumen aar repeticion replay linea de tiempo rubrica evaluacion comparar ejercicios resultado final perdidas gastos armas gastadas misiles disparados combustible consumido bajas",
      texto: `<p>El botón <b>Informe</b> abre el resumen del ejercicio de cada bando, la <b>línea de tiempo</b> (logística y
        combates), la <b>repetición</b> del ejercicio sobre el mapa, la <b>rúbrica</b> de evaluación por repartición y la
        comparación entre ejercicios. <b>Informe DIDA (Word)</b> baja el informe con el formato institucional de la DIDA (membrete, «FORMA DIDA» y firmas), listo para el legajo: Word lo guarda como PDF. <b>Replay 3D</b> abre el ejercicio sobre el relieve en 3D (exagerado ×3) con la foto satelital: se gira arrastrando, se acerca con la rueda y se reproduce con sus combates y novedades. Cada unidad tiene su modelo 3D; los disparos se ven volar (misiles, obuses en arco y trazadoras) y terminan en una explosión. <b>Alcances</b> muestra las cúpulas de las defensas antiaéreas (alcance de sus armas) y de los radares (alcance de detección, con su barrido). <b>Rutas</b> dibuja las rutas planificadas de las misiones (punteadas) y lo que voló cada aeronave. Un clic en una unidad la sigue con la cámara y abre su ficha (fuerza, estado, alcances y misión) con su ruta. La luz cambia con la hora del ejercicio (noche, amanecer, día) y con el clima (nubes, lluvia, tormenta). <b>Grabar video</b> repite el ejercicio desde el comienzo y baja un video con la hora, el marcador y las últimas novedades. Sobre la barra de tiempo hay marcas de los momentos clave (naranja: combate intenso; azul o rojo: unidad destruida de ese bando; verde: objetivo cumplido): un clic lleva a ese momento. <b>Presentación</b> mueve la cámara sola hacia donde están los combates (para proyectar en un stand o una sala, o para grabar). <b>Objetivos</b> marca en el terreno los objetivos de cada bando, que se ponen verdes al cumplirse. <b>Detecciones</b> une cada sensor con los enemigos que detectaba en ese momento: lo que el simulador registró de verdad (con el relieve, el clima y las interferencias). En ejercicios anteriores a esta función se estiman por distancia (radares contra aeronaves enemigas a su alcance). El informe trae además la sección <b>Detección y alerta temprana</b>: cuántos enemigos detectó cada bando, los sensores que más detectaron y, de los ataques enemigos que recibió, cuántos vio venir, con cuánto aviso en promedio y cuántos fueron sorpresa. En la ficha de una unidad, <b>Ver desde atrás</b> pone la cámara detrás de ella, mirando hacia donde va. <b>3D en vivo</b> (botón de arriba, para el director y los observadores) abre el ejercicio en 3D mientras corre, para una pantalla grande. La calidad automática baja la resolución si se ve entrecortado (por ejemplo, en una tableta). <b>Comparar</b> pone este ejercicio al lado de otro (por ejemplo, el mismo escenario jugado dos veces): para cada bando, cada cifra en A y en B, si mejoró o empeoró, y la curva de puntos.</p>
        <p>En el resumen están las <b>pérdidas y gastos</b> de cada bando: aeronaves (por avión), buques, unidades de tierra
        e instalaciones perdidas; el combustible consumido (en tanques llenos) y cada arma gastada: misiles y bombas de las
        aeronaves, misiles antiaéreos, interceptores antimisil, defensa de punto, misiles de crucero y balísticos,
        torpedos, sonoboyas, minas, bengalas y señuelos.</p>`,
    },
    // ------------------------------------------------------------------ dirección (solo director)
    {
      id: "preparar", seccion: "Dirección del ejercicio", titulo: "Preparar un ejercicio", director: true,
      claves: "preparar crear escenario nuevo plantilla desde plantilla guardar como plantilla agregar unidad objetivos puntaje editar escenario",
      texto: `<ul><li><b>Nuevo</b> o <b>Desde plantilla…</b> (arriba) crea el escenario; <b>Guardar como plantilla…</b> guarda el
        actual para reutilizarlo.</li>
        <li>En CONSOLA: <b>Agregar unidad</b>, <b>Objetivos y puntaje</b>, <b>Editar el escenario</b>, meteorología por zonas,
        calendario de la operación, identidad nacional, apresto y personal de cada bando.</li>
        <li>CONSOLA → <b>Escenario</b> → <b>Usuarios con acceso</b>: marque las cuentas que entran a este ejercicio.</li></ul>`,
    },
    {
      id: "primeros-pasos", seccion: "Primeros pasos", titulo: "La lista de primeros pasos (alumnos)",
      claves: "primeros pasos empezar alumno nuevo lista tareas tutorial como empiezo",
      texto: `<p>La primera vez que entra un alumno aparece abajo a la derecha la lista de <b>Primeros pasos</b>: elegir su
        ejercicio, seleccionar una de sus unidades, darle una orden, despegar aeronaves, mirar el cuadro radar y abrir la
        ayuda. Cada tarea se marca sola al cumplirla y debajo dice cómo hacerla. Con <b>–</b> se achica a una pastilla
        («Primeros pasos 2/6»); <b>No mostrar más</b> la cierra. Se vuelve a abrir desde el menú de su perfil (arriba a la
        derecha) → <b>Primeros pasos</b>. Desde la lista también se abre el recorrido guiado de la pantalla.</p>`,
    },
    {
      id: "banco", seccion: "Dirección del ejercicio", titulo: "Banco de pruebas de realismo", director: true,
      claves: "banco pruebas realismo calibrar escenario perdidas corridas azar promedio rango ia creible",
      texto: `<p><b>Banco de pruebas…</b> (arriba, junto a «Desde plantilla…») corre un escenario varias veces con el
        adversario automático conduciendo los dos bandos, en una base aparte: no toca los ejercicios reales ni frena el
        servidor. Se elige el escenario (una plantilla o un ejercicio tal como está ahora), la duración simulada, cuántas
        corridas y el nivel de la IA.</p>
        <p>Para cada bando muestra el promedio y el rango de lo que pierde: aeronaves (en combate aire-aire o por la
        antiaérea), unidades de tierra y buques, objetivos cumplidos y puntos; y la pérdida por hora comparada con una
        referencia (creíble, alto, muy alto). Con el azar encendido cada corrida sale distinta. Sirve para revisar un
        escenario antes de usarlo con alumnos: si un bando pierde demasiado, conviene cambiar sus medios o el nivel de la
        IA. Una corrida de 2 horas tarda de 1 a 3 minutos.</p>`,
    },
    {
      id: "conducir", seccion: "Dirección del ejercicio", titulo: "Conducir el ejercicio", director: true,
      claves: "conducir director reloj inyectar eventos informes ajuste manual ver como conducir bando adversario automatico ia demostracion interruptores fuego automatico niebla",
      texto: `<ul><li>Abajo: <b>PONER EN MARCHA / DETENER EL RELOJ</b>, la velocidad y <b>+1 h</b>.</li>
        <li>CONSOLA → <b>Eventos e informes inyectados</b>: mensajes para un bando (con lugar en el mapa si quiere) y el ajuste
        manual de una unidad (queda en el informe).</li>
        <li>CONSOLA → <b>Dirección del ejercicio</b>: interruptores del motor (niebla de guerra, fuego automático, clima, azar…) y
        el <b>adversario automático</b> para el bando que no tenga alumnos. En los niveles prudente y normal no manda sus
        aviones bajo la antiaérea enemiga conocida: primero la <b>suprime</b>. Las aeronaves que pueden llevar misiles
        antirradiación salen con esa carga contra las baterías que cubren sus objetivos (rasantes si la batería alcanza más
        lejos que sus misiles), con su guerra electrónica interfiriéndolas; si no conoce ninguna, sale a <b>cazar radares</b>
        hacia sus objetivos. Una batería con el radar fuera de servicio deja de cubrir y sus objetivos quedan libres.</li>
        <li><b>Conducir Azul / Rojo</b> (arriba) para dar órdenes como el comandante de un bando sin alumnos.</li>
        <li>CONSOLA → <b>Reloj y configuración</b>: qué causas detienen el reloj solas (pausa automática).</li></ul>`,
    },
    {
      id: "usuarios", seccion: "Dirección del ejercicio", titulo: "Cuentas y usuarios", director: true,
      claves: "usuarios cuentas crear cuenta contraseña olvidada restablecer solicitudes pendientes asignar escenario alumno",
      texto: `<p>CONSOLA → <b>Usuarios</b>: crear cuentas, cambiar su repartición, restablecer contraseñas y aprobar las
        solicitudes de cuenta pendientes. Para que una cuenta vea un ejercicio, márquela en CONSOLA → Escenario → <b>Usuarios
        con acceso a este escenario</b>.</p>`,
    },
    // ------------------------------------------------------------------ problemas
    {
      id: "no-puedo-ordenar", seccion: "Problemas frecuentes", titulo: "No puedo dar la orden",
      claves: "no puedo ordenar orden rechazada corresponde a otra reparticion no aparece el tipo de orden boton gris error unidad destruida embarcada",
      texto: `<ul><li>«Esa acción corresponde a otra repartición»: cada repartición ordena solo sus unidades (ver «Qué ordena cada
        repartición»).</li>
        <li>No aparece el tipo de orden: esa unidad no puede cumplirla (por ejemplo, solo las aeronaves patrullan).</li>
        <li>No aparece el blanco: el enemigo no está detectado por su bando.</li>
        <li>Una unidad embarcada, destruida o sin enlace (drones interferidos) no recibe órdenes.</li></ul>`,
    },
    {
      id: "reloj-quieto", seccion: "Problemas frecuentes", titulo: "El reloj no avanza o las unidades no se mueven",
      claves: "reloj no avanza detenido quieto no se mueven congelado pausa nada pasa",
      texto: `<ul><li>Mire abajo: si dice <b>RELOJ DETENIDO</b>, el director debe ponerlo en marcha.</li>
        <li>Si arriba hay una franja <b>PAUSA AUTOMÁTICA</b>, el reloj se detuvo por una alerta: el director lo reanuda.</li>
        <li>El reloj solo corre mientras alguien está conectado al ejercicio.</li>
        <li>Una unidad sin combustible, varada o esperando en tierra no se mueve: revise su detalle.</li></ul>`,
    },
    {
      id: "no-abre", seccion: "Problemas frecuentes", titulo: "La página no abre o se desconectó",
      claves: "no abre pagina no carga desconectado sin conexion servidor direccion puerto 8001 recargar f5 caida",
      texto: `<ul><li>Revise la dirección: es la de la PC del Cóndor y termina en <b>:8001</b>.</li>
        <li>El punto de conexión (arriba, junto al reloj) en rojo indica que se perdió la conexión: recargue con <b>F5</b>.</li>
        <li>Si se cerró la ventana del servidor, el director lo vuelve a abrir con el acceso directo <b>Condor</b>; no se pierde
        lo hecho.</li></ul>`,
    },
  ];

  // ------------------------------------------------------------------ buscador
  const VACIAS = new Set(("a al como con cual cuales cuando de del donde el en es esta este hay la las le lo los me mi mis " +
    "o para por porque puedo puede que se si sin su sus un una uno unos y yo hacer hace hago tengo tiene quiero saber " +
    "funciona funcionan sirve hago").split(" "));
  const SINONIMOS = {
    avion: "aeronave", aviones: "aeronave", aeronaves: "aeronave", jet: "aeronave", caza: "aeronave",
    disparar: "atacar", tirar: "atacar", bombardear: "atacar", fuego: "atacar",
    clave: "contraseña", password: "contraseña", login: "entrar", ingresar: "entrar",
    tiempo: "reloj", acelerar: "velocidad", pausar: "pausa", parar: "detener",
    lluvia: "clima", tormenta: "clima", meteorologia: "clima",
    gasolina: "combustible", nafta: "combustible", balas: "municion",
    jamming: "interferencia", interferir: "interferencia", radares: "radar",
  };

  function normalizar(texto) {
    return String(texto || "").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "")
      .replace(/\b([a-z])-(\d)/g, "$1$2")  // "A-4" = "a4", "C-E" queda igual
      .replace(/[^a-z0-9+\- ]+/g, " ");
  }

  function raizDe(p) {  // plural sencillo: "ordenes" -> "orden", "unidades" -> "unidad", "radares" -> "radar"
    if (p.length > 5 && p.endsWith("es")) return p.slice(0, -2);
    if (p.length > 3 && p.endsWith("s")) return p.slice(0, -1);
    return p;
  }

  function palabras(texto) {
    const salida = [];
    for (const p of normalizar(texto).split(/\s+/)) {
      if (!p || VACIAS.has(p)) continue;
      salida.push(raizDe(p));
      if (SINONIMOS[p]) salida.push(raizDe(normalizar(SINONIMOS[p])));
    }
    return [...new Set(salida)];
  }

  const sinEtiquetas = (html) => String(html).replace(/<[^>]+>/g, " ");
  const INDICE = new Map();
  function indice(t) {
    let i = INDICE.get(t.id);
    if (!i) {
      i = { titulo: palabras(t.titulo), claves: palabras(t.claves), texto: palabras(sinEtiquetas(t.texto)) };
      INDICE.set(t.id, i);
    }
    return i;
  }

  function coincide(p, lista) {
    for (const w of lista) {
      if (w === p) return 1;
      if (p.length >= 4 && w.length >= 4 && (w.startsWith(p) || p.startsWith(w))) return 0.7;
    }
    return 0;
  }

  /** Temas que responden a la pregunta, del más al menos pertinente (sin los del director si no corresponde). */
  function buscar(pregunta, opciones = {}) {
    const q = palabras(pregunta);
    if (!q.length) return [];
    const temas = opciones.temas || TEMAS;
    const res = [];
    for (const t of temas) {
      if (t.director && !opciones.director) continue;
      const i = indice(t);
      let puntos = 0;
      let halladas = 0;
      for (const p of q) {
        const s = 3 * coincide(p, i.titulo) + 2 * coincide(p, i.claves) + coincide(p, i.texto);
        if (s > 0) halladas += 1;
        puntos += s;
      }
      if (puntos > 0) res.push({ tema: t, puntos: puntos * (0.5 + halladas / q.length) });
    }
    res.sort((a, b) => b.puntos - a.puntos);
    return res.slice(0, opciones.max || 6).map((r) => r.tema);
  }

  const api = { SECCIONES, TEMAS, buscar, palabras, normalizar };
  if (typeof module !== "undefined") module.exports = api;
  raiz.AyudaTemas = api;
})(typeof window !== "undefined" ? window : globalThis);

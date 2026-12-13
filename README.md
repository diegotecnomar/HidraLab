# HidraLab

Laboratorio didáctico de neumática e hidráulica para 4.º de ESO y 2.º de Bachillerato. Incluye cuatro montajes, animación de cilindros, cálculo de fuerzas, áreas, velocidades y tiempos, y prácticas guiadas. Se pueden guardar y abrir parámetros en JSON.

## Versiones portables

En las publicaciones de GitHub (Releases), descarga el ZIP correspondiente:

- **Windows:** descomprime el ZIP y abre la carpeta `HidraLab`; ejecuta `HidraLab.exe`.
- **Linux:** descomprime el ZIP, abre la carpeta `HidraLab` y ejecuta `HidraLab`. Si tu gestor de archivos no conserva el permiso de ejecución, abre una terminal en esa carpeta y ejecuta `chmod +x HidraLab` y luego `./HidraLab`.

No es necesario instalar Python para usar estas versiones. Conserva todos los archivos de la carpeta juntos. Son para ordenadores de arquitectura x86-64; Linux necesita un escritorio gráfico y bibliotecas de sistema compatibles. La versión de GitHub se compila en Ubuntu 22.04 y está destinada a sistemas con glibc 2.35 o posterior.

## Crear los portables y publicar en GitHub

El flujo «Crear versiones portables» ejecuta las pruebas y genera los dos ZIP en máquinas Linux y Windows. Puedes lanzarlo desde la pestaña **Actions** mediante **Run workflow**; los ZIP aparecerán como artefactos de esa ejecución. Al subir una etiqueta como `v1.0.0`, el flujo crea además una publicación de GitHub con ambos ZIP adjuntos. Esto requiere que GitHub Actions tenga permiso para crear publicaciones.

Para generar un portable en tu ordenador, usa el sistema de destino (Windows para Windows; Linux para Linux), Python 3 con Tkinter, e instala la herramienta de construcción:

```bash
python -m pip install -r requirements-build.txt
python scripts/build_portable.py
```

En Linux puedes usar `python3` en lugar de `python`. El ZIP se crea en `dist/`. Un portable creado localmente depende de la versión de glibc del sistema donde se compile; para mayor compatibilidad usa el artefacto de GitHub.

## Inicio

Necesita Python 3.8 o posterior y Tkinter. En Windows y macOS suele incluirse con Python; en Linux puede ser necesario instalar el paquete `python3-tk` de la distribución.

En Linux también puedes abrirlo ejecutando el archivo **Iniciar HidraLab.sh** de esta carpeta. Según el gestor de archivos, puede ser necesario elegir «Ejecutar» en el menú contextual o activar la ejecución de archivos de texto ejecutables.

```bash
python3 hidralab.py
```

En Windows también puede ejecutarse `python hidralab.py`. Selecciona un montaje, pulsa **Aplicar y calcular**. En el editor gráfico crea y conecta el circuito o pulsa **Montaje de ejemplo**; después pulsa **Usar montaje**. Después usa **Accionar válvula** y **Soltar válvula**. El botón **Guía y prácticas** explica las fórmulas, ejercicios y límites del modelo.

Incluye válvulas 3/2, 4/2 y 5/2 para conectar un cilindro mediante selección de puertos. El dibujo es esquemático y no muestra el cableado seleccionado; todavía no permite montar redes libres con varios componentes. El modelo es ideal y no sirve para dimensionar equipos reales. El caudal es el efectivo en el cilindro; el retorno por muelle es ilustrativo. No se modelan compresibilidad, pérdidas, rozamiento ni presión de retorno.

## Comprobaciones

```bash
python3 -m unittest discover -s tests
```

## Válvulas y accionamientos

El montaje admite una válvula direccional 3/2, 4/2 o 5/2. Selecciona también pulsador, palanca o electroválvula con retorno por muelle; **Accionar válvula** conmuta y **Soltar válvula** vuelve a reposo. En palanca o doble solenoide biestable, la válvula conserva su posición al soltarla y se cambia con **Invertir**. El símbolo se puede desplazar horizontalmente arrastrándolo. Las conexiones se eligen con las listas de puertos y se guardan junto al accionamiento. La representación es esquemática, no un símbolo normalizado ni un editor de varias válvulas. Los accionamientos son controles manuales simulados; no hay circuitos eléctricos ni pilotos automáticos.

La regulación de caudal está disponible para aire y aceite: la apertura porcentual multiplica el caudal efectivo introducido. El regulador bidireccional afecta a ambos sentidos y el unidireccional solo al avance. Es una aproximación lineal ideal; el retorno por muelle sigue siendo una animación. Las válvulas lógicas Y y O se prueban con las señales A y B y su salida gobierna directamente la válvula principal. No se simulan conexiones gráficas ni redes de pilotaje; para lógica usa un accionamiento con retorno por muelle.

## Editor gráfico

Para borrar, selecciona un elemento o cable en modo **Mover** y pulsa **Supr** o **Borrar selección**. **Deshacer** (o Ctrl+Z con el lienzo enfocado) recupera los cambios del dibujo; después hay que volver a pulsar **Usar montaje** para simular. Para cambiar el recorrido de un cable, haz doble clic sobre él en modo Mover y arrastra el punto naranja; puedes añadir varios. El modo **Conectar** permanece activo para hacer varias conexiones; pulsa **Mover** para salir de él. El botón activo se muestra en azul.

Para probar una válvula lógica **Y** u **O** con un cilindro de simple efecto, conecta dos válvulas 3/2 con pulsador y muelle: sus salidas A a las entradas A y B de la lógica, su alimentación a una fuente y sus escapes a un escape. Conecta la salida de la lógica al cilindro y pulsa **Usar montaje**. Los botones **Señal A** y **Señal B** accionan las válvulas correspondientes (sus números se indican sobre el lienzo). La Y requiere ambas señales; la O, cualquiera de ellas. Se usa una aproximación ideal: los botones mantienen pulsada la válvula hasta volver a pulsarlos y el retorno por muelle tiene duración ilustrativa.

Para un retorno automático de un cilindro de doble efecto, selecciona **Pilotaje neumático** como retorno de su válvula 4/2 o 5/2. Añade un **Final de carrera**, indicando el número que aparece junto al cilindro, y conecta su puerto de salida al puerto **retorno** de la válvula. Después pulsa **Usar montaje** y acciona el avance: al alcanzar el extremo, el final ordena el retorno. Este elemento representa una señal ideal simplificada, no una válvula 3/2 con alimentación y escape independientes; en un montaje de un cilindro se admite un final de avance.

También se admiten varios cilindros con una válvula direccional por cilindro y una fuente compartida. Los finales de avance pueden conectarse al pilotaje de avance o retorno de otra válvula configurada con pilotaje neumático. El botón de accionamiento controla simultáneamente las válvulas manuales. Cada cilindro puede tener diámetro, vástago, carrera y carga propios; los circuitos con reguladores o válvulas lógicas siguen limitados a un cilindro. La señal de final es ideal y no modela alimentación, escape, conflictos de pilotaje ni redes neumáticas arbitrarias.

El editor gráfico está en la pantalla principal. Elige un componente y, para las válvulas direccionales, su accionamiento; pulsa **Añadir**. En modo **Mover** arrastra los componentes. En modo **Conectar** pulsa sucesivamente los círculos azules de dos puertos. Para borrar, selecciona un elemento o cable en modo Mover y pulsa **Borrar selección**. **Montaje de ejemplo** crea un circuito simple; **Usar montaje** comprueba sus conexiones y lo prepara para accionarlo y ajustar parámetros en la misma ventana.

El motor admite una fuente, una válvula direccional, un cilindro, un regulador opcional y una válvula lógica opcional. Conecta el regulador entre la fuente y P. En doble efecto conecta ambas cámaras y los escapes. La lógica requiere las dos señales y su salida conectada al puerto pilot de la válvula con muelle. El proyecto guarda el dibujo, sus conexiones, puntos de cable y parámetros de cilindros. Los símbolos son representaciones didácticas simplificadas inspiradas en la simbología funcional; no se garantiza su conformidad con una norma ISO. La simulación admite las topologías indicadas, pero no interpreta redes arbitrarias.

Al añadir una válvula direccional, elige por separado **Accionamiento** y **Retorno**. El retorno por muelle vuelve a la posición de reposo al pulsar «Soltar válvula». Con un segundo accionamiento la válvula conserva su posición y se cambia con «Invertir». Los tipos de accionamiento son representaciones didácticas; los sensores y pilotajes no se activan automáticamente. Al guardar se conserva también el dibujo del circuito.

Para accionar la válvula, mantén pulsado **Mantener pulsado: accionar**. Si el retorno elegido es un muelle, la válvula retorna automáticamente al soltar el botón. Con un segundo accionamiento, la posición se mantiene y debes pulsar **Accionar retorno**. Si hay una válvula lógica conectada, la controlan las señales A y B.

## Física de fluidos

La herramienta **Selectividad** incluye calculadoras con datos editables para los siete problemas de neumática e hidráulica de la relación propuesta. Muestra las fórmulas, resultados y las hipótesis de cada cálculo. La presión del consumo neumático es manométrica; la conversión a condiciones normales supone aire ideal y temperatura constante. Desde ella, **Simular secuencias neumáticas** muestra animaciones didácticas predefinidas para los problemas 2, 3 y 4, con inicio, pausa y reinicio. Son representaciones simplificadas, con tiempos ilustrativos; no interpretan el circuito dibujado ni calculan pilotajes. El editor de circuitos mantiene sus límites: admite un cilindro y no simula secuencias automáticas.

Pulsa **Física de fluidos** en la barra superior. Selecciona Pascal, cambio de sección o Bernoulli, introduce los datos en las unidades indicadas y pulsa **Resolver**. Aparecen un esquema, la fórmula y los resultados. En esta versión se calcula F₂ a partir de F₁ y las áreas, v₂ a partir de diámetros y v₁, o p₂ a partir de p₁, densidad, velocidades y alturas. Los dibujos son orientativos y no están a escala. Consulta en cada ejercicio las hipótesis del modelo.

En modo Mover, selecciona un cilindro y pulsa **Parámetros del cilindro seleccionado** para ajustar sus datos. Los parámetros no modificados se toman de la barra general. En los circuitos lógicos Y/O, las conexiones que llevan señal se resaltan en rojo; un clic derecho sobre una de sus válvulas 3/2 cambia su señal. **Ejemplos guiados Y / O** carga un circuito editable. En otros circuitos, el clic derecho cambia el sentido de la válvula; es un control simplificado, no un pulsador mantenido.

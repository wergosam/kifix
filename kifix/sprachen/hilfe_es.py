"""Texto de ayuda (es): lista de (ancla, título, HTML). Las anclas son idénticas en todos los idiomas."""

ABSCHNITTE = [
    ("ueberblick", "Resumen e inicio rápido", """
<p><b>kifix</b> ejecuta un comando de shell, muestra la salida en directo y, si falla, deja que una IA explique la
causa y sugiera comandos corregidos. La IA también puede revisar la salida de comandos que han funcionado y, en el
chat de IA, responde a preguntas sobre comandos de la línea de comandos.</p>

<h3>La ventana</h3>
<ul>
<li><b>Arriba</b> hay cuatro pestañas: <i>Ejecutar comando</i>, <i>Pegar texto de error</i>, <i>Historial</i> y
<i>Chat de IA</i>. Junto a la línea de comandos, en el extremo derecho, están «⚙ Ajustes» y el botón de ayuda «?»
(tecla F1).</li>
<li><b>Abajo a la izquierda</b>, «Análisis de IA»: la causa en una frase y debajo los comandos sugeridos como
tarjetas.</li>
<li><b>Abajo a la derecha</b>, «Detalles de la IA (en vivo)»: muestra lo que se envía a la IA y lo que responde.</li>
<li><b>Barra de estado</b>: mensajes, un indicador de actividad («La IA está analizando … 7 s») y la barra de
progreso.</li>
</ul>

<h3>Inicio rápido</h3>
<ol>
<li>En el primer inicio, kifix configura la IA local (consulta <a href="#ki-installation">Instalar la IA local</a>).
Como alternativa, elige en los ajustes una IA en línea e introduce una clave de API
(consulta <a href="#online-ki">Configurar una IA en línea</a>).</li>
<li>En la pestaña «Ejecutar comando» escribe un comando, p. ej. <code>sudo pacman -Syu</code>, y pulsa Intro.</li>
<li>Si el comando termina con un error, la IA lo analiza automáticamente. Entre las sugerencias, inicia la adecuada con
<i>Ejecutar</i> – o tómala con <i>Usar como entrada</i> y modifícala.</li>
</ol>
<p>Consejo: este texto de ayuda se puede buscar con el campo de búsqueda de arriba; la lista de la izquierda salta a
las secciones.</p>
"""),

    ("ausfuehren", "Ejecutar comandos", """
<h3>Entrada y carpeta</h3>
<p>Escribe el comando en la línea de comandos como en un terminal. Mientras escribes, kifix sugiere comandos
anteriores (basta una parte del comando). <b>Intro</b> o <i>Ejecutar</i> lo inicia, <i>Cancelar</i> detiene el
comando en curso. En «Carpeta» defines el directorio de trabajo (<i>Elegir …</i> abre un diálogo de archivos).</p>

<h3>Modo terminal (PTY)</h3>
<p>Cuando «Modo terminal (PTY)» está <b>activado</b> (valor predeterminado), el comando se ejecuta en un
pseudoterminal:</p>
<ul>
<li>Funcionan los colores, las preguntas («¿Continuar? [S/n]») y las solicitudes de contraseña.</li>
<li>Las respuestas se escriben en el campo bajo la salida (Intro las envía). En una solicitud de contraseña el campo
solo muestra puntos.</li>
<li><i>Ctrl+C</i> y <i>Ctrl+D</i> envían interrupción o fin de entrada, como en un terminal.</li>
<li>La salida estándar y la salida de error están mezcladas, tal como las verías en un terminal.</li>
</ul>
<p>Cuando está <b>desactivado</b>, la salida de error (stderr) se muestra en rojo y se pasa por separado a la IA; entonces
no es posible enviar entradas al programa.</p>

<h3>sudo</h3>
<p>Sin modo terminal, kifix sustituye <code>sudo</code> por <code>sudo -A</code> y pide la contraseña en una ventana
gráfica. Para ello debe haber un programa askpass instalado (p. ej. <code>ksshaskpass</code>). En modo terminal
introduces la contraseña en el campo de entrada bajo la salida.</p>

<h3>Los botones bajo la salida</h3>
<ul>
<li><i>Borrar salida</i> (Ctrl+L) – vacía el campo de salida. Conserva como máximo las últimas 5000 líneas.</li>
<li><i>Análisis de IA</i> – analiza el último comando (consulta <a href="#analyse">Análisis de IA</a>).</li>
<li><i>Revisar salida</i> – hace que la IA explique también una salida correcta y busque cosas inusuales.</li>
<li><i>Abrir en terminal</i> – para programas de pantalla completa como <code>vim</code> o <code>htop</code>, que no
funcionan bien dentro de kifix: el comando se inicia en Konsole, xterm, etc.</li>
</ul>
"""),

    ("analyse", "Análisis de IA y revisión de la salida", """
<h3>Análisis de errores</h3>
<p>Si un comando falla (código de salida distinto de 0), la IA lo analiza automáticamente – se puede desactivar en los
ajustes («Analizar automáticamente en caso de error»). Para iniciar el análisis a mano, usa <i>Análisis de IA</i>. Con
código de salida 0, este botón pasa automáticamente al modo «Revisar salida».</p>
<p>El resultado aparece en el área «Análisis de IA»: arriba la causa en una frase, debajo tarjetas con comandos
sugeridos y una breve descripción. Cada tarjeta tiene tres botones:</p>
<ul>
<li><i>Copiar</i> – pone el comando en el portapapeles.</li>
<li><i>Usar como entrada</i> – lo coloca en la línea de comandos para que puedas modificarlo.</li>
<li><i>Ejecutar</i> – lo inicia de inmediato.</li>
</ul>
<p><b>Lee cada sugerencia antes de ejecutarla.</b> Las respuestas de una IA pueden ser incorrectas. En los comandos que
pueden modificar datos o el sistema (como <code>rm -rf</code>, <code>dd</code>, <code>mkfs</code>,
<code>chmod -R</code>, <code>pacman -R</code>), kifix vuelve a preguntar antes de ejecutar.</p>

<h3>Más funciones</h3>
<ul>
<li><b>Probada:</b> si, según tu base de datos local, una sugerencia ya terminó una vez con código 0, se marca como
tal.</li>
<li><b>Cadenas:</b> si una sugerencia falla a su vez, la IA vuelve a analizar y conoce los intentos que ya fallaron,
por lo que no los repite.</li>
<li><b>Gestor de paquetes equivocado:</b> si escribes p. ej. <code>apt</code> en Arch, kifix lo detecta por sí mismo y
da el comando correcto, sin ninguna solicitud a la IA.</li>
<li><b>Revisar salida:</b> explica la salida de un comando correcto y señala advertencias o valores inusuales. En el
campo de debajo puedes hacer una pregunta («¿Por qué tarda tanto?»); sin pregunta, la salida se explica de forma
general.</li>
<li><b>Detalles de la IA (en vivo):</b> muestra el backend, el modelo, el mensaje enviado, el prompt del sistema y el
texto bruto de la respuesta con su duración – útil para ver qué recibe realmente la IA.</li>
</ul>
<p>La IA responde en el idioma elegido en «Ajustes → Idioma».</p>
"""),

    ("fehlertext", "Pegar texto de error e historial", """
<h3>Pegar texto de error</h3>
<p>Para mensajes de error de otro terminal o de un registro: introduce opcionalmente el comando que lo causó, pega el
mensaje (<i>Pegar desde el portapapeles</i> o Ctrl+V) y pulsa <i>Analizar</i>. <i>Revisar salida</i> trata el texto en
cambio como salida normal; una pregunta en el campo inferior solo vale para eso.</p>

<h3>Historial</h3>
<p>kifix recuerda los comandos ejecutados en una base de datos local (SQLite). En la pestaña «Historial» puedes buscar
en ella (comandos, mensajes de error y explicaciones), reutilizar una entrada con doble clic o con <i>Usar como
entrada</i>, y ordenar con <i>Eliminar entrada</i> o <i>Eliminar todo …</i>.</p>
<p>La columna «Resuelto con» muestra el comando que finalmente resolvió un problema. La IA recurre a esa experiencia
cuando vuelve a aparecer un error parecido (opción «Dar a la IA el historial de comandos … como contexto»). Solo se
guarda un extracto depurado de la salida de error, y solo si «Guardar la salida de error en la base de datos» está
activado.</p>
"""),

    ("chat", "Chat de IA", """
<p>En la pestaña «Chat de IA» haces preguntas sobre comandos de la línea de comandos, p. ej. «¿Cómo encuentro todos los
archivos de más de 1 GB en mi directorio personal?» o «¿Qué proceso ocupa el puerto 8080?». Intro envía la pregunta; la
respuesta aparece en directo. El chat y el análisis de errores usan la misma IA (la línea bajo la entrada indica
cuál).</p>
<ul>
<li>Los comandos de las respuestas aparecen debajo como tarjetas para <i>Copiar</i>, <i>Usar como entrada</i> o
<i>Ejecutar</i> – igual que en el análisis de errores.</li>
<li>El chat recuerda la conversación hasta el momento, así que la IA entiende las preguntas de seguimiento. <i>Nuevo
chat</i> empieza de cero.</li>
<li><i>Historial …</i> abre los chats guardados (reabrir, exportar, eliminar). Los chats solo se guardan si «Guardar
chats de IA» está activado en los ajustes.</li>
<li><i>Exportar …</i> guarda el chat actual como archivo Markdown.</li>
<li>Con la IA local, el modelo se precarga al abrir la pestaña, para que la primera respuesta llegue antes.</li>
</ul>
"""),

    ("ki-wahl", "¿Qué IA? Los tres backends", """
<p>kifix puede trabajar con tres tipos de IA. La elección se hace en «Ajustes → Backend de IA».</p>
<table border="1" cellspacing="0" cellpadding="5">
<tr><th>Backend</th><th>Ventajas</th><th>Desventajas</th></tr>
<tr><td><b>Ollama (local)</b> – predeterminado</td>
<td>Funciona en tu ordenador, incluso sin conexión. Ningún dato sale del equipo. Gratuito, sin cuenta.</td>
<td>Descarga única de varios GB. Necesita RAM y tiempo de cálculo; los modelos pequeños son menos fiables.</td></tr>
<tr><td><b>Anthropic (nube)</b></td>
<td>Muy buenas respuestas, rápido, sin necesidad de memoria.</td>
<td>Requiere Internet y clave de API; el uso se factura. Los datos (depurados) van al servicio.</td></tr>
<tr><td><b>IA en línea, compatible con OpenAI</b> (Groq, Mistral, proveedor personalizado)</td>
<td>Rápido, a menudo con una cuota gratuita; se pueden usar muchos proveedores.</td>
<td>Requiere Internet y clave de API; límites del servicio; los datos (depurados) van al servicio.</td></tr>
</table>
<p>Regla práctica: para entornos sensibles y uso sin conexión, <b>Ollama</b>; para las mejores respuestas, un
<b>servicio en la nube</b>. Si kifix no encuentra una clave de API para un backend en línea, recurre automáticamente a
la IA local (si está configurada). Detalles: <a href="#ki-installation">Instalar la IA local</a>,
<a href="#online-ki">Configurar una IA en línea</a>, <a href="#datenschutz">Privacidad</a>.</p>
"""),

    ("ki-installation", "Instalar la IA local (Ollama)", """
<p>La IA local consta de dos partes: <b>Ollama</b> (el programa que ejecuta los modelos) y un <b>modelo de
lenguaje</b> (predeterminado: <code>qwen2.5-coder:7b</code>). kifix puede configurar ambos por sí mismo – sin derechos
de administrador.</p>

<h3>Requisitos</h3>
<ul>
<li>Conexión a Internet <b>solo para la configuración</b>; después kifix también funciona sin conexión.</li>
<li>Espacio en disco: el modelo ocupa varios GB, Ollama en sí unos cientos de MB.</li>
<li>Memoria: como regla general, para un modelo de 7B tienen sentido unos 8 GB de RAM. En equipos más débiles usa un
modelo más pequeño (ver abajo).</li>
<li>Los programas <code>tar</code> y <code>zstd</code> (Arch: <code>sudo pacman -S zstd</code>) para descomprimir.
La arquitectura debe ser x86_64 o arm64.</li>
</ul>

<h3>Configuración automática</h3>
<p>Si «Comprobar la IA local al iniciar e instalar automáticamente lo que falte» está activado (valor predeterminado) y
«Ollama (local)» está seleccionado, kifix comprueba al iniciar si todo está listo. Si no, se abre el diálogo
«Configurar la IA local» con barra de progreso y registro. Realiza en orden:</p>
<ol>
<li><b>Buscar Ollama.</b> Si <code>ollama</code> ya está instalado, se usa.</li>
<li><b>Descargar Ollama</b> si falta – en <code>~/.local/share/kifix/ollama</code>, sin derechos de root.</li>
<li><b>Iniciar el servidor</b> (<code>ollama serve</code> en segundo plano). Un servidor en marcha demasiado antiguo se
reinicia.</li>
<li><b>Cargar el modelo</b>: descarga única de varios GB, con indicador de progreso. Según tu conexión puede tardar;
puedes cancelar en cualquier momento y continuar más tarde.</li>
<li><b>Calentar el modelo</b>, es decir, cargarlo en memoria para que la primera respuesta llegue antes.</li>
</ol>
<p>Al final aparece «IA local lista». El diálogo se cierra entonces solo.</p>

<h3>Iniciarla manualmente</h3>
<p><b>Ajustes → «Comprobar / instalar IA local ahora …»</b> inicia el mismo proceso en cualquier momento, incluso si la
comprobación automática está desactivada – y recoge los cambios que acabas de hacer en el diálogo (p. ej. otro
modelo) antes de guardar.</p>

<h3>Elegir otro modelo</h3>
<p>Escribe el nombre en los ajustes, en «Modelo de Ollama», y ejecuta «Comprobar / instalar IA local ahora …» para que
se cargue. Como alternativa, en un terminal:</p>
<pre>ollama pull qwen2.5-coder:3b</pre>
<p>Los modelos más pequeños (p. ej. <code>qwen2.5-coder:3b</code>) van más rápido en equipos débiles; los más grandes
suelen responder con más fiabilidad. Listar modelos: <code>ollama list</code>, eliminar uno:
<code>ollama rm &lt;modelo&gt;</code>.</p>

<h3>Instalar Ollama en todo el sistema (opcional)</h3>
<p>Si prefieres ejecutar Ollama como servicio de todo el sistema, usa el script oficial (necesita <code>curl</code> y
derechos de administrador):</p>
<pre>curl -fsSL https://ollama.com/install.sh | sh</pre>
<p>kifix reconoce esta instalación y la usa. kifix no actualiza por sí mismo una instalación de sistema: si es
demasiado antigua para los modelos actuales, el diálogo de configuración ofrece el botón «Actualizar Ollama ahora
(derechos de administrador) …» (tras confirmación; hace falta <code>pkexec</code>).</p>

<h3>Actualizar</h3>
<p>«Buscar actualización de Ollama …» en los ajustes consulta la última versión. <b>Nunca se descarga nada
automáticamente</b>: solo tras tu confirmación. Con «Al iniciar, comprobar si hay una nueva versión de Ollama», kifix
pregunta en cada inicio – también solo como consulta. Los modelos actuales necesitan una versión más reciente de
Ollama (actualmente al menos 0.40); si la tuya es más antigua, aparece un aviso en el registro.</p>

<h3>Servidor Ollama remoto</h3>
<p>Si Ollama se ejecuta en otro ordenador, escribe su dirección en «URL de Ollama» (predeterminada
<code>http://localhost:11434</code>). kifix no inicia ni actualiza servidores remotos: eso depende de ti.</p>

<h3>¿Funciona?</h3>
<pre>ollama list
curl http://localhost:11434/api/version</pre>
<p>La primera línea muestra los modelos instalados, la segunda la versión del servidor en marcha. Si hay problemas,
consulta <a href="#probleme">Solución de problemas</a>.</p>
"""),

    ("online-ki", "Configurar una IA en línea (Anthropic, Groq, Mistral …)", """
<h3>Conseguir una clave de API</h3>
<p>Para cada servicio en línea necesitas una cuenta con el proveedor y allí una <b>clave de API</b> (una cadena larga
de caracteres). Es tu acceso: no la compartas ni la publiques.</p>

<h3>Anthropic (nube)</h3>
<ol>
<li>Ajustes → Backend de IA: <b>Anthropic (nube)</b>.</li>
<li><b>Modelo de Anthropic</b>: el predeterminado es <code>claude-sonnet-5-5</code>; aquí escribes otro modelo.</li>
<li>Introduce la clave en el campo <b>Clave de API (opcional)</b> <i>o</i> colócala en la variable de entorno cuyo
nombre figura en «Variable para la clave de API» (predeterminada <code>ANTHROPIC_API_KEY</code>).</li>
</ol>

<h3>IA en línea, compatible con OpenAI</h3>
<ol>
<li>Ajustes → Backend de IA: <b>IA en línea, compatible con OpenAI</b>.</li>
<li><b>Proveedor en línea</b>: <i>Groq</i> o <i>Mistral</i> rellenan de antemano la URL, el modelo y el nombre de la
variable. Para otros servicios elige «Proveedor personalizado» e introduce tú mismo la URL de la interfaz compatible
con OpenAI (p. ej. <code>https://api.groq.com/openai/v1</code>).</li>
<li>Introduce la clave en «Clave de API (en línea, opcional)» o facilítala mediante una variable de entorno
(<code>GROQ_API_KEY</code>, <code>MISTRAL_API_KEY</code> o el nombre en «Variable de la clave (en línea)»).</li>
<li><b>Obtener modelos …</b> pregunta al servicio qué modelos hay disponibles y te deja elegir uno (necesita la
clave). También puedes escribir el nombre del modelo a mano.</li>
</ol>

<h3>¿Dónde se guarda la clave?</h3>
<ul>
<li>Si está instalado el paquete de Python <code>keyring</code> (Arch: <code>sudo pacman -S python-keyring</code>, y
reiniciar kifix), la clave va al <b>almacén de contraseñas</b> (p. ej. KDE Wallet).</li>
<li>Si no, queda en texto plano en <code>~/.config/kifix/config.json</code> (legible solo por ti, modo 600). kifix te
lo indica al guardar.</li>
<li>Con variables de entorno debes asegurarte de que kifix las herede – los programas iniciados desde el menú de
aplicaciones a menudo no ven las variables de <code>~/.bashrc</code>. En ese caso, el campo del diálogo es el camino
más fácil.</li>
<li>El botón para eliminar las claves de API guardadas del almacén de contraseñas las quita de nuevo.</li>
</ul>

<h3>Notas</h3>
<ul>
<li>Si el servicio informa de que se alcanzó su límite, espera un poco o cambia a la IA local.</li>
<li>Con los servicios en línea, los comandos y salidas (depurados) salen de tu ordenador – consulta
<a href="#datenschutz">Privacidad</a>.</li>
</ul>
"""),

    ("einstellungen", "Los ajustes en detalle", """
<p>Abrir: botón «⚙ Ajustes» o <b>Ctrl+,</b>. <i>Guardar</i> aplica los cambios y los guarda en
<code>~/.config/kifix/config.json</code>. Solo el idioma surte efecto de inmediato como vista previa;
<i>Cancelar</i> restablece el anterior.</p>

<h3>General</h3>
<ul>
<li><b>Idioma</b> – Deutsch, English, Français, Italiano, Español o «Automático» (idioma del sistema). La IA responde
también en este idioma.</li>
<li><b>Backend de IA</b> – consulta <a href="#ki-wahl">¿Qué IA?</a>. Los campos de los backends no seleccionados
aparecen atenuados.</li>
</ul>

<h3>Ollama (local)</h3>
<ul>
<li><b>URL de Ollama</b> y <b>Modelo de Ollama</b> – dirección del servidor y nombre del modelo.</li>
<li><b>Mantener el modelo en memoria</b> – cuánto tiempo permanece el modelo en memoria tras la última solicitud (de 5
minutos a «Siempre»). Más tiempo significa respuestas posteriores más rápidas, pero RAM ocupada de forma
permanente.</li>
<li><b>Comprobar la IA local al iniciar …</b>, <b>Al iniciar, comprobar si hay una nueva versión de Ollama</b>, y los
botones <b>Comprobar / instalar IA local ahora …</b> y <b>Buscar actualización de Ollama …</b> – consulta
<a href="#ki-installation">Instalar la IA local</a>.</li>
</ul>

<h3>Solicitudes a la IA</h3>
<ul>
<li><b>Texto de error máx. para la IA</b> – cuántos caracteres de la salida se envían como máximo (predeterminado
4000). Más texto da más contexto, pero cuesta más con los servicios en línea y tarda más.</li>
<li><b>Tiempo límite de la solicitud a la IA</b> – tras este tiempo (predeterminado 90 s) kifix desiste. Los modelos
locales lentos a veces necesitan más.</li>
<li><b>Analizar automáticamente en caso de error</b> – inicia el análisis sin hacer clic.</li>
<li><b>Dar a la IA el historial de comandos como contexto</b> – los últimos comandos y la experiencia de errores
parecidos van (depurados) a la IA.</li>
<li><b>Dar a la IA un resumen de opciones de la página man como contexto</b> – un breve extracto de las opciones del
programa afectado (en Arch también paquete y versión). Reduce las opciones inventadas pero alarga un poco la
solicitud.</li>
</ul>

<h3>Ejecución</h3>
<ul>
<li><b>Modo terminal (PTY)</b> – consulta <a href="#ausfuehren">Ejecutar comandos</a>.</li>
<li><b>sudo con solicitud de contraseña gráfica</b> – solo sin modo terminal; atenuado si no se encontró ningún
programa askpass.</li>
</ul>

<h3>Guardado y visualización</h3>
<ul>
<li><b>Guardar la salida de error en la base de datos</b> – sin ella, la IA no puede reconocer errores parecidos.</li>
<li><b>Guardar chats de IA</b> – conserva los chats para el historial de chats.</li>
<li><b>Mostrar el icono en la bandeja del sistema</b> – cerrar la ventana deja kifix funcionando en la bandeja; clic
derecho en el icono → «Abrir kifix», «Abrir chat de IA» o «Salir» (también Ctrl+Q).</li>
<li><b>Modo oscuro</b> – cambia la interfaz de tonos de azul claro a tonos de azul oscuro. El modo solo se cambia aquí, en los ajustes; el cambio se ve de inmediato, «Cancelar» lo revierte.</li>
</ul>
"""),

    ("shell", "Integración con el shell, línea de comandos y atajos", """
<h3>Integración con el shell (fx, fxr, fxa)</h3>
<p>La integración con el shell lleva comandos de tu terminal habitual directamente a kifix. Se añade una sola vez:</p>
<pre>eval "$(kifix --init bash)"       # en ~/.bashrc
eval "$(kifix --init zsh)"        # en ~/.zshrc
kifix --init fish | source        # en ~/.config/fish/config.fish</pre>
<p>Después están disponibles estos comandos (<code>fxa</code> solo en bash y zsh):</p>
<ul>
<li><code>fx</code> – abre en kifix el último comando escrito, con código de salida y directorio.</li>
<li><code>fxr &lt;comando&gt;</code> – ejecuta el comando; si falla, la salida de error va a kifix para su análisis.</li>
<li><code>fxa &lt;comando&gt;</code> – ejecuta el comando y envía <b>siempre</b> la salida a kifix (modo «Revisar
salida»). Como la salida se graba para ello, los programas se comportan como en una tubería: sin colores ni
paginador.</li>
</ul>

<h3>Línea de comandos</h3>
<pre>kifix                                 # abrir la interfaz
kifix "sudo pacman -Syu"              # con un comando rellenado
comando 2>&amp;1 | kifix -                # insertar texto desde stdin
kifix --pruefen --frage "…" --fehler-datei ARCHIVO -- comando
kifix --system                        # muestra lo que kifix detectó de tu sistema
kifix --chat                          # mostrar la ventana y abrir el chat de IA
kifix --anzeigen                      # traer al frente la ventana en ejecución
kifix --desktop-eintrag               # crear una entrada de menú con icono
kifix --version</pre>
<p>Al iniciar desde la carpeta de código fuente, la llamada es <code>python3 kifix.py</code>. Solo se ejecuta una
ventana a la vez; las llamadas posteriores pasan sus comandos a la que ya está en marcha
(<code>--neue-instanz</code> lo evita). <code>kifix --chat</code> sirve como atajo de teclado del escritorio para abrir
el chat desde cualquier sitio.</p>

<h3>Atajos de teclado en la ventana</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><b>Intro</b></td><td>Ejecutar comando / enviar pregunta</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Ajustes</td></tr>
<tr><td><b>F1</b></td><td>Esta ayuda</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Borrar salida</td></tr>
<tr><td><b>Ctrl+Q</b></td><td>Salir de kifix (también si sigue en la bandeja)</td></tr>
</table>
"""),

    ("datenschutz", "Privacidad, seguridad y archivos", """
<h3>¿Qué va a la IA?</h3>
<p>En cada solicitud, kifix envía al backend elegido:</p>
<ul>
<li>el comando, el código de salida y la salida (como máximo «Texto de error máx. para la IA» caracteres),</li>
<li>información del sistema (distribución, gestor de paquetes, escritorio, herramientas que faltan – se ve con
<code>kifix --system</code>),</li>
<li>si está activado: comandos anteriores y experiencia de la base de datos, y un extracto de la página man,</li>
<li>en el chat: tus preguntas y la conversación hasta el momento.</li>
</ul>
<p>Qué se envía exactamente lo ves en cualquier momento en el área «Detalles de la IA (en vivo)».</p>

<h3>Depuración</h3>
<p>Antes de enviar, kifix elimina contraseñas, tokens, formatos de clave conocidos y credenciales en URL
(<code>https://usuario:contraseña@…</code>). Esto <b>no es una garantía</b>: las salidas aún pueden contener nombres,
rutas o nombres de host. Para entornos sensibles usa la IA local: entonces nada sale de tu ordenador.</p>

<h3>Seguridad</h3>
<ul>
<li>kifix solo ejecuta comandos cuando tú lo activas. Las sugerencias de la IA nunca se inician automáticamente.</li>
<li>Los comandos arriesgados (borrar, formatear, chmod/chown recursivos …) exigen una confirmación adicional. La
detección es una ayuda, no una protección contra todo: revisa tú mismo las sugerencias.</li>
<li>El archivo de configuración solo es legible por ti porque puede contener una clave de API.</li>
</ul>

<h3>¿Dónde están los archivos?</h3>
<table border="1" cellspacing="0" cellpadding="4">
<tr><td><code>~/.config/kifix/config.json</code></td><td>Ajustes (posiblemente clave de API en texto plano)</td></tr>
<tr><td><code>~/.local/share/kifix/kifix.db</code></td><td>Historial, experiencia y chats guardados</td></tr>
<tr><td><code>~/.local/share/kifix/ollama/</code></td><td>Ollama instalado por kifix</td></tr>
<tr><td><code>~/.local/share/kifix/ollama.log</code></td><td>Registro del servidor Ollama iniciado por kifix</td></tr>
<tr><td><code>~/.ollama/models</code></td><td>modelos descargados (ubicación predeterminada de Ollama)</td></tr>
</table>
<p>Para restablecer, cierra kifix y elimina el archivo o la carpeta correspondiente.</p>
"""),

    ("probleme", "Solución de problemas", """
<h3>IA local</h3>
<ul>
<li><b>«IA local no configurada – consulta Ajustes»:</b> Ajustes → «Comprobar / instalar IA local ahora …» y leer el
registro.</li>
<li><b>La descarga falla / «sin conexión a Internet»:</b> comprueba la conexión y el proxy. Una descarga de modelo
interrumpida se puede simplemente reiniciar.</li>
<li><b>«Falta zstd para descomprimir» o «falta tar»:</b> instala el paquete (Arch:
<code>sudo pacman -S zstd</code>).</li>
<li><b>«El servidor de Ollama no arranca»:</b> el archivo <code>~/.local/share/kifix/ollama.log</code> da el motivo.
Con frecuencia otro proceso ocupa el puerto 11434 o la memoria no basta.</li>
<li><b>«Se necesita una versión más reciente» con Ollama de sistema:</b> elige «Actualizar Ollama ahora (derechos de
administrador) …» en el diálogo de configuración, o en un terminal
<code>curl -fsSL https://ollama.com/install.sh | sh</code> y <code>sudo systemctl restart ollama</code>.</li>
<li><b>Las respuestas son lentas:</b> la primera solicitud carga el modelo en memoria y tarda más. Ayuda: un periodo
más largo en «Mantener el modelo en memoria», un modelo más pequeño o un backend en la nube. Si el tiempo límite no
basta, auméntalo en los ajustes.</li>
<li><b>La IA inventa opciones:</b> los modelos pequeños a veces lo hacen. Deja activada la opción de la página man y
comprueba las sugerencias con <code>comando --help</code>.</li>
</ul>

<h3>IA en línea</h3>
<ul>
<li><b>«No se encontró ninguna clave de API»:</b> introduce la clave en el diálogo o asegúrate de que la variable de
entorno esté definida al iniciar kifix. Sin clave, kifix usa automáticamente la IA local.</li>
<li><b>«Límite alcanzado» o error 401/429:</b> comprueba la clave o el saldo, inténtalo más tarde o cambia de
backend.</li>
<li><b>Nombre de modelo desconocido:</b> <i>Obtener modelos …</i> muestra lo que el servicio ofrece actualmente.</li>
</ul>

<h3>Otros</h3>
<ul>
<li><b>«Could not register app ID»</b> al iniciar desde la carpeta de código fuente: inofensivo;
<code>python3 kifix.py --desktop-eintrag</code> crea una entrada de menú.</li>
<li><b>La ventana ha desaparecido:</b> probablemente kifix sigue en la bandeja: haz clic en el icono. Para salir,
Ctrl+Q.</li>
<li><b>sudo no pide contraseña / se queda colgado:</b> activa el modo terminal e introduce la contraseña en el campo bajo
la salida, o instala un programa askpass (p. ej. <code>ksshaskpass</code>).</li>
<li><b>Un programa no funciona bien en kifix</b> (pantalla completa, paginador): usa <i>Abrir en terminal</i>.</li>
<li><b>El historial está vacío:</b> comprueba si la base de datos está disponible (el mensaje aparece en la pestaña
«Historial») y si los ajustes permiten guardar.</li>
</ul>
<p>Más ayuda, código fuente e informes de errores están en el repositorio del proyecto (consulta README).</p>
"""),
]

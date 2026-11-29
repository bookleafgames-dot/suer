# Suer

Simulación psicogeográfica en directo: ocho vecinos de Suer, una ciudad imaginaria del norte de la costa mediterránea, viven una semana real. Caminan, contemplan, conversan, investigan en el archivo del Ateneo, se reúnen en la tertulia del anochecer, escriben su diario y sueñan. Todo queda registrado y se ve en una web con estilo de videojuego antiguo.

- `mundo/`: la ciudad (lugares, personajes, vecinos secundarios, calendario y el fondo del archivo del Ateneo).
- `motor/`: el programa en Python que hace avanzar la ciudad, bloque a bloque. No necesita instalar nada.
- `registro/`: lo que va pasando (`eventos.jsonl`) y el estado de cada personaje (`estado.json`).
- `web/`: el visor.
- `.github/workflows/suer.yml`: los horarios. GitHub lo ejecuta ocho veces al día.

## Puesta en marcha

1. **Sube los archivos** a la raíz del repositorio (`Add file → Upload files`, arrastrando todas las carpetas y archivos). Si la carpeta `.github` no aparece al arrastrar (en Mac está oculta), crea el archivo a mano: `Add file → Create new file`, escribe como nombre `.github/workflows/suer.yml` y pega dentro el contenido de ese archivo.
2. Comprueba en **Settings → Pages** que la fuente sea **GitHub Actions**, y en **Settings → Actions → General** que los permisos de los flujos sean **Read and write**.
3. **Ensayo gratis.** Pestaña **Actions → Suer → Run workflow**, orden `ensayo-gratis`. Simula un día con respuestas inventadas, sin gastar, para comprobar que todo funciona. Al terminar, abre `https://TU-USUARIO.github.io/suer/`.
4. **Ensayo real.** Repite con la orden `ensayo`. Simula un día entero seguido con la IA (aprox. 2–3 $). Lee las conversaciones, los diarios y la tertulia, y dime qué ajustar. Al final escribe también ensayos de prueba, para que veas cómo quedan en la web y en Word.
5. **Lanzamiento.** Orden `iniciar` con la fecha del primer día (mejor un lunes), por ejemplo `2026-12-07`. A partir de ahí GitHub hace avanzar la ciudad solo, a las horas de cada bloque.

## Durante la semana

- La web se actualiza sola después de cada bloque.
- **Susurros**: de 22:00 a 06:00 la web muestra el botón para susurrar. Abre una nota en GitHub titulada «Susurro para …». El motor la recoge esa noche y la cierra.
- **Gasto**: aparece al pie de la web. El motor pasa al modelo barato si llega a 30 $ y se detiene a los 38 $ (`motor/config.py`). El tope de la Consola de Anthropic protege además la clave.
- **Pausar**: Actions → Suer → `···` → *Disable workflow*. Para seguir, *Enable workflow*.
- **Ensayos finales**: la última noche, tras los diarios, cada personaje escribe su ensayo psicogeográfico (900–1.300 palabras) a partir de lo que vivió. Aparecen en la sección «Ensayos de Suer» y se descargan en Word, uno a uno o los ocho juntos. Si quieres que los reescriban, orden `ensayos` (aprox. 0,3 $).
- **Interiores**: toca un edificio en el plano para entrar y ver quién está dentro; con «Seguir a…» la cámara entra y sale con la persona.
- **Visiones**: de vez en cuando, al azar, alguien vive una experiencia visionaria que nadie más percibe (máx. 2 al día, 8 a la semana). Decide luego si la cuenta.
- **Acervo**: `mundo/acervo.json` reúne notas sobre símbolos y tradiciones (redactadas a partir de diccionarios de símbolos y de esoterismo, sin copiar sus textos). Cada personaje sabe las de su linaje; el resto se aprende en la biblioteca del Ateneo o porque alguien lo cuenta. Se ve en la ficha, pestaña «Lo que sabe».
- **Iniciativas**: si les nace, los vecinos pueden proponer y sacar adelante cosas (un pequeño museo, una ruta, una revista…). Cuestan días y apoyos, pueden toparse con problemas o quedarse en nada; si se inauguran en uno de los cuatro locales vacíos, aparecen en el plano con su interior. Sección «Lo que se ha hecho en Suer».
- **Ayer en Suer**: cada noche un cronista resume el día para quien mira (los vecinos no lo leen).
- **Gente nueva**: cada noche la IA decide si aparece alguien en Suer (casi nunca; como mucho 2 en la semana).
- GitHub puede retrasar las ejecuciones programadas en horas de mucha carga; el motor recupera los bloques pendientes en la ejecución siguiente.

## Ajustes

Todo en `motor/config.py`: modelos, topes, número de conversaciones por bloque, umbral de anomalías, ciudad de la que se toma el tiempo real, susurros solo del dueño, etc.

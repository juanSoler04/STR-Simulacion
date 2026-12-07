# Versiones del sistema operativo

Cada PC tiene `version_so` y `actualizacion_automatica`. La vulnerabilidad pertenece al catalogo compartido `modelo.versiones_so`: todas las PCs con la misma version tienen la misma vulnerabilidad.

Al inicio existen v1 vulnerable y v2 segura. Los estados JSON anteriores (`vulnerable`) se convierten en v1 o v2, respectivamente. La configuracion `prob_vulnerabilidad` conserva el sorteo de la version inicial de la red didactica.

Controles de la interfaz (se aplican al reiniciar):

- `prob_vulnerabilidad_so`: probabilidad por tick de que la ultima version segura se vuelva vulnerable; predeterminado 0.02.
- `prob_actualizacion`: probabilidad por tick de actualizar una PC habilitada; predeterminado 0.5.
- `proporcion_actualizacion_automatica`: probabilidad de asignar actualizacion automatica a cada PC al inicio; predeterminado 0.5. Los extremos 0 y 1 desactivan o activan para todas.

Cuando la ultima version es vulnerable, se sortea una unica demora uniforme entera de 1 a 5 ticks para publicar la siguiente version segura. La version recien publicada no se vulnera en su tick de lanzamiento. Las versiones anteriores conservan su vulnerabilidad.

En cada tick se aplican acciones manuales, evolucionan las versiones y se intentan actualizaciones automaticas antes de evaluar propagacion. Solo actualizan automaticamente las PCs disponibles, sin aislamiento y sin cifrado. Las PCs saltan directamente a la ultima version publicada, incluso si ya se volvio vulnerable.

En la pestana Equipo se puede programar una actualizacion manual o alternar la actualizacion automatica de la PC seleccionada para el siguiente tick. Actualizar no elimina infecciones ni descifra archivos. El parcheo defensivo tambien instala la ultima version, sin modificar globalmente una version existente.

API: `modelo.programar(tick, 'actualizar', equipo)` y `modelo.programar(tick, 'actualizacion_automatica', equipo, True)`.

CLI: `--prob-vulnerabilidad-so`, `--prob-actualizacion`, `--proporcion-actualizacion-automatica`. Los mismos parametros estan disponibles en campanas y se incluyen en la configuracion exportada. Historia y eventos registran versiones, vulnerabilidades, lanzamientos y actualizaciones; los sorteos son reproducibles por semilla.

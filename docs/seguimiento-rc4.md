# Seguimiento de JARVIS 0.6.5-rc.4

Punto de partida: rc.3 publicada y revisión documental posterior en la rama de desarrollo. Las pruebas del propietario validaron Epic (Rocket League y Fortnite), Steam, PWA y rechazo de órdenes ajenas en el caso probado con Discord. La conversación simultánea y el movimiento entre monitores fueron parciales. Se observaron activaciones accidentales, falta de reconocimiento natural y pérdida de la segunda parte de una orden. HoYoPlay con UAC queda pendiente de validar.

## Seguridad y activación

- La normalización convertía una negación deliberada en texto vacío. El analizador conserva la negación como intención sin efectos y reconoce la cancelación explícita. El historial conserva las palabras originales.
- El detector requiere voz al comienzo de la intervención y una duración mínima y máxima para las variantes fonéticas principales. La causa acústica exacta de las activaciones físicas sigue sin determinarse. Una activación sin orden ya no cuenta como fallo del dispositivo.
- Quedan por comprobar falsos positivos y negativos con voces reales, Discord y altavoces.

## Videojuegos y launchers

- Riot: una instalación asociada a su cliente en los metadatos locales puede abrir la página del producto correcto. Se usa primero el acceso directo del juego. [Riot explica](https://support.riotgames.com/en-us/riot/client/riot-client-faq) que puede requerir pulsar Jugar; el proceso del cliente no verifica el arranque.
- HoYoPlay: se distingue un acceso con argumentos de producto de uno genérico. En ausencia de una vía específica se conserva el cliente registrado y la indicación de pulsar Jugar. No se ha validado una API pública de HoYoPlay que inicie los juegos sin esa interacción.
- Si el cliente genérico, el juego o su proceso de inicio ya están activos, se evita una segunda solicitud. El juego dispone de hasta 60 segundos para presentar su ventana, con margen adicional si se detecta un arranque tardío.
- El cierre automático sigue condicionado a pruebas positivas de ausencia de descargas, instalaciones, otros juegos y operaciones. Los clientes sin señal fiable se conservan abiertos.

## UAC y foco

- Windows documenta el error 5 al bloquear WM_CLOSE por UIPI. En la RC4 se consulta el token del propietario de la ventana si es legible y se diferencia elevación confirmada de permisos desconocidos. La elevación física de esa instancia de HoYoPlay sigue pendiente de medir.
- Los juegos piden apertura sin activación a Windows. Es una preferencia que el proveedor puede ignorar. Un diálogo UAC o una pantalla de autenticación requiere intervención del usuario. Se informa si Windows deniega el acceso o se cancela el consentimiento.
- Se evaluó un ejecutor elevado de uso puntual. Por ahora el cierre manual desde la aplicación elevada cubre el caso sin introducir un proceso adicional ni una vía de elevación por voz.

## Órdenes naturales y nombres extranjeros

- La interpretación ya reconocía «quítame» si llegaba bien transcrito. Se cubren formas coloquiales cercanas sin convertir sustantivos de aplicación en verbos. No se determinó cómo se transcribió el fallo físico.
- Las gramáticas dinámicas de Vosk no añaden palabras fuera de su diccionario acústico. Si ya está instalado el modelo inglés local, una segunda lectura de la parte pronunciada como nombre puede añadir candidatos para «abre» en español. Se usa únicamente con una intención inequívoca, aplica un mínimo de similitud acústico-textual y obliga a confirmar coincidencias aproximadas. Si falta el modelo o los tiempos de palabra, sigue funcionando la resolución española.
- Se mantiene el motor base que dio mejor resultado en rc.3. Falta repetir con hablantes reales, acento andaluz y la RX 7700 XT.

## Llamadas y voz simultánea

- Se compara el medidor de salida con el intervalo de palabras que reconoce el motor. Antes, había una ventana fija y un pico de audio anterior podía penalizar otra intervención. La señal de salida se anota por separado de activación, confianza, biometría e intención en el diagnóstico local.
- Microsoft ofrece WASAPI loopback como referencia PCM para AEC y una interfaz de AEC cuando el endpoint y el controlador la soportan. Sin validar sincronía, doble habla y latencia con micrófonos reales, esta revisión conserva el medidor de nivel y la captura compartida. No cambia dispositivos de Discord ni añade una captura de audio de salida.
- Quedan por medir reconocimiento propio durante la doble habla, activaciones accidentales y órdenes ajenas con auriculares y altavoces.

## Ventanas gestionables

La enumeración original solo exigía WS_VISIBLE y título. Ahora examina DWM, estilos de ventana auxiliar y sin activación, propietario visible y área interactiva. Conserva las ventanas minimizadas y las ventanas independientes de una misma aplicación. El catálogo instalado se descubre por separado y el seguimiento de procesos aún puede observar juegos que todavía no tienen ventana. Pendiente comparar las ventanas reales de Configuración y entrada de texto con Alt+Tab.

## Pantallas

El analizador confundía una dirección del monitor con una posición de ventana. «Monitor de arriba» ahora usa la geometría relativa al monitor de la ventana. «Parte de arriba del monitor» usa la mitad superior del monitor actual. Se consultan coordenadas, áreas de trabajo, DPI e identificadores del dispositivo cuando están disponibles, con EDID opcional. Desde la bandeja se puede ver la distribución y asignar alias locales por identificador. Los modos clonados o controladores que no exponen una identidad única pueden limitar la asignación de alias. Pendiente validar el equipo de tres monitores, escalados distintos y reconexiones.

## Órdenes compuestas

Una orden con dos acciones identificables se rechaza completa, por escrito o por voz, y pide una por turno. «Y» por sí sola sigue siendo válida en nombres y en el comando de cierre con launcher asociado. El soporte de ejecución por lotes queda para automatizaciones, donde cada acción podrá confirmar permisos y resultados por separado. La detección depende de que la transcripción conserve la segunda acción, y se comprobará físicamente junto con el historial.

## Validación física prioritaria

1. Desde rc.3, busca rc.4 en Experimental y comprueba que las preferencias y el perfil Libertad siguen activos tras reiniciar.
2. En Discord, prueba conversación propia y órdenes ajenas con auriculares y altavoces. Anota por separado activación inesperada, transcripción, autorización y ejecución.
3. Comprueba Valorant, Honkai: Star Rail y Genshin Impact con el cliente abierto y cerrado. Verifica el proceso real, el caso que exige Jugar y el mensaje al cancelar UAC o cerrar un cliente elevado. Repite Epic, Steam y la PWA como regresión.
4. Prueba «monitor de arriba», «parte de arriba del monitor», «monitor principal» y un alias de cada ASUS. Compara la lista con Alt+Tab antes y después de minimizar y desconectar una pantalla.
5. Prueba «quítame Spotify», nombres ingleses, una negación y una orden compuesta. Comprueba en el historial qué palabras entendió JARVIS. Si falta la segunda acción en la transcripción, registra la diferencia como fallo acústico.

## Validación automatizada

Linux con Python 3.12 y ambos modelos locales: 149 pruebas descubiertas, 133 aprobadas y 16 omitidas por plataforma. La comparación reproducible de PocketSphinx y Vosk obtuvo 8/10 en ambas candidatas; sigue pendiente medir hablantes reales y GPU. [Datos y condiciones](evaluacion-motores.md)

La primera ejecución de Windows pasó 141 pruebas y empaquetado. El banco de actualización falló al importar el código del actualizador rc.3 sin __file__; se ajustó la prueba para reproducir la carga de un módulo real.

La [ejecución definitiva de Windows](https://github.com/GTAlex1/Jarvis/actions/runs/46198778003) superó 141 pruebas y 8 pruebas del ejecutable. Incluye el reemplazo y reinicio desde rc.3, el arranque del ejecutable empaquetado, la restauración por fallo y la comprobación de la huella publicada. [Candidata experimental](https://github.com/GTAlex1/Jarvis/releases/tag/v0.6.5-rc.4)

La segunda lectura opcional devolvió Firefox en un clip sintético aislado. En Linux tardó 27 ms con el modelo cargado; la carga inicial de esa ejecución tardó 1.427 ms. Esta comprobación no estima la precisión física con habla mixta.

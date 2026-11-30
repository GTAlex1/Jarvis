# JARVIS para Windows

JARVIS se queda en la bandeja del sistema y controla ventanas, aplicaciones y funciones de Windows con órdenes en español. Puedes escribirlas en el panel o activar el reconocimiento de voz local.

## Descargar y abrir

1. Descarga `JARVIS.exe` desde [GitHub Releases](https://github.com/GTAlex1/Jarvis/releases).
2. Abre el ejecutable. La X oculta el panel y **Salir de JARVIS**, en la bandeja, cierra el programa por completo.
3. Si quieres que arranque al iniciar sesión, marca **Iniciar con Windows** en la bandeja.

## Activación por voz

1. En **Ajustes de voz**, elige tu micrófono y activa **Escucha permanente**. Comprueba que **Micrófono** también esté marcado en la bandeja.
2. Con el panel abierto u oculto, di «Jarvis, abre Spotify». También puedes decir «Jarvis», hacer una pausa y dar la orden dentro de los seis segundos siguientes.
3. JARVIS ejecuta el comando, responde con una voz instalada en Windows y vuelve a esperar. Puedes cambiar la voz, el volumen y la sensibilidad de activación en los ajustes.

El estado aparece en el panel y al pasar el ratón sobre el icono de la bandeja. Los modelos incluidos trabajan localmente. El audio se procesa en memoria y la entrada se descarta durante las respuestas de JARVIS. Puedes desactivar la escucha desde la bandeja y seguir usando el panel.

## Voz y seguridad en 0.6.4.2

**Perfiles de voz** permite comprobar muestras, repetir una grabación, renovar el perfil y exportar un diagnóstico sin audio ni firmas. La verificación distingue muestras cortas, ruido, saturación y voces que no coinciden. Si pide más voz, repite la orden en una frase completa.

En **Seguridad y permisos** elige Libertad, Equilibrado, Estricto o Personalizado y configura **Verificar el hablante** por separado. Libertad permite las operaciones habituales sin introducir códigos. Equilibrado solicita confirmación verbal para las acciones intermedias. Puedes decir «cancela» durante la cuenta atrás de apagado o reinicio. Desmarca **Micrófono** en la bandeja para pausar la escucha.

**Adaptación de voz**, en la bandeja, permite guardar y editar pronunciaciones alternativas sin registrar audio, así como desactivarlas o borrarlas. El diagnóstico distingue activación, transcripción, autorización y ejecución. Puedes activar el asistente con «Jarvis, ayuda» o dar la orden tras una pausa.

0.6.4.2 se publica para validación interna. Desde 0.6.4.1 usa **Actualizar y reiniciar**. Si usas 0.6.4 o anterior, cierra el programa y reemplaza JARVIS.exe una vez. [Actualización y configuración](https://github.com/GTAlex1/Jarvis#actualizaciones) · [Pruebas físicas](https://github.com/GTAlex1/Jarvis/blob/main/Guia.md#comprobaciones-físicas-de-0642)

## Conversar sin abrir el panel

Di «Jarvis, ayuda» y responde «ventanas» cuando te pregunte. Puedes decir «continúa», «repite», «dame más detalles», «sí», «no» o «cancela». Las respuestas largas se pueden escuchar en partes. Si hay más de una coincidencia para una ventana o aplicación, JARVIS te pregunta cuál quieres.

Mientras habla, puedes decir «Jarvis, para» o elegir **Detener respuesta de voz** en la bandeja. **Ajustes de voz** permite cambiar el tiempo de seguimiento, la duración del contexto y el detalle de las respuestas. La voz y los comandos se procesan localmente.

## Probar un micrófono

En **Ajustes de voz** elige el micrófono y la **Interfaz de captura** por separado. **Automática** prueba rutas compatibles. El menú ofrece **MME**, **DirectSound**, **WASAPI** y **ASIO** cuando están disponibles para el micrófono elegido. Con **Predeterminado de Windows** y MME o DirectSound se pueden usar los asignadores de Windows.

Pulsa **Probar micrófono** y di «abre Spotify». La prueba separa señal, voz y palabras y muestra la transcripción en directo. En modo automático repite la frase si cambia la ruta que muestra el medidor. Puedes hacer la prueba con **Escucha permanente** desactivada.

Si necesitas distinguir problemas del controlador y del reconocimiento, abre `%LOCALAPPDATA%\JARVIS\voz.log`. Consulta las [pruebas físicas de la guía](https://github.com/GTAlex1/Jarvis/blob/main/Guia.md#pruebas-con-tu-micrófono) y la [hoja de ruta](https://github.com/GTAlex1/Jarvis/blob/main/ROADMAP.md).

## Catálogo de aplicaciones y videojuegos

La candidata **0.6.5-rc.5** conserva un catálogo de Windows, tiendas, accesos locales y carpetas portables. Di `actualiza aplicaciones` tras instalar un programa o configura una carpeta desde la bandeja. Si el launcher requiere pulsar **Jugar**, JARVIS deja el arranque del juego sin confirmar. Si hay varias coincidencias, puedes elegir una por nombre o número.

Consulta la [cobertura y restricciones por proveedor](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/docs/catalogo-aplicaciones.md) y la [lista de pruebas físicas](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/Guia.md#validación-física-de-065).

## Cambios y comprobaciones de rc.2

JARVIS relaciona las PWA con su ventana y muestra nombres comerciales como **Epic Games** en las confirmaciones. El juego puede seguir arrancando mientras usas otros comandos. Di «estado del arranque» para consultar el resultado.

La bandeja permite cambiar entre reconocimiento local en español e inglés. Los nombres extranjeros dentro de una orden española reciben sugerencias contextuales. Puedes guardar voluntariamente una corrección desde la bandeja. La X oculta JARVIS. Para liberar el micrófono y terminar la sesión, elige **Salir completamente**.

[Comandos y pruebas físicas](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/Guia.md#comprobaciones-físicas-de-065-rc2) · [Iconos y sustitución de instancias](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/docs/bandeja.md)

## Canal experimental y cierres en rc.3

[Descarga inicial de rc.3](https://github.com/GTAlex1/Jarvis/releases/tag/v0.6.5-rc.3). Después activa **Canal experimental** en la bandeja para recibir otras candidatas. JARVIS separa lo transcrito del destino confirmado. También vigila el cierre de juegos y deja el launcher abierto si no puede confirmar que está libre.

[Canales, privacidad y validación](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/Guia.md#comprobaciones-físicas-de-065-rc3)

## Órdenes y atajos

| Orden | Resultado |
| --- | --- |
| `abre VSCode` | Resuelve Visual Studio Code en el catálogo y comprueba evidencia del arranque. |
| `minimiza Chrome` | Minimiza las ventanas abiertas de Chrome. |
| `aplicaciones` | Lista las entradas del catálogo. Usa `actualiza aplicaciones` para forzar una actualización. |
| `VSCode izquierda` o `vscode izquieda` | Coloca VS Code en la mitad izquierda. |
| `Visual Studio Code pantalla completa` | Maximiza VS Code. |
| `Chrome derecha monitor 2` | Coloca Chrome en la mitad derecha del monitor 2. |
| `maximiza el Explorador en la pantalla 2` | Maximiza el Explorador en el monitor 2. |

**Pantallas** muestra los identificadores. Si omites el monitor, se usa el principal. **Ventanas** lista los programas y títulos visibles. Si hay varias coincidencias, usa un título más específico.

La [guía de desarrollo](https://github.com/GTAlex1/Jarvis/blob/main/Guia.md) explica las pruebas automáticas y qué comprobar con tu micrófono. El [README](https://github.com/GTAlex1/Jarvis#readme) incluye la lista completa de comandos y cómo probar el código fuente.

Consulta el [historial de cambios](https://github.com/GTAlex1/Jarvis/blob/main/CHANGELOG.md) y la [hoja de ruta de Nexora e Insider](https://github.com/GTAlex1/Jarvis/blob/main/ROADMAP.md).

En rc.4, el comando **pantallas** lista los monitores actuales. La bandeja permite ver su distribución y asignarles alias. Usa «monitor de arriba» para cambiar de pantalla y «parte de arriba del monitor» para posicionar una ventana en la mitad superior. La aplicación reconoce prohibiciones y pide dividir las órdenes compuestas. [Pruebas pendientes de rc.4](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/docs/seguimiento-rc4.md)

En rc.5 las órdenes compuestas se rechazan completas. La bandeja incluye evaluación local de voz y una vista de pantallas. «Monitor de arriba» se refiere a una pantalla encima de la principal; «mitad superior del monitor actual» actúa dentro de la pantalla de la ventana. [Seguimiento de rc.5](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/docs/seguimiento-rc5.md)

El [mapa de arquitectura](https://github.com/GTAlex1/Jarvis/blob/dev/0.6.5-universal-apps/docs/arquitectura.md) indica dónde están el código, las pruebas y la compilación de desarrollo.

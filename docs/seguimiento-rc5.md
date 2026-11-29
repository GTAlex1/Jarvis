# Seguimiento de JARVIS 0.6.5-rc.5

Base: rc.4 en la rama de desarrollo. El propietario registró 6 comprobaciones correctas, 6 parciales, 6 fallidas y 1 pendiente. Funcionaron actualización, persistencia, UAC de HoYoPlay, algunas variantes, alias de pantallas y negaciones básicas. Quedaron fallos de lanzamiento directo, nombres extranjeros, regiones y monitores relativos. Las activaciones, Discord, seguridad acústica, órdenes compuestas e historial tuvieron resultados parciales, al igual que la comprobación conjunta de Epic, Steam y PWA. Sigue pendiente comparar ventanas gestionables con Alt+Tab.

## Semántica y seguridad del verbo

La lista de verbos secundarios de rc.4 omitía «cierre». El segundo fragmento llegaba al catálogo como parte del nombre de la aplicación. La versión nueva comparte el léxico entre la normalización y la detección de límites de cláusula, tanto por voz como por teclado. Detecta peticiones compuestas completas o con una segunda acción incompleta y no ejecuta ninguna. Una negación mantiene el veto. Al responder, una segmentación como «No cierre se Spotify» omite el clítico espurio sin ejecutar ni alterar Spotify.

Vosk entrega confianza por palabra. Antes se usaba solo la media de la frase para estas acciones. Ahora se evalúa el verbo de apertura o cierre por separado. Si la evidencia es insuficiente, se pide una orden explícita nueva; un «sí» no concede permiso. En una banda intermedia se revisan también hipótesis alternativas sobre el audio en memoria, antes de resolver el nombre. Una alternativa contradictoria o una recuperación por gramática restringida no autoriza abrir o cerrar.

## Evaluación acústica local

La bandeja incluye «Evaluar motores de voz…». Pausa la escucha permanente, escribe una referencia y graba una orden. La ventana mide errores por palabra, intención, destino, acciones opuestas, mediana y percentil 95. La misma captura se usa para Vosk y, si el usuario elige dos archivos locales, whisper.cpp CPU o Vulkan. Nunca ejecuta la orden. La comparación mantiene las capturas en memoria; whisper.cpp usa un WAV temporal que se elimina tras la llamada normal. La opción no descarga modelos ni comparte resultados.

## Destinos en otros idiomas

La búsqueda contextual compara variantes aproximadas exclusivamente después de identificar el operador. Si está instalado el modelo inglés, se analiza solo el tramo del nombre, con una pasada libre y otra de candidatos. Una coincidencia alternativa requiere confirmación, incluso si hay una sola aplicación. Una palabra insegura exige confirmación aunque el texto coincida exactamente con el catálogo. Las transcripciones físicas publicadas se reproducen como entradas sintéticas de texto; comprobar que el micrófono entrega esos nombres sigue pendiente.

## Discord y audio de teléfonos

Una variante débil de activación se descarta si coincide con reproducción. Con biometría desactivada, una orden que cambia el escritorio o una confirmación verbal durante reproducción medida pide una intervención nueva, incluso si la transcripción es clara. Apagado y reinicio conservan un control local por botón si la biometría está desactivada y el perfil solo pedía confirmación verbal o ninguna. No se imponen códigos para las acciones habituales.

WASAPI loopback puede entregar una referencia sincronizable del sonido reproducido por el PC. La cancelación de eco necesita medir retardo y doble habla, y una referencia de Windows no contiene el sonido acústico de otro dispositivo. Se mantiene la captura compartida, sin modificar Discord ni abrir un flujo loopback. Otras voces y un teléfono siguen pudiendo activar el detector, especialmente con biometría desactivada. Los niveles de salida son indicios, no prueba de origen ni de identidad.

## Pantallas

En rc.4 «arriba» tomaba como referencia la ventana. Si Discord estaba en el monitor derecho y la pantalla superior solo cubría la principal, no existía un monitor directamente encima de Discord. La frase sin calificador se refiere ahora a la pantalla principal. «Monitor de arriba del monitor actual» toma como referencia la ventana. «Mitad superior del monitor actual» es una región en esa misma pantalla. La dirección se comprueba con bordes y solapamiento, sin elegir una diagonal arbitraria. JARVIS informa del rectángulo real tras mover o maximizar. Se conservan mapa y alias.

## Videojuegos

El FAQ oficial de Riot confirma que los accesos de escritorio abren primero la ficha del juego y requieren pulsar **Jugar**. La ruta registrada de producto sigue usando Riot Client y comunica desde el primer mensaje la intervención necesaria. Para HoYoPlay se conserva la entrada de escritorio del producto que haya creado el cliente; JARVIS verifica que no haya cambiado a una entrada genérica desde la indexación. Si solo hay acceso genérico se indica «Jugar» desde el primer mensaje. El proceso real del juego, no el cliente, es la comprobación del arranque. No se encontró una vía documentada y verificada que permita omitir esos pasos en el equipo de pruebas.

Fuentes: [Riot Client FAQ](https://support.riotgames.com/en-us/riot/client/riot-client-faq), [ayuda de HoYoPlay](https://support.hoyoverse.com/hc/en-us/articles/52362516439577-What-should-I-do-if-I-encounter-issues-with-the-HoYoPlay-launcher).

## Historial y diagnóstico

La sesión muestra la voz original, texto normalizado cuando difiere, cada intención detectada, candidatos y destino confirmado. Una negación o petición compuesta genera un resultado sin ejecución; se indica el rechazo de verbos ambiguos. El seguimiento distingue un arranque verificado de una solicitud al cliente. El diagnóstico exportable conserva etapas y categorías sin transcripciones, grabaciones ni firmas biométricas.

## Protocolo físico de rc.5

1. Actualiza desde rc.4 en Experimental y comprueba canal, micrófono, ajustes, perfil Libertad y biometría.
2. Escribe y di «abre la calculadora y cierre Spotify», «cierra Spotify y abre» y «no cierre se Spotify». Verifica que no cambia ninguna app y que el historial distingue las acciones. Si una elección de verbo es incierta, un «sí» no debe ejecutar la orden.
3. Usa el laboratorio de voz con los siete nombres del informe y repite cada uno con abrir y cerrar, habla natural y a velocidad normal. Conserva las grabaciones localmente si decides hacerlas con otra herramienta; comparte solo resultados o transcripciones que elijas.
4. En Discord, con auriculares y luego altavoces, prueba tu voz, otra persona y un vídeo desde el teléfono. Registra por separado activación, transcripción, autorización y ejecución. Comprueba el caso con biometría activada y desactivada solo con acciones inocuas. Verifica que apagar o reiniciar sin biometría exige confirmación local.
5. Desde la pantalla derecha, prueba «monitor de arriba», «monitor de arriba del monitor actual», «mitad superior del monitor actual» y un alias. Coteja el rectángulo reportado y las ventanas en Alt+Tab.
6. Comprueba Valorant, Genshin y Honkai con y sin el cliente abierto. Anota cuándo requiere pulsar **Jugar** y cuándo se confirma el proceso real. Repite Epic, Steam y la PWA; comprueba UAC y que las descargas del launcher se conservan.

## Resultados automatizados

Linux con modelos locales: **144 aprobadas y 17 omitidas por plataforma**, más ocho comprobaciones del motor con audio sintético. Windows: **152 pruebas y 9 pruebas del ejecutable aprobadas**, incluida sustitución desde rc.4 y restauración. El laboratorio se abrió desde el ejecutable empaquetado. [Workflow](https://github.com/GTAlex1/Jarvis/actions/runs/46204216367) · [Prerelease](https://github.com/GTAlex1/Jarvis/releases/tag/v0.6.5-rc.5)

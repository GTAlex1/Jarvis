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

# Arquitectura de JARVIS

## Directorios

~~~text
Jarvis/
├── .github/workflows/      CI de Windows y publicación manual desde main
├── src/jarvis/
│   ├── applications/       Catálogo, proveedores, lanzamiento y ciclo de vida
│   ├── commands/           Léxico, normalización y análisis de comandos
│   ├── core/               Sesión, ejecución, diálogo y preferencias
│   ├── security/           Políticas, autorizaciones y biometría
│   ├── ui/                 Panel, diálogos y apariencia de la bandeja
│   ├── updates/            Versiones, instalación y recuperación
│   ├── voice/              Captura, reconocimiento, diagnóstico y síntesis
│   └── windows/            Adaptadores nativos de Windows
├── assets/                 Diccionarios, modelos locales, iconos y política de versiones
├── docs/                   Guías temáticas y contenido de la wiki
├── scripts/                Lanzador de Windows, dependencias fijadas y compilación
├── tests/                  Suite automatizada y corpus de audio sintético
├── tools/                  Preparación de modelos, recursos y mediciones
├── .gitignore
├── AGENTS.md
├── CHANGELOG.md
├── Guia.md
├── README.md
├── ROADMAP.md
├── jarvis_gui.py
└── pyproject.toml
~~~

Antes de la reorganización, 73 archivos versionados ocupaban la raíz, entre ellos 48 módulos de la aplicación, 15 módulos de pruebas y cuatro herramientas o scripts. Se trasladaron 67 archivos sin modificar su contenido en el primer commit. La raíz queda con ocho archivos versionados. Las licencias de dependencias y modelos mantienen sus ubicaciones. El repositorio de partida carecía de una licencia general declarada.

## Responsabilidades

| Paquete | Módulos y función |
| --- | --- |
| `jarvis` | `__main__` selecciona interfaz o consola. `paths` resuelve la raíz del proyecto, el lanzador de origen y los recursos empaquetados. |
| `applications` | `catalog` indexa y resuelve destinos, `game_providers` lee los catálogos de las plataformas, `launch` verifica el arranque y `lifecycle` comprueba el cierre. |
| `commands` | `words` reúne variantes verbales, `language` normaliza texto y compara fonética, `parser` extrae intención y argumentos y calcula posiciones. |
| `core` | `assistant` serializa las órdenes, `resident` coordina bandeja, voz y actualización, `dialogue` gestiona aclaraciones y seguimiento, `preferences` accede al registro del usuario y `monitors` resuelve la geometría de pantallas. |
| `security` | `authorization` representa solicitudes y confirmaciones, `permissions` define categorías y perfiles, `speakers` valida firmas y `biometric_audio` extrae y contrasta muestras. |
| `ui` | `gui` presenta el panel. `adaptation_dialog`, `display_dialog`, `security_dialog` y `speaker_dialog` presentan ajustes locales. `tray_theme` asocia iconos a estados. |
| `updates` | `updater` descubre versiones, comprueba integridad y coordina el reemplazo, el recibo de arranque y la recuperación. |
| `voice` | `audio_input` abre el micrófono, `pcm_resample` normaliza PCM, `call_audio` evalúa reproducción simultánea y `wake_word` detecta «Jarvis». `recognition` transcribe, `english_voice` instala y carga el modelo opcional y `intent`, `context` y `adaptation` verifican verbo y destino. |
| `voice`, sesión y diagnóstico | `service` coordina la sesión, `audio` sintetiza, `speech_cancel` detecta interrupciones, `diagnostics` registra etapas y `probe` prueba el ejecutable. `lab` coordina la evaluación local y `whisper` invoca el binario opcional con la misma captura. |
| `windows` | `desktop` conecta el ejecutor y la consola con Win32. `actions` implementa operaciones del sistema. `catalog`, `instances`, `appid` y `visibility` examinan aplicaciones, procesos y ventanas. `monitors` consulta Windows y EDID, `audio` obtiene endpoints, `protection` cifra con DPAPI y `tray` gestiona icono, mensajes e instancia única. |

## Dependencias y recorrido de una orden

- La interfaz y el servicio de voz envían las órdenes al asistente. La voz pasa primero por captura, activación, transcripción y verificación del hablante. El intérprete valida intención y argumento antes de buscar destinos.
- El asistente serializa el trabajo. El catálogo resuelve el destino y el motor de permisos aplica la política. Si se requiere una confirmación, el diálogo la vincula a una acción concreta.
- El adaptador de escritorio ejecuta la acción. El catálogo y el seguimiento comprueban el resultado cuando Windows permite observarlo. El residente entrega el resultado al panel, al historial de sesión y a la síntesis cuando corresponde.
- Los recursos se consultan mediante `jarvis.paths`. En origen, `assets/` se encuentra en la raíz del checkout. PyInstaller conserva esa estructura al extraer el ejecutable. Los modelos principales y el icono se leen desde ahí.
- El código inicial carecía de ciclos de importación de nivel superior. Las relaciones diferidas entre analizador y normalizador, asistente y escritorio, y catálogo, proveedores y preferencias se conservan como importaciones locales. Los paquetes no realizan inicialización nativa en `__init__.py`.
- El actualizador conserva la ruta de política del repositorio, el nombre del recurso `JARVIS.exe` y el protocolo de arranque y restauración. En CI, el código de las versiones etiquetadas se lee desde su ruta histórica `updater.py` dentro de Git.

## Herramientas

- `prepare_voice_model.py` verifica y extrae los dos modelos principales. `windows_version.py` construye los metadatos del ejecutable. `build_tray_icons.py` regenera los recursos de la bandeja. `benchmark_voice.py` reproduce el corpus y las comparaciones locales.
- `scripts/Build-Jarvis.ps1` reúne la receta de PyInstaller. `scripts/Abrir-Jarvis.cmd` abre la aplicación desde Windows.

## Desarrollo y compilación

Instala la copia de trabajo en modo editable. El binario de distribución lo genera PyInstaller.

~~~powershell
python -m pip install -e . -r scripts/requirements-voice.txt pyinstaller==6.16.0
python -m tools.prepare_voice_model
python -m jarvis
~~~

El lanzador `python jarvis_gui.py` sigue disponible para las entradas de inicio ya guardadas y para iniciar desde el checkout sin instalar el paquete en modo editable. También puedes usar `scripts/Abrir-Jarvis.cmd`. La consola utiliza `python -m jarvis --console`. El banco reproducible utiliza `python -m tools.benchmark_voice` y acepta `--source` para revisiones archivadas.

En Windows, ejecuta `./scripts/Build-Jarvis.ps1` desde PowerShell. El script compartido con CI genera `dist/JARVIS.exe` con los mismos iconos, modelos y bibliotecas nativas. Comprueba la versión y el máximo de descarga del actualizador. Ejecuta `python -m unittest discover` para reproducir la suite desde la raíz. Las pruebas de sustitución necesitan el ejecutable en `dist/`. CI proporciona además los binarios etiquetados y ejecuta esas pruebas por separado.

La compilación de esta rama solo se distribuye como artefacto de CI. El entorno de pruebas coloca el binario reorganizado en una ruta temporal y ejecuta allí el instalador de RC5 para comprobar sustitución, reinicio y recuperación. Las rutas de persistencia siguen siendo las del usuario de Windows, entre ellas `HKCU\Software\JARVIS` y `%LOCALAPPDATA%\JARVIS`. El historial visible sigue siendo de sesión.

## Incorporar módulos

- Añade código al paquete responsable y coloca cada acceso al sistema en su adaptador. Evita registrar dependencias o acciones al importar un módulo.
- Mantén análisis, identificación de destinos, permisos y ejecución como pasos separados. Reutiliza las decisiones de permisos y las comprobaciones de resultados existentes.
- Añade recursos empaquetados a `assets/` y resuélvelos desde `jarvis.paths`. Mantén los datos del usuario fuera del checkout y conserva sus claves y formatos al actualizar.
- Usa `tests/` para pruebas, `tools/` para preparadores y mediciones y `scripts/` para los puntos de entrada de desarrollo o compilación. Deja en la raíz los documentos principales y los archivos requeridos por Git, el empaquetado o el sistema.

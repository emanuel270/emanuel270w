# Bedrock Seed Explorer (estimador)

Aplicación de escritorio para Windows 10/11, implementada en Python y Tkinter. Incluye una búsqueda paralela por lotes, puntuación y exportación CSV, un mapa isométrico manipulable y acciones para copiar una seed y preparar un comando `/tp`.

## Limitación importante

Esta versión **no implementa ni reproduce la generación de Minecraft Bedrock 1.21+**. No hay un motor verificado de biomas, aldeas, herrerías ni spawn: las coincidencias, coordenadas, puntuaciones, biomas y alturas son sintéticos/heurísticos. No se debe interpretar un resultado como una seed que tenga una aldea o herrería real. Verifica cada seed creando el mundo en Minecraft.

Del mismo modo, el programa no alcanza ni promete trillones de seeds por segundo. Utiliza procesos de CPU para aprovechar varios núcleos, pero Python, el filtrado y el hardware disponible limitan la velocidad. SIMD/GPU no están implementados. El objetivo es una base funcional para explorar la interfaz y, en el futuro, conectar un motor de generación Bedrock validado.

## Ejecutar desde el código

1. Instala Python 3.10 o posterior para Windows y activa la opción de añadirlo al `PATH`.
2. Descarga o clona este proyecto y abre una terminal en su carpeta.
3. (Opcional) Crea un entorno: `py -m venv .venv` y actívalo con `.venv\Scripts\activate`.
4. Ejecuta `py app.py`.

Tkinter forma parte de la distribución estándar de Python para Windows.

## Crear el instalador `.exe` en Windows 10/11

La forma más sencilla en Windows es instalar Python 3.10+ de 64 bits, [Inno Setup 6](https://jrsoftware.org/isdl.php) y Microsoft Edge WebView2 Runtime, y luego hacer doble clic en `build_windows.bat`. (WebView2 suele estar instalado con Microsoft Edge en Windows 10/11.) El script crea un entorno virtual, genera los iconos a partir del logo incluido, instala PyInstaller y empaqueta la app en un único ejecutable dentro de `dist\BedrockSeedExplorer-Setup.exe`. La app incluye el logo y botones visualmente renovados. Al terminar la instalación, se inicia la app directamente; también queda disponible desde un acceso en Inicio y, opcionalmente, desde el escritorio.

También puedes compilar manualmente en Windows (PyInstaller no genera un ejecutable Windows al ejecutarse en Linux/macOS):

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python tools\make_icon.py
pyinstaller --noconfirm --clean --onefile --windowed --collect-all webview --collect-all pythonnet --collect-all clr_loader --icon=assets\app.ico --add-data "assets\app.ico;assets" --add-data "assets\logo.png;assets" --name BedrockSeedExplorer app.py
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" setup.iss
```

El instalador final queda en `dist\BedrockSeedExplorer-Setup.exe`. Distribuye ese instalador; tras instalar, usa el acceso directo en Inicio o escritorio para abrir la app.

El workflow de GitHub Actions `.github/workflows/build-windows.yml` compila y publica el instalador como artefacto descargable en cada ejecución manual. Al publicar una etiqueta `v*`, también lo adjunta automáticamente al GitHub Release correspondiente.

La app incluye accesos a [mi aplicación web](https://emanuel270.github.io/), su [repositorio](https://github.com/emanuel270/emanuel270.github.io) y el [canal de YouTube fxbys](https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig).

### Chunkbase

Selecciona una seed y pulsa **Chunkbase WebView2** para abrir Seed Map en una ventana WebView2 propia con la seed Bedrock y las coordenadas propuestas. La ventana se ejecuta en un proceso separado para convivir con la interfaz Tkinter.

Chunkbase bloquea la inserción del sitio en un panel y no ofrece una API pública de verificación integrada aquí. El visor facilita la comprobación manual, pero no confirma desde la app que exista la estructura ni que la aldea tenga herrería. El visor 3D de la app continúa siendo una visualización sintética independiente; no se presenta como mapa 3D generado por Chunkbase.

## Uso

- Indica seed inicial, cantidad y radio de búsqueda; pulsa **Buscar**. El proceso usa varios núcleos y permite pausar, reanudar o detener.
- Selecciona una fila para visualizar el terreno sintético. Arrastra para rotar, arrastra con el botón derecho para desplazar y usa la rueda para acercar/alejar.
- La lista muestra las 2.000 mejores estimaciones encontradas y la velocidad aproximada de búsqueda; **Exportar CSV** exporta esa misma lista.
- **Copiar seed** copia el valor seleccionado. **Probar en Minecraft** también copia la seed y presenta un `/tp @s X 100 Z` para pegar en el juego. La coordenada se genera de manera heurística y puede no corresponder a una aldea real.

Las columnas con asterisco y los marcadores del mapa son estimaciones, no resultados contrastados con Bedrock.
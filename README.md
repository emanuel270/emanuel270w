# BedrockSeed2D

Aplicación de escritorio para buscar seeds de Minecraft Bedrock con
`cubiomes-bedrock`, filtrar por biomas y estructuras y explorar un mapa 2D
interactivo.

## Funciones

- Escanea rangos consecutivos de seeds de 64 bits. La búsqueda se reparte entre
  procesos locales y el motor C/C++.
- Los biomas seleccionados usan condición **cualquiera** y las estructuras
  seleccionadas deben aparecer **todas** dentro del radio.
- Cada seed presenta un candidato viable por cada tipo de estructura
  seleccionado. El mapa dibuja un marcador por tipo y al pasar sobre él muestra
  su nombre, coordenadas y distancia al centro; el CSV exporta una fila por
  candidato.
- El filtro de biomas permite elegir el muestreo 1:16, 1:64 o 1:256. Un muestreo
  más fino puede detectar biomas pequeños, pero tarda más.
- El mapa 2D muestra los biomas por color, leyenda y un marcador con nombre,
  coordenadas y distancia al centro. Permite arrastrar, acercar/alejar y
  consultar una celda; la cuadrícula se rasteriza una vez por mapa.
- La búsqueda de estructuras recorre primero las regiones próximas al centro y
  omite regiones fuera del radio antes de comprobar candidatos.
- La búsqueda se puede detener tras completar los lotes nativos activos y los
  resultados, incluso parciales, se pueden exportar a CSV.
- Las coordenadas de estructuras son candidatos viables según cubiomes. El
  recorrido desde el centro tiende a encontrar candidatos cercanos, pero no
  garantiza el más cercano ni simula bloques o interiores de edificios.

La versión objetivo es Bedrock 1.21.60. El resultado debe verificarse en el
juego, especialmente para estructuras cuya generación depende de terreno o de
detalles de bloques que cubiomes no simula.

## Ejecutar desde el código

Requisitos: Python 3.10+, CMake 3.16+, compilador C/C++ y Qt WebEngine.

```bash
python -m pip install -r requirements.txt
git submodule update --init --recursive
cmake -S src/native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --parallel
ctest --test-dir build/native --output-on-failure
python -m src.main
```

## Instaladores

El instalador se compila en Windows 10/11 con Python 3.11, CMake, un compilador
MSVC y Inno Setup 6:

```powershell
python -m pip install -r requirements.txt
cmake -S src/native -B build/native -A x64
cmake --build build/native --config Release
ctest --test-dir build/native -C Release --output-on-failure
pyinstaller --noconfirm --clean build.spec
ISCC.exe installer.iss
ISCC.exe /DClassicWizard=1 installer.iss
```

Se generan el instalador moderno `BedrockSeed3D-Setup.exe` y el clásico
`BedrockSeed3D-Classic-Setup.exe`.

En Ubuntu 24.04 amd64, instala CMake, GCC, `dpkg-dev` y los paquetes
Qt/WebEngine indicados en el workflow. Luego ejecuta:

```bash
python -m pip install -r requirements.txt
cmake -S src/native -B build/native -DCMAKE_BUILD_TYPE=Release
cmake --build build/native --config Release --parallel
ctest --test-dir build/native --output-on-failure
python -m unittest discover -s tests -v
pyinstaller --noconfirm --clean build.spec
bash tools/build_linux_deb.sh
```

El paquete resultante es `dist/bedrockseed3d_2.4.2_amd64.deb`. El workflow
`Build application releases` construye Windows, Linux y Android en runners
separados y publica los instaladores y el APK al etiquetar una versión `v*`.

## APK Android nativo

La app Android usa Kotlin y JNI; el APK se compila con Gradle y no necesita
Unity. Para compilar localmente se requieren JDK 17, Android SDK 35, NDK
27.2.12479018 y CMake 3.22.1:

```bash
git submodule update --init --recursive
cd android
gradle --no-daemon :app:assembleDebug
```

El APK instalable queda en `android/app/build/outputs/apk/debug/app-debug.apk`.
La release lo adjunta como `BedrockSeed2D-Android-v2.4.2.apk`; es una build
debug firmada para instalación manual, no una publicación de Google Play. La
app limita las búsquedas a 100.000 seeds y usa las versiones Bedrock modernas
que acepta el motor nativo. Las bibliotecas se compilan y verifican con
alineación de páginas de 16 KB para compatibilidad con dispositivos Android
15+.

## Proyecto Unity opcional

El proyecto Unity alternativo está en `unity/`; no se usa para compilar ni
publicar el APK Android de esta release. Usa el mismo submódulo
`lib/cubiomes` e incluye filtros y mapa 2D.

Requisitos: Unity `2022.3.62f1` con Android Build Support, Android SDK/NDK,
OpenJDK y CMake. En Linux, configura `ANDROID_NDK_HOME` o `ANDROID_NDK_ROOT` y
ejecuta:

```bash
git submodule update --init --recursive
bash tools/build_unity_android_plugin.sh
```

Abre la carpeta `unity/` en Unity y ejecuta **BedrockSeed2D → Build Android
APK**. El script crea la escena de entrada y genera `unity/Build/BedrockSeed2D.apk`
para ARM64. También puede compilarse en modo batch:

```bash
Unity -batchmode -quit -projectPath unity \
  -executeMethod BedrockSeed2D.Editor.BuildAndroid
```

## Límites

Una búsqueda de millones de seeds puede tardar mucho, según radio, filtros y
número de procesos. El programa no promete un rendimiento fijo. Las estructuras
del Nether y del End se comprueban en su dimensión correspondiente; el mapa 2D
representa biomas del Overworld.

## Licencias

Los términos y atribuciones de `cubiomes-bedrock` se incluyen en
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) y en cada paquete. El código
del proyecto está bajo [MIT](LICENSE).

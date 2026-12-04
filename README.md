# Bedrock Seed Explorer

Aplicación de escritorio para Windows y Linux que abre el mapa de semillas de Chunkbase con Bedrock seleccionado. La app no inventa ubicaciones ni simula biomas: los datos cartográficos se muestran en el servicio externo.

## Alcance y exactitud

El repositorio no incluye un motor local verificado que reproduzca la generación de mundo de Minecraft Bedrock 1.21+. Por ejemplo, el proyecto público [MC-SeedFinder](https://github.com/doublegate/MC-SeedFinder) documenta que la generación de mundo Bedrock no está implementada. Por ello, esta app elimina las coincidencias y el terreno sintéticos y usa Chunkbase para mostrar el mapa real disponible allí.

Chunkbase proporciona el mapa, sus datos y sus versiones compatibles. La disponibilidad de estructuras depende de su cobertura y de que se seleccione la versión correcta. El mapa puede mostrar aldeas, pero no verifica los edificios internos ni garantiza una herrería. Confirma la aldea dentro de Minecraft antes de confiar en ella.

La app no busca automáticamente entre todas las seeds ni asegura hallar una aldea con herrería: permite introducir una seed, abre el mapa externo en el navegador predeterminado y copia la seed o un comando `/tp` para las coordenadas que indiques.

## Usar la app

1. Abre Bedrock Seed Explorer.
2. Escribe la seed de tu mundo y, si quieres, unas coordenadas iniciales X/Z.
3. Pulsa **Abrir mapa real**. Chunkbase se abrirá en el navegador con **Bedrock** y **Overworld** seleccionados.
4. Comprueba en Chunkbase la versión del mundo y las estructuras señaladas. Verifica una posible herrería explorando la aldea en el juego.
5. **Copiar seed** copia la seed introducida. **Copiar /tp** copia `/tp @s X 100 Z` usando las coordenadas introducidas; no son coordenadas descubiertas por la app.

Se necesita conexión a internet y un navegador predeterminado para consultar Chunkbase.

## Instalar en Windows 10/11

Descarga `BedrockSeedExplorer-Setup.exe` desde [GitHub Releases](https://github.com/emanuel270/emanuel270w/releases), ejecútalo y sigue el asistente. Añade el acceso de la app al menú Inicio y permite crear uno en el escritorio.

Para compilar en Windows, instala Python 3.10+ de 64 bits e [Inno Setup 6](https://jrsoftware.org/isdl.php), luego ejecuta `build_windows.bat`. El instalador queda en `dist\BedrockSeedExplorer-Setup.exe`.

## Instalar en Debian/Ubuntu Linux

Descarga `bedrock-seed-explorer_1.0.7_amd64.deb` desde [GitHub Releases](https://github.com/emanuel270/emanuel270w/releases) e instala con:

```bash
sudo apt install ./bedrock-seed-explorer_1.0.7_amd64.deb
```

La app aparecerá en el menú de aplicaciones. Para quitarla:

```bash
sudo apt remove bedrock-seed-explorer
```

El paquete publicado es para Linux de 64 bits (amd64). Para construirlo desde el código se necesita Python 3.10+, Tkinter, PyInstaller, Pillow y `dpkg-deb`; ejecuta `bash tools/build_linux_deb.sh`.

## Pruebas

```bash
python -m unittest -v test_app.py
```

## Enlaces

- [Mi web](https://emanuel270.github.io/)
- [Repositorio de la web](https://github.com/emanuel270/emanuel270.github.io)
- [Canal de YouTube fxbys](https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig)

# Bedrock Seed Explorer

Aplicación de escritorio para Windows y Linux que consulta aldeas Bedrock mediante el motor de estructuras de [SeedFinder](https://github.com/zebedelu/SeedFinder) y su API pública. También permite abrir el mapa de Chunkbase en el navegador.

## Alcance y exactitud

SeedFinder calcula ubicaciones de estructuras para una seed conocida; la aplicación **no busca seeds aleatorias** ni encuentra semillas a partir de una herrería. La API ofrece soporte de estructuras para Bedrock 1.18 y posteriores, pero la respuesta no incluye la versión exacta del juego ni las características internas de una aldea.

El servicio devuelve aldeas y coordenadas X/Z, no edificios internos. Por ello no puede confirmar si una aldea tiene herrería. Compruébalo dentro de Minecraft antes de confiar en una ubicación. El mapa de Chunkbase es otro servicio externo y puede tener cobertura o versiones distintas.

Al pulsar **Buscar aldeas**, la seed y las coordenadas X/Z se envían a `api.mineseedfinder.com`. La app necesita internet; la API alojada está sujeta a disponibilidad y límites de uso. La implementación consume la API y no redistribuye código del motor.

## Usar la app

1. Escribe la seed de Minecraft y las coordenadas X/Z desde las que quieres buscar (por defecto, el origen).
2. Ajusta el radio en bloques (300 por defecto) y pulsa **Buscar aldeas**.
3. Selecciona una aldea para abrir Chunkbase centrado en sus coordenadas o para copiar el comando `/tp @s X 100 Z`.
4. **Exportar CSV** guarda las aldeas con la seed, el centro de búsqueda, el radio, las coordenadas y la distancia calculada.
5. **Copiar seed** copia la seed introducida. Comprueba la aldea y si tiene herrería dentro del juego.

El radio se filtra en bloques dentro de la aplicación; SeedFinder recibe el radio redondeado hacia arriba a chunks (16 bloques) y la app descarta los resultados fuera del radio exacto.

## Instalar en Windows 10/11

Descarga [BedrockSeedExplorer-Setup.exe de la versión 1.0.0](https://github.com/emanuel270/emanuel270w/releases/download/v1.0.0/BedrockSeedExplorer-Setup.exe), ejecútalo y sigue el asistente. Añade el acceso de la app al menú Inicio y permite crear uno en el escritorio.

Para compilar en Windows, instala Python 3.10+ de 64 bits e [Inno Setup 6](https://jrsoftware.org/isdl.php), luego ejecuta `build_windows.bat`. El instalador queda en `dist\BedrockSeedExplorer-Setup.exe`.

## Instalar en Debian/Ubuntu Linux

Descarga [el paquete Debian amd64 de la versión 1.0.0](https://github.com/emanuel270/emanuel270w/releases/download/v1.0.0/bedrock-seed-explorer_1.0.0_amd64.deb) e instala con:

```bash
sudo apt install ./bedrock-seed-explorer_1.0.0_amd64.deb
```

La app aparecerá en el menú de aplicaciones. Para quitarla:

```bash
sudo apt remove bedrock-seed-explorer
```

El paquete es para Linux de 64 bits (amd64). Para construirlo desde el código se necesita Python 3.10+, Tkinter, PyInstaller, Pillow y `dpkg-deb`; ejecuta `bash tools/build_linux_deb.sh`.

## Versión beta

La versión preliminar `1.1.0-beta.1` añade exportación CSV. Al ser beta, puede contener errores; pruébala en una copia de tus datos. Descargas:

- [Instalador beta para Windows](https://github.com/emanuel270/emanuel270w/releases/download/v1.1.0-beta.1/BedrockSeedExplorer-Setup.exe)
- [Paquete beta Debian/Ubuntu amd64](https://github.com/emanuel270/emanuel270w/releases/download/v1.1.0-beta.1/bedrock-seed-explorer_1.1.0.beta.1_amd64.deb)

## SeedFinder

- Repositorio y licencia del motor: [zebedelu/SeedFinder (MIT)](https://github.com/zebedelu/SeedFinder).
- API alojada: `https://api.mineseedfinder.com`.
- Las coordenadas de las aldeas se calculan para la seed introducida; no se comprueba la generación de edificios internos como herrerías.

## Pruebas

```bash
python -m unittest -v test_app.py
```

## Enlaces

- [Mi web](https://emanuel270.github.io/)
- [Repositorio de la web](https://github.com/emanuel270/emanuel270.github.io)
- [Canal de YouTube fxbys](https://www.youtube.com/channel/UCc_d9-ur6QAB4CMk6RBo3ig)

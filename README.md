# Generador d'Actes Policials — Android

Primera versión móvil basada en el programa de escritorio original.

## Incluido

- Interfaz vertical táctil en Kivy.
- Generación de A55J y A55.
- Opción de generar también A54.
- Fecha y hora automáticas.
- Limpieza rápida del formulario.
- Guardado local de documentos Word.
- Botón para compartir el último documento en Android.
- Plantillas A54, A55 y A55J incluidas.

## Privacidad

La aplicación trabaja localmente y no envía datos a internet. Los documentos se
guardan en la carpeta privada de la aplicación. Borra los datos del formulario y
los documentos cuando ya no sean necesarios, de acuerdo con la normativa y las
instrucciones internas aplicables.

## Probar en Windows

1. Instala Python 3.11 o 3.12.
2. Abre una terminal en esta carpeta.
3. Ejecuta:

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements-desktop.txt
python main.py
```

La prueba de escritorio sirve para revisar los formularios. El proyecto no usa
Tkinter ni el EXE anterior.

## Compilar APK desde Windows 11 con WSL2

En PowerShell como administrador:

```powershell
wsl --install -d Ubuntu
```

Dentro de Ubuntu/WSL:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3-venv \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
  libtinfo6 cmake libffi-dev libssl-dev

python3 -m venv ~/venvs/buildozer
source ~/venvs/buildozer/bin/activate
pip install --upgrade pip
pip install buildozer cython==0.29.36
```

Copia la carpeta del proyecto al sistema de archivos Linux de WSL, entra en ella
y ejecuta:

```bash
buildozer android debug
```

El APK aparecerá en `bin/`.

## Instalación en el teléfono

1. Pasa el APK al móvil.
2. Ábrelo desde Archivos.
3. Autoriza temporalmente la instalación desde esa fuente.
4. Instala la aplicación.
5. Haz una primera prueba con datos ficticios.

## Archivos principales

- `main.py`: interfaz móvil.
- `document_generator.py`: creación de Word sin dependencias nativas complejas.
- `plantilles/`: documentos Word usados como plantilla.
- `buildozer.spec`: configuración de la APK.

## Limitaciones de esta versión

- Solo integra las tres plantillas recibidas: A54, A55 y A55J.
- La interfaz no incluye todavía N01, I24, PD07, A55P ni lectura de DNI.
- El menú Compartir puede requerir un ajuste adicional de FileProvider según la
  versión final de python-for-android. Los Word se generan aunque compartir no
  esté disponible.

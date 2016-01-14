# ISO Loader (PyGTK)

![Python](https://img.shields.io/badge/Python-2.6-blue.svg?style=flat-square)
![Year](https://img.shields.io/badge/Year-2009-lightgrey.svg?style=flat-square)
![License](https://img.shields.io/badge/License-GPLv3-green.svg?style=flat-square)

> _"A simple ISO image loader using the power of mount and /dev/loop0... Who wants Daemon Tools when linux can do it better?"_

Utilidad ligera para el área de notificación (_systray_) de escritorios Linux que permite montar, listar, remontar y desmontar imágenes ISO de forma gráfica sobre `/media/cdrom` mediante dispositivos _loop_ (`/dev/loop0`), manteniendo un historial persistente en el directorio del usuario.

---

## Estructura del repositorio

```text
python.isoloader-gtk/
├── isoloader.py
├── LICENSE
└── README.md
```

---

## Uso

### Requisitos

- **Python 2.6** (o Python 2.7)
- **PyGTK 2.0** (`python-gtk2`)
- Utilidades estándar de Linux: `mount` y `umount` con soporte para dispositivos _loop_ (`/dev/loop0`)
- Directorio `/media/cdrom` creado y permisos configurados (por ejemplo, mediante `/etc/fstab` o `sudoers`) para permitir el montaje sin lanzar la interfaz gráfica como `root`

### Ejecución

```bash
python isoloader.py
```

_(Nota: Por seguridad, el programa bloquea su ejecución si se lanza directamente con privilegios de superusuario `root`)._

### Configuración

El programa crea y gestiona automáticamente dos archivos ocultos en el directorio personal del usuario (`~`):

- **`~/.isoloader`**: Archivo en formato INI (`ConfigParser`) donde se almacena el historial de imágenes ISO montadas previamente.
- **`~/.isoloader.pid`**: Archivo temporal de bloqueo que evita abrir múltiples instancias simultáneas de la aplicación y se elimina automáticamente al cerrar el programa.

---

## Autoría y Licencia

Desarrollado por **Jorge Antonio Rey de Piño** en 2009.
Distribuido bajo la licencia **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)**.

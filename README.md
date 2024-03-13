# ISO Loader (GTK4 & Libadwaita)

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg?style=flat-square)
![Year](https://img.shields.io/badge/Year-2024-lightgrey.svg?style=flat-square)
![License](https://img.shields.io/badge/License-GPLv3-green.svg?style=flat-square)

> _"A simple ISO image loader using udisks2, GTK4 and Libadwaita... Who wants Daemon Tools when Linux can do it better?"_

Aplicación gráfica moderna para escritorios Linux construida con **GTK4** y **Libadwaita** que permite montar y desmontar imágenes de disco (`.iso` e `.img`) en modo de solo lectura sin privilegios de `root` mediante `udisks2` (`udisksctl`), manteniendo un historial persistente en el directorio de configuración del usuario.

_(Nota: La versión original de 2009 desarrollada en Python 2.6 y PyGTK 2.0 se conserva en la rama [`legacy`](<..(../../tree/legacy)>).)_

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

- **Python 3.10** o superior
- **PyGObject** (`python-gobject` / `python3-gi`)
- **GTK 4** (`gir1.2-gtk-4.0`) y **Libadwaita 1.5+** (`gir1.2-adw-1`)
- **udisks2** (`udisksctl` disponible en el sistema para gestionar dispositivos _loop_ y puntos de montaje sin `root`)

### Ejecución

```bash
python3 isoloader.py
```

### Configuración

El historial de imágenes montadas se almacena automáticamente siguiendo la especificación XDG en formato INI (`RawConfigParser`):

- **`~/.config/isoloader/history.ini`** (o `$XDG_CONFIG_HOME/isoloader/history.ini`).

---

## Autoría y Licencia

Desarrollado por **Jorge Antonio Rey de Piño** (2009–2024).  
Distribuido bajo la licencia **[GNU General Public License v3.0 (GPL-3.0)](LICENSE)**.

#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
isoloader.py - Simple ISO image loader for Linux systray
 - --  ---   ------------------------------------------------------------
A simple ISO image loader using the power of mount and /dev/loop0.
Provides a PyGTK 2.0 system tray icon to mount, list, and unmount ISO
images stored in a local configuration file (~/.isoloader).

Author:  Jorge Antonio Rey de Piño <operador@gmail.com>
Date:    12.06.2009 20:16 UTC
Version: 0.1 - Python 2.6
License: GNU General Public License v3.0
"""

import atexit
import os
import subprocess
import sys

import ConfigParser
import pygtk

pygtk.require("2.0")
import gtk

# Estado global que indica si hay una imagen ISO montada actualmente
fileMount = False
PID_FILE = os.path.join(os.path.expanduser("~"), ".isoloader.pid")


# - --  ---   ------------------------------------------------------------
class StatusIcon(gtk.StatusIcon):
    """
    Creacion del programa en el area de notificacion y gestion de eventos:

    - on_popup_menu: Muestra el menu contextual de opciones.
    - on_open: Abre el selector de archivos ISO.
    - on_list: Abre la ventana con el historial de imagenes guardadas.
    - on_umount: Desmonta la imagen ISO actualmente activa.
    - on_about: Muestra el dialogo con los creditos del programa.
    - on_exit: Finaliza el bucle principal de GTK y cierra la aplicacion.
    """

    def on_popup_menu(self, status, button, time):
        """Despliega el menu contextual al hacer clic derecho en el icono."""
        self.menu.popup(None, None, None, button, time)

    def on_open(self, data):
        """Lanza la ventana de seleccion de archivo ISO."""
        FileSelect(self)

    def on_list(self, data):
        """Lanza la ventana de gestion de imagenes guardadas."""
        FileMounts(self)

    def on_umount(self, data):
        """Desmonta la unidad /media/cdrom y restablece el estado."""
        global fileMount
        if not fileMount:
            Message(
                "ISO Loader | Info",
                "No hay ninguna imagen ISO montada actualmente.",
            )
            return

        ret = subprocess.call(["umount", "/media/cdrom"])
        if ret == 0:
            fileMount = False
            self.set_from_stock(gtk.STOCK_CDROM)
        else:
            Message(
                "Error al desmontar",
                "No se pudo desmontar /media/cdrom. Comprueba los permisos o si la unidad esta en uso.",
            )

    def on_about(self, data):
        """Muestra la ventana modal con la informacion de autoria y licencia."""
        dialog = gtk.AboutDialog()
        dialog.set_name("ISO Loader")
        dialog.set_version("0.1")
        dialog.set_comments(
            "A simple ISO image loader using the power of mount and /dev/loop0... "
            "Who wants Daemon Tools when linux can do it better?"
        )
        dialog.set_website("https://worked.es")
        dialog.set_copyright("Worked 2009 - GNU General Public License v3.0")
        dialog.run()
        dialog.destroy()

    def on_exit(self, data):
        """Cierra la aplicacion de forma limpia."""
        gtk.main_quit()

    def __init__(self):
        """Inicializa el icono en el area de notificacion y construye su menu."""
        gtk.StatusIcon.__init__(self)

        # Definicion XML de la estructura del menu contextual
        menu = """
            <ui>
            <menubar name="Menubar">
                <menu action="Menu">
                    <menuitem action="Open"/>
                    <menuitem action="List"/>
                    <menuitem action="Umount"/>
                    <separator/>
                    <menuitem action="About"/>
                    <menuitem action="Quit"/>
                </menu>
            </menubar>
            </ui>
        """
        actions = [
            ("Menu", None, "Menu"),
            ("Open", None, "_Open...", None, "Search and open iso files", self.on_open),
            ("List", None, "_List...", None, "See all mounted images", self.on_list),
            (
                "Umount",
                None,
                "_Umount",
                None,
                "Unmount the active ISO image",
                self.on_umount,
            ),
            (
                "About",
                gtk.STOCK_ABOUT,
                "_About...",
                None,
                "About ISO Loader",
                self.on_about,
            ),
            ("Quit", gtk.STOCK_QUIT, "_Quit...", None, "Exit program", self.on_exit),
        ]

        # Registramos las acciones y construimos el UIManager
        app = gtk.ActionGroup("Actions")
        app.add_actions(actions)

        self.manager = gtk.UIManager()
        self.manager.insert_action_group(app, 0)
        self.manager.add_ui_from_string(menu)

        # Configuramos la apariencia en negrita de la accion principal
        self.menu = self.manager.get_widget("/Menubar/Menu/About").props.parent
        search = self.manager.get_widget("/Menubar/Menu/Open")
        search.get_children()[0].set_markup("<b>_Open...</b>")
        search.get_children()[0].set_use_underline(True)
        search.get_children()[0].set_use_markup(True)

        # Configuracion visual del icono en el systray
        self.set_from_stock(gtk.STOCK_CDROM)
        self.set_tooltip("ISO Loader")
        self.set_visible(True)

        # Eventos de clic izquierdo (activar) y clic derecho (menu)
        self.connect("activate", self.on_open)
        self.connect("popup-menu", self.on_popup_menu)


# - --  ---   ------------------------------------------------------------
class Message(gtk.Dialog):
    """
    Dialogo modal de aviso o error cuando ocurre una condicion inesperada
    o se requiere notificar al usuario antes de detener una accion.
    """

    def __init__(self, title, message):
        """Crea, muestra de forma bloqueante y destruye el dialogo de mensaje."""
        gtk.Dialog.__init__(
            self,
            title=title,
            flags=gtk.DIALOG_MODAL,
            buttons=(gtk.STOCK_OK, gtk.RESPONSE_OK),
        )
        self.set_size_request(400, 180)
        self.set_resizable(False)

        hbox = gtk.HBox()
        self.vbox.pack_start(hbox, True, True, 10)

        label = gtk.Label(message)
        label.set_width_chars(42)
        label.set_line_wrap(True)
        hbox.pack_start(label, True, False, 10)

        self.show_all()
        self.run()
        self.destroy()


# - --  ---   ------------------------------------------------------------
class FileVault:
    """
    Gestiona la persistencia en disco (~/.isoloader) del historial de
    imagenes ISO montadas mediante ConfigParser.
    """

    def add(self, data):
        """Anade una nueva ruta de imagen ISO al registro y guarda en disco."""
        name = os.path.basename(data)
        self.file.set("LIST", name, data)
        self.write()

    def save(self, names, paths):
        """Sobrescribe la seccion LIST completa con las listas actualizadas."""
        if self.file.has_section("LIST"):
            self.file.remove_section("LIST")
        self.file.add_section("LIST")

        for i in range(len(names)):
            self.file.set("LIST", names[i], paths[i])
        self.write()

    def write(self):
        """Vuelca la configuracion en memoria al fichero fisico."""
        with open(self.path, "w") as fp:
            self.file.write(fp)

    def list(self):
        """Devuelve una lista de tuplas (nombre, ruta) almacenadas en LIST."""
        if not self.file.has_section("LIST"):
            return []
        return self.file.items("LIST")

    def __init__(self):
        """Inicializa el parser y crea el fichero de configuracion si no existe."""
        self.file = ConfigParser.RawConfigParser()
        home_dir = os.path.expanduser("~")
        self.path = os.path.join(home_dir, ".isoloader")

        if os.path.isfile(self.path):
            with open(self.path, "r") as fp:
                self.file.readfp(fp)

        if not self.file.has_section("LIST"):
            self.file.add_section("LIST")
            self.write()


# - --  ---   ------------------------------------------------------------
class FileSelect:
    """
    Selector grafico de archivos para elegir y montar una imagen ISO.
    """

    def on_select(self, data):
        """Valida la extension del archivo elegido y ejecuta el montaje."""
        global fileMount
        filepath = self.fileChooser.get_filename()
        _, ext = os.path.splitext(filepath)

        if fileMount:
            Message(
                "ISO already loaded",
                "Ya existe una imagen ISO montada en este momento, por favor "
                "desmonte la imagen anterior antes de montar una nueva imagen.",
            )
        elif ext.lower() == ".iso":
            ret = subprocess.call(
                [
                    "mount",
                    "-t",
                    "iso9660",
                    "-o",
                    "ro,loop=/dev/loop0",
                    filepath,
                    "/media/cdrom",
                ]
            )
            if ret == 0:
                # Grabamos la nueva imagen en el historial y actualizamos estado
                FileVault().add(filepath)
                self.icon.set_from_stock(gtk.STOCK_EXECUTE)
                fileMount = True
            else:
                Message(
                    "Error de montaje",
                    "No se pudo montar la imagen ISO. Verifica que /media/cdrom "
                    "exista y que tengas permisos suficientes (ej. via sudo o fstab).",
                )
        else:
            Message(
                "Archivo incompatible",
                "El archivo que intenta montar no es una imagen ISO compatible con este programa.\n\n"
                "Si cree que puede tratarse de un error, por favor comuniqueselo por correo "
                "electronico al desarrollador de este software.",
            )

        self.fileChooser.destroy()

    def __init__(self, status_icon):
        """Construye y muestra la ventana de seleccion de ficheros."""
        self.icon = status_icon

        self.fileChooser = gtk.FileSelection("Select ISO image to mount")
        self.fileChooser.ok_button.connect("clicked", self.on_select)
        self.fileChooser.cancel_button.connect(
            "clicked", lambda w: self.fileChooser.destroy()
        )
        self.fileChooser.set_filename("*.iso")
        self.fileChooser.show()


# - --  ---   ------------------------------------------------------------
class FileMounts:
    """
    Ventana de listado de imagenes ISO guardadas con opciones para remontar o eliminar:

    - on_remove: Elimina la fila seleccionada del TreeView.
    - on_mount: Remonta la imagen seleccionada en /media/cdrom.
    - on_close: Guarda los cambios de la lista en ~/.isoloader al cerrar.
    """

    def on_remove(self, data):
        """Elimina de la vista la imagen seleccionada."""
        _, self.iterador = self.treeview.get_selection().get_selected()
        if self.iterador:
            self.liststore.remove(self.iterador)
            self.iterador = None

    def on_mount(self, data):
        """Monta la imagen seleccionada en el listado si no hay otra activa."""
        global fileMount
        seleccion, self.iterador = self.treeview.get_selection().get_selected()

        if not self.iterador:
            return

        if fileMount:
            Message(
                "ISO already loaded",
                "Ya existe una imagen ISO montada. Desmontala primero.",
            )
            return

        path = seleccion.get_value(self.iterador, 1)
        ret = subprocess.call(
            ["mount", "-t", "iso9660", "-o", "ro,loop=/dev/loop0", path, "/media/cdrom"]
        )

        if ret == 0:
            fileMount = True
            self.icon.set_from_stock(gtk.STOCK_EXECUTE)
            self.window.destroy()
        else:
            Message("Error de montaje", "No se pudo remontar la imagen seleccionada.")

    def on_close(self, data):
        """Persiste en disco la lista actual antes de destruir la ventana."""
        names = [r[0] for r in self.liststore]
        paths = [r[1] for r in self.liststore]
        FileVault().save(names, paths)

    def __init__(self, status_icon):
        """Inicializa la interfaz del listado y carga los datos desde FileVault."""
        self.icon = status_icon
        self.iterador = None

        self.window = gtk.Window(gtk.WINDOW_TOPLEVEL)
        self.window.set_size_request(600, 200)
        self.window.set_title("ISO Loader | Mounted images")
        self.window.connect("destroy", self.on_close)

        # Contenedores principales y botonera inferior
        self.scrolledwindow = gtk.ScrolledWindow()
        self.scrolledwindow.set_policy(gtk.POLICY_AUTOMATIC, gtk.POLICY_ALWAYS)
        self.vbox = gtk.VBox()
        self.hbox = gtk.HButtonBox()
        self.hbox.set_layout(gtk.BUTTONBOX_END)
        self.hbox.set_spacing(10)
        self.hbox.set_border_width(10)
        self.vbox.pack_start(self.scrolledwindow, True)
        self.vbox.pack_start(self.hbox, False)

        self.button_remove = gtk.Button("Remove", gtk.STOCK_REMOVE)
        self.button_mount = gtk.Button("Re-mount", gtk.STOCK_OPEN)
        self.button_remove.connect("clicked", self.on_remove)
        self.button_mount.connect("clicked", self.on_mount)
        self.hbox.pack_start(self.button_remove)
        self.hbox.pack_start(self.button_mount)

        # Modelo de datos y columnas del TreeView
        self.liststore = gtk.ListStore(str, str, "gboolean")
        self.treeview = gtk.TreeView(self.liststore)
        self.name = gtk.TreeViewColumn("Image")
        self.path = gtk.TreeViewColumn("Path")

        # Carga de imagenes almacenadas previamente
        items = FileVault().list()
        for item_name, item_path in items:
            self.liststore.append([item_name, item_path, True])

        # Renderizadores y vinculacion de columnas
        self.treeview.append_column(self.name)
        self.treeview.append_column(self.path)
        self.cell0 = gtk.CellRendererText()
        self.cell1 = gtk.CellRendererText()
        self.name.pack_start(self.cell0, True)
        self.path.pack_start(self.cell1, True)
        self.name.set_attributes(self.cell0, text=0)
        self.path.set_attributes(self.cell1, text=1)
        self.name.set_sort_column_id(0)

        self.scrolledwindow.add(self.treeview)
        self.window.add(self.vbox)
        self.window.show_all()


# - --  ---   ------------------------------------------------------------
def cleanup_pid():
    """Elimina el archivo PID al finalizar la ejecucion del programa."""
    if os.path.isfile(PID_FILE):
        try:
            os.remove(PID_FILE)
        except OSError:
            pass


# - --  ---   ------------------------------------------------------------
if __name__ == "__main__":
    # Verificamos que no se ejecute con privilegios de superusuario
    if os.geteuid() == 0:
        Message(
            "ISO Loader | root privileges",
            "Lo siento, pero el programa no puede ser lanzado con privilegios de root.\n\n"
            "Por favor elimina tus privilegios de root para poder lanzar el programa.",
        )
        sys.exit(1)

    # Evitamos instancias duplicadas mediante archivo PID en el HOME del usuario
    if os.path.isfile(PID_FILE):
        Message(
            "ISO Loader | already running",
            "Lo siento, pero el programa ya esta en ejecucion. Comprueba tu area de "
            "notificaciones o realiza una limpieza de procesos.\n\n"
            "En caso de que creas que es un error, elimina el archivo %s" % PID_FILE,
        )
        sys.exit(1)

    with open(PID_FILE, "w") as pid_fp:
        pid_fp.write(str(os.getpid()))

    atexit.register(cleanup_pid)
    StatusIcon()
    gtk.main()

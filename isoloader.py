#!/usr/bin/env python3
"""
isoloader.py - Simple ISO image loader for Linux (GTK4 & Libadwaita)
 - --  ---   ------------------------------------------------------------
A simple ISO image loader using udisks2, GTK4 and Libadwaita...
Who wants Daemon Tools when Linux can do it better?

Author:  Jorge Antonio Rey de Piño <operador@gmail.com>
Date:    12.03.2024 15:16 UTC
Version: 0.2 - Python 3
License: GNU General Public License v3.0
"""

import configparser
import os
import re
import subprocess
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, Gtk


# - --  ---   ------------------------------------------------------------
class FileVault:
    """Gestiona el historial de imágenes ISO en ~/.config/isoloader/history.ini."""

    def __init__(self) -> None:
        """Inicializa el directorio XDG y carga o crea el fichero history.ini."""
        config_dir = (
            Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
            / "isoloader"
        )
        config_dir.mkdir(parents=True, exist_ok=True)
        self.path = config_dir / "history.ini"

        # RawConfigParser evita fallos si el nombre de la ISO contiene '%'
        self.config = configparser.RawConfigParser()
        if self.path.exists():
            self.config.read(self.path, encoding="utf-8")

        if not self.config.has_section("LIST"):
            self.config.add_section("LIST")
            self.write()

    def add(self, filepath: str) -> None:
        """Añade o actualiza una imagen ISO en el historial."""
        name = Path(filepath).name
        self.config.set("LIST", name, filepath)
        self.write()

    def remove(self, name: str) -> None:
        """Elimina una entrada del historial por su nombre de archivo."""
        if self.config.has_option("LIST", name):
            self.config.remove_option("LIST", name)
            self.write()

    def write(self) -> None:
        """Guarda los cambios en disco."""
        with self.path.open("w", encoding="utf-8") as fp:
            self.config.write(fp)

    def list(self) -> list[tuple[str, str]]:
        """Devuelve la lista de tuplas (nombre, ruta) almacenadas."""
        return list(self.config.items("LIST"))


# - --  ---   ------------------------------------------------------------
class IsoLoaderWindow(Adw.ApplicationWindow):
    """Ventana principal moderna construida con Libadwaita."""

    def __init__(self, **kwargs) -> None:
        """Construye la interfaz de usuario, cabecera y grupos de preferencias."""
        super().__init__(**kwargs)
        self.set_title("ISO Loader")
        self.set_default_size(520, 440)

        self.vault = FileVault()
        self.loop_device: str | None = None
        self.current_iso: str | None = None

        # Layout raíz con ToastOverlay para notificaciones no intrusivas
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        toolbar_view = Adw.ToolbarView()
        self.toast_overlay.set_child(toolbar_view)

        # Barra superior (HeaderBar)
        header = Adw.HeaderBar()
        toolbar_view.add_top_bar(header)

        btn_open = Gtk.Button(label="Abrir ISO")
        btn_open.add_css_class("suggested-action")
        btn_open.connect("clicked", self.on_open_clicked)
        header.pack_start(btn_open)

        btn_about = Gtk.Button(icon_name="help-about-symbolic")
        btn_about.set_tooltip_text("Acerca de ISO Loader")
        btn_about.connect("clicked", self.on_about_clicked)
        header.pack_end(btn_about)

        # Contenedor principal centrado con Adw.PreferencesPage
        page = Adw.PreferencesPage()
        toolbar_view.set_content(page)

        # Grupo 1: Estado de la ISO montada actualmente
        self.status_group = Adw.PreferencesGroup(
            title="Unidad virtual",
            description="Monta imágenes ISO en modo lectura sin privilegios de root",
        )
        page.add(self.status_group)

        self.status_row = Adw.ActionRow(
            title="Ninguna imagen montada",
            subtitle="Pulsa «Abrir ISO» o selecciona una del historial",
        )
        self.status_row.add_prefix(
            Gtk.Image.new_from_icon_name("media-optical-symbolic")
        )

        self.btn_umount = Gtk.Button(label="Desmontar")
        self.btn_umount.add_css_class("destructive-action")
        self.btn_umount.set_valign(Gtk.Align.CENTER)
        self.btn_umount.set_sensitive(False)
        self.btn_umount.connect("clicked", self.on_umount_clicked)
        self.status_row.add_suffix(self.btn_umount)

        self.status_group.add(self.status_row)

        # Grupo 2: Historial de ISOs recientes
        self.history_group = Adw.PreferencesGroup(
            title="Historial de imágenes",
            description="Haz clic en el icono de reproducir para volver a montar",
        )
        page.add(self.history_group)
        self.history_rows: list[Gtk.Widget] = []
        self.refresh_history()

    def show_toast(self, message: str) -> None:
        """Muestra una notificación emergente temporal (toast)."""
        self.toast_overlay.add_toast(Adw.Toast.new(message))

    def show_error(self, title: str, detail: str) -> None:
        """Muestra un diálogo modal de error con Adw.AlertDialog."""
        dialog = Adw.AlertDialog.new(title, detail)
        dialog.add_response("ok", "Aceptar")
        dialog.set_default_response("ok")
        dialog.present(self)

    def refresh_history(self) -> None:
        """Reconstruye las filas visuales del historial desde FileVault."""
        for row in self.history_rows:
            self.history_group.remove(row)
        self.history_rows.clear()

        items = self.vault.list()
        if not items:
            empty_row = Adw.ActionRow(
                title="El historial está vacío",
                subtitle="Las imágenes que montes aparecerán aquí automáticamente",
            )
            self.history_group.add(empty_row)
            self.history_rows.append(empty_row)
            return

        for name, filepath in items:
            row = Adw.ActionRow(title=name, subtitle=filepath)
            row.add_prefix(
                Gtk.Image.new_from_icon_name("application-x-cd-image-symbolic")
            )

            btn_mount = Gtk.Button(icon_name="media-playback-start-symbolic")
            btn_mount.set_tooltip_text("Montar esta ISO")
            btn_mount.set_valign(Gtk.Align.CENTER)
            btn_mount.add_css_class("flat")
            btn_mount.connect("clicked", lambda _b, p=filepath: self.mount_iso(p))

            btn_del = Gtk.Button(icon_name="user-trash-symbolic")
            btn_del.set_tooltip_text("Eliminar del historial")
            btn_del.set_valign(Gtk.Align.CENTER)
            btn_del.add_css_class("flat")
            btn_del.connect("clicked", lambda _b, n=name: self.delete_from_history(n))

            row.add_suffix(btn_mount)
            row.add_suffix(btn_del)
            self.history_group.add(row)
            self.history_rows.append(row)

    def delete_from_history(self, name: str) -> None:
        """Elimina una entrada del historial y refresca la vista."""
        self.vault.remove(name)
        self.refresh_history()
        self.show_toast(f"Eliminado del historial: {name}")

    def on_open_clicked(self, _button: Gtk.Button) -> None:
        """Abre el selector nativo Gtk.FileDialog filtrado para imágenes ISO/IMG."""
        if self.loop_device:
            self.show_error(
                "Ya hay una imagen montada",
                f"Desmonta primero «{Path(self.current_iso).name}» antes de cargar otra imagen.",
            )
            return

        dialog = Gtk.FileDialog(title="Seleccionar imagen ISO")
        iso_filter = Gtk.FileFilter()
        iso_filter.set_name("Imágenes de disco (*.iso, *.img)")
        iso_filter.add_pattern("*.iso")
        iso_filter.add_pattern("*.ISO")
        iso_filter.add_pattern("*.img")

        filters = Gio.ListStore.new(Gtk.FileFilter)
        filters.append(iso_filter)
        dialog.set_filters(filters)

        dialog.open(self, None, self.on_file_dialog_response)

    def on_file_dialog_response(
        self, dialog: Gtk.FileDialog, result: Gio.AsyncResult
    ) -> None:
        """Callback asíncrono tras seleccionar un archivo en Gtk.FileDialog."""
        try:
            gfile = dialog.open_finish(result)
            if gfile and gfile.get_path():
                self.mount_iso(gfile.get_path())
        except Exception:
            pass  # El usuario canceló el diálogo

    def mount_iso(self, filepath: str) -> None:
        """Asocia la ISO a un dispositivo loop y la monta mediante udisksctl."""
        if self.loop_device:
            self.show_error(
                "Unidad ocupada", "Desmonta la imagen actual antes de montar una nueva."
            )
            return

        path = Path(filepath)
        if not path.is_file():
            self.show_error("Archivo no encontrado", f"No existe la ruta:\n{filepath}")
            return

        if path.suffix.lower() not in {".iso", ".img"}:
            self.show_error(
                "Archivo incompatible",
                "El archivo seleccionado no es una imagen ISO/IMG compatible.",
            )
            return

        # 1. Crear dispositivo loop sin root mediante udisks2
        res_loop = subprocess.run(
            ["udisksctl", "loop-setup", "-r", "-f", str(path)],
            capture_output=True,
            text=True,
        )
        if res_loop.returncode != 0:
            self.show_error("Error al crear dispositivo loop", res_loop.stderr.strip())
            return

        # Salida típica: "Mapped file ... as /dev/loop0."
        match = re.search(r"(/dev/loop\d+)", res_loop.stdout)
        if not match:
            self.show_error(
                "Error inesperado",
                f"No se detectó el dispositivo loop:\n{res_loop.stdout}",
            )
            return

        loop_dev = match.group(1)

        # 2. Montar el sistema de archivos en /media/$USER/...
        res_mount = subprocess.run(
            ["udisksctl", "mount", "-b", loop_dev], capture_output=True, text=True
        )
        if res_mount.returncode != 0:
            subprocess.run(
                ["udisksctl", "loop-delete", "-b", loop_dev], capture_output=True
            )
            self.show_error("Error al montar la ISO", res_mount.stderr.strip())
            return

        self.loop_device = loop_dev
        self.current_iso = str(path)

        self.status_row.set_title(path.name)
        self.status_row.set_subtitle(f"Montada en {loop_dev}")
        self.btn_umount.set_sensitive(True)

        self.vault.add(str(path))
        self.refresh_history()
        self.show_toast(f"ISO montada: {path.name}")

    def on_umount_clicked(self, _button: Gtk.Button) -> None:
        """Desmonta la imagen activa y libera el dispositivo loop."""
        if not self.loop_device:
            return

        res_umount = subprocess.run(
            ["udisksctl", "unmount", "-b", self.loop_device],
            capture_output=True,
            text=True,
        )
        if res_umount.returncode != 0:
            self.show_error("No se pudo desmontar", res_umount.stderr.strip())
            return

        subprocess.run(
            ["udisksctl", "loop-delete", "-b", self.loop_device], capture_output=True
        )
        self.loop_device = None
        self.current_iso = None
        self.status_row.set_title("Ninguna imagen montada")
        self.status_row.set_subtitle("Pulsa «Abrir ISO» o selecciona una del historial")
        self.btn_umount.set_sensitive(False)
        self.show_toast("Imagen desmontada correctamente")

    def on_about_clicked(self, _button: Gtk.Button) -> None:
        """Muestra el diálogo Acerca de con Adw.AboutDialog."""
        about = Adw.AboutDialog(
            application_name="ISO Loader",
            application_icon="media-optical",
            developer_name="Worked",
            version="0.2",
            website="https://worked.es",
            comments=(
                "A simple ISO image loader using udisks2, GTK4 and Libadwaita... "
                "Who wants Daemon Tools when Linux can do it better?"
            ),
            copyright="© 2009–2026 Worked",
            license_type=Gtk.License.GPL_3_0,
        )
        about.present(self)


# - --  ---   ------------------------------------------------------------
class IsoLoaderApp(Adw.Application):
    """Clase principal de aplicación Libadwaita."""

    def __init__(self) -> None:
        """Inicializa la aplicación con su identificador D-Bus."""
        super().__init__(application_id="es.worked.IsoLoader")

    def do_activate(self) -> None:
        """Crea o enfoca la ventana principal al activar la aplicación."""
        win = self.props.active_window
        if not win:
            win = IsoLoaderWindow(application=self)
        win.present()


# - --  ---   ------------------------------------------------------------
if __name__ == "__main__":
    app = IsoLoaderApp()
    app.run(None)

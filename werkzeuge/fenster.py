#!/usr/bin/python3
"""Fenster und lokale Schnittstelle für den Dark-Messiah-Launcher."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
import traceback
import signal
import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk, WebKit2
import launcher as core

UI = core.ROOT / "oberflaeche"
PAGE = (UI / "index.html").as_uri()
SOURCES = {
    "sdk": "https://github.com/KingDavidW/DarkMessiah-AdvancedSDK-Mod-Files",
    "coop": "https://github.com/KingDavidW/DarkMessiah-Coop-Mod-Files",
    "mods": "https://github.com/KingDavidW/DarkMessiah-ModLauncher-Files",
}


def snapshot():
    cfg = core.settings()
    game = Path(cfg["spiel"])
    files = core.saves(game)
    previews = {}
    for origin, path in core.catalog(game):
        tga = path.with_suffix(".tga")
        if tga.is_symlink() or not tga.is_file():
            continue
        try:
            if tga.stat().st_size > 1024 * 1024:
                continue
            pix = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(tga), 360, 200, True)
            _, buf = pix.save_to_bufferv("png", [], [])
            previews[origin + "/" + path.name] = base64.b64encode(buf).decode()
        except (OSError, GLib.Error):
            continue
    for item in files:
        item["preview"] = previews.get(item["id"])
    return dict(cfg=cfg, files=files, original=core.inspect_game(game),
                copy=core.inspect_game(core.COPY, True), net=core.connection(cfg),
                library=core.discover(), defaults=core.DEFAULTS)


def dispatch(action, args):
    core.safe_storage()
    if action == "snapshot":
        return snapshot()
    if action == "reset":
        return core.write_settings(core.DEFAULTS)
    cfg = core.settings()
    game = Path(cfg["spiel"])
    if action == "prefs":
        return core.write_settings({**cfg, **{k: args[k] for k in ("rolle", "adresse", "netz")}})
    if action == "path":
        path = Path(args["path"]).resolve()
        core.check((path / "mm.exe").is_file(), "Im gewählten Ordner fehlt mm.exe.")
        return core.write_settings({**cfg, "spiel": str(path)})
    if action in ("plan", "prepare"):
        return core.prepare(game, action == "prepare")
    if action in ("backup", "restore"):
        return core.transfer(game, args["id"], action == "restore")
    if action == "network":
        return core.write_settings({**cfg, "netz": args["netz"]})
    session = core.validate({**cfg, "rolle": args["rolle"], "adresse": args["adresse"]})
    if action == "check":
        return core.connection(session)
    if action == "tunnel":
        return core.tunnel(session, args["op"], True)
    if action in ("preview", "launch"):
        mode = args["mode"]
        core.check(mode in ("neu", "fortsetzen", "beitreten", "menue"), "Unbekannter Modus")
        options = argparse.Namespace(modus=mode, stand=args.get("id"),
                                     automatisch=args.get("auto") is True,
                                     ausfuehren=action == "launch")
        return core.launch(session, options)
    raise ValueError("Unbekannte Aktion")


class Desktop:
    def __init__(self, smoke):
        self.work = ThreadPoolExecutor(max_workers=1)
        self.smoke = smoke
        self.busy = False
        self.window = win = Gtk.Window(title="Dark Messiah Online")
        win.set_icon_from_file(str(UI.parent / "docs/assets/brand/icon.png"))
        win.set_decorated(False)
        win.set_size_request(900, 570)
        display = Gdk.Display.get_default()
        monitor = display.get_primary_monitor() or display.get_monitor(0)
        space = monitor.get_workarea()
        width = min(1440, int(space.width * .94), int(space.height * 1.61))
        win.set_default_size(width, max(600, round(width * 9 / 16)))
        win.set_position(Gtk.WindowPosition.CENTER)
        manager = WebKit2.UserContentManager()
        manager.register_script_message_handler("duo")
        manager.connect("script-message-received::duo", self.message)
        self.view = view = WebKit2.WebView.new_with_user_content_manager(manager)
        view.set_background_color(Gdk.RGBA(.04, .04, .04, 1))
        view.get_settings().set_enable_developer_extras(False)
        view.connect("context-menu", lambda *_: True)
        view.connect("decide-policy", self.policy)
        view.connect("button-press-event", self.mouse)
        win.add(view)
        win.connect("delete-event", self.closing)
        win.connect("destroy", lambda *_: Gtk.main_quit())
        win.show_all()
        view.load_uri(PAGE)
        if smoke:
            GLib.timeout_add_seconds(25, self.timeout)

    def closing(self, *_):
        if not self.view or self.view.get_uri() != PAGE:
            return False
        self.script("window.requestClose ? requestClose() : null")
        return True

    def mouse(self, widget, event):
        if event.button != 1:
            return False
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        if event.x > w-18 and event.y > h-18 and not self.window.is_maximized():
            self.window.begin_resize_drag(Gdk.WindowEdge.SOUTH_EAST, 1, int(event.x_root),
                                          int(event.y_root), event.time)
            return True
        if event.y < 34 and 8 < event.x < w-145 and event.x > w*.21:
            if event.type == Gdk.EventType.DOUBLE_BUTTON_PRESS:
                self.maximize()
            else:
                self.window.begin_move_drag(1, int(event.x_root), int(event.y_root), event.time)
            return True
        return False

    def maximize(self):
        if self.window.is_maximized():
            self.window.unmaximize()
        else:
            self.window.maximize()

    def policy(self, view, decision, kind):
        if kind in (WebKit2.PolicyDecisionType.NAVIGATION_ACTION,
                    WebKit2.PolicyDecisionType.NEW_WINDOW_ACTION):
            if decision.get_navigation_action().get_request().get_uri() != PAGE:
                decision.ignore()
                return True
        return False

    def script(self, code):
        self.view.evaluate_javascript(code, -1, None, None, None, None, None)

    def reply(self, seq, value=None, error=None):
        data = json.dumps([seq, value, error], ensure_ascii=True)
        self.script("window.receive(..."+data+")")
        return False

    def complete(self, seq, future):
        self.busy = False
        try:
            self.reply(seq, future.result())
        except Exception as exc:
            self.reply(seq, None, str(exc))
        return False

    def message(self, manager, result):
        if self.view.get_uri() != PAGE:
            return
        seq, action, args = json.loads(result.get_js_value().to_string())
        try:
            if action == "quit":
                if not self.busy:
                    self.window.destroy()
                return
            if action == "minimize":
                self.window.iconify()
            elif action == "maximize":
                self.maximize()
            elif action == "clipboard":
                Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(args["value"], -1)
            elif action == "source":
                Gtk.show_uri_on_window(self.window, SOURCES[args["id"]], Gdk.CURRENT_TIME)
            elif action == "folder":
                chooser = Gtk.FileChooserDialog(title="Dark Messiah auswählen", transient_for=self.window,
                                                action=Gtk.FileChooserAction.SELECT_FOLDER)
                chooser.add_buttons("Abbrechen", Gtk.ResponseType.CANCEL, "Auswählen", Gtk.ResponseType.OK)
                chooser.set_current_folder(core.settings()["spiel"])
                path = chooser.get_filename() if chooser.run() == Gtk.ResponseType.OK else None
                chooser.destroy()
                return self.reply(seq, path)
            elif action == "smoke" and self.smoke:
                print(json.dumps(args, ensure_ascii=False), flush=True)
                self.passed = args.get("passed") is True
                self.window.destroy()
                return
            else:
                if self.busy:
                    return self.reply(seq, None, "Die vorige Prüfung läuft noch.")
                self.busy = True
                self.work.submit(dispatch, action, args).add_done_callback(
                    lambda f: GLib.idle_add(self.complete, seq, f))
                return
            self.reply(seq)
        except Exception as exc:
            traceback.print_exc()
            self.reply(seq, None, str(exc))

    def timeout(self):
        print("Oberflächentest ohne Rückmeldung", file=sys.stderr)
        self.window.destroy()
        return False


if __name__ == "__main__":
    os.umask(0o077)
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    smoke = "--test" in sys.argv
    GLib.set_prgname("dark-messiah-online")
    GLib.set_application_name("Dark Messiah Online")
    app = Desktop(smoke)
    if smoke:
        app.view.connect("load-changed", lambda v, event:
                         app.script("selfTest()") if event == WebKit2.LoadEvent.FINISHED else None)
    Gtk.main()
    app.work.shutdown()
    sys.exit(int(smoke and not getattr(app, "passed", False)))

#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""Grab the whole screen through the XDG portal."""
import os
import shutil
import sys
import urllib.parse

import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/roboos-screen.png"
limit = int(sys.argv[2]) if len(sys.argv) > 2 else 90

bus = Gio.bus_get_sync(Gio.BusType.SESSION)
token = "roboos%d" % os.getpid()
sender = bus.get_unique_name()[1:].replace(".", "_")
handle = "/org/freedesktop/portal/desktop/request/%s/%s" % (sender, token)

loop = GLib.MainLoop()
state = {}


def on_response(conn, sender_name, path, iface, signal, params):
    resp, results = params.unpack()
    state["resp"] = resp
    state["uri"] = results.get("uri")
    loop.quit()


sub = bus.signal_subscribe("org.freedesktop.portal.Desktop",
                           "org.freedesktop.portal.Request", "Response",
                           handle, None, Gio.DBusSignalFlags.NONE, on_response)

opts = {
    "handle_token": GLib.Variant("s", token),
    "interactive": GLib.Variant("b", False),
    "modal": GLib.Variant("b", True),
}
try:
    bus.call_sync("org.freedesktop.portal.Desktop",
                  "/org/freedesktop/portal/desktop",
                  "org.freedesktop.portal.Screenshot", "Screenshot",
                  GLib.Variant("(sa{sv})", ("", opts)),
                  None, Gio.DBusCallFlags.NONE, -1, None)
except Exception as e:
    print("call failed: %r" % (e,))
    sys.exit(2)

GLib.timeout_add_seconds(limit, lambda: (loop.quit(), False)[1])
loop.run()
bus.signal_unsubscribe(sub)

if state.get("resp") != 0 or not state.get("uri"):
    print("denied or timeout: %r" % (state,))
    sys.exit(3)

src = urllib.parse.unquote(urllib.parse.urlparse(state["uri"]).path)
try:
    shutil.copyfile(src, out)
    os.chmod(out, 0o644)
except Exception as e:
    print("copy failed: %r" % (e,))
    sys.exit(4)
print("ok " + out)

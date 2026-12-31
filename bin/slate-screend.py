#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""Slate Assistant screen share: one permission, then a live view of the screen."""
import os
import sys
import time

import gi
gi.require_version("Gio", "2.0")
gi.require_version("Gst", "1.0")
from gi.repository import Gio, GLib, Gst

Gst.init(None)

STATE = os.path.expanduser("~/.local/share/jarvis")
TOKEN_FILE = os.path.join(STATE, "screencast.token")
REQ = "/tmp/slate-grab.req"
OUT = "/tmp/slate-screen.png"
READY = "/tmp/slate-screen.ready"
LOG = "/tmp/slate-screend.log"

PORTAL = "org.freedesktop.portal.Desktop"
PATH = "/org/freedesktop/portal/desktop"
IFACE = "org.freedesktop.portal.ScreenCast"

os.makedirs(STATE, exist_ok=True)
bus = Gio.bus_get_sync(Gio.BusType.SESSION)


def log(m):
    try:
        with open(LOG, "a") as f:
            f.write(time.strftime("%H:%M:%S ") + str(m) + "\n")
    except OSError:
        pass


def portal_request(method, params, token, timeout=300):
    sender = bus.get_unique_name()[1:].replace(".", "_")
    handle = "%s/request/%s/%s" % (PATH, sender, token)
    loop = GLib.MainLoop()
    st = {}

    def cb(conn, snd, path, iface, sig, prm):
        r, res = prm.unpack()
        st["r"] = r
        st["res"] = res
        loop.quit()

    sub = bus.signal_subscribe(PORTAL, "org.freedesktop.portal.Request", "Response",
                               handle, None, Gio.DBusSignalFlags.NONE, cb)
    try:
        bus.call_sync(PORTAL, PATH, IFACE, method, params, None,
                      Gio.DBusCallFlags.NONE, -1, None)
    except Exception as e:
        log("%s call failed: %r" % (method, e))
        bus.signal_unsubscribe(sub)
        return None
    GLib.timeout_add_seconds(timeout, lambda: (loop.quit(), False)[1])
    loop.run()
    bus.signal_unsubscribe(sub)
    if st.get("r") != 0:
        log("%s response=%r" % (method, st.get("r")))
        return None
    return st.get("res", {})


def open_session():
    token = "rb%d" % os.getpid()
    opts = {
        "handle_token": GLib.Variant("s", token),
        "session_handle_token": GLib.Variant("s", token),
    }
    res = None
    try:
        res = portal_request("CreateSession", GLib.Variant("(a{sv})", (opts,)), token)
    except Exception as e:
        log("CreateSession error %r" % (e,))
    if not res or "session_handle" not in res:
        res = portal_request("Create", GLib.Variant("(a{sv})", (opts,)), token + "c")
    if not res or "session_handle" not in res:
        return None, None
    session = res["session_handle"]
    log("session=%s" % session)
    parent = ""
    try:
        with open("/tmp/slate-winid") as f:
            wid = f.read().strip()
        if wid:
            parent = "x11:" + wid
    except OSError:
        pass
    log("parent=%r" % parent)
    sopts = {
        "types": GLib.Variant("u", 1),
        "multiple": GLib.Variant("b", False),
        "cursor_mode": GLib.Variant("u", 1),
        "persist_mode": GLib.Variant("u", 2),
    }
    try:
        with open(TOKEN_FILE) as f:
            rt = f.read().strip()
        if rt:
            sopts["restore_token"] = GLib.Variant("s", rt)
            log("using restore token")
    except OSError:
        pass
    res = portal_request("SelectSources",
                         GLib.Variant("(oa{sv})", (session, sopts)), token + "s")
    if res is None:
        return session, None
    res = portal_request("Start", GLib.Variant("(osa{sv})", (session, parent, {})), token + "t")
    if not res:
        return session, None
    rt = res.get("restore_token")
    if rt:
        try:
            with open(TOKEN_FILE, "w") as f:
                f.write(rt)
            log("saved restore token")
        except OSError:
            pass
    streams = res.get("streams") or []
    if not streams:
        return session, None
    return session, streams[0][0]


latest = {"buf": None}


def on_sample(sink):
    s = sink.emit("pull-sample")
    if s is not None:
        latest["buf"] = bytes(s.get_buffer().extract_duplicate().get_data())
    return Gst.FlowReturn.OK


def serve():
    session, node = open_session()
    if node is None:
        log("no stream; exiting")
        sys.exit(1)
    desc = ("pipewiresrc path=%d ! videoconvert ! videorate ! "
            "video/x-raw,framerate=1/1 ! pngenc snapshot=true ! "
            "appsink name=sink max-buffers=1 drop=true emit-signals=true" % node)
    pipe = Gst.parse_launch(desc)
    pipe.get_by_name("sink").connect("new-sample", on_sample)
    pipe.set_state(Gst.State.PLAYING)
    try:
        os.remove(READY)
    except OSError:
        pass
    open(READY, "w").close()
    log("live node=%s" % node)

    def tick():
        if os.path.exists(REQ):
            try:
                os.remove(REQ)
            except OSError:
                pass
            buf = latest["buf"]
            if buf:
                try:
                    tmp = OUT + ".tmp"
                    with open(tmp, "wb") as f:
                        f.write(buf)
                    os.replace(tmp, OUT)
                except OSError as e:
                    log("write failed %r" % (e,))
        return True

    GLib.timeout_add(200, tick)
    GLib.MainLoop().run()


if __name__ == "__main__":
    serve()

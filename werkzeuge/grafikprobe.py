"""Kurzer EGL-Gerätetest ohne X11, mit OpenGL ES und Pixelrücklesung."""
import ctypes as c
import json
import os
import sys


def probe():
    os.environ.update(__GL_SHADER_DISK_CACHE="0", MESA_SHADER_CACHE_DISABLE="true")
    egl = c.CDLL("libEGL.so.1")
    ptr, integer, uint = c.c_void_p, c.c_int, c.c_uint
    egl.eglGetProcAddress.argtypes = [c.c_char_p]
    egl.eglGetProcAddress.restype = ptr

    def function(name, result, *args):
        symbol = egl.eglGetProcAddress(name.encode())
        if not symbol:
            raise RuntimeError(name + " fehlt")
        return c.CFUNCTYPE(result, *args)(symbol)

    def check(ok, name):
        if not ok:
            raise RuntimeError(f"{name} EGL-Fehler {egl.eglGetError():#x}")

    query = function("eglQueryDevicesEXT", uint, integer, ptr, ptr)
    display = function("eglGetPlatformDisplayEXT", ptr, uint, ptr, ptr)
    initialize = function("eglInitialize", uint, ptr, ptr, ptr)
    choose = function("eglChooseConfig", uint, ptr, ptr, ptr, integer, ptr)
    surface = function("eglCreatePbufferSurface", ptr, ptr, ptr, ptr)
    context = function("eglCreateContext", ptr, ptr, ptr, ptr, ptr)
    current = function("eglMakeCurrent", uint, ptr, ptr, ptr, ptr)
    terminate = function("eglTerminate", uint, ptr)
    devices, count = (ptr * 16)(), integer()
    check(query(len(devices), devices, c.byref(count)), "Geräteliste")
    # EGL_SURFACE_TYPE=PBUFFER_BIT, R/G/B je 8 Bit, RENDERABLE_TYPE=ES2_BIT.
    config_attrs = (integer * 11)(0x3033, 1, 0x3024, 8, 0x3023, 8, 0x3022, 8,
                                  0x3040, 4, 0x3038)
    size = (integer * 5)(0x3057, 16, 0x3056, 16, 0x3038)
    version = (integer * 3)(0x3098, 2, 0x3038)
    get_string = function("glGetString", c.c_char_p, uint)
    clear_color = function("glClearColor", None, *([c.c_float] * 4))
    clear = function("glClear", None, uint)
    read_pixels = function("glReadPixels", None, integer, integer, integer, integer, uint, uint, ptr)
    gl_error = function("glGetError", uint)
    for device in devices[:count.value]:
        dpy = display(0x313F, device, None)  # EGL_PLATFORM_DEVICE_EXT
        try:
            check(dpy and initialize(dpy, None, None), "Initialisierung")
            config, found = ptr(), integer()
            check(choose(dpy, config_attrs, c.byref(config), 1, c.byref(found))
                  and found.value, "Konfiguration")
            buf = surface(dpy, config, size)
            check(buf, "Bildpuffer")
            ctx = context(dpy, config, None, version)
            check(ctx and current(dpy, buf, buf, ctx), "Grafikkontext")
            renderer = get_string(0x1F01).decode()
            pixel = (c.c_ubyte * 4)()
            for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255)):
                clear_color(*(v / 255 for v in rgb), 1)
                clear(0x4000)
                read_pixels(8, 8, 1, 1, 0x1908, 0x1401, pixel)
                if gl_error() or tuple(pixel[:3]) != rgb:
                    raise RuntimeError("Pixelvergleich fehlgeschlagen")
            yield {"renderer": renderer, "rgb": True}
        except RuntimeError as error:
            yield {"fehler": str(error)}
        finally:
            if dpy:
                current(dpy, None, None, None)
                terminate(dpy)


if __name__ == "__main__":
    try:
        results = list(probe())
    except (OSError, RuntimeError) as error:
        sys.exit(str(error))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    sys.exit(0 if any(row.get("rgb") for row in results) else 1)

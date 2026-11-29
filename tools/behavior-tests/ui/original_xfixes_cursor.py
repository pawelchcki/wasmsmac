"""Measure the cursor image and hotspot exposed by the original session's X server."""

from contextlib import contextmanager
import ctypes
from hashlib import sha256
import struct

from protocol import ProtocolError

LOCAL_SPACE = "original-element-local"
MAX_CURSOR_SIDE = 128


class XFixesCursorImage(ctypes.Structure):
    """Prefix of XFixesCursorImage in the upstream Xfixes.h ABI."""

    _fields_ = [
        ("x", ctypes.c_short), ("y", ctypes.c_short),
        ("width", ctypes.c_ushort), ("height", ctypes.c_ushort),
        ("xhot", ctypes.c_ushort), ("yhot", ctypes.c_ushort),
        ("cursor_serial", ctypes.c_ulong), ("pixels", ctypes.POINTER(ctypes.c_ulong)),
    ]


def bounds(points):
    if not points:
        return None
    return [min(x for x, _ in points), min(y for _, y in points),
            max(x for x, _ in points) + 1, max(y for _, y in points) + 1]


def geometry(position, size, hotspot, pixels, viewport):
    width, height = size
    local = [(index % width, index // width) for index, pixel in enumerate(pixels) if pixel >> 24]
    origin_x, origin_y = [point - local_point for point, local_point in zip(position, hotspot, strict=True)]
    viewport_width, viewport_height = viewport
    projected = [(origin_x + x, origin_y + y) for x, y in local]
    onscreen = [(x, y) for x, y in projected if 0 <= x < viewport_width and 0 <= y < viewport_height]
    return {
        "label": "X server mouse cursor",
        "visible": bool(onscreen),
        "clipped": len(onscreen) != len(local),
        "hotspot_viewport_point": list(position),
        "bitmap_origin_viewport_point": [origin_x, origin_y],
        "visible_bounds": bounds(onscreen),
        "visible_nontransparent_pixels": len(onscreen),
        "bitmap": {
            "space": LOCAL_SPACE,
            "size": [width, height],
            "hotspot_local_point": list(hotspot),
            "bounds": bounds(local),
            "nontransparent_pixels": len(local),
            "argb32_le_sha256": sha256(struct.pack(f"<{len(pixels)}I", *pixels)).hexdigest(),
        },
    }


class CursorReader:
    def __init__(self, display, library, fixes):
        self.display = display
        self.library = library
        self.fixes = fixes

    def read(self, viewport):
        foreign = self.fixes.XFixesGetCursorImage(self.display)
        if not foreign:
            raise ProtocolError("Original private X server returned no cursor image")
        try:
            cursor = foreign.contents
            width, height = cursor.width, cursor.height
            if (not 0 < width <= MAX_CURSOR_SIDE or not 0 < height <= MAX_CURSOR_SIDE
                    or not 0 <= cursor.xhot < width or not 0 <= cursor.yhot < height or not cursor.pixels):
                raise ProtocolError("Original private X server returned invalid cursor geometry")
            # Xlib uses an unsigned long array while the wire pixels are ARGB32.
            pixels = [cursor.pixels[index] & 0xFFFFFFFF for index in range(width * height)]
            return geometry((cursor.x, cursor.y), (width, height), (cursor.xhot, cursor.yhot), pixels, viewport)
        finally:
            self.library.XFree(foreign)


@contextmanager
def connect(display_name):
    """Open only the explicitly supplied private display and release both Xlib resources."""
    if not display_name:
        raise ProtocolError("Original cursor capture requires a private X display name")
    try:
        library = ctypes.CDLL("libX11.so.6")
        fixes = ctypes.CDLL("libXfixes.so.3")
    except OSError as error:
        raise ProtocolError("Original cursor capture requires the X11 and XFixes runtime libraries") from error
    display_type = ctypes.c_void_p
    int_pointer = ctypes.POINTER(ctypes.c_int)
    library.XOpenDisplay.argtypes = (ctypes.c_char_p,)
    library.XOpenDisplay.restype = display_type
    library.XCloseDisplay.argtypes = (display_type,)
    library.XCloseDisplay.restype = ctypes.c_int
    library.XFree.argtypes = (ctypes.c_void_p,)
    library.XFree.restype = ctypes.c_int
    fixes.XFixesQueryExtension.argtypes = (display_type, int_pointer, int_pointer)
    fixes.XFixesQueryExtension.restype = ctypes.c_int
    fixes.XFixesGetCursorImage.argtypes = (display_type,)
    fixes.XFixesGetCursorImage.restype = ctypes.POINTER(XFixesCursorImage)
    display = library.XOpenDisplay(display_name.encode())
    if not display:
        raise ProtocolError("Could not connect to the original private X display")
    try:
        event, error = ctypes.c_int(), ctypes.c_int()
        if not fixes.XFixesQueryExtension(display, ctypes.byref(event), ctypes.byref(error)):
            raise ProtocolError("Original private X display does not expose XFixes")
        yield CursorReader(display, library, fixes)
    finally:
        library.XCloseDisplay(display)

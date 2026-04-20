"""Screenshot da janela do Robot via PrintWindow do Win32."""
from __future__ import annotations

import io
from ctypes import windll

import win32gui
import win32ui
from fastmcp.utilities.types import Image
from PIL import Image as PILImage

from ..robot import get_robot


def _find_robot_hwnd() -> int:
    """Encontra o HWND da janela principal do Robot.

    Tenta primeiro `app.MainWindowHandle` (se disponível); cai para
    EnumWindows filtrando janelas visíveis com "Robot Structural Analysis"
    no título.
    """
    r = get_robot()
    for attr in ("MainWindowHandle", "HWND", "WindowHandle"):
        try:
            val = int(getattr(r.app, attr))
            if val:
                return val
        except Exception:
            continue

    matches: list[tuple[int, str]] = []

    def cb(hwnd: int, _ctx) -> bool:
        if not win32gui.IsWindowVisible(hwnd):
            return True
        title = win32gui.GetWindowText(hwnd)
        if "Robot Structural Analysis" in title or "Autodesk Robot" in title:
            matches.append((hwnd, title))
        return True

    win32gui.EnumWindows(cb, None)
    if not matches:
        raise RuntimeError("Janela do Robot não encontrada.")
    return matches[0][0]


def _capture_window_png(hwnd: int) -> bytes:
    left, top, right, bot = win32gui.GetClientRect(hwnd)
    w, h = right - left, bot - top
    if w <= 0 or h <= 0:
        raise RuntimeError(f"Dimensão inválida da janela ({w}x{h}).")

    hwnd_dc = win32gui.GetWindowDC(hwnd)
    mfc_dc = win32ui.CreateDCFromHandle(hwnd_dc)
    save_dc = mfc_dc.CreateCompatibleDC()
    bitmap = win32ui.CreateBitmap()
    bitmap.CreateCompatibleBitmap(mfc_dc, w, h)
    save_dc.SelectObject(bitmap)

    # PW_RENDERFULLCONTENT = 0x00000002 — captura mesmo se ocluído
    ok = windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 0x00000002)
    if not ok:
        windll.user32.PrintWindow(hwnd, save_dc.GetSafeHdc(), 0)

    bmp_info = bitmap.GetInfo()
    bmp_bits = bitmap.GetBitmapBits(True)
    im = PILImage.frombuffer(
        "RGB",
        (bmp_info["bmWidth"], bmp_info["bmHeight"]),
        bmp_bits,
        "raw",
        "BGRX",
        0,
        1,
    )

    win32gui.DeleteObject(bitmap.GetHandle())
    save_dc.DeleteDC()
    mfc_dc.DeleteDC()
    win32gui.ReleaseDC(hwnd, hwnd_dc)

    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def screenshot(max_width: int = 1600) -> Image:
    """Captura a janela do Robot e retorna como PNG.

    Use depois de modelar/editar pra 'ver' o resultado, ou quando o
    usuário perguntar "como está a estrutura?".

    Args:
        max_width: Redimensiona proporcionalmente se a janela for mais
            larga que isso (default 1600px).
    """
    hwnd = _find_robot_hwnd()
    png = _capture_window_png(hwnd)
    if max_width > 0:
        im = PILImage.open(io.BytesIO(png))
        if im.width > max_width:
            ratio = max_width / im.width
            new_size = (max_width, int(im.height * ratio))
            im = im.resize(new_size, PILImage.LANCZOS)
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            png = buf.getvalue()
    return Image(data=png, format="png")

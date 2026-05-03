# ui/panels.py
# Paneles con imagen de fondo difuminada — misma logica que gui.py original.
# Busca la imagen en img/uni.jpg relativo a la raiz del proyecto.

import os
from PyQt5.QtWidgets import QWidget
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPainter, QPixmap, QColor

# Raiz del proyecto = dos niveles arriba de ui/panels.py
_RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Busca en img/uni.jpg (igual que el proyecto original)
# Si no existe intenta assets/uni.jpg como fallback
def _buscar_imagen():
    for carpeta in ('img', 'assets'):
        ruta = os.path.join(_RAIZ, carpeta, 'uni.jpg')
        if os.path.exists(ruta):
            return ruta
    return ''

RUTA_IMAGEN = _buscar_imagen()


def _blur_izq(ruta):
    """Blur del panel izquierdo — igual que PanelFondo en gui.py original."""
    px = QPixmap(ruta)
    if px.isNull():
        return None
    w, h = px.width(), px.height()
    tmp = px
    for divisor in [4, 2, 1]:
        tmp = tmp.scaled(w // 12, h // 12,
                         Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        tmp = tmp.scaled(w // divisor, h // divisor,
                         Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return tmp.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def _blur_der(ruta):
    """Blur del panel derecho — igual que PanelFondoDer en gui.py original."""
    px = QPixmap(ruta)
    if px.isNull():
        return None
    w, h = px.width(), px.height()
    tmp = px
    for _ in range(3):
        tmp = tmp.scaled(max(1, w // 10), max(1, h // 10),
                         Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        tmp = tmp.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return tmp


class PanelFondo(QWidget):
    """Panel izquierdo — imagen difuminada + capa oscura para legibilidad del editor."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = _blur_izq(RUTA_IMAGEN) if RUTA_IMAGEN else None

    def paintEvent(self, event):
        p = QPainter(self)
        if self._pixmap:
            scaled = self._pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (self.width()  - scaled.width())  // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
            p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        else:
            p.fillRect(self.rect(), QColor('#0e0e0e'))
        p.end()


class PanelFondoDer(QWidget):
    """Panel derecho — imagen difuminada + capa oscura para las pestanas."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = _blur_der(RUTA_IMAGEN) if RUTA_IMAGEN else None

    def paintEvent(self, event):
        p = QPainter(self)
        if self._pixmap:
            scaled = self._pixmap.scaled(
                self.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (self.width()  - scaled.width())  // 2
            y = (self.height() - scaled.height()) // 2
            p.drawPixmap(x, y, scaled)
        p.fillRect(self.rect(), QColor(0, 0, 0, 150))
        p.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update()
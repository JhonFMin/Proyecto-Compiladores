# ui/editor.py
# Editor con numeracion de lineas, resaltado de sintaxis y zoom Ctrl+Rueda/+/-/0.
# COLORES IDENTICOS a gui.py original para que coincidan con la tabla lexica.

import re
from PyQt5.QtWidgets import QPlainTextEdit, QWidget
from PyQt5.QtCore import Qt, QRect, QSize
from PyQt5.QtGui import (
    QFont, QColor, QPainter, QSyntaxHighlighter, QTextCharFormat, QTextCursor, QPalette,
)

FONT_SIZE_DEFAULT = 12   # igual que gui.py: QFont('Consolas', 12)
FONT_SIZE_MIN     = 8
FONT_SIZE_MAX     = 28

# ── Colores exactos de gui.py original ────────────────────────────────────────
# Estos DEBEN coincidir con COLORES_TOKEN en ui/theme.py
C_KEYWORD  = '#00e5ff'   # PALABRA_CLAVE — cian
C_BUILTIN  = '#a78bfa'   # BUILTIN       — violeta
C_STRING   = '#4ade80'   # CADENA        — verde
C_NUMBER   = '#fb923c'   # NUMERO        — naranja
C_OPERATOR = '#fbbf24'   # OPERADOR      — amarillo
C_DELIM    = '#7dd3fc'   # SIMBOLO       — azul claro
C_COMMENT  = '#64748b'   # COMENTARIO    — gris (italica)
C_IDENT    = '#e8e8e8'   # IDENTIFICADOR — blanco suave

KEYWORDS_PYTHON = [
    'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await',
    'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except',
    'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
    'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'try',
    'while', 'with', 'yield',
]
BUILTINS_PYTHON = [
    'print', 'len', 'range', 'int', 'float', 'str', 'list', 'dict', 'set',
    'tuple', 'bool', 'type', 'isinstance', 'issubclass', 'hasattr', 'getattr',
    'setattr', 'delattr', 'callable', 'iter', 'next', 'enumerate', 'zip',
    'map', 'filter', 'sorted', 'reversed', 'sum', 'min', 'max', 'abs',
    'round', 'pow', 'divmod', 'chr', 'ord', 'hex', 'oct', 'bin', 'repr',
    'input', 'open', 'super', 'object', 'property', 'staticmethod',
    'classmethod', 'Exception', 'ValueError', 'TypeError', 'KeyError',
    'IndexError', 'AttributeError', 'RuntimeError', 'StopIteration',
    'NotImplementedError',
]


class Resaltador(QSyntaxHighlighter):
    def __init__(self, document):
        super().__init__(document)
        self.rules = []

        def f(color, bold=False, italic=False):
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(color))
            if bold:   fmt.setFontWeight(QFont.Bold)
            if italic: fmt.setFontItalic(True)
            return fmt

        # Palabras clave — CIAN, negrita
        kw_fmt = f(C_KEYWORD, bold=True)
        for kw in KEYWORDS_PYTHON:
            if kw not in ('True', 'False', 'None'):
                self.rules.append((re.compile(r'\b' + kw + r'\b'), kw_fmt))

        # Builtins — VIOLETA (incluyendo True/False/None)
        bi_fmt = f(C_BUILTIN)
        for bi in BUILTINS_PYTHON:
            self.rules.append((re.compile(r'\b' + bi + r'\b'), bi_fmt))
        for cv in ('True', 'False', 'None'):
            self.rules.append((re.compile(r'\b' + cv + r'\b'), bi_fmt))

        # Cadenas — VERDE
        self.rules.append((re.compile(
            r'[fFrRbBuU]{0,2}("""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')'
        ), f(C_STRING)))

        # Numeros — NARANJA
        self.rules.append((re.compile(
            r'\b(0[xX][0-9a-fA-F]+|0[oO][0-7]+|0[bB][01]+|\d+\.?\d*([eE][+-]?\d+)?[jJ]?)\b'
        ), f(C_NUMBER)))

        # Operadores — AMARILLO
        self.rules.append((re.compile(
            r'(\*\*=?|//=?|<<=?|>>=?|[+\-*/%&|^~]=?|==|!=|<=|>=|->|:=|@=?)'
        ), f(C_OPERATOR)))

        # Delimitadores — AZUL CLARO
        self.rules.append((re.compile(r'[(){}\[\]:,.]'), f(C_DELIM)))

        # Comentarios — GRIS ITALICA — AL FINAL para sobreescribir
        self.rules.append((re.compile(r'#[^\n]*'), f(C_COMMENT, italic=True)))

    def highlightBlock(self, text):
        for pattern, fmt in self.rules:
            for m in pattern.finditer(text):
                self.setFormat(m.start(), m.end() - m.start(), fmt)


class MargenLineas(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor._ancho_margen(), 0)

    def paintEvent(self, ev):
        self.editor._pintar_margen(ev)


class EditorCodigo(QPlainTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._font_size = FONT_SIZE_DEFAULT
        self._aplicar_fuente()
        self.setStyleSheet(
            'QPlainTextEdit{'
            'background:rgba(10,10,10,180);'
            'border:none;'
            'selection-background-color:#1a1a1a;'
            '}'
        )
        self._margen = MargenLineas(self)
        self._highlighter = Resaltador(self.document())
        self.blockCountChanged.connect(lambda _: self._upd_ancho())
        self.updateRequest.connect(self._upd_margen)
        self._upd_ancho()
        self.setPlainText(
            'def saludar(nombre):\n    mensaje = "Hola " + nombre\n    return mensaje\n\n'
            'edad = 20\nif edad >= 18:\n    print("Mayor de edad")\nelse:\n    print("Menor de edad")\n\n'
            'numeros = [1, 2, 3, 4, 5]\nfor n in numeros:\n    resultado = n * 2\n    print(resultado)\n'
        )

    def _aplicar_fuente(self):
        f = QFont('Consolas', self._font_size)
        if not f.exactMatch():
            f = QFont('Courier New', self._font_size)
        self.setFont(f)
        self.document().setDefaultFont(f)
        pal = self.palette()
        pal.setColor(QPalette.Text, QColor(C_IDENT))
        pal.setColor(QPalette.Base, QColor(10, 10, 10, 180))
        self.setPalette(pal)
        if hasattr(self, '_highlighter'):
            self._highlighter.rehighlight()

    def zoom_in(self):
        if self._font_size < FONT_SIZE_MAX:
            self._font_size += 1
            self._aplicar_fuente()
            self._upd_ancho()

    def zoom_out(self):
        if self._font_size > FONT_SIZE_MIN:
            self._font_size -= 1
            self._aplicar_fuente()
            self._upd_ancho()

    def zoom_reset(self):
        self._font_size = FONT_SIZE_DEFAULT
        self._aplicar_fuente()
        self._upd_ancho()

    def _ancho_margen(self):
        digitos = len(str(max(1, self.blockCount())))
        return 12 + self.fontMetrics().horizontalAdvance('9') * (digitos + 1)

    def _upd_ancho(self):
        self.setViewportMargins(self._ancho_margen(), 0, 0, 0)

    def _upd_margen(self, rect, dy):
        if dy:
            self._margen.scroll(0, dy)
        else:
            self._margen.update(0, rect.y(), self._margen.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._upd_ancho()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        cr = self.contentsRect()
        self._margen.setGeometry(QRect(cr.left(), cr.top(), self._ancho_margen(), cr.height()))

    def _pintar_margen(self, ev):
        p = QPainter(self._margen)
        p.fillRect(ev.rect(), QColor('#1c1c1c'))
        bloque = self.firstVisibleBlock()
        num    = bloque.blockNumber()
        top    = self.blockBoundingGeometry(bloque).translated(self.contentOffset()).top()
        bot    = top + self.blockBoundingRect(bloque).height()
        p.setFont(QFont('Consolas', self._font_size - 2))
        while bloque.isValid() and top <= ev.rect().bottom():
            if bloque.isVisible() and bot >= ev.rect().top():
                p.setPen(QColor('#F1E1B0'))
                p.drawText(0, int(top), self._margen.width() - 4,
                           self.fontMetrics().height(), Qt.AlignRight, str(num + 1))
            bloque = bloque.next()
            top = bot
            bot = top + self.blockBoundingRect(bloque).height()
            num += 1

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            if e.angleDelta().y() > 0: self.zoom_in()
            else:                       self.zoom_out()
        else:
            super().wheelEvent(e)

    def keyPressEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            if e.key() in (Qt.Key_Plus, Qt.Key_Equal): self.zoom_in();    return
            if e.key() == Qt.Key_Minus:                self.zoom_out();   return
            if e.key() == Qt.Key_0:                    self.zoom_reset(); return
        if e.key() == Qt.Key_Tab:
            self.insertPlainText('    ')
        else:
            super().keyPressEvent(e)

    def resaltar_linea(self, linea):
        doc    = self.document()
        bloque = doc.findBlockByLineNumber(linea - 1)
        if not bloque.isValid(): return
        cursor = self.textCursor()
        cursor.setPosition(bloque.position())
        cursor.select(QTextCursor.LineUnderCursor)
        fmt_clear = QTextCharFormat()
        fmt_clear.setBackground(QColor('transparent'))
        cursor_all = self.textCursor()
        cursor_all.select(QTextCursor.Document)
        cursor_all.setCharFormat(fmt_clear)
        fmt = QTextCharFormat()
        fmt.setBackground(QColor('#1c1a00'))
        cursor.setCharFormat(fmt)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()
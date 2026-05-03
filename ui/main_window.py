# ui/main_window.py
# Ventana principal: barra superior, splitter editor/resultados, pestanas y acciones.

import datetime
import sys
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QSplitter, QTabWidget, QTextEdit, QFileDialog,
    QInputDialog,
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QColor, QFont

from ui.theme import QSS, ACENTO, ACENTO2, BORDE, PANEL, PANEL2, TEXTO, TEXTO2, FONT_UI, FONT_MONO
from ui.editor import EditorCodigo
from ui.panels import PanelFondo, PanelFondoDer
from ui.lexical_tab import TablaLexica
from ui.syntactic_tab import PanelArbol
from ui.sessions import cargar_sesiones, guardar_sesiones, DialogoSesiones
from ui.info_tab import PanelInfo
from compiler.lexer import tokenizar
from compiler.parser import AnalizadorSintactico

INTEGRANTES = ['Jhon Mindiola', 'Jose Barreto', 'Yeleinys Gomez']


def _aplicar_titlebar(hwnd):
    """Pinta la barra de titulo de Windows con el color ambar/carbon del tema."""
    try:
        import ctypes
        # DWMWA_CAPTION_COLOR = 35  (disponible desde Windows 11 build 22000)
        # Color en formato 0x00BBGGRR
        # #111111 → R=0x11, G=0x11, B=0x11 → 0x00111111
        color_fondo = 0x00111111   # negro carbon — fondo de la barra
        dwmapi = ctypes.windll.dwmapi
        dwmapi.DwmSetWindowAttribute(
            hwnd, 35,
            ctypes.byref(ctypes.c_int(color_fondo)),
            ctypes.sizeof(ctypes.c_int)
        )
        # DWMWA_TEXT_COLOR = 36
        color_texto = 0x000BE5F5   # #F5E50B → BGR → 0x000BE5F5  ≈ ambar
        dwmapi.DwmSetWindowAttribute(
            hwnd, 36,
            ctypes.byref(ctypes.c_int(color_texto)),
            ctypes.sizeof(ctypes.c_int)
        )
    except Exception:
        pass  # En Windows 10 o Linux simplemente no hace nada


class VentanaPrincipal(QMainWindow):
    # Ventana raiz de la aplicacion: orquesta editor, tabla lexica y arbol sintactico.
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Compilador — Analisis Lexico y Sintactico')
        self.setMinimumSize(1200, 750)
        self.resize(1440, 860)
        self.setStyleSheet(QSS)
        self._build()
        self.statusBar().showMessage('Listo  —  escribe codigo Python y pulsa Analizar')
        # Colorear la barra de titulo de Windows al color del tema
        QTimer.singleShot(100, self._colorear_titlebar)

    def _colorear_titlebar(self):
        hwnd = int(self.winId())
        _aplicar_titlebar(hwnd)

    def _build(self):
        # Construye toda la UI: barra superior, splitter y pestanas.
        c = QWidget()
        self.setCentralWidget(c)
        root = QVBoxLayout(c)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._barra_superior())
        root.addWidget(self._splitter())

    # BARRA SUPERIOR

    def _barra_superior(self):
        # Construye la barra con titulo, integrantes y botones de accion — estilo ambar/carbon.
        bar = QWidget()
        bar.setFixedHeight(54)
        bar.setStyleSheet(f'background:{PANEL2};border-bottom:3px solid {ACENTO};')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(20, 0, 16, 0)
        bl.setSpacing(0)

        # Bloque titulo con linea lateral ambar
        blk = QWidget()
        blk.setStyleSheet(f'border-left:3px solid {ACENTO};padding-left:10px;')
        blk_l = QVBoxLayout(blk)
        blk_l.setContentsMargins(0, 0, 0, 0)
        blk_l.setSpacing(0)
        t1 = QLabel('COMPILADOR')
        t1.setStyleSheet(f'color:{ACENTO};font-size:11px;font-weight:800;letter-spacing:3px;font-family:Consolas;')
        t2 = QLabel('Análisis Léxico y Sintáctico')
        t2.setStyleSheet(f'color:#ffffff;font-size:10px;letter-spacing:1px;')
        blk_l.addWidget(t1)
        blk_l.addWidget(t2)
        bl.addWidget(blk)
        bl.addSpacing(24)

        # Separador
        sep_v = QWidget(); sep_v.setFixedSize(1, 30)
        sep_v.setStyleSheet(f'background:{BORDE};')
        bl.addWidget(sep_v)
        bl.addSpacing(16)

        # Integrantes
        lbl_int = QLabel('GRUPO:')
        lbl_int.setStyleSheet(f'color:#ffffff;font-size:9px;font-weight:700;letter-spacing:2px;font-family:Consolas;')
        bl.addWidget(lbl_int)
        bl.addSpacing(8)

        for i, nombre in enumerate(INTEGRANTES):
            if i > 0:
                dot = QLabel('·')
                dot.setStyleSheet(f'color:{BORDE};font-size:14px;padding:0 6px;')
                bl.addWidget(dot)
            n_lbl = QLabel(nombre)
            n_lbl.setStyleSheet(f'color:{TEXTO};font-size:11px;font-weight:600;')
            bl.addWidget(n_lbl)

        bl.addSpacing(16)
        sep_v2 = QWidget(); sep_v2.setFixedSize(1, 30)
        sep_v2.setStyleSheet(f'background:{BORDE};')
        bl.addWidget(sep_v2)
        bl.addStretch()

        # Botones
        for txt, fn in [
            ('ABRIR',    self._abrir),
            ('LIMPIAR',  self._limpiar),
            ('GUARDAR',  self._guardar_sesion),
            ('SESIONES', self._ver_sesiones),
        ]:
            b = self._mkbtn(txt, PANEL, ACENTO, fn)
            bl.addSpacing(4)
            bl.addWidget(b)

        bl.addSpacing(10)
        self.btn = self._mkbtn('▶ ANALIZAR', ACENTO, '#000000', self._analizar, 140)
        bl.addWidget(self.btn)
        return bar

    def _separador(self):
        # Linea vertical de separacion en la barra.
        sep = QWidget()
        sep.setFixedSize(1, 28)
        sep.setStyleSheet(f'background: {BORDE};')
        return sep

    def _mkbtn(self, txt, bg, fg, fn, w=None):
        # Replica exacta de _mkbtn de gui.py original.
        b = QPushButton(txt)
        b.setCursor(Qt.PointingHandCursor)
        b.setFixedHeight(34)
        if w: b.setFixedWidth(w)
        b.setStyleSheet(
            f'QPushButton{{background:{bg};color:{fg};font-weight:700;font-size:11px;'
            f'border:none;padding:0 16px;letter-spacing:0.5px;}}'
            f'QPushButton:hover{{background:{BORDE};color:{ACENTO};}}'
            f'QPushButton:disabled{{background:{PANEL2};color:#ffffff;}}'
        )
        b.clicked.connect(fn)
        return b

    # SPLITTER Y PESTANAS

    def _splitter(self):
        # Construye el splitter horizontal con el editor a la izquierda y las pestanas a la derecha.
        sp = QSplitter(Qt.Horizontal)
        sp.setHandleWidth(1)

        izq = PanelFondo()
        il = QVBoxLayout(izq)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(0)

        # Cabecera del editor
        hdr = QWidget()
        hdr.setFixedHeight(36)
        hdr.setStyleSheet(
            f'background: {PANEL};'
            f'border-bottom: 1px solid {BORDE};'
        )
        hdr_l = QHBoxLayout(hdr)
        hdr_l.setContentsMargins(16, 0, 16, 0)
        lbl_ed = QLabel('Editor  —  Python')
        lbl_ed.setStyleSheet(
            f'color: {TEXTO2}; font-size: 11px;'
            f'font-family: {FONT_UI}; font-weight: 600; letter-spacing: 0.3px;'
        )
        hdr_l.addWidget(lbl_ed)
        hdr_l.addStretch()
        self.lbl_zoom_editor = QLabel('13px')
        self.lbl_zoom_editor.setStyleSheet(
            f'color: {TEXTO2}; font-size: 10px; font-family: {FONT_MONO};'
            f'background: {PANEL2}; border: 1px solid {BORDE};'
            f'border-radius: 4px; padding: 1px 6px;'
        )
        hdr_l.addWidget(self.lbl_zoom_editor)
        il.addWidget(hdr)

        self.editor = EditorCodigo()
        self.editor.blockCountChanged.connect(lambda _: self._upd_zoom_label())
        self.editor.document().modificationChanged.connect(lambda _: self._upd_zoom_label())
        il.addWidget(self.editor)

        self.perr = QTextEdit()
        self.perr.setReadOnly(True)
        self.perr.setMaximumHeight(80)
        self.perr.setVisible(False)
        self.perr.setStyleSheet(
            f'QTextEdit {{'
            f'  background: rgba(248,81,73,0.08);'
            f'  color: #f85149;'
            f'  border: none;'
            f'  border-top: 1px solid rgba(248,81,73,0.3);'
            f'  font-family: {FONT_MONO};'
            f'  font-size: 11px;'
            f'  padding: 8px 16px;'
            f'}}'
        )
        il.addWidget(self.perr)

        der = PanelFondoDer()
        dl = QVBoxLayout(der)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(0)

        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(
            'QTabWidget::pane { background: transparent; border: none; }'
            'QTabWidget { background: transparent; }'
        )
        self.tabs.setAttribute(Qt.WA_TranslucentBackground)
        self.tlex = TablaLexica()
        self.tarb = PanelArbol()
        self.tarb.vista.editor_ref = self.editor
        self.tinfo = PanelInfo()
        self.tabs.addTab(self.tlex,  '  Léxico  ')
        self.tabs.addTab(self.tarb,  '  Sintáctico  ')
        self.tabs.addTab(self.tinfo, '  Referencia  ')
        self.tabs.currentChanged.connect(
            lambda i: QTimer.singleShot(50, self.tarb.ajustar) if i == 1 else None)
        dl.addWidget(self.tabs)

        sp.addWidget(izq)
        sp.addWidget(der)
        sp.setSizes([480, 720])
        return sp

    def _upd_zoom_label(self):
        # Actualiza el indicador de tamanio de fuente del editor.
        if hasattr(self, 'lbl_zoom_editor') and hasattr(self, 'editor'):
            self.lbl_zoom_editor.setText(f'{self.editor._font_size}px')

    # ACCIONES

    def _analizar(self):
        # Ejecuta el analisis lexico y sintactico del codigo en el editor.
        codigo = self.editor.toPlainText()
        if not codigo.strip():
            self.statusBar().showMessage('Sin codigo.')
            return

        # ── Paso 0: validar sintaxis Python con compile() ──────────────────
        # Si el codigo tiene errores de sintaxis reales de Python,
        # se muestra el error y la linea antes de hacer cualquier analisis.
        try:
            compile(codigo, '<codigo>', 'exec')
        except SyntaxError as e:
            linea   = e.lineno or '?'
            col     = e.offset or '?'
            msg     = e.msg or str(e)
            detalle = f'  {e.text.rstrip()}' if e.text else ''
            error_txt = (
                f'⚠  Error de sintaxis Python — Línea {linea}, columna {col}\n'
                f'   {msg}{detalle}'
            )
            self.perr.setMaximumHeight(90)
            self.perr.setPlainText(error_txt)
            self.perr.setVisible(True)
            # Resaltar la linea con error en el editor
            if e.lineno:
                self.editor.resaltar_linea(e.lineno)
            self.statusBar().showMessage(
                f'Error de sintaxis en línea {linea}: {msg}'
            )
            return
        except Exception as e:
            # IndentationError u otros errores de compilacion
            self.perr.setPlainText(f'⚠  Error en el código: {e}')
            self.perr.setVisible(True)
            self.statusBar().showMessage(f'Error: {e}')
            return

        # ── Paso 1: analisis lexico ────────────────────────────────────────
        self.btn.setEnabled(False)
        self.btn.setText('Analizando...')
        self.tlex.limpiar()
        self.tarb.limpiar()
        self.perr.setVisible(False)
        self.statusBar().showMessage('Analizando...')
        try:
            tokens = tokenizar(codigo)
            self.tlex.actualizar(tokens, codigo)
        except SyntaxError as e:
            self.perr.setPlainText(f'Error lexico: {e}')
            self.perr.setVisible(True)
            self.btn.setEnabled(True)
            self.btn.setText('▶ ANALIZAR')
            self.statusBar().showMessage(f'Error lexico: {e}')
            return

        # ── Paso 2: analisis sintactico ────────────────────────────────────
        arbol   = None
        errores = []
        try:
            arbol = AnalizadorSintactico(tokens).analizar()
            self.tarb.actualizar(arbol)
        except SyntaxError as e:
            errores.append(str(e))
            self.perr.setPlainText(f'Error sintactico: {e}')
            self.perr.setVisible(True)
        self.btn.setEnabled(True)
        self.btn.setText('▶ ANALIZAR')
        n  = sum(1 for t in tokens if t[0] not in ('INDENT', 'DEDENT', 'NUEVA_LINEA'))
        nd = self.tarb._cnt(arbol) if arbol else 0
        self.statusBar().showMessage(
            f'{n} tokens  ·  {nd} nodos AST' +
            (f'  ·  {len(errores)} error(es)' if errores else '')
        )

    def _abrir(self):
        # Abre un archivo .py o .txt y carga su contenido en el editor.
        ruta, _ = QFileDialog.getOpenFileName(
            self, 'Abrir archivo', '',
            'Python (*.py);;Texto (*.txt);;Todos (*.*)'
        )
        if ruta:
            with open(ruta, encoding='utf-8') as f:
                self.editor.setPlainText(f.read())
            self.statusBar().showMessage(f'Archivo cargado: {ruta}')

    def _limpiar(self):
        # Vacia el editor, las pestanas y el panel de errores.
        self.editor.setPlainText('')
        self.tlex.limpiar()
        self.tarb.limpiar()
        self.perr.setVisible(False)
        self.statusBar().showMessage('Limpiado.')

    def _guardar_sesion(self):
        # Pide un nombre y guarda el codigo actual como sesion en disco.
        codigo = self.editor.toPlainText().strip()
        if not codigo:
            self.statusBar().showMessage('No hay codigo para guardar.')
            return
        nombre, ok = QInputDialog.getText(self, 'Guardar sesion', 'Nombre:')
        if not ok or not nombre.strip(): return
        sesiones = cargar_sesiones()
        sesiones.append({
            'nombre': nombre.strip(),
            'codigo': codigo,
            'fecha':  datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
        })
        guardar_sesiones(sesiones)
        self.statusBar().showMessage(f'Sesion "{nombre}" guardada.')

    def _ver_sesiones(self):
        # Abre el dialogo de sesiones guardadas; si se elige una, la carga y analiza.
        sesiones = cargar_sesiones()
        if not sesiones:
            self.statusBar().showMessage('No hay sesiones guardadas.')
            return
        dlg = DialogoSesiones(sesiones, self)
        if dlg.exec_() and dlg.seleccion is not None:
            self.editor.setPlainText(dlg.seleccion)
            self.statusBar().showMessage('Sesion cargada.')
            QTimer.singleShot(100, self._analizar)
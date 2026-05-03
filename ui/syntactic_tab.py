# ui/syntactic_tab.py
# Pestana Fase 2: arbol sintactico visual con zoom, minimap y nodos colapsables.
# El arbol se construye a partir del diccionario devuelto por compiler/parser.py.

import os
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QGraphicsScene, QGraphicsView, QGraphicsPathItem,
    QPushButton, QFileDialog, QMessageBox,
)
from PyQt5.QtCore import Qt, QRectF, QPointF, QTimer, pyqtSignal
from PyQt5.QtGui import (
    QColor, QFont, QPen, QBrush, QPainterPath, QFontMetrics, QPainter, QPixmap,
)
from ui.theme import ACENTO, BORDE, PANEL2, AMARI, COLORES_NODO
from ui.panels import RUTA_IMAGEN

NODE_H = 40
PAD_X  = 20
PAD_Y  = 90
FSZ    = 9

# Tipos de nodo cuyo orden de hijos se invierte para mejor legibilidad visual.
_BLOQUES = {
    'PROGRAMA', 'FUNCION', 'CLASE', 'SI', 'RAMA_SI',
    'RAMA_SINO_SI', 'RAMA_SINO', 'MIENTRAS', 'PARA', 'TRY', 'CON',
}


# CONSTRUCCION DEL ARBOL

def _vnode(tipo, hijos, linea=0):
    # Crea un nodo virtual de agrupacion que no proviene directamente del parser.
    return {'tipo': tipo, '_hijos_virtual': hijos, 'linea': linea, 'valor': '', 'nombre': ''}


def _etiqueta(n):
    # Devuelve el texto que se muestra dentro del rectangulo del nodo.
    t = n.get('tipo', '?')
    nm = n.get('nombre', '')
    v  = n.get('valor', '')
    op = n.get('operador', '')
    if t == 'PROGRAMA':      return 'PROGRAMA'
    if t == 'FUNCION':       return f"def {nm}"
    if t == 'CLASE':
        h = ', '.join(n.get('herencia', []))
        return f"class {nm}" + (f"({h})" if h else '')
    if t == 'SI':            return 'if'
    if t == 'RAMA_SI':       return 'if :'
    if t == 'RAMA_SINO_SI':  return 'elif :'
    if t == 'RAMA_SINO':     return 'else :'
    if t == 'MIENTRAS':      return 'while'
    if t == 'PARA':          return f"for {n.get('variable','')} in"
    if t == 'TRY':           return 'try'
    if t == 'CON':
        a = n.get('alias') or ''
        return f"with{' as ' + a if a else ''}"
    if t == 'OPERACION':     return op or '?'
    if t == 'ASIGNACION':    return n.get('operador', '=')
    if t == 'RETORNO':       return 'return'
    if t == 'LLAMADA':       return nm
    if t == 'IMPORTAR':      return f"import {', '.join(n.get('modulos', []))}"
    if t == 'IMPORTAR_DESDE': return f"from {n.get('modulo', '')} import"
    if t in ('NUMERO', 'IDENTIFICADOR', 'CONSTANTE'): return str(v)
    if t == 'CADENA':
        s = str(v)
        return s[:20] + '...' if len(s) > 20 else s
    if t == 'LISTA':
        return '[]' if not n.get('elementos') else '[,]'
    if t == 'DICCIONARIO':   return '{:}'
    if t == 'NEGACION':      return '-'
    if t == 'NOT':           return 'not'
    if t == 'LAMBDA':        return 'lambda'
    if t in ('RAISE', 'ASSERT', 'GLOBAL', 'NONLOCAL'): return t.lower()
    if t == 'ACCESO':        return n.get('nombre', str(v))
    if t in ('GRUPO_ARGS', 'GRUPO_PARAMS'):
        kids = n.get('_hijos_virtual', [])
        return '(,)' if len(kids) > 1 else '()'
    if t == 'GRUPO_KWARGS':  return '(=)'
    if t == 'GRUPO_DICT':    return '{:}'
    return t


def _hijos(n):
    # Devuelve la lista de nodos hijo de un nodo del arbol segun su tipo.
    if not n: return []
    t = n.get('tipo')
    linea = n.get('linea', 0)

    if '_hijos_virtual' in n:
        return [x for x in n['_hijos_virtual'] if x]

    def cuerpo_expandido(cuerpo):
        # Expande sentencias SI en sus ramas dentro de un cuerpo.
        resultado = []
        for s in cuerpo or []:
            if s and s.get('tipo') == 'SI':
                resultado += [r for r in s.get('ramas', []) if r]
            elif s:
                resultado.append(s)
        return resultado

    if t == 'PROGRAMA':
        return cuerpo_expandido(n.get('cuerpo', []))

    if t == 'FUNCION':
        params = n.get('parametros', [])
        nodos_p = [{'tipo': 'IDENTIFICADOR', 'valor': p, 'linea': linea} for p in params]
        return [_vnode('GRUPO_PARAMS', nodos_p, linea)] + cuerpo_expandido(n.get('cuerpo', []))

    if t == 'CLASE':
        bases = [{'tipo': 'IDENTIFICADOR', 'valor': b, 'linea': linea} for b in n.get('herencia', [])]
        grupo = [_vnode('GRUPO_PARAMS', bases, linea)] if len(bases) > 1 else bases
        return grupo + cuerpo_expandido(n.get('cuerpo', []))

    if t == 'SI':
        return [r for r in n.get('ramas', []) if r]

    if t in ('RAMA_SI', 'RAMA_SINO_SI'):
        h = []
        if n.get('condicion'): h.append(n['condicion'])
        return h + cuerpo_expandido(n.get('cuerpo', []))

    if t == 'RAMA_SINO':
        return cuerpo_expandido(n.get('cuerpo', []))

    if t in ('MIENTRAS', 'CON', 'TRY'):
        h = []
        if t == 'MIENTRAS' and n.get('condicion'): h.append(n['condicion'])
        if t == 'CON' and n.get('expresion'):      h.append(n['expresion'])
        return h + cuerpo_expandido(n.get('cuerpo', []))

    if t == 'PARA':
        h = []
        if n.get('iterable'): h.append(n['iterable'])
        return h + cuerpo_expandido(n.get('cuerpo', []))

    if t == 'ASIGNACION':
        h = []
        if n.get('nombre'): h.append({'tipo': 'IDENTIFICADOR', 'valor': n['nombre'], 'linea': linea})
        if n.get('valor'):  h.append(n['valor'])
        return h

    if t == 'RETORNO':
        return [n['valor']] if n.get('valor') else []

    if t == 'LLAMADA':
        args = [a for a in n.get('argumentos', []) if a]
        if len(args) > 1:  return [_vnode('GRUPO_ARGS', args, linea)]
        if len(args) == 1: return [args[0]]
        return []

    if t == 'OPERACION':
        return [n['izquierda'], n['derecha']] if n.get('izquierda') and n.get('derecha') else []

    if t == 'LISTA':
        return [e for e in n.get('elementos', []) if e]

    if t in ('NEGACION', 'NOT', 'RAISE'):
        return [n['valor']] if n.get('valor') else []

    if t == 'LAMBDA':
        return [n['cuerpo']] if n.get('cuerpo') else []

    if t == 'ASSERT':
        return [n['condicion']] if n.get('condicion') else []

    return []


def _ancho(nd):
    # Calcula el ancho minimo del rectangulo del nodo segun el texto de su etiqueta.
    fm = QFontMetrics(QFont('Consolas', FSZ))
    return max(140, fm.horizontalAdvance(_etiqueta(nd)) + 40)


# ESTRUCTURA DE DATOS PARA EL LAYOUT

class NodoGrafico:
    # Nodo del arbol grafico con posicion, subtree width y estado de colapso.
    def __init__(self, nd, ar=''):
        self.nodo = nd
        self.ar   = ar
        self.hijos = []
        self.x = self.y = self.sw = 0.0
        self.col = False  # True cuando el nodo esta colapsado

    def vis(self):
        # Devuelve los hijos visibles: lista vacia si esta colapsado.
        return [] if self.col else self.hijos


def _build_ng(nd, depth=0):
    # Construye el arbol de NodoGrafico recursivamente desde el diccionario del parser.
    if depth > 14 or not nd: return None
    ng = NodoGrafico(nd)
    for h in _hijos(nd):
        hg = _build_ng(h, depth + 1)
        if hg: ng.hijos.append(hg)
    return ng


def _layout(raiz):
    # Calcula la posicion (x, y) de cada nodo usando un algoritmo bottom-up / top-down.
    def post(ng):
        # Calcula el ancho del subarbol de cada nodo de abajo hacia arriba.
        w = _ancho(ng.nodo)
        vis = ng.vis()
        for h in vis: post(h)
        if not vis:
            ng.sw = w
        else:
            tot = sum(h.sw for h in vis) + PAD_X * (len(vis) - 1)
            ng.sw = max(w, tot)
            pos = 0
            hijos_ord = list(reversed(vis)) if ng.nodo.get('tipo') in _BLOQUES else vis
            for h in hijos_ord:
                h.x = pos + h.sw / 2
                pos += h.sw + PAD_X
            ng.x = ng.sw / 2

    def pre(ng, ox, d):
        # Asigna posicion final a cada nodo de arriba hacia abajo.
        ng.x += ox
        ng.y = d * (NODE_H + PAD_Y)
        for h in ng.vis():
            pre(h, ng.x - ng.sw / 2, d + 1)

    post(raiz)
    pre(raiz, 0, 0)


# ITEMS DE LA ESCENA

class NodoItem(QGraphicsPathItem):
    # Rectangulo clickeable que representa un nodo en la escena grafica.
    def __init__(self, ng, vista):
        super().__init__()
        self.ng   = ng
        self.vista = vista
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e):
        # Al hacer clic izquierdo, resalta la linea en el editor y colapsa/expande el nodo.
        if e.button() == Qt.LeftButton:
            linea = self.ng.nodo.get('linea', 0)
            if linea and self.vista.editor_ref:
                self.vista.editor_ref.resaltar_linea(linea)
            if self.ng.hijos:
                self.ng.col = not self.ng.col
                QTimer.singleShot(0, self.vista.redibujar)
        super().mousePressEvent(e)

    def hoverEnterEvent(self, e):
        p = self.pen(); p.setWidth(3); self.setPen(p)
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):
        p = self.pen(); p.setWidth(2); self.setPen(p)
        super().hoverLeaveEvent(e)


# VISTA PRINCIPAL DEL ARBOL

class VistaArbol(QGraphicsView):
    zoom_changed = pyqtSignal(int)  # emite el porcentaje de zoom actual

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene()
        self.setScene(self.scene)
        self._raiz     = None
        self.editor_ref = None  # referencia al EditorCodigo para resaltar lineas
        self._fondo    = self._cargar_fondo()
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setBackgroundBrush(QBrush(Qt.black))
        self.setStyleSheet('border:none;')

    def _cargar_fondo(self):
        # Carga y difumina la imagen de fondo del panel del arbol.
        px = QPixmap(RUTA_IMAGEN)
        if px.isNull(): return None
        w, h = px.width(), px.height()
        tmp = px
        for _ in range(3):
            tmp = tmp.scaled(max(1, w // 10), max(1, h // 10),
                             Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
            tmp = tmp.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        return tmp

    def drawBackground(self, painter, rect):
        # Dibuja la imagen difuminada como fondo de la escena grafica.
        if self._fondo:
            vr = self.viewport().rect()
            scaled = self._fondo.scaled(
                vr.size(), Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            x = (vr.width()  - scaled.width())  // 2
            y = (vr.height() - scaled.height()) // 2
            painter.save()
            painter.resetTransform()
            painter.drawPixmap(x, y, scaled)
            painter.fillRect(vr, QColor(0, 0, 0, 160))
            painter.restore()
        else:
            painter.fillRect(rect, QColor('#0e0e0e'))

    def wheelEvent(self, e):
        # Aplica zoom centrado en el cursor y emite el porcentaje actual.
        f = 1.15 if e.angleDelta().y() > 0 else 1 / 1.15
        self.scale(f, f)
        self.zoom_changed.emit(int(self.transform().m11() * 100))

    def dibujar(self, raiz):
        # Recibe la raiz del arbol grafico y lanza el primer render.
        self._raiz = raiz
        self._render()

    def redibujar(self):
        # Vuelve a renderizar el arbol manteniendo la posicion de la camara (usado al colapsar).
        if self._raiz: self._render(keep=True)

    def _render(self, keep=False):
        # Limpia la escena, recalcula el layout y dibuja todos los nodos y aristas.
        pt = self.transform()
        pc = self.mapToScene(self.viewport().rect().center())
        self.scene.clear()
        if not self._raiz: return
        _layout(self._raiz)
        self._rec(self._raiz)
        self.scene.setSceneRect(self.scene.itemsBoundingRect().adjusted(-60, -60, 60, 60))
        if keep:
            self.setTransform(pt)
            self.centerOn(pc)

    def _rec(self, ng):
        # Dibuja recursivamente aristas y luego el nodo actual.
        for h in ng.vis():
            self._rec(h)
            self._arista(ng.x, ng.y, h.x, h.y)
        self._nodo(ng)

    def _arista(self, px, py, cx, cy):
        # Dibuja una curva de Bezier entre un nodo padre y un hijo.
        p1 = QPointF(px, py + NODE_H / 2)
        p2 = QPointF(cx, cy - NODE_H / 2)
        path = QPainterPath()
        path.moveTo(p1)
        my = (p1.y() + p2.y()) / 2
        path.cubicTo(QPointF(p1.x(), my), QPointF(p2.x(), my), p2)
        it = QGraphicsPathItem(path)
        it.setPen(QPen(QColor('#FFFFFF'), 1.5, Qt.SolidLine))
        self.scene.addItem(it)

    def _nodo(self, ng):
        # Dibuja el rectangulo redondeado, la etiqueta, el badge de colapso y el triangulo indicador.
        nd  = ng.nodo
        txt = _etiqueta(nd)
        t   = nd.get('tipo', '')
        cols = COLORES_NODO.get(t, ('#94a3b8', '#0d1520'))
        fg = QColor(cols[0])
        bg = QColor(cols[1])
        bold = t in ('PROGRAMA', 'FUNCION', 'CLASE')
        w  = _ancho(nd)
        cx = ng.x
        cy = ng.y
        path = QPainterPath()
        path.addRoundedRect(QRectF(cx - w/2, cy - NODE_H/2, w, NODE_H), 8, 8)
        item = NodoItem(ng, self)
        item.setPath(path)
        item.setBrush(QBrush(bg))
        item.setPen(QPen(fg, 2))
        self.scene.addItem(item)
        if ng.col and ng.hijos:
            b = self.scene.addText(f'+{len(ng.hijos)}')
            b.setDefaultTextColor(QColor(AMARI))
            b.setFont(QFont('Consolas', 7, QFont.Bold))
            b.setPos(cx + w/2 - b.boundingRect().width() - 2,
                     cy - NODE_H/2 - b.boundingRect().height() + 4)
        tx = self.scene.addText(txt)
        tx.setDefaultTextColor(fg)
        font = QFont('Consolas', FSZ)
        font.setBold(bold)
        tx.setFont(font)
        tx.setPos(cx - tx.boundingRect().width() / 2, cy - tx.boundingRect().height() / 2)
        if ng.hijos:
            arr = '▲' if ng.col else '▼'
            tri = self.scene.addText(arr)
            tri.setDefaultTextColor(QColor(fg.red(), fg.green(), fg.blue(), 100))
            tri.setFont(QFont('Segoe UI', 6))
            tri.setPos(cx - tri.boundingRect().width() / 2,
                       cy + NODE_H/2 - tri.boundingRect().height())


# MINIMAP

class MiniMapa(QWidget):
    # Vista en miniatura del arbol completo con rectangulo que indica la zona visible.
    def __init__(self, vista, parent=None):
        super().__init__(parent)
        self.vista = vista
        self.setFixedSize(160, 100)
        self.setStyleSheet(f'background:#0a0a0a;border:1px solid {BORDE};border-radius:2px;')
        QTimer(self, timeout=self.update, interval=300).start()

    def paintEvent(self, ev):
        # Dibuja los nodos en miniatura y el rectangulo del viewport actual.
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor(PANEL2))
        sc = self.vista.scene
        if not sc.items(): return
        sr = sc.sceneRect()
        if sr.width() == 0 or sr.height() == 0: return
        mg = 6
        aw = self.width() - mg * 2
        ah = self.height() - mg * 2
        s  = min(aw / sr.width(), ah / sr.height())
        ox = mg + (aw - sr.width() * s) / 2
        oy = mg + (ah - sr.height() * s) / 2

        def mm(pt):
            return QPointF(ox + (pt.x() - sr.x()) * s, oy + (pt.y() - sr.y()) * s)

        for item in sc.items():
            if isinstance(item, NodoItem):
                r  = item.boundingRect()
                c  = mm(item.mapToScene(r.center()))
                ww = r.width() * s
                hh = r.height() * s
                p.setPen(QPen(item.pen().color(), 0.8))
                p.setBrush(QBrush(item.brush().color()))
                p.drawRoundedRect(QRectF(c.x() - ww/2, c.y() - hh/2, ww, hh), 2, 2)

        vr = self.vista.mapToScene(self.vista.viewport().rect()).boundingRect()
        p.setPen(QPen(QColor(ACENTO), 1))
        p.setBrush(QBrush(QColor(0, 229, 255, 20)))
        p.drawRect(QRectF(mm(vr.topLeft()), mm(vr.bottomRight())))
        p.end()


# PANEL CONTENEDOR

class PanelArbol(QWidget):
    # Contenedor de la vista del arbol con barra de controles, indicador de zoom y minimap.
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build()

    def _build(self):
        self.setAttribute(Qt.WA_TranslucentBackground)
        lo = QVBoxLayout(self)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.setSpacing(0)

        bar = QWidget()
        bar.setStyleSheet(f'background:rgba(28,28,28,200);border-bottom:1px solid {BORDE};')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 6, 12, 6)
        bl.setSpacing(10)

        self.lbl = QLabel('0 nodos')
        self.lbl.setStyleSheet(f'color:{ACENTO};font-weight:bold;font-size:13px;')
        bl.addWidget(self.lbl)

        hint = QLabel('Rueda: zoom  |  Arrastrar: mover  |  Clic: colapsar/expandir')
        hint.setStyleSheet('color:#ffffff;font-size:10px;')
        bl.addWidget(hint)
        bl.addStretch()

        self.lbl_zoom = QLabel('100%')
        self.lbl_zoom.setFixedWidth(52)
        self.lbl_zoom.setAlignment(Qt.AlignCenter)
        self.lbl_zoom.setStyleSheet(
            f'color:#ffffff;font-size:11px;font-family:Consolas;'
            f'background:{PANEL2};border:1px solid {BORDE};border-radius:3px;padding:1px 4px;'
        )
        bl.addWidget(self.lbl_zoom)

        btn = QPushButton('Ajustar')
        btn.setFixedSize(90, 26)
        btn.setCursor(Qt.PointingHandCursor)
        btn.setStyleSheet(
            f'QPushButton{{background:{BORDE};color:{ACENTO};border:1px solid {BORDE};'
            f'font-size:11px;padding:0 8px;}}'
            f'QPushButton:hover{{background:#1e3a5a;}}'
        )
        btn.clicked.connect(self.ajustar)
        bl.addWidget(btn)

        btn_exp = QPushButton('PNG')
        btn_exp.setFixedSize(80, 26)
        btn_exp.setCursor(Qt.PointingHandCursor)
        btn_exp.setToolTip('Exportar arbol sintactico como imagen PNG de alta calidad')
        btn_exp.setStyleSheet(
            f'QPushButton{{background:{BORDE};color:#58a6ff;border:1px solid #58a6ff;'
            f'font-size:11px;padding:0 8px;font-weight:600;}}'
            f'QPushButton:hover{{background:rgba(88,166,255,0.12);}}'
        )
        btn_exp.clicked.connect(self._exportar_png)
        bl.addWidget(btn_exp)
        lo.addWidget(bar)

        self.vista = VistaArbol()
        self.vista.zoom_changed.connect(lambda p: self.lbl_zoom.setText(f'{p}%'))
        lo.addWidget(self.vista)

        self.mm = MiniMapa(self.vista, self.vista)
        self.mm.move(8, 8)
        self.mm.raise_()

    def resizeEvent(self, e):
        # Reposiciona el minimap en la esquina inferior derecha al cambiar el tamano.
        super().resizeEvent(e)
        if hasattr(self, 'mm') and hasattr(self, 'vista'):
            self.mm.setParent(self.vista)
            self.mm.move(self.vista.width() - 170, self.vista.height() - 110)
            self.mm.raise_()

    def ajustar(self):
        # Encuadra todo el arbol en la vista y actualiza el indicador de zoom.
        if not self.vista.scene.items(): return
        sr = self.vista.scene.sceneRect()
        vw = self.vista.viewport().width()
        vh = self.vista.viewport().height()
        if sr.width() == 0 or sr.height() == 0: return
        escala = min(vw / sr.width(), vh / sr.height()) * 0.92
        self.vista.resetTransform()
        self.vista.scale(escala, escala)
        self.vista.centerOn(sr.center())
        self.lbl_zoom.setText(f'{int(escala * 100)}%')

    def limpiar(self):
        # Vacia la escena y reinicia el contador de nodos.
        self.vista.scene.clear()
        self.vista._raiz = None
        self.lbl.setText('0 nodos')

    def actualizar(self, arbol):
        # Recibe el arbol del parser, construye los NodoGrafico y los dibuja.
        self.vista.scene.clear()
        self.vista._raiz = None
        if not arbol:
            self.lbl.setText('0 nodos')
            return
        rng = _build_ng(arbol)
        if rng:
            self.vista.dibujar(rng)
            self.lbl.setText(f'{self._cnt(arbol)} nodos')
            self.ajustar()

    def _cnt(self, n):
        # Cuenta recursivamente el total de nodos del arbol.
        if not n: return 0
        return 1 + sum(self._cnt(h) for h in _hijos(n))

    def _exportar_png(self):
        # Exporta el arbol sintactico completo a una imagen PNG de alta calidad (3x).
        if not self.vista.scene.items():
            QMessageBox.information(self, 'Sin arbol', 'No hay arbol para exportar.')
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self, 'Exportar arbol sintactico', 'arbol_sintactico.png',
            'Imagen PNG (*.png)'
        )
        if not ruta:
            return

        ESCALA = 3  # factor de supersampling para alta calidad
        sc = self.vista.scene
        sr = sc.itemsBoundingRect().adjusted(-80, -80, 80, 80)

        w = int(sr.width()  * ESCALA)
        h = int(sr.height() * ESCALA)
        img = QPixmap(w, h)
        img.fill(QColor('#0d1117'))

        painter = QPainter(img)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.scale(ESCALA, ESCALA)

        # Fondo degradado oscuro
        from PyQt5.QtGui import QLinearGradient
        grad = QLinearGradient(0, 0, 0, sr.height())
        grad.setColorAt(0, QColor('#0d1117'))
        grad.setColorAt(1, QColor('#161b22'))
        painter.fillRect(QRectF(0, 0, sr.width(), sr.height()), grad)

        # Renderizar la escena (sin fondo de imagen del viewport)
        sc.render(painter, QRectF(0, 0, sr.width(), sr.height()), sr)
        painter.end()

        if img.save(ruta, 'PNG', 100):
            QMessageBox.information(
                self, 'Exportado',
                f'Arbol exportado exitosamente:\n{ruta}\n\nResolucion: {w} x {h} px (calidad 3x)'
            )
        else:
            QMessageBox.critical(self, 'Error', f'No se pudo guardar la imagen en:\n{ruta}')
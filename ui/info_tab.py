# ui/info_tab.py
# Pestana de referencia: teoria del compilador, categorias de tokens,
# tipos de nodos AST y palabras clave de Python.

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea,
    QFrame, QGridLayout,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont

from ui.theme import BG, PANEL, PANEL2, BORDE, ACENTO, TEXTO, TEXTO2

# Colores exactos del resaltador/tabla — para las tarjetas de tokens
C_KW   = '#00e5ff'  # cian — PALABRA_CLAVE
C_BI   = '#a78bfa'
C_STR  = '#4ade80'
C_NUM  = '#fb923c'
C_OP   = '#fbbf24'
C_DEL  = '#7dd3fc'
C_COM  = '#64748b'
C_ID   = '#e8e8e8'


def _sep():
    """Linea divisora horizontal."""
    l = QFrame()
    l.setFrameShape(QFrame.HLine)
    l.setStyleSheet(f'color:{BORDE};background:{BORDE};border:none;max-height:1px;')
    return l


def _titulo(texto, color=None):
    lbl = QLabel(texto)
    lbl.setStyleSheet(
        f'color:{color or ACENTO};font-size:13px;font-weight:800;'
        f'letter-spacing:2px;font-family:Consolas;'
        f'border-left:3px solid {color or ACENTO};padding-left:10px;'
        f'margin-top:6px;'
    )
    return lbl


def _parrafo(texto):
    lbl = QLabel(texto)
    lbl.setWordWrap(True)
    lbl.setStyleSheet(
        f'color:{TEXTO};font-size:11px;font-family:"Segoe UI",Arial;'
        f'line-height:1.6;padding:2px 0;'
    )
    return lbl


def _chip(texto, color):
    """Pequeña etiqueta coloreada estilo badge."""
    w = QWidget()
    w.setFixedHeight(26)
    w.setStyleSheet(
        f'background:rgba({_hex_to_rgb(color)},0.12);'
        f'border:1px solid {color};border-radius:4px;'
    )
    lay = QHBoxLayout(w)
    lay.setContentsMargins(8, 0, 8, 0)
    lbl = QLabel(texto)
    lbl.setStyleSheet(
        f'color:{color};font-size:10px;font-weight:700;'
        f'font-family:Consolas;background:transparent;border:none;'
    )
    lay.addWidget(lbl)
    return w


def _hex_to_rgb(h):
    h = h.lstrip('#')
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f'{r},{g},{b}'


def _tarjeta_token(tipo, color, categoria, ejemplos, descripcion):
    """Tarjeta de una categoria de token con color, ejemplos y descripcion."""
    card = QWidget()
    card.setStyleSheet(
        f'background:{PANEL};border:1px solid {BORDE};border-radius:6px;'
        f'border-left:3px solid {color};'
    )
    lay = QVBoxLayout(card)
    lay.setContentsMargins(12, 10, 12, 10)
    lay.setSpacing(4)

    # Encabezado: tipo + categoria
    top = QHBoxLayout()
    t_lbl = QLabel(tipo)
    t_lbl.setStyleSheet(
        f'color:{color};font-size:12px;font-weight:800;'
        f'font-family:Consolas;background:transparent;border:none;'
    )
    cat_lbl = QLabel(categoria)
    cat_lbl.setStyleSheet(
        f'color:{TEXTO2};font-size:10px;font-family:"Segoe UI";'
        f'background:transparent;border:none;'
    )
    top.addWidget(t_lbl)
    top.addStretch()
    top.addWidget(cat_lbl)
    lay.addLayout(top)

    # Descripcion
    d_lbl = QLabel(descripcion)
    d_lbl.setWordWrap(True)
    d_lbl.setStyleSheet(
        f'color:{TEXTO2};font-size:10px;font-family:"Segoe UI";'
        f'background:transparent;border:none;'
    )
    lay.addWidget(d_lbl)

    # Ejemplos
    ej_lbl = QLabel(f'Ej: {ejemplos}')
    ej_lbl.setStyleSheet(
        f'color:{color};font-size:10px;font-family:Consolas;'
        f'background:transparent;border:none;opacity:0.8;'
    )
    lay.addWidget(ej_lbl)
    return card


def _tarjeta_nodo(tipo, color, bg_color, descripcion):
    card = QWidget()
    card.setStyleSheet(
        f'background:{PANEL};border:1px solid {BORDE};border-radius:6px;'
        f'border-left:3px solid {color};'
    )
    lay = QHBoxLayout(card)
    lay.setContentsMargins(10, 8, 10, 8)
    lay.setSpacing(10)

    # Miniatura del nodo
    nodo_lbl = QLabel(tipo)
    nodo_lbl.setFixedWidth(120)
    nodo_lbl.setAlignment(Qt.AlignCenter)
    nodo_lbl.setStyleSheet(
        f'background:{bg_color};color:{color};'
        f'border:1px solid {color};border-radius:4px;'
        f'font-family:Consolas;font-size:9px;font-weight:700;'
        f'padding:4px 6px;'
    )
    lay.addWidget(nodo_lbl)

    desc_lbl = QLabel(descripcion)
    desc_lbl.setWordWrap(True)
    desc_lbl.setStyleSheet(
        f'color:{TEXTO};font-size:10px;font-family:"Segoe UI";'
        f'background:transparent;border:none;'
    )
    lay.addWidget(desc_lbl)
    return card


class PanelInfo(QWidget):
    """Pestana de referencia teorica del compilador."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._build()

    def _build(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Area scrollable
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f'QScrollArea{{background:transparent;border:none;}}'
            f'QScrollBar:vertical{{background:{PANEL2};width:6px;border:none;}}'
            f'QScrollBar::handle:vertical{{background:{BORDE};border-radius:3px;min-height:20px;}}'
            f'QScrollBar::handle:vertical:hover{{background:{ACENTO};}}'
            f'QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0;}}'
        )

        contenido = QWidget()
        contenido.setStyleSheet(f'background:transparent;')
        lay = QVBoxLayout(contenido)
        lay.setContentsMargins(24, 20, 24, 30)
        lay.setSpacing(14)

        # ── ENCABEZADO ──────────────────────────────────────────────────
        hdr = QWidget()
        hdr.setStyleSheet(
            f'background:{PANEL};border:1px solid {BORDE};'
            f'border-bottom:3px solid {ACENTO};border-radius:6px;'
        )
        hdr_l = QVBoxLayout(hdr)
        hdr_l.setContentsMargins(20, 14, 20, 14)
        hdr_l.setSpacing(4)

        t = QLabel('REFERENCIA DEL COMPILADOR')
        t.setStyleSheet(
            f'color:{ACENTO};font-size:14px;font-weight:800;'
            f'letter-spacing:3px;font-family:Consolas;'
        )
        s = QLabel('Análisis Léxico y Sintáctico de código Python  ·  Universidad de La Guajira')
        s.setStyleSheet(
            f'color:{TEXTO2};font-size:11px;font-family:"Segoe UI";'
        )
        hdr_l.addWidget(t)
        hdr_l.addWidget(s)
        lay.addWidget(hdr)

        # ── FASES DEL COMPILADOR ────────────────────────────────────────
        lay.addWidget(_titulo('FASES DEL COMPILADOR'))
        fases_w = QWidget()
        fases_lay = QHBoxLayout(fases_w)
        fases_lay.setContentsMargins(0, 0, 0, 0)
        fases_lay.setSpacing(10)

        for num, nombre, color, desc in [
            ('01', 'ANÁLISIS LÉXICO',    '#00e5ff',
             'Convierte el código fuente (texto) en una secuencia de tokens. '
             'Cada token es la unidad mínima del lenguaje: una palabra clave, '
             'un número, un operador, etc. Se ignoran espacios y comentarios estructurales.'),
            ('02', 'ANÁLISIS SINTÁCTICO', '#4ade80',
             'Toma la lista de tokens y verifica que su estructura sea gramaticalmente '
             'correcta según las reglas del lenguaje Python. Produce el Árbol Sintáctico '
             'Abstracto (AST) que representa la jerarquía del programa.'),
            ('03', 'ÁRBOL AST',           '#fbbf24',
             'Representación jerárquica del programa. Cada nodo es una construcción '
             'del lenguaje: funciones, clases, condicionales, bucles, expresiones. '
             'Es la base para fases posteriores como generación de código.'),
        ]:
            card = QWidget()
            card.setStyleSheet(
                f'background:{PANEL};border:1px solid {BORDE};'
                f'border-top:3px solid {color};border-radius:6px;'
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(14, 12, 14, 12)
            cl.setSpacing(6)
            n_lbl = QLabel(num)
            n_lbl.setStyleSheet(
                f'color:{color};font-size:22px;font-weight:800;'
                f'font-family:Consolas;background:transparent;border:none;'
            )
            nm_lbl = QLabel(nombre)
            nm_lbl.setStyleSheet(
                f'color:{color};font-size:11px;font-weight:700;'
                f'letter-spacing:1px;font-family:Consolas;'
                f'background:transparent;border:none;'
            )
            d_lbl = QLabel(desc)
            d_lbl.setWordWrap(True)
            d_lbl.setStyleSheet(
                f'color:{TEXTO2};font-size:10px;font-family:"Segoe UI";'
                f'background:transparent;border:none;'
            )
            cl.addWidget(n_lbl)
            cl.addWidget(nm_lbl)
            cl.addWidget(d_lbl)
            fases_lay.addWidget(card)

        lay.addWidget(fases_w)
        lay.addWidget(_sep())

        # ── CATEGORÍAS DE TOKENS ────────────────────────────────────────
        lay.addWidget(_titulo('CATEGORÍAS DE TOKENS'))
        lay.addWidget(_parrafo(
            'El analizador léxico clasifica cada fragmento del código en una de estas categorías. '
            'Los colores en el editor y en la tabla siempre coinciden.'
        ))

        grid = QWidget()
        g_lay = QGridLayout(grid)
        g_lay.setContentsMargins(0, 0, 0, 0)
        g_lay.setSpacing(8)

        tokens_info = [
            ('PALABRA_CLAVE', C_KW,  'Estructura',
             'if · else · def · for · while · return · class · import · try · with',
             'Palabras reservadas del lenguaje Python. No pueden usarse como nombres de variables.'),
            ('BUILTIN',       C_BI,  'Función/Tipo',
             'print · len · range · int · str · list · Exception · type',
             'Identificadores predefinidos por Python. Funciones y tipos disponibles sin importar.'),
            ('CADENA',        C_STR, 'Literal',
             '"hola" · \'mundo\' · """texto\nmultilinea"""',
             'Secuencias de caracteres delimitadas por comillas simples o dobles.'),
            ('NUMERO',        C_NUM, 'Literal',
             '42 · 3.14 · 0xFF · 0b1010 · 1.5e-3',
             'Literales numéricos: enteros, decimales, hexadecimales, binarios, científicos.'),
            ('OPERADOR',      C_OP,  'Operación',
             '+ · - · * · / · == · != · <= · >= · and · or · not',
             'Símbolos que representan operaciones aritméticas, relacionales o lógicas.'),
            ('SIMBOLO',       C_DEL, 'Delimitador',
             '( ) [ ] { } : , . ;',
             'Caracteres que delimitan estructuras: paréntesis, corchetes, llaves, dos puntos.'),
            ('IDENTIFICADOR', C_ID,  'Nombre',
             'nombre · saldo · calcular · MiClase · _privado',
             'Nombres definidos por el programador: variables, funciones, clases, parámetros.'),
            ('COMENTARIO',    C_COM, 'Documentación',
             '# Este es un comentario  · # TODO: implementar',
             'Texto ignorado por el compilador. Sirve para documentar el código fuente.'),
        ]

        for i, (tipo, color, cat, ej, desc) in enumerate(tokens_info):
            g_lay.addWidget(_tarjeta_token(tipo, color, cat, ej, desc), i // 2, i % 2)

        lay.addWidget(grid)
        lay.addWidget(_sep())

        # ── TIPOS DE NODOS AST ──────────────────────────────────────────
        lay.addWidget(_titulo('NODOS DEL ÁRBOL SINTÁCTICO (AST)'))
        lay.addWidget(_parrafo(
            'El árbol sintáctico abstracto representa la estructura jerárquica del programa. '
            'Cada nodo corresponde a una construcción del lenguaje. '
            'Haz clic sobre cualquier nodo del árbol para resaltar su línea en el editor.'
        ))

        # Colores identicos a COLORES_NODO en theme.py
        CK = '#00e5ff'   # cian   — palabras clave
        CO = '#fbbf24'   # amarillo — operadores
        CB = '#a78bfa'   # violeta  — builtins/llamadas
        CS = '#4ade80'   # verde    — cadenas
        CN = '#fb923c'   # naranja  — numeros
        CD = '#7dd3fc'   # azul claro — delimitadores
        CI = '#e8e8e8'   # blanco   — identificadores
        nodos_info = [
            ('PROGRAMA',      CK, '#001a20', 'Nodo raíz. Contiene todas las sentencias del nivel superior del archivo.'),
            ('FUNCION',       CK, '#001a20', 'Definición de función con def. Incluye nombre, parámetros y cuerpo.'),
            ('CLASE',         CK, '#001a20', 'Definición de clase con class. Puede tener herencia y métodos.'),
            ('RAMA_SI',       CK, '#001520', 'Rama if de un condicional. Contiene la condición y el bloque verdadero.'),
            ('RAMA_SINO_SI',  CK, '#001520', 'Rama elif. Condición alternativa que se evalúa si la anterior fue falsa.'),
            ('RAMA_SINO',     CK, '#001520', 'Rama else. Bloque que se ejecuta si todas las condiciones anteriores fueron falsas.'),
            ('PARA',          CK, '#001a20', 'Bucle for. Itera sobre una secuencia con una variable de control.'),
            ('MIENTRAS',      CK, '#001a20', 'Bucle while. Repite mientras una condición sea verdadera.'),
            ('ASIGNACION',    CO, '#1a1500', 'Asignación de valor. Puede ser =, +=, -=, *=, /= u otro operador compuesto.'),
            ('LLAMADA',       CB, '#140d20', 'Llamada a función o método. Incluye el nombre y la lista de argumentos.'),
            ('OPERACION',     CO, '#1a1500', 'Expresión binaria: suma, resta, comparación, operación lógica, etc.'),
            ('RETORNO',       CK, '#001520', 'Sentencia return. Devuelve un valor desde una función.'),
            ('IMPORTAR',      CK, '#001520', 'Sentencia import. Carga un módulo completo al espacio de nombres.'),
            ('IMPORTAR_DESDE',CK, '#001520', 'Sentencia from ... import. Importa nombres específicos de un módulo.'),
            ('TRY',           CK, '#001a20', 'Bloque try/except. Captura y maneja excepciones en tiempo de ejecución.'),
            ('GRUPO_PARAMS',  CD, '#041420', 'Nodo virtual que agrupa los parámetros de una función definida.'),
            ('GRUPO_ARGS',    CD, '#041420', 'Nodo virtual que agrupa los argumentos de una llamada a función.'),
            ('ACCESO',        CI, '#111111', 'Acceso a atributo: self.nombre, objeto.método, módulo.función.'),
        ]

        nodos_grid = QWidget()
        ng_lay = QGridLayout(nodos_grid)
        ng_lay.setContentsMargins(0, 0, 0, 0)
        ng_lay.setSpacing(6)
        for i, (tipo, color, bg, desc) in enumerate(nodos_info):
            ng_lay.addWidget(_tarjeta_nodo(tipo, color, bg, desc), i // 2, i % 2)
        lay.addWidget(nodos_grid)
        lay.addWidget(_sep())

        # ── PALABRAS CLAVE ──────────────────────────────────────────────
        lay.addWidget(_titulo('PALABRAS CLAVE DE PYTHON', C_KW))
        lay.addWidget(_parrafo(
            'Python 3 tiene 35 palabras clave reservadas. No pueden usarse como '
            'identificadores. El compilador las clasifica como PALABRA_CLAVE.'
        ))
        kw_w = QWidget()
        kw_lay = QHBoxLayout(kw_w)
        kw_lay.setContentsMargins(0, 4, 0, 4)
        kw_lay.setSpacing(6)
        kw_lay.setAlignment(Qt.AlignLeft)

        grupos = {
            'Control de flujo': ['if', 'elif', 'else', 'for', 'while', 'break', 'continue', 'pass'],
            'Funciones/Clases': ['def', 'class', 'return', 'yield', 'lambda'],
            'Excepciones':      ['try', 'except', 'finally', 'raise', 'assert'],
            'Módulos':          ['import', 'from', 'as'],
            'Operadores':       ['and', 'or', 'not', 'in', 'is'],
            'Otros':            ['True', 'False', 'None', 'global', 'nonlocal', 'del', 'with', 'async', 'await'],
        }

        colores_grupos = ['#00e5ff', '#4ade80', '#f87171', '#c084fc', '#fbbf24', '#94a3b8']

        kw_outer = QWidget()
        kw_outer_lay = QVBoxLayout(kw_outer)
        kw_outer_lay.setContentsMargins(0, 0, 0, 0)
        kw_outer_lay.setSpacing(8)

        for (grupo, palabras), color in zip(grupos.items(), colores_grupos):
            fila_w = QWidget()
            fila_l = QHBoxLayout(fila_w)
            fila_l.setContentsMargins(0, 0, 0, 0)
            fila_l.setSpacing(6)
            fila_l.setAlignment(Qt.AlignLeft)

            g_lbl = QLabel(f'{grupo}:')
            g_lbl.setFixedWidth(130)
            g_lbl.setStyleSheet(
                f'color:{TEXTO2};font-size:10px;font-family:"Segoe UI";'
                f'font-weight:600;background:transparent;border:none;'
            )
            fila_l.addWidget(g_lbl)

            for kw in palabras:
                fila_l.addWidget(_chip(kw, color))
            fila_l.addStretch()
            kw_outer_lay.addWidget(fila_w)

        lay.addWidget(kw_outer)
        lay.addWidget(_sep())

        # ── INDENTACION ─────────────────────────────────────────────────
        lay.addWidget(_titulo('INDENTACIÓN Y BLOQUES', '#fbbf24'))
        lay.addWidget(_parrafo(
            'Python usa indentación (espacios) para delimitar bloques de código, '
            'en lugar de llaves { }. El analizador léxico genera tokens sintéticos '
            'INDENT y DEDENT al detectar cambios de nivel de indentación, '
            'que el parser usa para construir la estructura del árbol.'
        ))

        ind_w = QWidget()
        ind_w.setStyleSheet(
            f'background:{PANEL};border:1px solid {BORDE};'
            f'border-radius:6px;border-left:3px solid #fbbf24;'
        )
        ind_l = QVBoxLayout(ind_w)
        ind_l.setContentsMargins(16, 12, 16, 12)
        ind_l.setSpacing(2)
        for linea, color in [
            ('def calcular(x):',    C_KW),
            ('    INDENT →',        '#fbbf24'),
            ('    resultado = x * 2', C_ID),
            ('    return resultado', C_KW),
            ('    DEDENT ←',        '#fbbf24'),
            ('z = calcular(5)',     C_ID),
        ]:
            l = QLabel(linea)
            l.setStyleSheet(
                f'color:{color};font-family:Consolas;font-size:11px;'
                f'background:transparent;border:none;'
            )
            ind_l.addWidget(l)
        lay.addWidget(ind_w)

        # ── INTEGRANTES ─────────────────────────────────────────────────
        lay.addWidget(_sep())
        lay.addWidget(_titulo('EQUIPO DE DESARROLLO', TEXTO2))

        eq_w = QWidget()
        eq_lay = QHBoxLayout(eq_w)
        eq_lay.setContentsMargins(0, 4, 0, 4)
        eq_lay.setSpacing(12)

        for nombre, rol in [
            ('Jhon Mindiola',   'Desarrollador'),
            ('Jose Barreto',    'Desarrollador'),
            ('Yeleinys Gomez',  'Desarrolladora'),
        ]:
            card = QWidget()
            card.setStyleSheet(
                f'background:{PANEL};border:1px solid {BORDE};'
                f'border-top:3px solid {ACENTO};border-radius:6px;'
            )
            cl = QVBoxLayout(card)
            cl.setContentsMargins(16, 12, 16, 12)
            cl.setSpacing(2)
            n_lbl = QLabel(nombre)
            n_lbl.setStyleSheet(
                f'color:{ACENTO};font-size:12px;font-weight:700;'
                f'font-family:Consolas;background:transparent;border:none;'
            )
            r_lbl = QLabel(rol)
            r_lbl.setStyleSheet(
                f'color:{TEXTO2};font-size:10px;font-family:"Segoe UI";'
                f'background:transparent;border:none;'
            )
            u_lbl = QLabel('Universidad de La Guajira')
            u_lbl.setStyleSheet(
                f'color:{TEXTO2};font-size:9px;font-family:"Segoe UI";'
                f'background:transparent;border:none;'
            )
            cl.addWidget(n_lbl)
            cl.addWidget(r_lbl)
            cl.addWidget(u_lbl)
            eq_lay.addWidget(card)

        lay.addWidget(eq_w)
        lay.addStretch()

        scroll.setWidget(contenido)
        outer.addWidget(scroll)
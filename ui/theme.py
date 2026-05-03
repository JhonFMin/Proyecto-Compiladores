# ui/theme.py
# Paleta industrial carbón/ámbar — basada en el diseño original del proyecto.

BG      = '#141414'
PANEL   = '#1c1c1c'
PANEL2  = '#111111'
BORDE   = '#2e2e2e'
ACENTO  = '#f59e0b'   # ámbar cálido — acción principal
ACENTO2 = '#fbbf24'   # ámbar claro — hover / acento secundario
ROJO    = '#ef4444'
VERDE   = '#22c55e'
AMARI   = '#eab308'
PURP    = '#a855f7'
NARAN   = '#f97316'
TEAL    = '#14b8a6'
AZUL    = '#60a5fa'
TEXTO   = '#e8e8e8'
TEXTO2  = '#ffffff'

FONT_UI   = "'Segoe UI','Helvetica Neue',Arial,sans-serif"
FONT_MONO = "'Consolas','Courier New',monospace"

QSS = f"""
QMainWindow, QWidget {{
    background: {BG};
    color: {TEXTO};
    font-family: {FONT_UI};
    font-size: 13px;
}}
QTabWidget::pane {{
    border: none;
    background: transparent;
    border-top: 2px solid {BORDE};
}}
QTabBar::tab {{
    background: {PANEL2};
    color: #ffffff;
    border: none;
    border-right: 1px solid {BORDE};
    padding: 10px 24px;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.5px;
    min-width: 200px;
}}
QTabBar::tab:selected {{
    background: {PANEL};
    color: {ACENTO};
    border-bottom: 2px solid {ACENTO};
}}
QTabBar::tab:hover {{
    color: {TEXTO};
    background: {PANEL};
}}
QSplitter::handle {{
    background: {BORDE};
    width: 2px;
}}
QScrollBar:vertical {{
    background: {PANEL2};
    width: 8px;
    border: none;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: {BORDE};
    min-height: 30px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACENTO};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: {PANEL2};
    height: 8px;
    border: none;
    margin: 0;
}}
QScrollBar::handle:horizontal {{
    background: {BORDE};
    min-width: 30px;
    border-radius: 4px;
    margin: 1px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QStatusBar {{
    background: {PANEL2};
    color: #ffffff;
    border-top: 1px solid {BORDE};
    font-size: 11px;
    padding: 2px 12px;
    font-family: {FONT_MONO};
}}
QToolTip {{
    background: {PANEL};
    color: {TEXTO};
    border: 1px solid {ACENTO};
    padding: 4px 8px;
    font-size: 11px;
    border-radius: 2px;
}}
"""

# COLORES_NODO — cada nodo usa el color del TOKEN que lo representa:
#   def/class/if/for/while/return/import... → PALABRA_CLAVE  = #00e5ff  cian
#   print/len/type...                       → BUILTIN        = #a78bfa  violeta
#   "texto"                                 → CADENA         = #4ade80  verde
#   42 / 3.14                               → NUMERO         = #fb923c  naranja
#   = + - * / == !=                         → OPERADOR       = #fbbf24  amarillo
#   ( ) [ ] { } : ,                         → SIMBOLO        = #7dd3fc  azul claro
#   nombre / variable                       → IDENTIFICADOR  = #e8e8e8  blanco
#   True / False / None                     → BUILTIN        = #a78bfa  violeta

_KW  = '#00e5ff'   # cian      — palabras clave
_BI  = '#a78bfa'   # violeta   — builtins / llamadas
_STR = '#4ade80'   # verde     — cadenas
_NUM = '#fb923c'   # naranja   — numeros
_OP  = '#fbbf24'   # amarillo  — operadores / asignacion
_DEL = '#7dd3fc'   # azul claro — delimitadores / simbolos
_ID  = '#e8e8e8'   # blanco    — identificadores

def _bg(h, a='18'):
    # Genera un fondo oscuro derivado del color hex dado.
    r = int(h[1:3], 16); g = int(h[3:5], 16); b = int(h[5:7], 16)
    return f'#{r//a:02x}{g//a:02x}{b//a:02x}' if isinstance(a, int) else \
           f'#{r//int(a):02x}{g//int(a):02x}{b//int(a):02x}'

COLORES_NODO = {
    # ── Nodo raiz ────────────────────────────────────────────────────────
    'PROGRAMA':       (_KW,  '#001a20'),   # cian  — raiz del programa

    # ── Palabras clave estructurales → color PALABRA_CLAVE ───────────────
    'FUNCION':        (_KW,  '#001a20'),   # def
    'CLASE':          (_KW,  '#001a20'),   # class
    'SI':             (_KW,  '#001a20'),   # if
    'RAMA_SI':        (_KW,  '#001520'),   # if :
    'RAMA_SINO_SI':   (_KW,  '#001520'),   # elif :
    'RAMA_SINO':      (_KW,  '#001520'),   # else :
    'MIENTRAS':       (_KW,  '#001a20'),   # while
    'PARA':           (_KW,  '#001a20'),   # for
    'TRY':            (_KW,  '#001a20'),   # try
    'CON':            (_KW,  '#001a20'),   # with
    'RETORNO':        (_KW,  '#001520'),   # return
    'IMPORTAR':       (_KW,  '#001520'),   # import
    'IMPORTAR_DESDE': (_KW,  '#001520'),   # from ... import
    'GLOBAL':         (_KW,  '#001520'),   # global
    'NONLOCAL':       (_KW,  '#001520'),   # nonlocal
    'RAISE':          (_KW,  '#001520'),   # raise
    'ASSERT':         (_KW,  '#001520'),   # assert
    'LAMBDA':         (_KW,  '#001520'),   # lambda
    'NOT':            (_KW,  '#001520'),   # not

    # ── Operadores → color OPERADOR ──────────────────────────────────────
    'ASIGNACION':     (_OP,  '#1a1500'),   # = += -= etc.
    'OPERACION':      (_OP,  '#1a1500'),   # + - * / == != etc.
    'NEGACION':       (_OP,  '#1a1500'),   # - (unario)

    # ── Llamadas → color BUILTIN ─────────────────────────────────────────
    'LLAMADA':        (_BI,  '#140d20'),   # func()

    # ── Literales ────────────────────────────────────────────────────────
    'NUMERO':         (_NUM, '#1a0a00'),   # 42
    'CADENA':         (_STR, '#041a08'),   # "texto"
    'CONSTANTE':      (_BI,  '#140d20'),   # True False None

    # ── Identificadores → color IDENTIFICADOR ────────────────────────────
    'IDENTIFICADOR':  (_ID,  '#111111'),   # nombre_variable
    'ACCESO':         (_ID,  '#111111'),   # self.atributo

    # ── Delimitadores / agrupadores → color SIMBOLO ──────────────────────
    'LISTA':          (_DEL, '#041420'),   # [,]
    'DICCIONARIO':    (_DEL, '#041420'),   # {:}
    'GRUPO_PARAMS':   (_DEL, '#041420'),   # ()  parametros
    'GRUPO_ARGS':     (_DEL, '#041420'),   # ()  argumentos
    'GRUPO_KWARGS':   (_DEL, '#041420'),   # (=) keyword args
    'GRUPO_LISTA':    (_DEL, '#041420'),   # [,]
    'GRUPO_DICT':     (_DEL, '#041420'),   # {:}
}

# Colores de tokens — IDENTICOS a los colores del Resaltador en editor.py
# para que la tabla lexica y el editor muestren el mismo color por tipo.
COLORES_TOKEN = {
    'PALABRA_CLAVE': '#00e5ff',   # cian       — igual a COLOR_KEYWORDS
    'BUILTIN':       '#a78bfa',   # violeta    — igual a COLOR_BUILTINS
    'CADENA':        '#4ade80',   # verde      — igual a COLOR_STRINGS
    'NUMERO':        '#fb923c',   # naranja    — igual a COLOR_NUMBERS
    'OPERADOR':      '#fbbf24',   # amarillo   — igual a COLOR_OPERATORS
    'SIMBOLO':       '#7dd3fc',   # azul claro — igual a COLOR_DELIMITERS
    'COMENTARIO':    '#64748b',   # gris       — igual a COLOR_COMMENTS
    'IDENTIFICADOR': '#e8e8e8',   # blanco suave
    'INDENT':        '#444444',
    'DEDENT':        '#444444',
}

# Categorías de token para el filtro de la tabla léxica.
CATEGORIAS_TOKEN = {
    'NUMERO':        'Numero',
    'IDENTIFICADOR': 'Identificador',
    'PALABRA_CLAVE': 'Palabra clave',
    'BUILTIN':       'Builtin',
    'OPERADOR':      'Operador',
    'SIMBOLO':       'Delimitador',
    'CADENA':        'String',
    'COMENTARIO':    'Comentario',
    'INDENT':        'Estructura',
    'DEDENT':        'Estructura',
    'NUEVA_LINEA':   'Estructura',
}
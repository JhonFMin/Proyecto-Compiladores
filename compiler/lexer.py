# compiler/lexer.py
# Fase 1: analizador lexico basado en regex (sin PLY).
#
# BUFFER DE ENTRADA
# Este modulo usa dos niveles de buffer, igual que el lexer PLY pero implementados manualmente:
#
#   BUFFER PRIMARIO   codigo_fuente (str) — el texto completo del programa.
#                     La funcion tokenizar() lo divide en lineas y _tokenizar_linea()
#                     aplica _REGEX_PRINCIPAL sobre cada una avanzando por coincidencias.
#                     Cada llamada a _REGEX_PRINCIPAL.finditer() es el equivalente
#                     al avance de lexpos en PLY.
#
#   BUFFER SECUNDARIO pila_indent (list) — pila de niveles de indentacion activos.
#                     Cuando el nivel de espacios cambia, tokenizar() inserta tokens
#                     sinteticos INDENT / DEDENT en el resultado antes de pasar
#                     los tokens reales de la linea. Es el mismo rol que self.cola
#                     en PythonLexer del compilador PLY.
#
# Metodos que operan el buffer primario:   tokenizar(), _tokenizar_linea()
# Metodos que operan el buffer secundario: tokenizar() con pila_indent

import re

# Palabras reservadas de Python que el buffer primario debe reclasificar como PALABRA_CLAVE.
PALABRAS_CLAVE = {
    'False', 'None', 'True', 'and', 'as', 'assert', 'async', 'await',
    'break', 'class', 'continue', 'def', 'del', 'elif', 'else', 'except',
    'finally', 'for', 'from', 'global', 'if', 'import', 'in', 'is',
    'lambda', 'nonlocal', 'not', 'or', 'pass', 'raise', 'return', 'try',
    'while', 'with', 'yield',
}

# Identificadores predefinidos de Python que se muestran con color distinto en la tabla lexica.
TIPOS_BUILTIN = {
    'int', 'float', 'str', 'bool', 'list', 'dict', 'tuple', 'set',
    'bytes', 'bytearray', 'memoryview', 'complex', 'frozenset',
    'print', 'input', 'len', 'range', 'type', 'isinstance', 'enumerate',
    'zip', 'map', 'filter', 'sorted', 'reversed', 'open', 'super',
    'abs', 'all', 'any', 'bin', 'callable', 'chr', 'compile', 'delattr',
    'dir', 'divmod', 'eval', 'exec', 'format', 'getattr', 'globals',
    'hasattr', 'hash', 'help', 'hex', 'id', 'issubclass', 'iter',
    'locals', 'max', 'min', 'next', 'object', 'oct', 'ord', 'pow',
    'property', 'repr', 'round', 'setattr', 'slice', 'staticmethod',
    'sum', 'vars', 'classmethod',
    'Exception', 'ValueError', 'TypeError', 'KeyError', 'IndexError',
    'AttributeError', 'RuntimeError', 'StopIteration', 'OSError',
    'FileNotFoundError', 'PermissionError', 'ImportError', 'NameError',
    'ZeroDivisionError', 'NotImplementedError', 'AssertionError',
    'append', 'extend', 'insert', 'remove', 'pop', 'clear', 'copy',
    'count', 'index', 'sort', 'reverse', 'update', 'get', 'keys',
    'values', 'items', 'upper', 'lower', 'strip', 'split', 'join',
    'replace', 'find', 'startswith', 'endswith',
}

# Patrones regex ordenados por prioridad: los primeros tienen mayor prioridad al hacer match.
PATRONES_TOKEN = [
    ('COMENTARIO', r'#.*'),
    ('CADENA',     r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''),
    ('CADENA',     r'"(?:[^"\\]|\\.)*"'),
    ('CADENA',     r"'(?:[^'\\]|\\.)*'"),
    ('NUMERO',     r'\d+\.\d*|\.\d+|\d+'),
    ('IDENTIFICADOR', r'[a-zA-Z_]\w*'),
    ('OPERADOR',   r'==|!=|<=|>=|//|<<|>>|\*\*|\+=|-=|\*=|/=|->|:='),
    ('OPERADOR',   r'[+\-*/%=<>&|^~@]'),
    ('SIMBOLO',    r'[(){}\[\]:;,.]'),
    ('ESPACIO',    r'[ \t]+'),
    ('ERROR',      r'.'),
]

# Patron combinado compilado una sola vez para eficiencia.
_REGEX_PRINCIPAL = re.compile(
    '|'.join(f'(?P<{nombre}_{i}>{patron})'
             for i, (nombre, patron) in enumerate(PATRONES_TOKEN)),
    re.UNICODE,
)


def tokenizar(codigo_fuente):
    # BUFFER PRIMARIO: recorre el texto linea a linea y aplica _REGEX_PRINCIPAL sobre cada una.
    # BUFFER SECUNDARIO: pila_indent rastrea niveles de indentacion e inserta INDENT/DEDENT sinteticos.
    lineas = codigo_fuente.split('\n')
    tokens_por_linea = []      # lineas con codigo ejecutable: (espacios, num_linea, tokens)
    resultado_comentarios = [] # comentarios de linea propia: (num_linea, tokens)

    for num_linea, linea in enumerate(lineas, 1):
        stripped = linea.lstrip()
        if not stripped:
            continue
        # Lineas que son solo un comentario: tokenizar y agregar directamente
        # sin modificar la pila de indentacion (no son sentencias ejecutables).
        if stripped.startswith('#'):
            tokens_linea = _tokenizar_linea(stripped, num_linea)
            if tokens_linea:
                resultado_comentarios.append((num_linea, tokens_linea))
            continue
        espacios = len(linea) - len(stripped)
        tokens_linea = _tokenizar_linea(stripped, num_linea)
        if tokens_linea:
            tokens_por_linea.append((espacios, num_linea, tokens_linea))

    resultado = []
    pila_indent = [0]  # BUFFER SECUNDARIO: pila de niveles de indentacion activos

    for nivel_espacios, num_linea, tokens_linea in tokens_por_linea:
        # Insertar comentarios de linea propia que aparecen antes de esta linea de codigo.
        while resultado_comentarios and resultado_comentarios[0][0] <= num_linea:
            _, ctoks = resultado_comentarios.pop(0)
            resultado.extend(ctoks)

        nivel_actual = pila_indent[-1]
        if nivel_espacios > nivel_actual:
            pila_indent.append(nivel_espacios)
            resultado.append(('INDENT', '{', num_linea))
        elif nivel_espacios < nivel_actual:
            while pila_indent[-1] > nivel_espacios:
                pila_indent.pop()
                resultado.append(('DEDENT', '}', num_linea))
        resultado.extend(tokens_linea)
        resultado.append(('NUEVA_LINEA', '\n', num_linea))

    # Comentarios que quedaron despues de la ultima linea de codigo.
    for _, ctoks in resultado_comentarios:
        resultado.extend(ctoks)

    while len(pila_indent) > 1:
        pila_indent.pop()
        resultado.append(('DEDENT', '}', 0))

    return resultado


def _tokenizar_linea(texto, num_linea):
    # BUFFER PRIMARIO: aplica _REGEX_PRINCIPAL sobre el texto de una linea y clasifica cada match.
    tokens = []
    for coincidencia in _REGEX_PRINCIPAL.finditer(texto):
        valor = coincidencia.group()
        tipo = None
        for nombre, _ in PATRONES_TOKEN:
            if coincidencia.lastgroup and coincidencia.lastgroup.startswith(nombre):
                tipo = nombre
                break
        if tipo == 'ESPACIO':
            continue
        if tipo == 'COMENTARIO':
            tokens.append(('COMENTARIO', valor, num_linea))
            continue
        if tipo == 'IDENTIFICADOR':
            if valor in PALABRAS_CLAVE:
                tipo = 'PALABRA_CLAVE'
            elif valor in TIPOS_BUILTIN:
                tipo = 'BUILTIN'
        if tipo == 'ERROR':
            continue
        tokens.append((tipo, valor, num_linea))
    return tokens


def obtener_descripcion(tipo):
    # Devuelve el nombre legible de un tipo de token para mostrar en la tabla lexica.
    return {
        'NUMERO':        'Numero',
        'IDENTIFICADOR': 'Identificador',
        'PALABRA_CLAVE': 'Palabra clave',
        'BUILTIN':       'Funcion built-in',
        'OPERADOR':      'Operador',
        'SIMBOLO':       'Simbolo',
        'CADENA':        'Cadena de texto',
        'COMENTARIO':    'Comentario',
        'INDENT':        'Inicio bloque',
        'DEDENT':        'Fin bloque',
        'NUEVA_LINEA':   'Nueva linea',
        'ERROR':         'Error lexico',
    }.get(tipo, tipo)

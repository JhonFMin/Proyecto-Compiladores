# compiler/parser.py
# Fase 2: analizador sintactico recursivo descendente (LL manual).
# Recibe la lista de tokens producida por lexer.tokenizar() y construye
# un arbol sintactico como diccionarios anidados Python.


class AnalizadorSintactico:
    # Recibe la lista de tokens del lexer y filtra los que no aportan estructura.
    def __init__(self, lista_tokens):
        self.tokens = [
            t for t in lista_tokens
            if t[0] not in ('COMENTARIO', 'NUEVA_LINEA')
        ]
        self.pos = 0

    def actual(self):
        """
        Returns the token at the current position without advancing the token pointer.

        This method peeks at the current token in the token stream without consuming it.
        If the current position is within the bounds of the tokens list, it returns the
        token at that position. Otherwise, it returns a tuple of three None values.

        Returns:
            tuple: A tuple containing (token_type, token_value, token_position) if a token
                   exists at the current position, or (None, None, None) if the position
                   is beyond the end of the tokens list.
        """
        # Devuelve el token en la posicion actual sin avanzar.
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return (None, None, None)

    def siguiente(self):
        # Devuelve el token siguiente sin avanzar (lookahead de 1).
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return (None, None, None)

    def avanzar(self):
        # Avanza la posicion actual en uno.
        self.pos += 1

    def consumir(self, tipo):
        # Consume el token actual si su tipo coincide, lanza SyntaxError si no.
        t, v, l = self.actual()
        if t == tipo:
            self.pos += 1
            return (t, v, l)
        raise SyntaxError(f"Linea {l}: se esperaba '{tipo}' pero se encontro '{v}'")

    # PROGRAMA

    def analizar(self):
        # Punto de entrada: analiza todo el codigo y devuelve el nodo raiz PROGRAMA.
        return {'tipo': 'PROGRAMA', 'cuerpo': self._bloque_sentencias()}

    def _bloque_sentencias(self):
        # Analiza sentencias consecutivas hasta encontrar DEDENT o fin de entrada.
        sentencias = []
        while self.actual()[0] not in (None, 'DEDENT'):
            s = self._sentencia()
            if s:
                sentencias.append(s)
        return sentencias

    def _bloque_indentado(self):
        # Consume INDENT, analiza el bloque interior y consume DEDENT.
        if self.actual()[0] != 'INDENT':
            return []
        self.avanzar()
        cuerpo = self._bloque_sentencias()
        if self.actual()[0] == 'DEDENT':
            self.avanzar()
        return cuerpo

    # SENTENCIAS

    def _sentencia(self):
        # Despacha al metodo correcto segun el token actual.
        tipo, valor, linea = self.actual()
        if tipo == 'SIMBOLO' and valor in (':', ';'):
            self.avanzar()
            return None
        if tipo == 'PALABRA_CLAVE':
            despacho = {
                'def': self._def, 'class': self._class,
                'if': self._if, 'while': self._while, 'for': self._for,
                'return': self._return, 'import': self._import,
                'from': self._from_import, 'try': self._try,
                'with': self._with, 'raise': self._raise,
                'del': self._del, 'global': self._global,
                'nonlocal': self._nonlocal, 'assert': self._assert,
                'lambda': self._lambda_stmt,
            }
            if valor in despacho:
                return despacho[valor]()
            if valor in ('break', 'continue', 'pass', 'yield'):
                self.avanzar()
                return {'tipo': valor.upper(), 'linea': linea}
            self.avanzar()
            return None
        if tipo in ('IDENTIFICADOR', 'BUILTIN'):
            sig_t, sig_v, _ = self.siguiente()
            if sig_v == '(':
                return self._llamada()
            if sig_t == 'OPERADOR' and sig_v in ('=', '+=', '-=', '*=', '/=', '//=', '**=', '%='):
                return self._asignacion()
            if sig_t == 'SIMBOLO' and sig_v in ('.', '['):
                return self._acceso_o_asignacion()
            self.avanzar()
            return None
        if tipo in ('NUMERO', 'CADENA'):
            self.avanzar()
            return None
        self.avanzar()
        return None

    # DEFINICIONES

    def _def(self):
        # Parsea una definicion de funcion: def nombre(params): bloque
        _, _, linea = self.consumir('PALABRA_CLAVE')
        _, nombre, _ = self.actual(); self.avanzar()
        params = self._params()
        if self.actual()[1] == '->':
            self.avanzar(); self.avanzar()
        if self.actual()[1] == ':':
            self.avanzar()
        return {'tipo': 'FUNCION', 'nombre': nombre, 'parametros': params,
                'cuerpo': self._bloque_indentado(), 'linea': linea}

    def _class(self):
        # Parsea una definicion de clase: class nombre(bases): bloque
        _, _, linea = self.consumir('PALABRA_CLAVE')
        _, nombre, _ = self.actual(); self.avanzar()
        herencia = []
        if self.actual()[1] == '(':
            self.avanzar()
            while self.actual()[1] != ')' and self.actual()[0]:
                if self.actual()[1] == ',':
                    self.avanzar()
                else:
                    herencia.append(self.actual()[1]); self.avanzar()
            if self.actual()[1] == ')': self.avanzar()
        if self.actual()[1] == ':': self.avanzar()
        return {'tipo': 'CLASE', 'nombre': nombre, 'herencia': herencia,
                'cuerpo': self._bloque_indentado(), 'linea': linea}

    def _params(self):
        # Extrae la lista de nombres de parametros entre parentesis.
        params = []
        if self.actual()[1] != '(': return params
        self.avanzar()
        while self.actual()[1] != ')' and self.actual()[0]:
            t, v, _ = self.actual()
            if v == ',':
                self.avanzar()
            elif v in ('*', '**'):
                self.avanzar()
                params.append(v + self.actual()[1]); self.avanzar()
            elif t in ('IDENTIFICADOR', 'PALABRA_CLAVE', 'BUILTIN'):
                params.append(v); self.avanzar()
                if self.actual()[1] == ':': self.avanzar(); self.avanzar()
                if self.actual()[1] == '=': self.avanzar(); self._factor()
            else:
                self.avanzar()
        if self.actual()[1] == ')': self.avanzar()
        return params

    # CONTROL DE FLUJO

    def _if(self):
        # Parsea if/elif/else y devuelve un nodo SI con lista de ramas.
        _, _, linea = self.consumir('PALABRA_CLAVE')
        condicion = self._expresion()
        if self.actual()[1] == ':': self.avanzar()
        ramas = [{'tipo': 'RAMA_SI', 'condicion': condicion,
                  'cuerpo': self._bloque_indentado()}]
        while self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] in ('elif', 'else'):
            if self.actual()[1] == 'elif':
                self.avanzar()
                cond = self._expresion()
                if self.actual()[1] == ':': self.avanzar()
                ramas.append({'tipo': 'RAMA_SINO_SI', 'condicion': cond,
                              'cuerpo': self._bloque_indentado()})
            else:
                self.avanzar()
                if self.actual()[1] == ':': self.avanzar()
                ramas.append({'tipo': 'RAMA_SINO', 'condicion': None,
                              'cuerpo': self._bloque_indentado()})
                break
        return {'tipo': 'SI', 'ramas': ramas, 'linea': linea}

    def _while(self):
        # Parsea while condicion: bloque
        _, _, linea = self.consumir('PALABRA_CLAVE')
        condicion = self._expresion()
        if self.actual()[1] == ':': self.avanzar()
        return {'tipo': 'MIENTRAS', 'condicion': condicion,
                'cuerpo': self._bloque_indentado(), 'linea': linea}

    def _for(self):
        # Parsea for variable in iterable: bloque
        _, _, linea = self.consumir('PALABRA_CLAVE')
        _, variable, _ = self.actual(); self.avanzar()
        if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'in':
            self.avanzar()
        iterable = self._expresion()
        if self.actual()[1] == ':': self.avanzar()
        return {'tipo': 'PARA', 'variable': variable, 'iterable': iterable,
                'cuerpo': self._bloque_indentado(), 'linea': linea}

    def _return(self):
        # Parsea return [expresion].
        _, _, linea = self.consumir('PALABRA_CLAVE')
        if self.actual()[0] in (None, 'DEDENT') or self.actual()[1] == ':':
            return {'tipo': 'RETORNO', 'valor': None, 'linea': linea}
        return {'tipo': 'RETORNO', 'valor': self._expresion(), 'linea': linea}

    def _try(self):
        # Parsea try/except/finally con sus bloques.
        _, _, linea = self.consumir('PALABRA_CLAVE')
        if self.actual()[1] == ':': self.avanzar()
        cuerpo = self._bloque_indentado()
        ramas = []
        while self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'except':
            self.avanzar()
            exc = None
            if self.actual()[0] in ('IDENTIFICADOR', 'BUILTIN', 'PALABRA_CLAVE') and self.actual()[1] != ':':
                exc = self.actual()[1]; self.avanzar()
                if self.actual()[1] == 'as': self.avanzar(); self.avanzar()
            if self.actual()[1] == ':': self.avanzar()
            ramas.append({'tipo': 'EXCEPT', 'excepcion': exc,
                          'cuerpo': self._bloque_indentado()})
        finally_cuerpo = []
        if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'finally':
            self.avanzar()
            if self.actual()[1] == ':': self.avanzar()
            finally_cuerpo = self._bloque_indentado()
        return {'tipo': 'TRY', 'cuerpo': cuerpo, 'ramas': ramas,
                'finally_cuerpo': finally_cuerpo, 'linea': linea}

    def _with(self):
        # Parsea with expresion [as alias]: bloque
        _, _, linea = self.consumir('PALABRA_CLAVE')
        expr = self._expresion()
        alias = None
        if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'as':
            self.avanzar(); alias = self.actual()[1]; self.avanzar()
        if self.actual()[1] == ':': self.avanzar()
        return {'tipo': 'CON', 'expresion': expr, 'alias': alias,
                'cuerpo': self._bloque_indentado(), 'linea': linea}

    # ASIGNACION Y LLAMADAS

    def _asignacion(self):
        # Parsea nombre op= expresion (asignacion simple o aumentada).
        _, nombre, linea = self.actual(); self.avanzar()
        operador = self.actual()[1]; self.avanzar()
        return {'tipo': 'ASIGNACION', 'nombre': nombre,
                'operador': operador, 'valor': self._expresion(), 'linea': linea}

    def _llamada(self):
        # Parsea nombre(args) con posible encadenamiento de metodos.
        _, nombre, linea = self.actual(); self.avanzar()
        args = self._args()
        while self.actual()[1] == '.':
            self.avanzar()
            _, m, _ = self.actual(); self.avanzar()
            nombre = f"{nombre}.{m}"
            if self.actual()[1] == '(':
                args = self._args()
        return {'tipo': 'LLAMADA', 'nombre': nombre, 'argumentos': args, 'linea': linea}

    def _args(self):
        # Consume (arg1, arg2, ...) y devuelve lista de expresiones.
        args = []
        if self.actual()[1] != '(': return args
        self.avanzar()
        while self.actual()[1] != ')' and self.actual()[0] is not None:
            if self.actual()[1] == ',':
                self.avanzar()
            else:
                args.append(self._expresion())
        if self.actual()[1] == ')': self.avanzar()
        return args

    def _acceso_o_asignacion(self):
        # Parsea acceso encadenado (obj.attr[idx]) y lo convierte en asignacion si va seguido de =.
        _, nombre, linea = self.actual(); self.avanzar()
        partes = [nombre]
        while self.actual()[1] in ('.', '['):
            s = self.actual()[1]; self.avanzar()
            if s == '.':
                partes.append('.' + self.actual()[1]); self.avanzar()
            else:
                while self.actual()[1] != ']' and self.actual()[0]: self.avanzar()
                if self.actual()[1] == ']': self.avanzar()
        nombre_completo = ''.join(partes)
        if self.actual()[0] == 'OPERADOR' and self.actual()[1] in ('=', '+=', '-=', '*=', '/='):
            op = self.actual()[1]; self.avanzar()
            return {'tipo': 'ASIGNACION', 'nombre': nombre_completo,
                    'operador': op, 'valor': self._expresion(), 'linea': linea}
        return {'tipo': 'ACCESO', 'nombre': nombre_completo, 'linea': linea}

    # OTRAS SENTENCIAS

    def _import(self):
        # Parsea import modulo [as alias], ...
        _, _, linea = self.consumir('PALABRA_CLAVE')
        modulos = []
        while self.actual()[0] in ('IDENTIFICADOR', 'BUILTIN', 'PALABRA_CLAVE') or self.actual()[1] == ',':
            v = self.actual()[1]
            if v == ',': self.avanzar()
            elif v in ('from', 'import'): break
            elif v == 'as': self.avanzar(); self.avanzar()
            else:
                modulos.append(v); self.avanzar()
                while self.actual()[1] == '.':
                    self.avanzar(); modulos[-1] += '.' + self.actual()[1]; self.avanzar()
                if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'as':
                    self.avanzar(); self.avanzar()
        return {'tipo': 'IMPORTAR', 'modulos': modulos, 'linea': linea}

    def _from_import(self):
        # Parsea from modulo import nombre1, nombre2
        _, _, linea = self.consumir('PALABRA_CLAVE')
        _, modulo, _ = self.actual(); self.avanzar()
        if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'import':
            self.avanzar()
        elementos = []
        if self.actual()[1] == '(':
            self.avanzar()
            while self.actual()[1] != ')' and self.actual()[0]:
                if self.actual()[1] == ',': self.avanzar()
                else: elementos.append(self.actual()[1]); self.avanzar()
            if self.actual()[1] == ')': self.avanzar()
        else:
            while self.actual()[0] in ('IDENTIFICADOR', 'BUILTIN') or self.actual()[1] in (',', '*'):
                if self.actual()[1] == ',': self.avanzar()
                elif self.actual()[1] == '*': elementos.append('*'); self.avanzar(); break
                else:
                    elementos.append(self.actual()[1]); self.avanzar()
                    if self.actual()[0] == 'PALABRA_CLAVE' and self.actual()[1] == 'as':
                        self.avanzar(); self.avanzar()
        return {'tipo': 'IMPORTAR_DESDE', 'modulo': modulo, 'elementos': elementos, 'linea': linea}

    def _raise(self):
        # Parsea raise [expresion].
        _, _, linea = self.consumir('PALABRA_CLAVE')
        expr = self._expresion() if self.actual()[0] in ('IDENTIFICADOR', 'BUILTIN') else None
        return {'tipo': 'RAISE', 'valor': expr, 'linea': linea}

    def _del(self):
        # Parsea del objetivo.
        _, _, linea = self.consumir('PALABRA_CLAVE')
        _, obj, _ = self.actual(); self.avanzar()
        return {'tipo': 'DEL', 'objetivo': obj, 'linea': linea}

    def _global(self):
        # Parsea global var1, var2
        _, _, linea = self.consumir('PALABRA_CLAVE')
        vars_ = []
        while self.actual()[0] == 'IDENTIFICADOR' or self.actual()[1] == ',':
            if self.actual()[1] == ',': self.avanzar()
            else: vars_.append(self.actual()[1]); self.avanzar()
        return {'tipo': 'GLOBAL', 'variables': vars_, 'linea': linea}

    def _nonlocal(self):
        # Parsea nonlocal var1, var2
        _, _, linea = self.consumir('PALABRA_CLAVE')
        vars_ = []
        while self.actual()[0] == 'IDENTIFICADOR' or self.actual()[1] == ',':
            if self.actual()[1] == ',': self.avanzar()
            else: vars_.append(self.actual()[1]); self.avanzar()
        return {'tipo': 'NONLOCAL', 'variables': vars_, 'linea': linea}

    def _assert(self):
        # Parsea assert condicion.
        _, _, linea = self.consumir('PALABRA_CLAVE')
        return {'tipo': 'ASSERT', 'condicion': self._expresion(), 'linea': linea}

    def _lambda_stmt(self):
        # Parsea lambda params: expresion como sentencia.
        _, _, linea = self.consumir('PALABRA_CLAVE')
        params = []
        while self.actual()[1] != ':' and self.actual()[0]:
            if self.actual()[1] == ',': self.avanzar()
            else: params.append(self.actual()[1]); self.avanzar()
        if self.actual()[1] == ':': self.avanzar()
        return {'tipo': 'LAMBDA', 'parametros': params,
                'cuerpo': self._expresion(), 'linea': linea}

    # EXPRESIONES

    def _expresion(self):
        # Parsea expresiones con operadores de comparacion y logicos (menor precedencia).
        izq = self._termino()
        while True:
            t, v, _ = self.actual()
            if t == 'OPERADOR' and v in ('+', '-', '==', '!=', '<', '>', '<=', '>='):
                self.avanzar()
                izq = {'tipo': 'OPERACION', 'operador': v,
                       'izquierda': izq, 'derecha': self._termino()}
            elif t == 'PALABRA_CLAVE' and v in ('and', 'or', 'in', 'not', 'is'):
                self.avanzar()
                izq = {'tipo': 'OPERACION', 'operador': v,
                       'izquierda': izq, 'derecha': self._termino()}
            else:
                break
        return izq

    def _termino(self):
        # Parsea multiplicacion, division y operaciones de mayor precedencia.
        izq = self._factor()
        while self.actual()[0] == 'OPERADOR' and self.actual()[1] in ('*', '/', '//', '%', '**'):
            op = self.actual()[1]; self.avanzar()
            izq = {'tipo': 'OPERACION', 'operador': op,
                   'izquierda': izq, 'derecha': self._factor()}
        return izq

    def _factor(self):
        # Parsea un factor: literal, identificador, llamada, lista, diccionario, expresion entre parentesis.
        t, v, linea = self.actual()
        if t == 'NUMERO':
            self.avanzar()
            return {'tipo': 'NUMERO', 'valor': v, 'linea': linea}
        if t == 'CADENA':
            self.avanzar()
            return {'tipo': 'CADENA', 'valor': v, 'linea': linea}
        if t == 'PALABRA_CLAVE' and v in ('True', 'False', 'None'):
            self.avanzar()
            return {'tipo': 'CONSTANTE', 'valor': v, 'linea': linea}
        if t in ('IDENTIFICADOR', 'BUILTIN'):
            if self.siguiente()[1] == '(':
                return self._llamada_con_acceso()
            self.avanzar()
            nombre_completo = v
            while self.actual()[1] == '.' and self.actual()[0] == 'SIMBOLO':
                self.avanzar()
                _, attr, _ = self.actual(); self.avanzar()
                nombre_completo += '.' + attr
                if self.actual()[1] == '(':
                    return {'tipo': 'LLAMADA', 'nombre': nombre_completo,
                            'argumentos': self._args(), 'linea': linea}
            if nombre_completo != v:
                return {'tipo': 'ACCESO', 'nombre': nombre_completo,
                        'valor': nombre_completo, 'linea': linea}
            return {'tipo': 'IDENTIFICADOR', 'valor': v, 'linea': linea}
        if t == 'SIMBOLO' and v == '(':
            self.avanzar()
            expr = self._expresion()
            if self.actual()[1] == ')': self.avanzar()
            return expr
        if t == 'SIMBOLO' and v == '[':
            return self._lista()
        if t == 'SIMBOLO' and v == '{':
            return self._diccionario()
        if t == 'OPERADOR' and v in ('-', '+', '~'):
            self.avanzar()
            return {'tipo': 'NEGACION', 'valor': self._factor(), 'linea': linea}
        if t == 'PALABRA_CLAVE' and v == 'not':
            self.avanzar()
            return {'tipo': 'NOT', 'valor': self._factor(), 'linea': linea}
        self.avanzar()
        return {'tipo': 'DESCONOCIDO', 'valor': v, 'linea': linea}

    def _llamada_con_acceso(self):
        # Parsea nombre.attr.metodo() con posible encadenamiento posterior.
        _, nombre, linea = self.actual(); self.avanzar()
        nombre_completo = nombre
        while self.actual()[1] == '.' and self.actual()[0] == 'SIMBOLO':
            self.avanzar()
            _, attr, _ = self.actual(); self.avanzar()
            nombre_completo += '.' + attr
        args = self._args() if self.actual()[1] == '(' else []
        nodo = {'tipo': 'LLAMADA', 'nombre': nombre_completo,
                'argumentos': args, 'linea': linea}
        while self.actual()[1] == '.' and self.actual()[0] == 'SIMBOLO':
            self.avanzar()
            _, attr, _ = self.actual(); self.avanzar()
            nombre_completo += '.' + attr
            if self.actual()[1] == '(':
                nodo = {'tipo': 'LLAMADA', 'nombre': nombre_completo,
                        'argumentos': self._args(), 'linea': linea}
        return nodo

    def _lista(self):
        # Parsea un literal de lista [e1, e2, ...].
        _, _, linea = self.actual(); self.avanzar()
        elems = []
        while self.actual()[1] != ']' and self.actual()[0]:
            if self.actual()[1] == ',': self.avanzar()
            else: elems.append(self._expresion())
        if self.actual()[1] == ']': self.avanzar()
        return {'tipo': 'LISTA', 'elementos': elems, 'linea': linea}

    def _diccionario(self):
        # Parsea un literal de diccionario {clave: valor, ...}.
        _, _, linea = self.actual(); self.avanzar()
        pares = []
        while self.actual()[1] != '}' and self.actual()[0]:
            if self.actual()[1] == ',': self.avanzar()
            else:
                clave = self._expresion()
                if self.actual()[1] == ':':
                    self.avanzar()
                    pares.append((clave, self._expresion()))
                else:
                    pares.append((clave, None))
        if self.actual()[1] == '}': self.avanzar()
        return {'tipo': 'DICCIONARIO', 'pares': len(pares), 'linea': linea}

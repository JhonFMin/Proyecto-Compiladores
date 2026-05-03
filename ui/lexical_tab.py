# ui/lexical_tab.py
# Pestana Fase 1: barra de stats por categoria + tabla de tokens con buscador y filtro.

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView,
    QLineEdit, QComboBox, QPushButton, QFileDialog, QMessageBox,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
from ui.theme import (
    ACENTO, BG, BORDE, PANEL, PANEL2, TEXTO, TEXTO2,
    COLORES_TOKEN, CATEGORIAS_TOKEN, FONT_MONO, FONT_UI,
)

# Colores exactos por tipo (igual que editor y arbol)
_C = {
    'PALABRA_CLAVE': '#00e5ff',
    'BUILTIN':       '#a78bfa',
    'CADENA':        '#4ade80',
    'NUMERO':        '#fb923c',
    'OPERADOR':      '#fbbf24',
    'SIMBOLO':       '#7dd3fc',
    'IDENTIFICADOR': '#e8e8e8',
    'COMENTARIO':    '#64748b',
}

_ORDEN_STATS = [
    ('PALABRA_CLAVE', 'Palabras clave'),
    ('IDENTIFICADOR', 'Identificadores'),
    ('OPERADOR',      'Operadores'),
    ('SIMBOLO',       'Delimitadores'),
    ('NUMERO',        'Números'),
    ('CADENA',        'Cadenas'),
    ('BUILTIN',       'Builtins'),
    ('COMENTARIO',    'Comentarios'),
]


class TablaLexica(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._toks   = []
        self._codigo = ''
        self._build()

    def _build(self):
        self.setAttribute(Qt.WA_TranslucentBackground)
        lo = QVBoxLayout(self)
        lo.setContentsMargins(0, 0, 0, 0)
        lo.setSpacing(0)

        # ── BARRA SUPERIOR: contador + filtros + exportar ─────────────────
        bar = QWidget()
        bar.setStyleSheet(f'background:rgba(28,28,28,200);border-bottom:1px solid {BORDE};')
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(12, 6, 12, 6)
        bl.setSpacing(8)

        self.lbl = QLabel('0 tokens')
        self.lbl.setStyleSheet(f'color:{ACENTO};font-weight:bold;font-size:13px;')
        bl.addWidget(self.lbl)
        bl.addStretch()

        self.search = QLineEdit()
        self.search.setPlaceholderText('🔍  Buscar valor...')
        self.search.setFixedWidth(180)
        self.search.setFixedHeight(24)
        self.search.setStyleSheet(
            f'QLineEdit{{background:{BG};color:{TEXTO};border:1px solid {BORDE};'
            f'border-radius:2px;padding:0 8px;font-size:11px;font-family:Consolas;}}'
            f'QLineEdit:focus{{border:1px solid {ACENTO};}}'
        )
        self.search.textChanged.connect(self._filtrar)
        bl.addWidget(self.search)

        self.combo = QComboBox()
        self.combo.addItems([
            'Todas', 'Palabra clave', 'Identificador', 'Numero',
            'String', 'Operador', 'Delimitador', 'Builtin',
            'Comentario', 'Estructura',
        ])
        self.combo.setFixedWidth(130)
        self.combo.setFixedHeight(24)
        self.combo.setStyleSheet(
            f'QComboBox{{background:{PANEL2};color:{TEXTO};border:1px solid {BORDE};'
            f'border-radius:2px;padding:0 8px;font-size:11px;}}'
            f'QComboBox QAbstractItemView{{background:{PANEL2};color:{TEXTO};'
            f'selection-background-color:#1a3a5c;}}'
        )
        self.combo.currentIndexChanged.connect(self._filtrar)
        bl.addWidget(self.combo)

        bx = QPushButton('✕')
        bx.setFixedSize(24, 24)
        bx.setCursor(Qt.PointingHandCursor)
        bx.setStyleSheet(
            f'QPushButton{{background:{BORDE};color:#fff;border:none;border-radius:2px;font-size:11px;}}'
            f'QPushButton:hover{{color:{ACENTO};}}'
        )
        bx.clicked.connect(self._clear_filters)
        bl.addWidget(bx)

        btn_xls = QPushButton('Excel')
        btn_xls.setFixedHeight(24)
        btn_xls.setCursor(Qt.PointingHandCursor)
        btn_xls.setStyleSheet(
            f'QPushButton{{background:{PANEL};color:{ACENTO};border:1px solid {ACENTO};'
            f'font-size:11px;font-weight:700;padding:0 10px;}}'
            f'QPushButton:hover{{background:{BORDE};color:{ACENTO};}}'
        )
        btn_xls.clicked.connect(self._exportar_excel)
        bl.addWidget(btn_xls)
        lo.addWidget(bar)

        # ── BARRA DE STATS: chips por categoria ──────────────────────────
        self.stats_bar = QWidget()
        self.stats_bar.setFixedHeight(32)
        self.stats_bar.setStyleSheet(
            f'background:{PANEL2};border-bottom:1px solid {BORDE};'
        )
        self.stats_lay = QHBoxLayout(self.stats_bar)
        self.stats_lay.setContentsMargins(12, 0, 12, 0)
        self.stats_lay.setSpacing(6)
        self.stats_lay.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        # Label fijo
        lbl_cat = QLabel('Por tipo:')
        lbl_cat.setStyleSheet(
            f'color:{TEXTO2};font-size:10px;font-family:Consolas;'
            f'font-weight:600;'
        )
        self.stats_lay.addWidget(lbl_cat)

        # Chips de conteo — uno por categoria
        self._chips = {}
        for tipo, nombre_corto in _ORDEN_STATS:
            color = _C.get(tipo, TEXTO)
            chip = QWidget()
            chip.setFixedHeight(20)
            chip.setStyleSheet(
                f'background:transparent;border:1px solid {color};'
                f'border-radius:3px;'
            )
            chip_l = QHBoxLayout(chip)
            chip_l.setContentsMargins(6, 0, 6, 0)
            chip_l.setSpacing(4)

            dot = QLabel('●')
            dot.setStyleSheet(f'color:{color};font-size:8px;background:transparent;border:none;')
            cnt = QLabel('0')
            cnt.setStyleSheet(
                f'color:{color};font-size:10px;font-family:Consolas;'
                f'font-weight:700;background:transparent;border:none;'
            )
            nm = QLabel(nombre_corto)
            nm.setStyleSheet(
                f'color:{TEXTO2};font-size:9px;font-family:Consolas;'
                f'background:transparent;border:none;'
            )
            chip_l.addWidget(dot)
            chip_l.addWidget(cnt)
            chip_l.addWidget(nm)
            self._chips[tipo] = cnt
            self.stats_lay.addWidget(chip)

        self.stats_lay.addStretch()
        lo.addWidget(self.stats_bar)

        # ── TABLA ─────────────────────────────────────────────────────────
        self.tabla = QTableWidget()
        self.tabla.setColumnCount(4)
        self.tabla.setHorizontalHeaderLabels(['TIPO', 'VALOR', 'LÍNEA', 'CATEGORÍA'])

        hdr = self.tabla.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeToContents)

        self.tabla.verticalHeader().setVisible(False)
        self.tabla.verticalHeader().setDefaultSectionSize(24)
        self.tabla.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabla.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.setShowGrid(False)
        self.tabla.setContentsMargins(0, 0, 0, 0)
        self.tabla.setStyleSheet(
            f'QTableWidget{{background:transparent;'
            f'alternate-background-color:rgba(17,17,17,160);'
            f'color:{TEXTO};border:none;gridline-color:{BORDE};'
            f'font-size:11px;font-family:Consolas;margin:0;padding:0;}}'
            f'QHeaderView::section{{background:{PANEL2};color:{ACENTO};'
            f'border:none;border-bottom:2px solid {ACENTO};'
            f'padding:4px 8px;font-weight:700;font-size:11px;letter-spacing:1px;}}'
            f'QTableWidget::item{{padding:0 8px;border:none;}}'
            f'QTableWidget::item:selected{{background-color:#1a1a1a;color:{ACENTO};}}'
        )
        lo.addWidget(self.tabla)

    def _clear_filters(self):
        self.search.blockSignals(True)
        self.combo.blockSignals(True)
        self.search.clear()
        self.combo.setCurrentIndex(0)
        self.search.blockSignals(False)
        self.combo.blockSignals(False)
        self._filtrar()

    def _filtrar(self):
        texto = self.search.text().lower()
        cat   = self.combo.currentText()
        fnt   = QFont('Consolas', 10)

        vis = [
            t for t in self._toks
            if t[0] not in ('NUEVA_LINEA', 'INDENT', 'DEDENT')
            and (not texto or texto in t[1].lower() or texto in t[0].lower())
            and (cat == 'Todas' or CATEGORIAS_TOKEN.get(t[0], 'Identificador') == cat)
        ]

        self.tabla.setRowCount(0)
        self.tabla.setRowCount(len(vis))

        for i, (tipo, valor, linea) in enumerate(vis):
            clr = QColor(_C.get(tipo, TEXTO))
            vd  = valor[:80] + '...' if len(valor) > 80 else valor
            items = [
                QTableWidgetItem(tipo),
                QTableWidgetItem(vd),
                QTableWidgetItem(str(linea)),
                QTableWidgetItem(CATEGORIAS_TOKEN.get(tipo, 'Identificador')),
            ]
            for ci, item in enumerate(items):
                item.setForeground(clr)
                item.setFont(fnt)
                item.setTextAlignment(
                    Qt.AlignVCenter | (Qt.AlignLeft if ci == 1 else Qt.AlignCenter)
                )
                self.tabla.setItem(i, ci, item)
            self.tabla.setRowHeight(i, 24)

        total = sum(1 for t in self._toks if t[0] not in ('NUEVA_LINEA', 'INDENT', 'DEDENT'))
        shown = len(vis)
        self.lbl.setText(f'{shown} / {total} tokens' if shown != total else f'{total} tokens')

        # Actualizar chips de stats
        conteos = {}
        for tipo, _, _ in [t for t in self._toks if t[0] not in ('NUEVA_LINEA','INDENT','DEDENT')]:
            conteos[tipo] = conteos.get(tipo, 0) + 1
        for tipo, lbl_cnt in self._chips.items():
            lbl_cnt.setText(str(conteos.get(tipo, 0)))

    def limpiar(self):
        self._toks = []
        self.tabla.setRowCount(0)
        self.lbl.setText('0 tokens')
        for lbl in self._chips.values():
            lbl.setText('0')

    def actualizar(self, tokens, codigo=''):
        self._toks   = tokens
        self._codigo = codigo
        self._clear_filters()

    def _exportar_excel(self):
        if not self._toks:
            QMessageBox.information(self, 'Sin datos', 'No hay tokens para exportar.')
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self, 'Exportar tabla lexica', 'tokens_lexicos.xlsx', 'Excel (*.xlsx)')
        if not ruta:
            return
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = 'Tokens Lexicos'
            encabezados = ['TIPO', 'VALOR', 'LÍNEA', 'CATEGORÍA']
            for ci, enc in enumerate(encabezados, 1):
                c = ws.cell(row=1, column=ci, value=enc)
                c.font = Font(bold=True, color='f59e0b', name='Consolas', size=11)
                c.fill = PatternFill('solid', fgColor='1c1c1c')
                c.alignment = Alignment(horizontal='center', vertical='center')
                c.border = Border(bottom=Side(style='thin', color='2e2e2e'))
            ws.row_dimensions[1].height = 22
            ws.column_dimensions['A'].width = 22
            ws.column_dimensions['B'].width = 32
            ws.column_dimensions['C'].width = 10
            ws.column_dimensions['D'].width = 18
            toks_vis = [t for t in self._toks if t[0] not in ('NUEVA_LINEA','INDENT','DEDENT')]
            MAPA_COLOR = {
                'NUMERO':'fb923c','IDENTIFICADOR':'e8e8e8','PALABRA_CLAVE':'00e5ff',
                'BUILTIN':'a78bfa','OPERADOR':'fbbf24','SIMBOLO':'7dd3fc',
                'CADENA':'4ade80','COMENTARIO':'64748b',
            }
            for ri, (tipo, valor, linea) in enumerate(toks_vis, 2):
                hex_col = MAPA_COLOR.get(tipo, 'e8e8e8')
                fnt = Font(color=hex_col, name='Consolas', size=10)
                fnt2 = Font(color='8b949e', name='Consolas', size=10)
                fill = PatternFill('solid', fgColor='111111' if ri%2==0 else '1c1c1c')
                aln_c = Alignment(horizontal='center', vertical='center')
                aln_l = Alignment(horizontal='left', vertical='center')
                def cel(col, val, f=fnt, al=aln_c):
                    c = ws.cell(row=ri, column=col, value=val)
                    c.font=f; c.fill=fill; c.alignment=al; return c
                cel(1, tipo)
                cel(2, valor[:120], f=fnt, al=aln_l)
                cel(3, linea, f=fnt2)
                cel(4, CATEGORIAS_TOKEN.get(tipo,'Identificador'), f=fnt2)
                ws.row_dimensions[ri].height = 18

            # Hoja 2: codigo fuente
            ws2 = wb.create_sheet('Codigo Fuente')
            ws2.column_dimensions['A'].width = 8
            ws2.column_dimensions['B'].width = 70
            ws2.column_dimensions['C'].width = 55
            for ci, enc in enumerate(['LÍNEA','CÓDIGO FUENTE','TOKENS EN ESTA LÍNEA'], 1):
                c = ws2.cell(row=1, column=ci, value=enc)
                c.font = Font(bold=True, color='00e5ff', name='Consolas', size=11)
                c.fill = PatternFill('solid', fgColor='1c1c1c')
                c.alignment = Alignment(horizontal='center', vertical='center')
            ws2.row_dimensions[1].height = 22
            from collections import defaultdict
            toks_por_linea = defaultdict(list)
            for tipo, valor, linea in toks_vis:
                toks_por_linea[linea].append(f'{tipo}({valor})')
            lineas_codigo = self._codigo.split('\n') if self._codigo else []
            for i, linea_txt in enumerate(lineas_codigo, 1):
                ri2 = i + 1
                fill2 = PatternFill('solid', fgColor='111111' if i%2==0 else '1c1c1c')
                c = ws2.cell(row=ri2, column=1, value=i)
                c.font=Font(color='484f58',name='Consolas',size=10); c.fill=fill2
                c.alignment=Alignment(horizontal='center',vertical='top')
                c = ws2.cell(row=ri2, column=2, value=linea_txt)
                c.font=Font(color='e8e8e8',name='Consolas',size=10); c.fill=fill2
                c.alignment=Alignment(horizontal='left',vertical='top',wrap_text=False)
                resumen = '  ·  '.join(toks_por_linea.get(i, []))
                c = ws2.cell(row=ri2, column=3, value=resumen)
                c.font=Font(color='8b949e',name='Consolas',size=9); c.fill=fill2
                c.alignment=Alignment(horizontal='left',vertical='top',wrap_text=True)
                ws2.row_dimensions[ri2].height = 16

            wb.save(ruta)
            QMessageBox.information(self, 'Exportado',
                f'Excel exportado:\n{ruta}\n\n• {len(toks_vis)} tokens\n• {len(lineas_codigo)} líneas de código')
        except ImportError:
            QMessageBox.critical(self, 'Dependencia faltante',
                'Se necesita openpyxl.\n\nInstálalo con:\n  uv pip install openpyxl --system')
import mmap
import os
from PyQt6.QtCore import (
    Qt, 
    QRect, 
    QPoint, 
    pyqtSignal, 
    )
from PyQt6.QtGui import (
    QFont, 
    QPainter, 
    QColor, 
    QFontMetrics, 
    QKeySequence, 
    QAction
    )
from PyQt6.QtWidgets import (
    QAbstractScrollArea, 
    QApplication, 
    QMenu, 
    QDialog, 
    QMessageBox
    )

from source.dialogs.go_to_offsets import GoToOffsetDialog
from source.dialogs.find_dialog import FindDialog
from source.translate import Locale


class HexViewerWidget(QAbstractScrollArea, Locale):
    # File size, Selected start, Selected end, Selected size
    hex_returned_data = pyqtSignal(int, int, int, int) 

    def __init__(self, file_path: str = None, parent=None):
        super().__init__(parent)
        self.bytes_per_line = 16

        self._file = None
        self._mmap = None
        self._file_size = 0
        self.file_path = None

        # Состояние выделения
        self._sel_anchor = None      # Индекс байта начала выделения
        self._sel_cursor = None      # Индекс байта конца выделения
        self._active_pane = "hex"    # 'hex' или 'ascii' (определяет поведение Ctrl+C)
        self._is_selecting = False

        # Настройка шрифта
        self.font = QFont("Consolas", 11)

        if not self.font.exactMatch():
            self.font = QFont("Monospace", 11)

        self.font.setStyleHint(QFont.StyleHint.Monospace)
        self.setFont(self.font)

        # Цветовая палитра
        self.text_color =       QColor("#909090")
        self.offset_color =     QColor("#569cd6")
        self.ascii_color =      QColor("#ce9178")
        self.line_color =       QColor("#3e3e42")
        self.sel_active_bg =    QColor("#264f78")    # Основное выделение (активная панель)
        self.sel_mirror_bg =    QColor("#3a3d41")    # Зеркальное выделение (вторая панель)

        self._last_search_bytes = None
        self._last_search_pos = -1

        self.file_size = 0

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.viewport().setCursor(Qt.CursorShape.IBeamCursor)

        self._calculate_metrics()
        self.hex_returned_data.emit(self.file_size, 0, 0, 0)

        if file_path:
            self.load_file(file_path)

    def _calculate_metrics(self):
        """Расчет геометрии символов и колонок."""
        fm = QFontMetrics(self.font)
        self.char_width = fm.horizontalAdvance("0")
        self.char_height = fm.height()
        self.line_height = self.char_height + 4
        self.header_height = self.line_height + 6

        self.offset_x = 10
        self.hex_x = self.offset_x + (8 * self.char_width) + 20
        self.ascii_x = self.hex_x + (16 * 3 * self.char_width) + 25

    def load_file(self, file_path: str):
        """Загрузка нового файла без пересоздания виджета."""
        self._close_file()

        if not os.path.exists(file_path):
            return

        self.file_path = file_path
        self._file_size = os.path.getsize(file_path)
        self._file = open(file_path, "rb")

        if self._file_size > 0:
            self._mmap = mmap.mmap(self._file.fileno(), 0, access=mmap.ACCESS_READ)

        # Сброс выделения и прокрутки
        self._sel_anchor = None
        self._sel_cursor = None
        self.verticalScrollBar().setValue(0)
        self.horizontalScrollBar().setValue(0)

        self._update_scrollbars()
        self.viewport().update()

        self.file_size = os.path.getsize(file_path)
        self.hex_returned_data.emit(self.file_size, 0, 0, 0)

    def _close_file(self):
        """Освобождение дескрипторов текущего файла."""

        if self._mmap:
            self._mmap.close()
            self._mmap = None
            
        if self._file:
            self._file.close()
            self._file = None

        self._file_size = 0

    def _update_scrollbars(self):
        total_lines = (self._file_size + self.bytes_per_line - 1) // self.bytes_per_line
        visible_lines = max(1, (self.viewport().height() - self.header_height) // self.line_height)

        self.verticalScrollBar().setRange(0, max(0, total_lines - visible_lines))
        self.verticalScrollBar().setPageStep(visible_lines)

        total_width = self.ascii_x + (16 * self.char_width) + 20
        visible_width = self.viewport().width()
        self.horizontalScrollBar().setRange(0, max(0, total_width - visible_width))
        self.horizontalScrollBar().setPageStep(visible_width)

    def _get_selection_range(self):
        """Возвращает кортеж (start_byte, end_byte) включительно или None."""

        if self._sel_anchor is None or self._sel_cursor is None:
            return None
        
        return (min(self._sel_anchor, self._sel_cursor), max(self._sel_anchor, self._sel_cursor))

    def _pos_to_byte_index(self, pos: QPoint):
        """Преобразует координаты клика мыши в (индекс_байта, 'hex'|'ascii')."""

        if self._file_size == 0:
            return None, None

        h_offset = -self.horizontalScrollBar().value()
        v_offset = self.verticalScrollBar().value()

        # Игнорируем клик по шапке
        if pos.y() < self.header_height:
            return None, None

        line_idx = v_offset + (pos.y() - self.header_height) // self.line_height
        total_lines = (self._file_size + self.bytes_per_line - 1) // self.bytes_per_line

        if line_idx < 0 or line_idx >= total_lines:
            return None, None

        x_rel = pos.x() - h_offset

        # Проверка попадания в HEX-область
        hex_end_x = self.hex_x + (16 * 3 * self.char_width) + self.char_width

        if self.hex_x - 5 <= x_rel <= hex_end_x:
            rel_x = max(0, x_rel - self.hex_x)
            # Учитываем разделительный пробел после 8-го байта
            mid_point = 8 * 3 * self.char_width

            if rel_x > mid_point:
                rel_x = max(mid_point, rel_x - self.char_width)

            col = min(15, int(rel_x // (3 * self.char_width)))
            byte_idx = min(self._file_size - 1, line_idx * self.bytes_per_line + col)
            return byte_idx, "hex"

        # Проверка попадания в ASCII-область
        ascii_end_x = self.ascii_x + (16 * self.char_width) + 5

        if self.ascii_x - 5 <= x_rel <= ascii_end_x:
            rel_x = max(0, x_rel - self.ascii_x)
            col = min(15, int(rel_x // self.char_width))
            byte_idx = min(self._file_size - 1, line_idx * self.bytes_per_line + col)
            return byte_idx, "ascii"

        return None, None

    # --- Обработка событий мыши и клавиатуры ---

    def mousePressEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:
            byte_idx, pane = self._pos_to_byte_index(event.pos())

            if byte_idx is not None:
                self._active_pane = pane
                self._is_selecting = True

                if event.modifiers() & Qt.KeyboardModifier.ShiftModifier and self._sel_anchor is not None:
                    self._sel_cursor = byte_idx
                else:
                    self._sel_anchor = byte_idx
                    self._sel_cursor = byte_idx

                self.viewport().update()

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):

        if self._is_selecting and (event.buttons() & Qt.MouseButton.LeftButton):
            byte_idx, _ = self._pos_to_byte_index(event.pos())

            if byte_idx is not None and byte_idx != self._sel_cursor:
                self._sel_cursor = byte_idx
                self.viewport().update()

        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):

        if event.button() == Qt.MouseButton.LeftButton:
            self._is_selecting = False
            sel_len = self._sel_cursor - self._sel_anchor + 1
            self.hex_returned_data.emit(self.file_size, self._sel_anchor, self._sel_cursor, sel_len)

        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event):

        if event.matches(QKeySequence.StandardKey.Copy):

            if self._active_pane == "ascii":
                self.copy_as_ascii()
            else:
                self.copy_as_hex_text()

            return
        
        elif event.matches(QKeySequence.StandardKey.SelectAll) and self._file_size > 0:
            self._sel_anchor = 0
            self._sel_cursor = self._file_size - 1
            self.viewport().update()

            return
        
        elif event.modifiers() == Qt.KeyboardModifier.ControlModifier and event.key() == Qt.Key.Key_G:
            self.open_goto_dialog()

            return
        
        elif event.matches(QKeySequence.StandardKey.Find):
            self.open_find_dialog()

            return
        
        elif event.key() == Qt.Key.Key_F3 and self._last_search_bytes:
            self.find_next(self._last_search_bytes)

            return
        
        # TODO: Говно, переделать
        elif event.key() == Qt.Key.Key_PageDown:
            current_pos = self.verticalScrollBar().value()
            self.verticalScrollBar().setValue(current_pos + 20)

            return
        
        elif event.key() == Qt.Key.Key_PageUp:
            current_pos = self.verticalScrollBar().value()
            self.verticalScrollBar().setValue(current_pos - 20)

            return
        
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):

        if not self._get_selection_range():
            return

        menu = QMenu(self)

        act_hex = QAction(self.local.get("act_hex", "Copy HEX as text (00 0F 01 ...)"), self)
        act_hex.triggered.connect(self.copy_as_hex_text)

        act_py_list = QAction(self.local.get("act_py_list", "Copy as Python bites array ([0x00, 0x0F, ...])"), self)
        act_py_list.triggered.connect(self.copy_as_python_list)

        act_py_bytes = QAction(self.local.get("act_py_bytes", "Copy as Python string of bites (b\"\\x00\\x0f...\")"), self)
        act_py_bytes.triggered.connect(self.copy_as_python_bytes)

        act_ascii = QAction(self.local.get( "act_ascii", "Copy decoded text (ASCII)"), self)
        act_ascii.triggered.connect(self.copy_as_ascii)

        menu.addAction(act_hex)
        menu.addAction(act_py_list)
        menu.addAction(act_py_bytes)
        menu.addSeparator()
        menu.addAction(act_ascii)

        menu.exec(event.globalPos())

    # --- Методы копирования в буфер обмена ---

    def _get_selected_bytes(self) -> bytes:
        sel = self._get_selection_range()

        if not sel or self._mmap is None:
            return b""
        
        start, end = sel

        return self._mmap[start : end + 1]

    def copy_as_hex_text(self):
        data = self._get_selected_bytes()

        if data:
            text = " ".join(f"{b:02X}" for b in data)
            QApplication.clipboard().setText(text)

    def copy_as_python_list(self):
        data = self._get_selected_bytes()

        if data:
            text = "[" + ", ".join(f"0x{b:02X}" for b in data) + "]"
            QApplication.clipboard().setText(text)

    def copy_as_python_bytes(self):
        data = self._get_selected_bytes()

        if data:
            hex_seq = "".join(f"\\x{b:02x}" for b in data)
            QApplication.clipboard().setText(f'b"{hex_seq}"')

    def copy_as_ascii(self):
        data = self._get_selected_bytes()

        if data:
            text = "".join(chr(b) if 32 <= b <= 126 else "." for b in data)
            QApplication.clipboard().setText(text)

    def goto_offset(self, offset: int, length: int = 1):
        """Перемещает прокрутку к указанному байту и выделяет диапазон."""

        if self._file_size == 0 or offset < 0 or offset >= self._file_size:
            return

        end_offset = min(self._file_size - 1, offset + max(1, length) - 1)
        self._sel_anchor = offset
        self._sel_cursor = end_offset

        target_line = offset // self.bytes_per_line
        first_line = self.verticalScrollBar().value()
        visible_lines = max(1, (self.viewport().height() - self.header_height) // self.line_height)

        # Прокручиваем только если целевая строка за пределами видимой области
        if target_line < first_line or target_line >= first_line + visible_lines - 1:
            self.verticalScrollBar().setValue(max(0, target_line - visible_lines // 3))

        self.viewport().update()

    def open_goto_dialog(self):

        if self._file_size == 0:
            return
        
        dlg = GoToOffsetDialog(self._file_size - 1, self)

        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.target_offset is not None:
            self.goto_offset(dlg.target_offset)

    def open_find_dialog(self):

        if self._file_size == 0 or self._mmap is None:
            return
        
        dlg = FindDialog(self)

        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.search_bytes:
            self._last_search_bytes = dlg.search_bytes
            start_pos = self._sel_cursor + 1 if self._sel_cursor is not None else 0
            self.find_next(dlg.search_bytes, start_pos)

    def find_next(self, pattern: bytes, start_pos: int = None):
        """Ищет последовательность байтов начиная с start_pos (с переходом в начало при достижении конца)."""

        if not pattern or self._mmap is None:
            return

        if start_pos is None:
            start_pos = (self._sel_anchor + 1) if self._sel_anchor is not None else 0

        idx = self._mmap.find(pattern, start_pos)

        if idx == -1 and start_pos > 0:
            # Если дошли до конца файла — пробуем найти с начала
            idx = self._mmap.find(pattern, 0)

        if idx != -1:
            self._last_search_pos = idx
            self.goto_offset(idx, len(pattern))
        else:
            QMessageBox.information(self, 
                                    self.local.get('search', 'Search'), 
                                    self.local.get('no_found', "No matches were found...")                                   
                                    )

    # --- Отрисовка ---
    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_scrollbars()

    def paintEvent(self, event):
        painter = QPainter(self.viewport())
        painter.setFont(self.font)

        rect = self.viewport().rect()
        # painter.fillRect(rect, self.bg_color)

        h_offset = -self.horizontalScrollBar().value()

        # Шапка таблицы
        header_rect = QRect(0, 0, rect.width(), self.header_height)
        # painter.fillRect(header_rect, self.header_bg_color)

        painter.setPen(self.offset_color)
        painter.drawText(self.offset_x + h_offset, self.char_height + 2, self.local.get("offset", "Offset"))

        for i in range(self.bytes_per_line):
            extra_space = self.char_width if i >= 8 else 0
            x = self.hex_x + (i * 3 * self.char_width) + extra_space + h_offset
            painter.drawText(x, self.char_height + 2, f"{i:02X}")

        painter.drawText(self.ascii_x + h_offset, self.char_height + 2, self.local.get("decoded_text", "Decoded Text"))

        painter.setPen(self.line_color)
        painter.drawLine(0, self.header_height, rect.width(), self.header_height)

        if self._file_size == 0 or self._mmap is None:
            return

        sel_range = self._get_selection_range()
        first_line = self.verticalScrollBar().value()
        visible_lines = (rect.height() - self.header_height) // self.line_height + 2

        for line_idx in range(first_line, first_line + visible_lines):
            byte_offset = line_idx * self.bytes_per_line
            
            if byte_offset >= self._file_size:
                break

            y_top = self.header_height + ((line_idx - first_line) * self.line_height)
            y_text = y_top + self.line_height - 4

            # Адрес
            painter.setPen(self.offset_color)
            painter.drawText(self.offset_x + h_offset, y_text, f"{byte_offset:08X}")

            chunk = self._mmap[byte_offset : byte_offset + self.bytes_per_line]

            for i, byte in enumerate(chunk):
                curr_idx = byte_offset + i
                extra_space = self.char_width if i >= 8 else 0
                hx = self.hex_x + (i * 3 * self.char_width) + extra_space + h_offset
                ax = self.ascii_x + (i * self.char_width) + h_offset

                # Отрисовка фона выделения в обеих колонках
                if sel_range and sel_range[0] <= curr_idx <= sel_range[1]:
                    hex_bg = self.sel_active_bg if self._active_pane == "hex" else self.sel_mirror_bg
                    ascii_bg = self.sel_active_bg if self._active_pane == "ascii" else self.sel_mirror_bg

                    # Подсветка HEX-байта (включая пробел между смежными выделенными байтами)
                    w_hex = self.char_width * 3 if (curr_idx < sel_range[1] and i != 7 and i != 15) else self.char_width * 2
                    painter.fillRect(QRect(hx - 1, y_top + 1, w_hex + 2, self.line_height - 1), hex_bg)

                    # Подсветка ASCII-символа
                    painter.fillRect(QRect(ax, y_top + 1, self.char_width, self.line_height - 1), ascii_bg)

                # Отрисовка HEX-значения
                painter.setPen(self.text_color)
                painter.drawText(hx, y_text, f"{byte:02X}")

                # Отрисовка ASCII-символа
                ch = chr(byte) if 32 <= byte <= 126 else "."
                painter.setPen(self.ascii_color)
                painter.drawText(ax, y_text, ch)

        # Вертикальные разделители
        painter.setPen(self.line_color)
        painter.drawLine(self.hex_x - 10 + h_offset, 0, self.hex_x - 10 + h_offset, rect.height())
        painter.drawLine(self.ascii_x - 12 + h_offset, 0, self.ascii_x - 12 + h_offset, rect.height())

    def closeEvent(self, event):
        self._close_file()
        super().closeEvent(event)


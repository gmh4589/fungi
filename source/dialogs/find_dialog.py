from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import (
    QDialog, 
    QVBoxLayout, 
    QHBoxLayout, 
    QRadioButton, 
    QLineEdit,
    QPushButton, 
    QMessageBox
)

from source.translate import Locale


class FindDialog(QDialog, Locale):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(340)
        self.search_bytes = None

        layout = QVBoxLayout(self)

        # Радиокнопки типа поиска
        radio_layout = QHBoxLayout()
        self.rb_hex = QRadioButton()
        self.rb_text = QRadioButton()
        self.rb_hex.setChecked(True)
        radio_layout.addWidget(self.rb_hex)
        radio_layout.addWidget(self.rb_text)
        layout.addLayout(radio_layout)

        # Поле ввода
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText(
                    f"{self.local.get('for_example', 'For example')}: 4D 5A 90 00 {self.local.get('or', 'or')} 4D5A9000")
                
        layout.addWidget(self.input_edit)

        # Кнопки ОК / Отмена
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.btn_ok = QPushButton()
        self.btn_cancel = QPushButton()
        self.btn_ok.setDefault(True)
        btn_layout.addWidget(self.btn_ok)
        btn_layout.addWidget(self.btn_cancel)
        layout.addLayout(btn_layout)

        # Сигналы
        self.rb_hex.toggled.connect(self._on_mode_changed)
        self.btn_ok.clicked.connect(self._on_accept)
        self.btn_cancel.clicked.connect(self.reject)
        self.retranslateUi(self)

    def _on_mode_changed(self, is_hex: bool):

        if is_hex:
            self.input_edit.setPlaceholderText(
                    f"{self.local.get('for_example', 'For example')}: 4D 5A 90 00 {self.local.get('or', 'or')} 4D5A9000")
                
        else:
            self.input_edit.setPlaceholderText(self.local.get('string_for_search', 'Enter the string for search'))

    def _on_accept(self):
        text = self.input_edit.text()

        if not text:
            return

        if self.rb_hex.isChecked():
            cleaned = text.replace(" ", "").replace("0x", "").replace("0X", "")

            try:
                self.search_bytes = bytes.fromhex(cleaned)

                if not self.search_bytes:
                    raise ValueError
                
                self.accept()
            except ValueError:
                QMessageBox.warning(
                        self.local.get('error', 'Error'), 
                        self.local.get('enter_valid_hex', "Enter an even number of valid HEX characters (0-9, A-F)!")
                )
        else:
            self.search_bytes = text.encode("utf-8")
            self.accept()

    def retranslateUi(self, FindDialog):
        _translate = QCoreApplication.translate
        self.setWindowTitle(_translate("FindDialog", self.local.get("search", "Search")))
        self.rb_hex.setText(_translate("FindDialog", self.local.get("hex", "Heximal (HEX)")))
        self.rb_text.setText(_translate("FindDialog", self.local.get("textual", "Textual (ASCII/UTF-8)")))
        self.btn_ok.setText(_translate("FindDialog", self.local.get("ok", "OK")))
        self.btn_cancel.setText(_translate("FindDialog", self.local.get("cancel", "Cancel")))

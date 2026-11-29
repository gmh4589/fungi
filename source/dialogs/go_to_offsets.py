from PyQt6.QtGui import QRegularExpressionValidator
from PyQt6.QtCore import QRegularExpression, QCoreApplication
from PyQt6.QtWidgets import (
    QDialog, 
    QVBoxLayout, 
    QHBoxLayout, 
    QRadioButton, 
    QLineEdit,
    QPushButton, 
    QLabel, 
    QMessageBox
)

from source.translate import Locale


class GoToOffsetDialog(QDialog, Locale):

    def __init__(self, max_offset: int, parent=None):
        super().__init__(parent)
        self.setFixedWidth(320)
        self.max_offset = max_offset
        self.target_offset = None

        layout = QVBoxLayout(self)

        # Радиокнопки выбора системы счисления
        radio_layout = QHBoxLayout()
        self.rb_hex = QRadioButton()
        self.rb_dec = QRadioButton()
        self.rb_hex.setChecked(True)
        radio_layout.addWidget(self.rb_hex)
        radio_layout.addWidget(self.rb_dec)
        layout.addLayout(radio_layout)

        # Поле ввода
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText(
            f"{self.local.get('for_example', 'For example')}: 1A0 {self.local.get('or', 'or')} 0x1A0")
        layout.addWidget(self.input_edit)

        self.info_label = QLabel(f"{self.local.get('allowed_diap', 'Allowed Diapasone')}: 0 — {max_offset:X} (Hex)")
        self.info_label.setStyleSheet("color: gray; font-size: 11px;")
        layout.addWidget(self.info_label)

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

        self._update_validator()

    def _update_validator(self):

        if self.rb_hex.isChecked():
            rx = QRegularExpression(r"^(0[xX])?[0-9a-fA-F]+$")
            self.info_label.setText(f"{self.local.get('diap', 'Diapasone')}: 0 — {self.max_offset:X} (Hex)")
            self.input_edit.setPlaceholderText(
                    f"{self.local.get('for_example', 'For example')}: 1A0 {self.local.get('or', 'or')} 0x1A0")
        else:
            rx = QRegularExpression(r"^[0-9]+$")
            self.info_label.setText(f"{self.local.get('diap', 'Diapasone')}: 0 — {self.max_offset} (Dec)")
            self.input_edit.setPlaceholderText(
                    f"{self.local.get('for_example', 'For example')}: 160")

        self.input_edit.setValidator(QRegularExpressionValidator(rx, self))

    def _on_mode_changed(self, checked: bool):
        text = self.input_edit.text().strip()
        self._update_validator()

        if not text:
            return

        try:

            if checked:
                # Переключились с Dec на Hex
                val = int(text, 10)
                self.input_edit.setText(f"{val:X}")
            else:
                # Переключились с Hex на Dec
                val = int(text, 16)
                self.input_edit.setText(str(val))

        except ValueError:
            self.input_edit.clear()

    def _on_accept(self):
        text = self.input_edit.text().strip()

        if not text:
            return
        
        try:
            base = 16 if self.rb_hex.isChecked() else 10
            val = int(text, base)

            if 0 <= val <= self.max_offset:
                self.target_offset = val
                self.accept()
            else:
                QMessageBox.warning(self, 
                                    self.local.get('error', 'Error'), 
                                    self.local.get('wrong_offset', 'The offset exceeds the file size!'))

        except ValueError:
            QMessageBox.warning(self, 
                                self.local.get('error', 'Error'), 
                                self.local.get('wrong_digit', 'Wrong digit format!'))

    def retranslateUi(self, GoToOffsetDialog):
        _translate = QCoreApplication.translate
        self.setWindowTitle(_translate("GoToOffsetDialog", self.local.get("go_to_offset", "Go to offset")))
        self.rb_hex.setText(_translate("GoToOffsetDialog", self.local.get("hex", "Heximal (HEX)")))
        self.rb_dec.setText(_translate("GoToOffsetDialog", self.local.get("dec", "Decimal (DEC)")))
        self.btn_ok.setText(_translate("GoToOffsetDialog", self.local.get("ok", "OK")))
        self.btn_cancel.setText(_translate("GoToOffsetDialog", self.local.get("cancel", "Cancel")))

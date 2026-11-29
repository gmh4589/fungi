import json
import os

from PyQt6.QtCore import (
    Qt, 
    QRect,
    QCoreApplication,
    QTimer
    )
from PyQt6.QtWidgets import (
    QMainWindow,
    QSplitter,
    QVBoxLayout,
    QComboBox, 
    QWidget, 
    QFormLayout,
    QSpinBox,
    QLabel,
    QLineEdit,
    QTabWidget,
    QScrollArea,
    QPushButton,
    )
from PyQt6.QtGui import QIcon

from source.hex_viewer import HexViewerWidget
from source.translate import Locale
from source.zip_list import zip_methods
from source.dialogs.auto_complete_cb import AutoCompleteComboBox


class Ui_MainWindow(QMainWindow, Locale):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("FUNGI (Find and UNpack Graphics and Images)")
        
        self.splitter = QSplitter(self)
        self.formLayoutWidget = QWidget(self.splitter)
        self.formLayoutWidget.setGeometry(QRect(10, 20, 230, 290))
        self.formLayout = QFormLayout(self.formLayoutWidget)
        self.widthLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(1, QFormLayout.ItemRole.LabelRole, self.widthLabel)
        self.widthInput = QSpinBox(self.formLayoutWidget)
        self.widthInput.setMaximum(100000)
        self.widthInput.setSingleStep(1)
        self.widthInput.setProperty("value", 512)
        self.formLayout.setWidget(1, QFormLayout.ItemRole.FieldRole, self.widthInput)
        self.heightLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(2, QFormLayout.ItemRole.LabelRole, self.heightLabel)
        self.heightInput = QSpinBox(self.formLayoutWidget)
        self.heightInput.setMaximum(100000)
        self.heightInput.setSingleStep(1)
        self.heightInput.setProperty("value", 512)
        self.formLayout.setWidget(2, QFormLayout.ItemRole.FieldRole, self.heightInput)
        self.offset_hexLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(3, QFormLayout.ItemRole.LabelRole, self.offset_hexLabel)
        self.offset_hexData = QLineEdit(self.formLayoutWidget)
        self.formLayout.setWidget(3, QFormLayout.ItemRole.FieldRole, self.offset_hexData)
        self.offset_hexData.setText("0x0")
        self.offsetLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(4, QFormLayout.ItemRole.LabelRole, self.offsetLabel)
        self.offsetInput = QSpinBox(self.formLayoutWidget)
        self.offsetInput.setMaximum(2_000_000_000)
        self.formLayout.setWidget(4, QFormLayout.ItemRole.FieldRole, self.offsetInput)
        self.zoomLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(5, QFormLayout.ItemRole.LabelRole, self.zoomLabel)
        self.zoomInput = QSpinBox(self.formLayoutWidget)
        self.zoomInput.setMinimum(10)
        self.zoomInput.setMaximum(1000)
        self.zoomInput.setSingleStep(10)
        self.zoomInput.setProperty("value", 100)
        self.formLayout.setWidget(5, QFormLayout.ItemRole.FieldRole, self.zoomInput)
        self.compressLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(6, QFormLayout.ItemRole.LabelRole, self.compressLabel)
        self.compressInput = AutoCompleteComboBox(self.formLayoutWidget)
        self.formLayout.setWidget(6, QFormLayout.ItemRole.FieldRole, self.compressInput)
        self.bppLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(7, QFormLayout.ItemRole.LabelRole, self.bppLabel)
        self.bppInput = QComboBox(self.formLayoutWidget)
        self.formLayout.setWidget(7, QFormLayout.ItemRole.FieldRole, self.bppInput)
        self.colorLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(8, QFormLayout.ItemRole.LabelRole, self.colorLabel)
        self.color_schemeInput = QComboBox(self.formLayoutWidget)
        self.formLayout.setWidget(8, QFormLayout.ItemRole.FieldRole, self.color_schemeInput)
        self.rotateLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(9, QFormLayout.ItemRole.LabelRole, self.rotateLabel)
        self.rotateInput = QComboBox(self.formLayoutWidget)
        self.formLayout.setWidget(9, QFormLayout.ItemRole.FieldRole, self.rotateInput)

        self.formatData = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(11, QFormLayout.ItemRole.FieldRole, self.formatData)
        self.langLabel = QLabel(self.formLayoutWidget)
        self.formLayout.setWidget(12, QFormLayout.ItemRole.LabelRole, self.langLabel)
        self.langInput = QComboBox(self.formLayoutWidget)
        self.formLayout.setWidget(12, QFormLayout.ItemRole.FieldRole, self.langInput)
        self.lng_list = {}

        for _, _, lang_file in os.walk('data\\local'):

            for file in lang_file:

                with open(f'data/local/{file}', 'r', encoding='utf-8') as json_file:
                    lng = json.load(json_file)
                    self.lng_list[lng['lang']] = file.split('.')[0]

        self.langInput.addItems([key for key in self.lng_list.keys()])
        self.langInput.setCurrentText(self.local['lang'])

        # Tabs
        self.tabWidget = QTabWidget(self.splitter)

        # Image preview widget
        self.preView = QWidget()
        self.imageScrollArea = QScrollArea(self.preView)
        self.imageScrollArea.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.imageScrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOn)
        self.imageScrollArea.setWidgetResizable(True)
        self.scrollAreaWidgetContents = QWidget()
        self.scrollAreaWidgetContents.setGeometry(QRect(0, 0, 520, 510))
        self.graphicsPreview = QLabel(self.scrollAreaWidgetContents)
        self.graphicsPreview.setGeometry(QRect(0, 0, 520, 510))
        self.graphicsPreview.setAutoFillBackground(False)
        self.graphicsPreview.setStyleSheet("font: 20pt \"MS Shell Dlg 2\";")
        self.graphicsPreview.setTextFormat(Qt.TextFormat.AutoText)
        self.graphicsPreview.setScaledContents(False)
        self.graphicsPreview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.imageScrollArea.setWidget(self.scrollAreaWidgetContents)
        self.previewLayout = QVBoxLayout(self.preView)
        self.previewLayout.setContentsMargins(0, 0, 0, 0)
        self.previewLayout.addWidget(self.imageScrollArea)
        self.tabWidget.addTab(self.preView, "")

        # HEX-veiwer widget
        self.hex_tab = QWidget()
        self.hex_viewer = HexViewerWidget(file_path="./data/fungus.png", parent=self.hex_tab)
        self.hex_viewer.hex_returned_data.connect(self.update_status_bar)
        self.hex_viewer.setMinimumSize(self.width() + 90, self.height())
        self.status_bar = QLabel(self.hex_tab)
        self.tip_bar = QLabel(self.hex_tab)
        self.hexLayout = QVBoxLayout(self.hex_tab)
        self.hexLayout.setContentsMargins(0, 0, 0, 0)
        self.hexLayout.addWidget(self.hex_viewer, 1)
        self.hexLayout.addWidget(self.status_bar)
        self.hexLayout.addWidget(self.tip_bar)

        self.tabWidget.addTab(self.hex_tab, "")
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.hex_tab), "HEX")

        self.palette_btn = QPushButton(self.formLayoutWidget)
        self.openButton = QPushButton(self.formLayoutWidget)
        self.reOpenButton = QPushButton(self.formLayoutWidget)
        self.reOpenButton.setStyleSheet('QPushButton {font-size: 15pt;}')
        self.reOpenButton.setToolTip(self.local["reopen"])
        self.saveButton = QPushButton(self.formLayoutWidget)
        self.settingButton = QPushButton(self.formLayoutWidget)
        self.settingButton.setStyleSheet('QPushButton {font-size: 15pt;}')
        self.label_info = QLabel(self.formLayoutWidget)
        self.fname_info = QLabel(self.formLayoutWidget)

        with open('setting.json', 'r', encoding='utf-8') as json_file:
            setting = json.load(json_file)

        width = setting.get('width', 1030)
        height = setting.get('height', 600)

        self.resize(
            width if width >= 1030 else 1030, 
            height if height >= 600 else 600
            )
        
        self.file_name = ''
        self.short_name = ''
        self.ext = 'webp'
        self.temp_path = 'temp'
        self.temp_file = f'{self.temp_path}\\image.dat'

        if not os.path.exists(self.temp_path):
            os.makedirs(self.temp_path)

        if os.path.exists(self.temp_file):
            os.remove(self.temp_file)

        self.setWindowIcon(QIcon('data\\fungus.ico'))
        self.offsetInput.valueChanged.connect(self.dec2hex)
        self.compressInput.items = [key for key in zip_methods.keys()]
        self.compressInput.setCurrentText(self.local["no_zip"])
        self.bppInput.addItems(
            [
                'Palette',
                '1BPP',
                # '2BPP',
                '4BPP',
                '8BPP',
                '10BPP',
                '12BPP',
                '16BPP',
                '24BPP',
                '32BPP',
                # '48BPP',
                '64BPP',
                '96BPP',
                '128BPP',
                'DirectX',
            ]
          )
        
        self.bppInput.setCurrentText('32BPP')
        self.rotateInput.addItems(
                [
                    self.local['no'], 
                    f'90° {self.local["left"]}', 
                    f'90° {self.local["right"]}', 
                    '180°',
                    self.local['mirror_h'], 
                    self.local['mirror_v'], 
                    self.local['invert_read'],
                    self.local["invert"], 
                    self.local["negative"], 
                    self.local["grayscale"]
                ]
            )

        self.openButton.clicked.connect(self.file_open)
        self.saveButton.clicked.connect(self.save_image)
        self.reOpenButton.clicked.connect(lambda: self.file_open(reopen=True))
        self.settingButton.clicked.connect(self.hide_show_setting)
        self.palette_btn.clicked.connect(self.select_palette)

        self.widthInput.valueChanged.connect(lambda: self.draw_image(first_open=False))
        self.heightInput.valueChanged.connect(lambda: self.draw_image(first_open=False))
        self.offsetInput.valueChanged.connect(lambda: self.draw_image(first_open=False))
        self.zoomInput.valueChanged.connect(lambda: self.draw_image(first_open=False))
        self.compressInput.currentIndexChanged.connect(self.unzip)
        self.bppInput.currentIndexChanged.connect(self.createList)
        self.color_schemeInput.currentIndexChanged.connect(lambda: self.draw_image(first_open=False))
        self.color_schemeInput.currentTextChanged.connect(self.set_buttons)
        self.rotateInput.currentIndexChanged.connect(lambda: self.draw_image(first_open=False))
        self.langInput.currentIndexChanged.connect(self.change_lang)
        self.offset_hexData.textChanged.connect(self.hex_offset_set)
        self.langInput.hide()
        self.langLabel.hide()
        self.hide_setting = True
        self.lay = QVBoxLayout(self.scrollAreaWidgetContents)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.addWidget(self.graphicsPreview)

        self.reOpenButton.setText("⭯")
        self.settingButton.setText("⛭")
        self.langLabel.setText('Language')

        self.createList()
        self.color_schemeInput.setCurrentText('RGBA')
        self.imageScrollArea.setWidgetResizable(True)
        self.graphicsPreview.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter)
        self.timer = QTimer(self)
        self.show()

        self.setCentralWidget(self.splitter)

        self.retranslateUi(self)
        self.tabWidget.setCurrentIndex(0)

    def update_status_bar(self, file_size, selected_start, selected_end, selected_size):

        def get_size(size):

            if size < 1024:
                return f"{size} B"

            for suffix in ('B', 'KB', 'MB', 'GB'):

                if size < 1024:
                    break
                else:
                    size /= 1024

            return f"{size:.2f} {suffix}"

        self.status_bar.setText(
            f"{self.local.get('file_size', 'File size')}: {get_size(file_size)} | " + 
            f"{self.local.get('selected', 'Selected')}: {selected_start}-{selected_end} ({hex(selected_start)}-{hex(selected_end)}) | " +
            f"{self.local.get('selected_size', 'Selected size')}: {selected_size} ({hex(selected_size)})"
        )

    def resizeEvent(self, event):
        x = event.size().width()
        y = event.size().height()

        if x < 1000:
            self.resize(1000, y)
        elif y < 600:
            self.resize(x, 600)
        else:

            if self.color_schemeInput.currentText() == 'Palette':
                self.palette_btn.setGeometry(QRect(30, y - 140, 160, 30))
            else:
                self.palette_btn.setGeometry(QRect(30, y - 140, 0, 0))

            self.openButton.setGeometry(QRect(30, y - 100, 160, 30))
            self.saveButton.setGeometry(QRect(30, y - 60, 160, 30))
            self.reOpenButton.setGeometry(QRect(190, y - 100, 30, 30))
            self.settingButton.setGeometry(QRect(190, y - 60, 30, 30))
            self.label_info.setGeometry(QRect(10, y - 240, 230, 50))
            self.fname_info.setGeometry(QRect(10, y - 190, 230, 40))
            
            with open('setting.json', 'r', encoding='utf-8') as json_file:
                setting = json.load(json_file)
    
            setting['width'] = x
            setting['height'] = y
    
            with open('setting.json', 'w', encoding='utf-8') as fp:
                json.dump(setting, fp, indent=4)

    def closeEvent(self, event=None):        
        ext_list = ['bmp', 'png', 'tga', 'webp', 'tif', 'dds', 'dat']

        if os.path.exists(self.temp_file):
            os.remove(self.temp_file)

        if os.path.exists(f'{self.temp_path}\\palette.dat'):
            os.remove(f'{self.temp_path}\\palette.dat')

        for ext in ext_list:

            if os.path.exists(f'{self.temp_path}\\temp.{ext}'):
                os.remove(f'{self.temp_path}\\temp.{ext}')

    def hide_show_setting(self):

        if self.hide_setting:
            self.langInput.show()
            self.langLabel.show()
            self.formLayoutWidget.setGeometry(QRect(10, 20, 230, 320))
        else:
            self.langInput.hide()
            self.langLabel.hide()
            self.formLayoutWidget.setGeometry(QRect(10, 20, 230, 290))

        self.hide_setting = not self.hide_setting

    def change_lang(self):
        selected = self.langInput.currentText()
        lang = self.lng_list[selected]

        with open('setting.json', 'r', encoding='utf-8') as json_file:
            setting = json.load(json_file)

        setting['lang'] = lang

        with open('setting.json', 'w', encoding='utf-8') as fp:
            json.dump(setting, fp, indent=4)

        with open(f'data/local/{lang}.json', 'r', encoding='utf-8') as json_file:
            self.local = json.load(json_file)

        self.retranslateUi(self)

    def set_buttons(self):

        if self.color_schemeInput.currentText() == 'Palette':
            self.palette_btn.setGeometry(QRect(30, self.size().height() - 140, 160, 30))
        else:
            self.palette_btn.setGeometry(QRect(30000, 30000, 160, 30))

    def retranslateUi(self, MainWindow):
        _translate = QCoreApplication.translate
        self.widthLabel.setText         (_translate("MainWindow", self.local.get("width",       "Width")))
        self.heightLabel.setText        (_translate("MainWindow", self.local.get("height",      "Height")))
        self.offsetLabel.setText        (_translate("MainWindow", self.local.get("offset",      "Offset")))
        self.offset_hexLabel.setText    (_translate("MainWindow", self.local.get("hex_offset",  "HEX Offset")))
        self.zoomLabel.setText          (_translate("MainWindow", self.local.get("zoom",        "Zoom")))
        self.compressLabel.setText      (_translate("MainWindow", self.local.get("zip",         "ZIP Methode")))
        self.bppLabel.setText           (_translate("MainWindow", self.local.get("bpp",         "BPP")))
        self.colorLabel.setText         (_translate("MainWindow", self.local.get("codec",       "Codec")))
        self.rotateLabel.setText        (_translate("MainWindow", self.local.get("change",      "Change")))
        self.saveButton.setText         (_translate("MainWindow", self.local.get("save",        "SAVE")))
        self.openButton.setText         (_translate("MainWindow", self.local.get("file_open",   "Open File")))
        self.palette_btn.setText        (_translate("MainWindow", self.local.get("set_palette", "Set Palette")))
        self.tip_bar.setText            (_translate("MainWindow", self.local.get("hex_tip",     "Press CTRL+G for going to offset, CTRL+F for data search, F3 for going to next finded value")))
        self.tabWidget.setTabText(self.tabWidget.indexOf(self.preView), 
                                        _translate("MainWindow", self.local.get("preview",      "Preview")))

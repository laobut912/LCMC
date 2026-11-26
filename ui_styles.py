DARK_QSS = '''
* {
    font-family: "Segoe UI", "Inter", sans-serif;
    color: #E2E8F0;
}

QMainWindow, QDialog {
    background-color: #0B0D12;
}

#TopBar {
    background-color: #0F1219;
    border-bottom: 1px solid #1E2433;
}

#BrandTitle {
    font-size: 16px;
    font-weight: 800;
    letter-spacing: 1.5px;
    color: #F8FAFC;
}

QPushButton[nav="true"] {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    padding: 7px 14px;
    font-size: 13px;
    font-weight: 600;
    color: #94A3B8;
}

QPushButton[nav="true"]:hover {
    background-color: #171C28;
    color: #F8FAFC;
}

QPushButton[nav="true"][active="true"] {
    background-color: #1A202E;
    border: 1px solid #2E374C;
    color: #FFFFFF;
}

QFrame[card="true"] {
    background-color: #121620;
    border: 1px solid #1F2636;
    border-radius: 14px;
}

QFrame[subcard="true"] {
    background-color: #161B28;
    border: 1px solid #232B3D;
    border-radius: 10px;
}

#HeroTitle {
    font-size: 26px;
    font-weight: 800;
    color: #FFFFFF;
}

#SectionTitle {
    font-size: 16px;
    font-weight: 700;
    color: #F8FAFC;
}

#MutedText {
    color: #94A3B8;
    font-size: 12px;
}

#Badge {
    background-color: #1B2436;
    border: 1px solid #2B3954;
    border-radius: 6px;
    padding: 3px 8px;
    font-size: 11px;
    font-weight: 700;
    color: #34D399;
}

#PlayButton {
    background-color: #FFFFFF;
    color: #0B0D12;
    border: none;
    border-radius: 10px;
    font-size: 15px;
    font-weight: 800;
    padding: 12px 24px;
}

#PlayButton:hover {
    background-color: #E2E8F0;
}

#PlayButton:disabled {
    background-color: #334155;
    color: #94A3B8;
}

QPushButton[secondary="true"] {
    background-color: #1A202E;
    border: 1px solid #2B3448;
    border-radius: 8px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 600;
    color: #E2E8F0;
}

QPushButton[secondary="true"]:hover {
    background-color: #232B3D;
    border-color: #3D4A66;
}

QPushButton[danger="true"] {
    background-color: #2A161B;
    border: 1px solid #592632;
    border-radius: 8px;
    padding: 6px 12px;
    font-size: 12px;
    font-weight: 600;
    color: #FCA5A5;
}

QPushButton[danger="true"]:hover {
    background-color: #3B1C24;
}

QLineEdit, QComboBox {
    background-color: #0E1119;
    border: 1px solid #262E42;
    border-radius: 8px;
    padding: 7px 10px;
    font-size: 13px;
    color: #F8FAFC;
}

QLineEdit:focus, QComboBox:focus {
    border-color: #34D399;
}

QListWidget {
    background-color: #0E1119;
    border: 1px solid #1F2636;
    border-radius: 10px;
    padding: 4px;
    outline: none;
}

QListWidget::item {
    padding: 9px 10px;
    border-radius: 7px;
    margin: 2px 0;
}

QListWidget::item:selected {
    background-color: #1D2538;
    border: 1px solid #34D399;
    color: #FFFFFF;
}

QListWidget::item:hover {
    background-color: #161C2B;
}

QProgressBar {
    background-color: #0E1119;
    border: 1px solid #232B3D;
    border-radius: 6px;
    text-align: center;
    height: 12px;
    font-size: 10px;
}

QProgressBar::chunk {
    background-color: #34D399;
    border-radius: 5px;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #1E2536;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #FFFFFF;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}

QTextEdit {
    background-color: #090B10;
    border: 1px solid #1F2636;
    border-radius: 8px;
    font-family: "Consolas", monospace;
    font-size: 12px;
    color: #CBD5E1;
}
'''

import sys
from PySide6.QtWidgets import QApplication
from ui_main import LauncherWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("MCAT Launcher")
    win = LauncherWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

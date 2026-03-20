"""
Lynn Desktop — Clippy Interface
PyQt5 version — works cleanly on Windows.
Floating fox, always on top, connects to Lynn's brain.

Run with: python lynn_desktop.py
"""

import sys
import os
import time
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def start_api():
    from lynn_api import start_api as run_api
    run_api()


def main():
    print("🦊 Lynn is waking up...")

    # start API in background thread
    api_thread = threading.Thread(
        target=start_api,
        daemon=True
    )
    api_thread.start()

    print("Starting Lynn's brain...")
    time.sleep(4)

    # path to clippy HTML
    html_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "output",
        "lynn_clippy.html"
    )

    if not os.path.exists(html_path):
        print(f"Error: Cannot find {html_path}")
        sys.exit(1)

    html_url = f"file:///{html_path.replace(os.sep, '/')}"

    print("Launching Lynn...")

    from PyQt5.QtWidgets import (
        QApplication, QMainWindow,
        QWidget, QVBoxLayout, QLabel
    )
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    from PyQt5.QtCore import QUrl, Qt, QPoint
    from PyQt5.QtGui import QColor, QCursor

    app = QApplication(sys.argv)
    app.setApplicationName("Lynn")

    screen = app.primaryScreen().geometry()
    win_w  = 360
    win_h  = 500
    pos_x  = screen.width()  - win_w - 20
    pos_y  = screen.height() - win_h - 60

    class DragBar(QWidget):
        """
        Thin invisible drag bar at top of window.
        User grabs this to move Lynn around.
        """
        def __init__(self, parent):
            super().__init__(parent)
            self.parent    = parent
            self._drag_pos = None
            self.setFixedHeight(20)
            self.setCursor(QCursor(Qt.SizeAllCursor))
            self.setStyleSheet(
                "background: rgba(240,165,0,0.15);"
                "border-radius: 4px;"
            )
            # small label so user knows to grab here
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            lbl = QLabel("⠿ Lynn — drag here", self)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(
                "color: rgba(240,165,0,0.5);"
                "font-size: 9px;"
                "letter-spacing: 2px;"
                "background: transparent;"
            )
            layout.addWidget(lbl)

        def mousePressEvent(self, event):
            if event.button() == Qt.LeftButton:
                self._drag_pos = (
                    event.globalPos()
                    - self.parent.frameGeometry().topLeft()
                )

        def mouseMoveEvent(self, event):
            if (event.buttons() == Qt.LeftButton
                    and self._drag_pos is not None):
                self.parent.move(
                    event.globalPos() - self._drag_pos
                )

        def mouseReleaseEvent(self, event):
            self._drag_pos = None

    class LynnWindow(QMainWindow):
        def __init__(self):
            super().__init__()

            self.setWindowFlags(
                Qt.FramelessWindowHint  |
                Qt.WindowStaysOnTopHint |
                Qt.Tool
            )
            self.setAttribute(Qt.WA_TranslucentBackground)
            self.setAttribute(Qt.WA_NoSystemBackground)
            self.setGeometry(pos_x, pos_y, win_w, win_h)
            self.setFixedSize(win_w, win_h)

            # central widget with layout
            central = QWidget(self)
            central.setAttribute(Qt.WA_TranslucentBackground)
            self.setCentralWidget(central)

            layout = QVBoxLayout(central)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            # drag bar at top
            self.drag_bar = DragBar(self)
            layout.addWidget(self.drag_bar)

            # webview below drag bar
            self.browser = QWebEngineView(self)
            self.browser.page().setBackgroundColor(
                QColor(0, 0, 0, 0)
            )
            self.browser.load(QUrl(html_url))
            layout.addWidget(self.browser)

    window = LynnWindow()
    window.show()

    print("🦊 Lynn is on your desktop.")
    print("Grab the amber bar at the top to drag her.")
    print("Close terminal to quit.")

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
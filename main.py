"""DocuWise — entry point."""
import sys
from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow, apply_dark_theme

app = QApplication(sys.argv)
app.setApplicationName("DocuWise")
apply_dark_theme(app)
window = MainWindow()
window.show()
sys.exit(app.exec())
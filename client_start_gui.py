import sys
from PyQt5.QtWidgets import QApplication
from client.gui_client import ChatClient


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # 设置全局字体
    font = app.font()
    font.setPointSize(10)
    app.setFont(font)
    
    window = ChatClient()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()

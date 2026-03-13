import sys
from PyQt5.QtWidgets import QApplication
from client.gui_client import LoginWindow, ChatWindow

if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    chat_window = None
    
    def show_chat(worker):
        global chat_window
        chat_window = ChatWindow(worker)
        chat_window.show()
    
    login = LoginWindow()
    login.login_successful.connect(show_chat)
    login.show()
    
    sys.exit(app.exec_())

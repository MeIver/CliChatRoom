import sys
import socket
import threading
import json
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QLineEdit, QPushButton, QTextEdit, QListWidget,
    QTabWidget, QMessageBox, QGroupBox, QRadioButton,
    QButtonGroup, QFrame, QSplitter, QScrollArea
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QTimer
from PyQt5.QtGui import QFont, QPalette, QColor, QIcon, QTextCursor


class ClientWorker(QObject):
    message_received = pyqtSignal(str, str, str)
    connection_error = pyqtSignal(str)
    login_success = pyqtSignal(str, str)
    login_failed = pyqtSignal(str)
    register_success = pyqtSignal(str)
    register_failed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.socket = None
        self.is_connected = False
        self.user_id = None
        self.nickname = None

    def connect_to_server(self):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect(('127.0.0.1', 8888))
            return True
        except Exception as e:
            self.connection_error.emit(f'连接服务器失败: {str(e)}')
            return False

    def register(self, username, password, nickname):
        if not self.connect_to_server():
            return
        try:
            self.socket.send(json.dumps({
                'type': 'register',
                'username': username,
                'password': password,
                'nickname': nickname
            }).encode())
            buffer = self.socket.recv(1024).decode()
            obj = json.loads(buffer)
            if obj['success']:
                self.register_success.emit(obj['message'])
            else:
                self.register_failed.emit(obj['message'])
            self.socket.close()
        except Exception as e:
            self.register_failed.emit(str(e))

    def login_registered(self, username, password):
        if not self.connect_to_server():
            return
        try:
            self.socket.send(json.dumps({
                'type': 'login',
                'username': username,
                'password': password
            }).encode())
            buffer = self.socket.recv(1024).decode()
            obj = json.loads(buffer)
            if obj['success']:
                self.user_id = str(obj['id'])
                self.nickname = obj['nickname']
                self.is_connected = True
                self.login_success.emit(self.user_id, self.nickname)
                self.start_receive_thread()
            else:
                self.login_failed.emit(obj['message'])
                self.socket.close()
        except Exception as e:
            self.login_failed.emit(str(e))

    def login_anonymous(self, nickname):
        if not self.connect_to_server():
            return
        try:
            self.socket.send(json.dumps({
                'type': 'anonymous_login',
                'nickname': nickname
            }).encode())
            buffer = self.socket.recv(1024).decode()
            obj = json.loads(buffer)
            if obj['success']:
                self.user_id = str(obj['id'])
                self.nickname = obj['nickname']
                self.is_connected = True
                self.login_success.emit(self.user_id, self.nickname)
                self.start_receive_thread()
            else:
                self.login_failed.emit(obj['message'])
                self.socket.close()
        except Exception as e:
            self.login_failed.emit(str(e))

    def start_receive_thread(self):
        thread = threading.Thread(target=self.receive_messages, daemon=True)
        thread.start()

    def receive_messages(self):
        while self.is_connected:
            try:
                buffer = self.socket.recv(1024).decode()
                if not buffer:
                    break
                obj = json.loads(buffer)
                self.message_received.emit(
                    str(obj['sender_id']),
                    str(obj['sender_nickname']),
                    str(obj['message'])
                )
            except Exception as e:
                if self.is_connected:
                    self.connection_error.emit(f'接收消息失败: {str(e)}')
                break

    def send_message(self, message):
        if not self.is_connected:
            return
        try:
            self.socket.send(json.dumps({
                'type': 'broadcast',
                'sender_id': int(self.user_id),
                'message': message
            }).encode())
        except Exception as e:
            self.connection_error.emit(f'发送消息失败: {str(e)}')

    def logout(self):
        if self.is_connected and self.socket:
            try:
                self.socket.send(json.dumps({
                    'type': 'logout',
                    'sender_id': int(self.user_id)
                }).encode())
            except:
                pass
        self.is_connected = False
        if self.socket:
            self.socket.close()


class LoginWindow(QWidget):
    login_successful = pyqtSignal(object)

    def __init__(self):
        super().__init__()
        self.worker = ClientWorker()
        self.init_ui()
        self.setup_signals()

    def init_ui(self):
        self.setWindowTitle('聊天室 - 登录')
        self.setFixedSize(420, 550)
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f7fa;
                font-family: 'Microsoft YaHei';
            }
            QGroupBox {
                background-color: white;
                border: 1px solid #e0e6ed;
                border-radius: 8px;
                margin-top: 12px;
                margin-bottom: 8px;
                padding-top: 18px;
                padding-bottom: 12px;
                font-weight: bold;
                color: #2c3e50;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
            }
            QLineEdit {
                border: 1px solid #d1d5db;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
            }
            QLineEdit:focus {
                border: 1px solid #3498db;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:pressed {
                background-color: #217dbb;
            }
            QRadioButton {
                padding: 5px;
            }
        """)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(30, 30, 30, 30)
        main_layout.setSpacing(20)

        title = QLabel('欢迎来到聊天室')
        title.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
            padding: 10px;
        """)
        title.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(title)

        desc = QLabel('请选择登录方式')
        desc.setStyleSheet("font-size: 14px; color: #7f8c8d;")
        desc.setAlignment(Qt.AlignCenter)
        main_layout.addWidget(desc)

        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: none;
            }
            QTabBar::tab {
                background-color: #ecf0f1;
                padding: 8px 20px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
            }
            QTabBar::tab:selected {
                background-color: white;
            }
        """)

        self.setup_login_tab()
        self.setup_register_tab()

        main_layout.addWidget(self.tab_widget)
        self.setLayout(main_layout)

    def setup_login_tab(self):
        login_widget = QWidget()
        layout = QVBoxLayout(login_widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        self.login_type_group = QButtonGroup()

        anonymous_radio = QRadioButton('匿名登录')
        anonymous_radio.setChecked(True)
        self.login_type_group.addButton(anonymous_radio, 0)

        registered_radio = QRadioButton('账号登录')
        self.login_type_group.addButton(registered_radio, 1)

        radio_layout = QHBoxLayout()
        radio_layout.addWidget(anonymous_radio)
        radio_layout.addWidget(registered_radio)
        radio_layout.addStretch()
        layout.addLayout(radio_layout)

        self.anonymous_group = QGroupBox('匿名登录设置')
        anon_layout = QVBoxLayout(self.anonymous_group)
        anon_layout.setSpacing(8)
        anon_layout.setContentsMargins(20, 25, 20, 20)
        anon_layout.addWidget(QLabel('昵称:'))
        self.anon_nickname = QLineEdit()
        self.anon_nickname.setPlaceholderText('请输入昵称')
        self.anon_nickname.setMinimumHeight(20)
        anon_layout.addWidget(self.anon_nickname)

        self.registered_group = QGroupBox('账号登录设置')
        reg_layout = QVBoxLayout(self.registered_group)
        reg_layout.setSpacing(8)
        reg_layout.setContentsMargins(20, 25, 20, 20)
        reg_layout.addWidget(QLabel('用户名:'))
        self.reg_username = QLineEdit()
        self.reg_username.setPlaceholderText('请输入用户名')
        self.reg_username.setMinimumHeight(20)
        reg_layout.addWidget(self.reg_username)
        reg_layout.addWidget(QLabel('密码:'))
        self.reg_password = QLineEdit()
        self.reg_password.setEchoMode(QLineEdit.Password)
        self.reg_password.setPlaceholderText('请输入密码')
        self.reg_password.setMinimumHeight(20)
        reg_layout.addWidget(self.reg_password)
        self.registered_group.setEnabled(False)

        self.login_type_group.buttonClicked.connect(self.toggle_login_type)

        layout.addWidget(self.anonymous_group)
        layout.addWidget(self.registered_group)

        self.login_btn = QPushButton('登录')
        self.login_btn.clicked.connect(self.do_login)
        self.login_btn.setMinimumHeight(25)
        layout.addWidget(self.login_btn)

        layout.addStretch()
        self.tab_widget.addTab(login_widget, '登录')

    def setup_register_tab(self):
        register_widget = QWidget()
        layout = QVBoxLayout(register_widget)
        layout.setSpacing(10)
        layout.setContentsMargins(20, 20, 20, 20)

        layout.addWidget(QLabel('用户名:'))
        self.reg_new_username = QLineEdit()
        self.reg_new_username.setPlaceholderText('请输入用户名')
        self.reg_new_username.setMinimumHeight(20)
        layout.addWidget(self.reg_new_username)

        layout.addWidget(QLabel('昵称:'))
        self.reg_new_nickname = QLineEdit()
        self.reg_new_nickname.setPlaceholderText('请输入昵称')
        self.reg_new_nickname.setMinimumHeight(20)
        layout.addWidget(self.reg_new_nickname)

        layout.addWidget(QLabel('密码:'))
        self.reg_new_password = QLineEdit()
        self.reg_new_password.setEchoMode(QLineEdit.Password)
        self.reg_new_password.setPlaceholderText('请输入密码')
        self.reg_new_password.setMinimumHeight(20)
        layout.addWidget(self.reg_new_password)

        layout.addWidget(QLabel('确认密码:'))
        self.reg_confirm_password = QLineEdit()
        self.reg_confirm_password.setEchoMode(QLineEdit.Password)
        self.reg_confirm_password.setPlaceholderText('请确认密码')
        self.reg_confirm_password.setMinimumHeight(20)
        layout.addWidget(self.reg_confirm_password)

        layout.addSpacing(15)

        self.register_btn = QPushButton('注册')
        self.register_btn.clicked.connect(self.do_register)
        self.register_btn.setMinimumHeight(25)
        layout.addWidget(self.register_btn)

        layout.addStretch()
        self.tab_widget.addTab(register_widget, '注册')

    def toggle_login_type(self, button):
        is_registered = self.login_type_group.id(button) == 1
        self.anonymous_group.setEnabled(not is_registered)
        self.registered_group.setEnabled(is_registered)

    def setup_signals(self):
        self.worker.login_success.connect(self.on_login_success)
        self.worker.login_failed.connect(self.on_login_failed)
        self.worker.register_success.connect(self.on_register_success)
        self.worker.register_failed.connect(self.on_register_failed)
        self.worker.connection_error.connect(self.on_connection_error)

    def do_login(self):
        if self.login_type_group.checkedId() == 0:
            nickname = self.anon_nickname.text().strip()
            if not nickname:
                QMessageBox.warning(self, '提示', '请输入昵称')
                return
            threading.Thread(target=self.worker.login_anonymous, args=(nickname,), daemon=True).start()
        else:
            username = self.reg_username.text().strip()
            password = self.reg_password.text()
            if not username or not password:
                QMessageBox.warning(self, '提示', '请输入用户名和密码')
                return
            threading.Thread(target=self.worker.login_registered, args=(username, password), daemon=True).start()

    def do_register(self):
        username = self.reg_new_username.text().strip()
        nickname = self.reg_new_nickname.text().strip()
        password = self.reg_new_password.text()
        confirm = self.reg_confirm_password.text()

        if not username or not nickname or not password:
            QMessageBox.warning(self, '提示', '请填写所有字段')
            return
        if password != confirm:
            QMessageBox.warning(self, '提示', '两次输入的密码不一致')
            return

        threading.Thread(target=self.worker.register, args=(username, password, nickname), daemon=True).start()

    def on_login_success(self, user_id, nickname):
        self.login_successful.emit(self.worker)
        self.close()

    def on_login_failed(self, message):
        QMessageBox.warning(self, '登录失败', message)

    def on_register_success(self, message):
        QMessageBox.information(self, '注册成功', message)
        self.tab_widget.setCurrentIndex(0)
        self.reg_new_username.clear()
        self.reg_new_nickname.clear()
        self.reg_new_password.clear()
        self.reg_confirm_password.clear()

    def on_register_failed(self, message):
        QMessageBox.warning(self, '注册失败', message)

    def on_connection_error(self, message):
        QMessageBox.critical(self, '连接错误', message)


class ChatWindow(QWidget):
    def __init__(self, worker):
        super().__init__()
        self.worker = worker
        self.init_ui()
        self.setup_signals()

    def init_ui(self):
        self.setWindowTitle(f'聊天室 - {self.worker.nickname}')
        self.setGeometry(100, 100, 800, 600)
        self.setStyleSheet("""
            QWidget {
                font-family: 'Microsoft YaHei';
            }
            QTextEdit {
                border: 1px solid #e0e6ed;
                border-radius: 6px;
                padding: 8px;
                font-size: 14px;
            }
            QLineEdit {
                border: 1px solid #e0e6ed;
                border-radius: 6px;
                padding: 8px 12px;
                font-size: 14px;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 10px 20px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)

        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        header = QLabel(f'欢迎, {self.worker.nickname} (ID: {self.worker.user_id})')
        header.setStyleSheet("""
            font-size: 18px;
            font-weight: bold;
            color: #2c3e50;
            padding-bottom: 10px;
            border-bottom: 2px solid #3498db;
        """)
        main_layout.addWidget(header)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet("background-color: #fafbfc;")
        main_layout.addWidget(self.chat_display)

        input_layout = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText('输入消息...')
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input)

        self.send_btn = QPushButton('发送')
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)

        main_layout.addLayout(input_layout)
        self.setLayout(main_layout)

        self.add_message('系统', '欢迎加入聊天室！')

    def setup_signals(self):
        self.worker.message_received.connect(self.on_message_received)
        self.worker.connection_error.connect(self.on_connection_error)

    def on_message_received(self, sender_id, sender_nickname, message):
        self.add_message(sender_nickname, message, sender_id)

    def add_message(self, sender, message, sender_id='0'):
        if sender_id == '0':
            color = '#7f8c8d'
            prefix = '[系统]'
        elif sender_id == self.worker.user_id:
            color = '#27ae60'
            prefix = f'[我({self.worker.user_id})]'
        else:
            color = '#2c3e50'
            prefix = f'[{sender}({sender_id})]'
        
        self.chat_display.append(f'<span style="color: {color};"><b>{prefix}</b> {message}</span>')
        self.chat_display.moveCursor(QTextCursor.End)

    def send_message(self):
        message = self.message_input.text().strip()
        if not message:
            return
        self.worker.send_message(message)
        self.add_message(self.worker.nickname, message, self.worker.user_id)
        self.message_input.clear()

    def on_connection_error(self, message):
        QMessageBox.warning(self, '连接错误', message)

    def closeEvent(self, event):
        self.worker.logout()
        event.accept()


if __name__ == '__main__':
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    login = LoginWindow()
    chat_window = None
    
    def show_chat(worker):
        global chat_window
        chat_window = ChatWindow(worker)
        chat_window.show()
    
    login.login_successful.connect(show_chat)
    login.show()
    
    sys.exit(app.exec_())

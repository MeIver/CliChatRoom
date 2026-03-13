import socket
import threading
import json
import sys
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QMessageBox,
    QStackedWidget, QFrame, QGraphicsDropShadowEffect, QScrollArea,
    QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal, QThread, QSize, QTimer
from PyQt5.QtGui import QColor, QFont, QPalette, QIcon


class MessageReceiver(QThread):
    """消息接收线程"""
    message_received = pyqtSignal(dict)
    connection_lost = pyqtSignal()

    def __init__(self, sock):
        super().__init__()
        self.sock = sock
        self.running = True

    def run(self):
        while self.running:
            try:
                buffer = self.sock.recv(1024).decode()
                if buffer:
                    obj = json.loads(buffer)
                    self.message_received.emit(obj)
                else:
                    break
            except Exception:
                if self.running:
                    self.connection_lost.emit()
                break

    def stop(self):
        self.running = False


class LoginPage(QWidget):
    """登录页面"""
    login_success = pyqtSignal(str, int, str)  # nickname, user_id, login_type

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()

    @property
    def client_socket(self):
        return self.main_window.client_socket

    def init_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f6fa;
                font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        layout.setContentsMargins(50, 50, 50, 50)

        # 卡片容器
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 15px;
                padding: 20px;
            }
        """)
        card.setFixedWidth(400)

        # 添加阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 5)
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(15)
        card_layout.setContentsMargins(30, 30, 30, 30)

        # 标题
        title = QLabel('ChatRoom')
        title.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                font-size: 32px;
                font-weight: bold;
                margin-bottom: 10px;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)

        subtitle = QLabel('选择登录方式')
        subtitle.setStyleSheet("""
            QLabel {
                color: #7f8c8d;
                font-size: 14px;
                margin-bottom: 20px;
            }
        """)
        subtitle.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(subtitle)

        # 匿名登录区域
        anon_frame = QFrame()
        anon_frame.setStyleSheet("""
            QFrame {
                background-color: #ecf0f1;
                border-radius: 10px;
                padding: 10px;
            }
        """)
        anon_layout = QVBoxLayout(anon_frame)
        anon_layout.setSpacing(10)

        anon_label = QLabel('匿名登录')
        anon_label.setStyleSheet('font-weight: bold; color: #2c3e50; font-size: 14px;')
        anon_layout.addWidget(anon_label)

        self.anon_nickname = QLineEdit()
        self.anon_nickname.setPlaceholderText('输入昵称')
        self.anon_nickname.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        anon_layout.addWidget(self.anon_nickname)

        anon_btn = QPushButton('匿名进入聊天室')
        anon_btn.setStyleSheet("""
            QPushButton {
                background-color: #95a5a6;
                color: white;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #7f8c8d;
            }
        """)
        anon_btn.clicked.connect(self.anonymous_login)
        anon_layout.addWidget(anon_btn)

        card_layout.addWidget(anon_frame)

        # 分隔线
        separator = QLabel('─ 或 ─')
        separator.setStyleSheet('color: #95a5a6; font-size: 12px;')
        separator.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(separator)

        # 注册用户登录区域
        reg_frame = QFrame()
        reg_frame.setStyleSheet("""
            QFrame {
                background-color: #e8f4f8;
                border-radius: 10px;
                padding: 10px;
            }
        """)
        reg_layout = QVBoxLayout(reg_frame)
        reg_layout.setSpacing(10)

        reg_label = QLabel('注册用户登录')
        reg_label.setStyleSheet('font-weight: bold; color: #2c3e50; font-size: 14px;')
        reg_layout.addWidget(reg_label)

        self.reg_username = QLineEdit()
        self.reg_username.setPlaceholderText('用户名')
        self.reg_username.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        reg_layout.addWidget(self.reg_username)

        self.reg_password = QLineEdit()
        self.reg_password.setPlaceholderText('密码')
        self.reg_password.setEchoMode(QLineEdit.Password)
        self.reg_password.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        reg_layout.addWidget(self.reg_password)

        login_btn = QPushButton('登录')
        login_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        login_btn.clicked.connect(self.registered_login)
        reg_layout.addWidget(login_btn)

        card_layout.addWidget(reg_frame)

        # 注册按钮
        register_btn = QPushButton('还没有账号？立即注册')
        register_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #3498db;
                border: none;
                font-size: 13px;
                margin-top: 10px;
            }
            QPushButton:hover {
                color: #2980b9;
                text-decoration: underline;
            }
        """)
        register_btn.clicked.connect(self.go_to_register)
        card_layout.addWidget(register_btn)

        layout.addWidget(card)

    def anonymous_login(self):
        nickname = self.anon_nickname.text().strip()
        if not nickname:
            QMessageBox.warning(self, '提示', '请输入昵称')
            return

        try:
            self.client_socket.send(json.dumps({
                'type': 'login',
                'login_type': 'anonymous',
                'nickname': nickname
            }).encode())

            buffer = self.client_socket.recv(1024).decode()
            obj = json.loads(buffer)

            if obj.get('success'):
                self.login_success.emit(obj['nickname'], obj['id'], 'anonymous')
            else:
                QMessageBox.warning(self, '登录失败', obj.get('message', '登录失败'))
        except Exception as e:
            QMessageBox.critical(self, '错误', f'连接服务器失败: {str(e)}')

    def registered_login(self):
        username = self.reg_username.text().strip()
        password = self.reg_password.text().strip()

        if not username or not password:
            QMessageBox.warning(self, '提示', '请输入用户名和密码')
            return

        try:
            self.client_socket.send(json.dumps({
                'type': 'login',
                'login_type': 'registered',
                'username': username,
                'password': password
            }).encode())

            buffer = self.client_socket.recv(1024).decode()
            obj = json.loads(buffer)

            if obj.get('success'):
                self.login_success.emit(obj['nickname'], obj['id'], 'registered')
            else:
                QMessageBox.warning(self, '登录失败', obj.get('message', '登录失败'))
        except Exception as e:
            QMessageBox.critical(self, '错误', f'连接服务器失败: {str(e)}')

    def go_to_register(self):
        self.parent().setCurrentIndex(1)

    def reset_fields(self):
        self.anon_nickname.clear()
        self.reg_username.clear()
        self.reg_password.clear()


class RegisterPage(QWidget):
    """注册页面"""
    register_success = pyqtSignal()

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.init_ui()

    @property
    def client_socket(self):
        return self.main_window.client_socket

    def init_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f6fa;
                font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(20)
        layout.setContentsMargins(50, 50, 50, 50)

        # 卡片容器
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 15px;
                padding: 20px;
            }
        """)
        card.setFixedWidth(400)

        # 添加阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(0, 0, 0, 50))
        shadow.setOffset(0, 5)
        card.setGraphicsEffect(shadow)

        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(15)
        card_layout.setContentsMargins(30, 30, 30, 30)

        # 标题
        title = QLabel('注册账号')
        title.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                font-size: 28px;
                font-weight: bold;
                margin-bottom: 10px;
            }
        """)
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)

        # 表单
        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText('用户名 (3-20个字符)')
        self.username_input.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        card_layout.addWidget(self.username_input)

        self.nickname_input = QLineEdit()
        self.nickname_input.setPlaceholderText('昵称 (1-20个字符)')
        self.nickname_input.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        card_layout.addWidget(self.nickname_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('密码 (至少6个字符)')
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        card_layout.addWidget(self.password_input)

        self.confirm_password = QLineEdit()
        self.confirm_password.setPlaceholderText('确认密码')
        self.confirm_password.setEchoMode(QLineEdit.Password)
        self.confirm_password.setStyleSheet("""
            QLineEdit {
                padding: 12px;
                border: 2px solid #bdc3c7;
                border-radius: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
        """)
        card_layout.addWidget(self.confirm_password)

        # 注册按钮
        register_btn = QPushButton('注册')
        register_btn.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
                margin-top: 10px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        register_btn.clicked.connect(self.register)
        card_layout.addWidget(register_btn)

        # 返回登录按钮
        back_btn = QPushButton('已有账号？返回登录')
        back_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #7f8c8d;
                border: none;
                font-size: 13px;
                margin-top: 10px;
            }
            QPushButton:hover {
                color: #3498db;
                text-decoration: underline;
            }
        """)
        back_btn.clicked.connect(self.go_back)
        card_layout.addWidget(back_btn)

        layout.addWidget(card)

    def register(self):
        username = self.username_input.text().strip()
        nickname = self.nickname_input.text().strip()
        password = self.password_input.text()
        confirm = self.confirm_password.text()

        if not username or not nickname or not password:
            QMessageBox.warning(self, '提示', '请填写所有字段')
            return

        if password != confirm:
            QMessageBox.warning(self, '提示', '两次输入的密码不一致')
            return

        try:
            self.client_socket.send(json.dumps({
                'type': 'register',
                'username': username,
                'password': password,
                'nickname': nickname
            }).encode())

            buffer = self.client_socket.recv(1024).decode()
            obj = json.loads(buffer)

            if obj.get('success'):
                QMessageBox.information(self, '成功', obj.get('message', '注册成功'))
                self.reset_fields()
                self.register_success.emit()
            else:
                QMessageBox.warning(self, '注册失败', obj.get('message', '注册失败'))
        except Exception as e:
            QMessageBox.critical(self, '错误', f'连接服务器失败: {str(e)}')

    def go_back(self):
        self.reset_fields()
        self.parent().setCurrentIndex(0)

    def reset_fields(self):
        self.username_input.clear()
        self.nickname_input.clear()
        self.password_input.clear()
        self.confirm_password.clear()


class ChatPage(QWidget):
    """聊天页面"""

    def __init__(self, main_window):
        super().__init__()
        self.main_window = main_window
        self.user_id = None
        self.nickname = None
        self.message_receiver = None
        self.init_ui()

    @property
    def client_socket(self):
        return self.main_window.client_socket

    def init_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f6fa;
                font-family: 'Microsoft YaHei', 'SimHei', sans-serif;
            }
        """)

        layout = QHBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)

        # 左侧边栏 - 用户信息
        sidebar = QFrame()
        sidebar.setFixedWidth(250)
        sidebar.setStyleSheet("""
            QFrame {
                background-color: #2c3e50;
                border: none;
            }
        """)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setSpacing(20)
        sidebar_layout.setContentsMargins(20, 30, 20, 20)

        # 应用标题
        app_title = QLabel('ChatRoom')
        app_title.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 24px;
                font-weight: bold;
            }
        """)
        sidebar_layout.addWidget(app_title)

        # 分隔线
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet('background-color: #34495e;')
        line.setFixedHeight(1)
        sidebar_layout.addWidget(line)

        # 用户信息
        user_info_frame = QFrame()
        user_info_frame.setStyleSheet("""
            QFrame {
                background-color: #34495e;
                border-radius: 10px;
                padding: 15px;
            }
        """)
        user_info_layout = QVBoxLayout(user_info_frame)
        user_info_layout.setSpacing(10)

        user_label = QLabel('当前用户')
        user_label.setStyleSheet('color: #95a5a6; font-size: 12px;')
        user_info_layout.addWidget(user_label)

        self.user_name_label = QLabel('未登录')
        self.user_name_label.setStyleSheet("""
            QLabel {
                color: white;
                font-size: 18px;
                font-weight: bold;
            }
        """)
        user_info_layout.addWidget(self.user_name_label)

        self.user_type_label = QLabel('')
        self.user_type_label.setStyleSheet("""
            QLabel {
                color: #1abc9c;
                font-size: 12px;
            }
        """)
        user_info_layout.addWidget(self.user_type_label)

        sidebar_layout.addWidget(user_info_frame)
        sidebar_layout.addStretch()

        # 退出按钮
        logout_btn = QPushButton('退出登录')
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                padding: 12px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        logout_btn.clicked.connect(self.logout)
        sidebar_layout.addWidget(logout_btn)

        layout.addWidget(sidebar)

        # 右侧聊天区域
        chat_area = QFrame()
        chat_area.setStyleSheet('background-color: #f5f6fa;')
        chat_layout = QVBoxLayout(chat_area)
        chat_layout.setSpacing(15)
        chat_layout.setContentsMargins(20, 20, 20, 20)

        # 聊天标题
        chat_header = QLabel('聊天室')
        chat_header.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                font-size: 20px;
                font-weight: bold;
            }
        """)
        chat_layout.addWidget(chat_header)

        # 消息显示区域
        self.message_area = QTextEdit()
        self.message_area.setReadOnly(True)
        self.message_area.setStyleSheet("""
            QTextEdit {
                background-color: white;
                border: 1px solid #dcdde1;
                border-radius: 10px;
                padding: 15px;
                font-size: 14px;
                line-height: 1.5;
            }
        """)
        chat_layout.addWidget(self.message_area)

        # 输入区域
        input_frame = QFrame()
        input_frame.setStyleSheet("""
            QFrame {
                background-color: white;
                border-radius: 10px;
                border: 1px solid #dcdde1;
            }
        """)
        input_layout = QHBoxLayout(input_frame)
        input_layout.setSpacing(10)
        input_layout.setContentsMargins(15, 10, 15, 10)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText('输入消息...')
        self.message_input.setStyleSheet("""
            QLineEdit {
                border: none;
                padding: 10px;
                font-size: 14px;
                background-color: transparent;
            }
        """)
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input, 1)

        send_btn = QPushButton('发送')
        send_btn.setFixedWidth(80)
        send_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                padding: 10px 20px;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(send_btn)

        chat_layout.addWidget(input_frame)

        layout.addWidget(chat_area, 1)

    def set_user_info(self, nickname, user_id, login_type):
        self.nickname = nickname
        self.user_id = user_id
        self.user_name_label.setText(nickname)
        if login_type == 'registered':
            self.user_type_label.setText('✓ 注册用户')
        else:
            self.user_type_label.setText('匿名用户')

        # 启动消息接收线程
        self.message_receiver = MessageReceiver(self.client_socket)
        self.message_receiver.message_received.connect(self.handle_message)
        self.message_receiver.connection_lost.connect(self.handle_connection_lost)
        self.message_receiver.start()

    def handle_message(self, obj):
        sender_id = obj.get('sender_id', 0)
        sender_nickname = obj.get('sender_nickname', 'System')
        message = obj.get('message', '')

        if sender_id == 0:
            # 系统消息
            self.append_message(f'[系统] {message}', '#e74c3c')
        elif sender_id == self.user_id:
            # 自己发送的消息
            self.append_message(f'[我] {message}', '#3498db')
        else:
            # 其他用户的消息
            self.append_message(f'[{sender_nickname}] {message}', '#2c3e50')

    def append_message(self, text, color):
        self.message_area.append(f'<span style="color: {color};">{text}</span>')
        # 滚动到底部
        scrollbar = self.message_area.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def send_message(self):
        message = self.message_input.text().strip()
        if not message:
            return

        try:
            self.client_socket.send(json.dumps({
                'type': 'broadcast',
                'sender_id': self.user_id,
                'message': message
            }).encode())
            self.message_input.clear()
        except Exception as e:
            QMessageBox.critical(self, '错误', f'发送消息失败: {str(e)}')

    def handle_connection_lost(self):
        QMessageBox.critical(self, '连接断开', '与服务器的连接已断开')
        self.logout()

    def logout(self):
        try:
            self.client_socket.send(json.dumps({
                'type': 'logout',
                'sender_id': self.user_id
            }).encode())
        except:
            pass

        if self.message_receiver:
            self.message_receiver.stop()
            self.message_receiver.wait()

        self.parent().parent().parent().logout()

    def clear_chat(self):
        self.message_area.clear()


class ChatClient(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle('ChatRoom - 聊天室')
        self.setMinimumSize(900, 600)
        self.client_socket = None
        self.init_ui()
        self.connect_to_server()

    def init_ui(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f6fa;
            }
        """)

        # 创建堆叠窗口
        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        # 创建页面
        self.login_page = LoginPage(self)
        self.register_page = RegisterPage(self)
        self.chat_page = ChatPage(self)

        # 添加页面到堆叠窗口
        self.stack.addWidget(self.login_page)
        self.stack.addWidget(self.register_page)
        self.stack.addWidget(self.chat_page)

        # 连接信号
        self.login_page.login_success.connect(self.on_login_success)
        self.register_page.register_success.connect(self.on_register_success)

    def get_socket(self):
        return self.client_socket

    def connect_to_server(self):
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect(('127.0.0.1', 8888))
        except Exception as e:
            QMessageBox.critical(self, '连接失败', f'无法连接到服务器: {str(e)}\n请确保服务器已启动。')
            sys.exit(1)

    def on_login_success(self, nickname, user_id, login_type):
        self.chat_page.set_user_info(nickname, user_id, login_type)
        self.stack.setCurrentIndex(2)
        self.login_page.reset_fields()

    def on_register_success(self):
        self.stack.setCurrentIndex(0)
        # 重新连接服务器
        try:
            self.client_socket.close()
        except:
            pass
        self.connect_to_server()
        # 更新socket引用
        self.login_page.client_socket = self.client_socket
        self.register_page.client_socket = self.client_socket
        self.chat_page.client_socket = self.client_socket

    def logout(self):
        self.chat_page.clear_chat()
        self.stack.setCurrentIndex(0)
        self.login_page.reset_fields()
        # 重新连接服务器
        try:
            self.client_socket.close()
        except:
            pass
        self.connect_to_server()
        # 更新socket引用
        self.login_page.client_socket = self.client_socket
        self.register_page.client_socket = self.client_socket
        self.chat_page.client_socket = self.client_socket

    def closeEvent(self, event):
        try:
            self.client_socket.close()
        except:
            pass
        event.accept()

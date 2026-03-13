import socket
import threading
import json
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QStackedWidget,
    QFrame, QSpacerItem, QSizePolicy, QMessageBox
)
from PySide6.QtCore import Qt, Signal, QObject
from PySide6.QtGui import QFont


class SocketWorker(QObject):
    """Socket通信工作线程"""
    message_received = Signal(dict)
    connected = Signal()
    connection_failed = Signal(str)
    login_response = Signal(dict)
    register_response = Signal(dict)

    def __init__(self):
        super().__init__()
        self.socket = None
        self.is_connected = False
        self.receive_thread = None

    def connect_to_server(self, host: str, port: int):
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((host, port))
            self.is_connected = True
            self.connected.emit()
            self._start_receive_thread()
        except Exception as e:
            self.connection_failed.emit(str(e))

    def _start_receive_thread(self):
        self.receive_thread = threading.Thread(target=self._receive_loop, daemon=True)
        self.receive_thread.start()

    def _receive_loop(self):
        while self.is_connected:
            try:
                buffer = self.socket.recv(1024).decode()
                if not buffer:
                    break
                obj = json.loads(buffer)
                msg_type = obj.get('type')
                if msg_type == 'login_response':
                    self.login_response.emit(obj)
                elif msg_type == 'register_response':
                    self.register_response.emit(obj)
                else:
                    self.message_received.emit(obj)
            except json.JSONDecodeError:
                pass
            except Exception as e:
                if self.is_connected:
                    print(f'接收数据失败: {e}')
                break

    def send_data(self, data: dict):
        if self.socket and self.is_connected:
            try:
                self.socket.send(json.dumps(data).encode())
            except Exception as e:
                print(f'发送数据失败: {e}')

    def stop(self):
        self.is_connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass


class ModernStyle:
    """现代风格样式定义"""

    MAIN_BG = "#1a1a2e"
    SECONDARY_BG = "#16213e"
    CARD_BG = "#0f3460"
    ACCENT = "#e94560"
    ACCENT_HOVER = "#ff6b6b"
    TEXT_PRIMARY = "#ffffff"
    TEXT_SECONDARY = "#a0a0a0"
    INPUT_BG = "#1a1a2e"
    BORDER = "#2d2d44"

    BUTTON_STYLE = f"""
        QPushButton {{
            background-color: {ACCENT};
            color: {TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 12px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {ACCENT_HOVER};
        }}
        QPushButton:pressed {{
            background-color: #c73e54;
        }}
    """

    SECONDARY_BUTTON_STYLE = f"""
        QPushButton {{
            background-color: transparent;
            color: {ACCENT};
            border: 2px solid {ACCENT};
            border-radius: 8px;
            padding: 10px 22px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: rgba(233, 69, 96, 0.1);
        }}
    """

    INPUT_STYLE = f"""
        QLineEdit {{
            background-color: {INPUT_BG};
            color: {TEXT_PRIMARY};
            border: 2px solid {BORDER};
            border-radius: 8px;
            padding: 12px 16px;
            font-size: 14px;
        }}
        QLineEdit:focus {{
            border-color: {ACCENT};
        }}
        QLineEdit::placeholder {{
            color: {TEXT_SECONDARY};
        }}
    """


class LoginWindow(QWidget):
    """登录窗口"""

    login_success = Signal(int, str)
    switch_to_register = Signal()

    def __init__(self, socket_worker: SocketWorker):
        super().__init__()
        self.socket_worker = socket_worker
        self.setup_ui()
        self.connect_signals()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        container = QFrame()
        container.setStyleSheet(f"background-color: {ModernStyle.SECONDARY_BG}; border-radius: 20px;")
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(20)
        container_layout.setContentsMargins(50, 50, 50, 50)

        title = QLabel("欢迎来到聊天室")
        title.setFont(QFont("Microsoft YaHei", 28, QFont.Bold))
        title.setStyleSheet(f"color: {ModernStyle.TEXT_PRIMARY}; border: none;")
        title.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(title)

        subtitle = QLabel("请选择登录方式")
        subtitle.setFont(QFont("Microsoft YaHei", 14))
        subtitle.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none;")
        subtitle.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(subtitle)

        container_layout.addSpacerItem(QSpacerItem(20, 30, QSizePolicy.Minimum, QSizePolicy.Fixed))

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("用户名")
        self.username_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.username_input.setMinimumHeight(48)
        container_layout.addWidget(self.username_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("密码")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.password_input.setMinimumHeight(48)
        container_layout.addWidget(self.password_input)

        self.login_btn = QPushButton("登录")
        self.login_btn.setStyleSheet(ModernStyle.BUTTON_STYLE)
        self.login_btn.setMinimumHeight(48)
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.clicked.connect(self.handle_login)
        container_layout.addWidget(self.login_btn)

        container_layout.addSpacerItem(QSpacerItem(20, 20, QSizePolicy.Minimum, QSizePolicy.Fixed))

        separator_layout = QHBoxLayout()
        line1 = QFrame()
        line1.setFrameShape(QFrame.HLine)
        line1.setStyleSheet(f"background-color: {ModernStyle.BORDER}; border: none;")
        line1.setFixedHeight(1)
        or_label = QLabel("或")
        or_label.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none; padding: 0 10px;")
        line2 = QFrame()
        line2.setFrameShape(QFrame.HLine)
        line2.setStyleSheet(f"background-color: {ModernStyle.BORDER}; border: none;")
        line2.setFixedHeight(1)
        separator_layout.addWidget(line1)
        separator_layout.addWidget(or_label)
        separator_layout.addWidget(line2)
        container_layout.addLayout(separator_layout)

        self.anonymous_btn = QPushButton("匿名登录")
        self.anonymous_btn.setStyleSheet(ModernStyle.SECONDARY_BUTTON_STYLE)
        self.anonymous_btn.setMinimumHeight(48)
        self.anonymous_btn.setCursor(Qt.PointingHandCursor)
        self.anonymous_btn.clicked.connect(self.handle_anonymous_login)
        container_layout.addWidget(self.anonymous_btn)

        container_layout.addSpacerItem(QSpacerItem(20, 20, QSizePolicy.Minimum, QSizePolicy.Fixed))

        register_layout = QHBoxLayout()
        register_layout.addStretch()
        register_label = QLabel("还没有账号？")
        register_label.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none;")
        self.register_link = QPushButton("立即注册")
        self.register_link.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {ModernStyle.ACCENT};
                border: none;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                color: {ModernStyle.ACCENT_HOVER};
                text-decoration: underline;
            }}
        """)
        self.register_link.setCursor(Qt.PointingHandCursor)
        self.register_link.clicked.connect(self.switch_to_register.emit)
        register_layout.addWidget(register_label)
        register_layout.addWidget(self.register_link)
        register_layout.addStretch()
        container_layout.addLayout(register_layout)

        layout.addStretch()
        layout.addWidget(container)
        layout.addStretch()

        self.setLayout(layout)

    def connect_signals(self):
        self.socket_worker.login_response.connect(self.on_login_response)

    def handle_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()

        if not username or not password:
            QMessageBox.warning(self, "提示", "请输入用户名和密码")
            return

        self.socket_worker.send_data({
            'type': 'login',
            'username': username,
            'password': password
        })

    def handle_anonymous_login(self):
        nickname = self.username_input.text().strip() or "匿名用户"

        self.socket_worker.send_data({
            'type': 'anonymous_login',
            'nickname': nickname
        })

    def on_login_response(self, response):
        if response.get('success'):
            self.login_success.emit(response.get('id'), response.get('nickname'))
        else:
            QMessageBox.warning(self, "登录失败", response.get('message', '登录失败'))


class RegisterWindow(QWidget):
    """注册窗口"""

    register_success = Signal()
    switch_to_login = Signal()

    def __init__(self, socket_worker: SocketWorker):
        super().__init__()
        self.socket_worker = socket_worker
        self.setup_ui()
        self.connect_signals()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        container = QFrame()
        container.setStyleSheet(f"background-color: {ModernStyle.SECONDARY_BG}; border-radius: 20px;")
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(20)
        container_layout.setContentsMargins(50, 50, 50, 50)

        title = QLabel("创建新账户")
        title.setFont(QFont("Microsoft YaHei", 28, QFont.Bold))
        title.setStyleSheet(f"color: {ModernStyle.TEXT_PRIMARY}; border: none;")
        title.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(title)

        subtitle = QLabel("填写以下信息完成注册")
        subtitle.setFont(QFont("Microsoft YaHei", 14))
        subtitle.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none;")
        subtitle.setAlignment(Qt.AlignCenter)
        container_layout.addWidget(subtitle)

        container_layout.addSpacerItem(QSpacerItem(20, 30, QSizePolicy.Minimum, QSizePolicy.Fixed))

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("用户名")
        self.username_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.username_input.setMinimumHeight(48)
        container_layout.addWidget(self.username_input)

        self.nickname_input = QLineEdit()
        self.nickname_input.setPlaceholderText("昵称")
        self.nickname_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.nickname_input.setMinimumHeight(48)
        container_layout.addWidget(self.nickname_input)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("密码")
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.password_input.setMinimumHeight(48)
        container_layout.addWidget(self.password_input)

        self.confirm_password_input = QLineEdit()
        self.confirm_password_input.setPlaceholderText("确认密码")
        self.confirm_password_input.setEchoMode(QLineEdit.Password)
        self.confirm_password_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.confirm_password_input.setMinimumHeight(48)
        container_layout.addWidget(self.confirm_password_input)

        self.register_btn = QPushButton("注册")
        self.register_btn.setStyleSheet(ModernStyle.BUTTON_STYLE)
        self.register_btn.setMinimumHeight(48)
        self.register_btn.setCursor(Qt.PointingHandCursor)
        self.register_btn.clicked.connect(self.handle_register)
        container_layout.addWidget(self.register_btn)

        container_layout.addSpacerItem(QSpacerItem(20, 20, QSizePolicy.Minimum, QSizePolicy.Fixed))

        login_layout = QHBoxLayout()
        login_layout.addStretch()
        login_label = QLabel("已有账号？")
        login_label.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none;")
        self.login_link = QPushButton("返回登录")
        self.login_link.setStyleSheet(f"""
            QPushButton {{
                background: transparent;
                color: {ModernStyle.ACCENT};
                border: none;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                color: {ModernStyle.ACCENT_HOVER};
                text-decoration: underline;
            }}
        """)
        self.login_link.setCursor(Qt.PointingHandCursor)
        self.login_link.clicked.connect(self.switch_to_login.emit)
        login_layout.addWidget(login_label)
        login_layout.addWidget(self.login_link)
        login_layout.addStretch()
        container_layout.addLayout(login_layout)

        layout.addStretch()
        layout.addWidget(container)
        layout.addStretch()

        self.setLayout(layout)

    def connect_signals(self):
        self.socket_worker.register_response.connect(self.on_register_response)

    def handle_register(self):
        username = self.username_input.text().strip()
        nickname = self.nickname_input.text().strip()
        password = self.password_input.text()
        confirm_password = self.confirm_password_input.text()

        if not username or not nickname or not password:
            QMessageBox.warning(self, "提示", "请填写所有必填项")
            return

        if password != confirm_password:
            QMessageBox.warning(self, "提示", "两次输入的密码不一致")
            return

        if len(password) < 6:
            QMessageBox.warning(self, "提示", "密码长度至少6位")
            return

        self.socket_worker.send_data({
            'type': 'register',
            'username': username,
            'password': password,
            'nickname': nickname
        })

    def on_register_response(self, response):
        if response.get('success'):
            QMessageBox.information(self, "成功", "注册成功！请登录")
            self.register_success.emit()
        else:
            QMessageBox.warning(self, "注册失败", response.get('message', '注册失败'))


class ChatWindow(QWidget):
    """聊天窗口"""

    logout = Signal()

    def __init__(self, socket_worker: SocketWorker):
        super().__init__()
        self.socket_worker = socket_worker
        self.user_id = None
        self.nickname = None
        self.setup_ui()
        self.connect_signals()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setFixedHeight(70)
        header.setStyleSheet(f"background-color: {ModernStyle.SECONDARY_BG};")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(20, 10, 20, 10)

        self.title_label = QLabel("聊天室")
        self.title_label.setFont(QFont("Microsoft YaHei", 18, QFont.Bold))
        self.title_label.setStyleSheet(f"color: {ModernStyle.TEXT_PRIMARY}; border: none;")
        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        self.user_info_label = QLabel()
        self.user_info_label.setFont(QFont("Microsoft YaHei", 12))
        self.user_info_label.setStyleSheet(f"color: {ModernStyle.TEXT_SECONDARY}; border: none;")
        header_layout.addWidget(self.user_info_label)

        self.logout_btn = QPushButton("退出")
        self.logout_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {ModernStyle.ACCENT};
                color: {ModernStyle.TEXT_PRIMARY};
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {ModernStyle.ACCENT_HOVER};
            }}
        """)
        self.logout_btn.setCursor(Qt.PointingHandCursor)
        self.logout_btn.clicked.connect(self.handle_logout)
        header_layout.addWidget(self.logout_btn)

        layout.addWidget(header)

        chat_container = QFrame()
        chat_container.setStyleSheet(f"background-color: {ModernStyle.MAIN_BG};")
        chat_layout = QVBoxLayout(chat_container)
        chat_layout.setContentsMargins(20, 20, 20, 20)
        chat_layout.setSpacing(15)

        self.chat_display = QTextEdit()
        self.chat_display.setReadOnly(True)
        self.chat_display.setStyleSheet(f"""
            QTextEdit {{
                background-color: {ModernStyle.INPUT_BG};
                color: {ModernStyle.TEXT_PRIMARY};
                border: 2px solid {ModernStyle.BORDER};
                border-radius: 12px;
                padding: 15px;
                font-size: 14px;
            }}
        """)
        self.chat_display.setFont(QFont("Microsoft YaHei", 11))
        chat_layout.addWidget(self.chat_display)

        input_container = QFrame()
        input_container.setStyleSheet(f"background-color: {ModernStyle.MAIN_BG}; border: none;")
        input_layout = QHBoxLayout(input_container)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(10)

        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("输入消息...")
        self.message_input.setStyleSheet(ModernStyle.INPUT_STYLE)
        self.message_input.setMinimumHeight(50)
        self.message_input.returnPressed.connect(self.send_message)
        input_layout.addWidget(self.message_input)

        self.send_btn = QPushButton("发送")
        self.send_btn.setStyleSheet(ModernStyle.BUTTON_STYLE)
        self.send_btn.setMinimumSize(100, 50)
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.clicked.connect(self.send_message)
        input_layout.addWidget(self.send_btn)

        chat_layout.addWidget(input_container)
        layout.addWidget(chat_container)

        self.setLayout(layout)

    def connect_signals(self):
        self.socket_worker.message_received.connect(self.display_message)

    def set_user_info(self, user_id: int, nickname: str):
        self.user_id = user_id
        self.nickname = nickname
        self.user_info_label.setText(f"{nickname} (ID: {user_id})")
        self.append_system_message(f"欢迎 {nickname} 加入聊天室！")

    def send_message(self):
        message = self.message_input.text().strip()
        if not message:
            return

        self.socket_worker.send_data({
            'type': 'broadcast',
            'sender_id': self.user_id,
            'message': message
        })

        self.append_message(self.nickname, self.user_id, message, is_self=True)
        self.message_input.clear()

    def display_message(self, data):
        sender_id = data.get('sender_id', 0)
        sender_nickname = data.get('sender_nickname', 'System')
        message = data.get('message', '')

        if sender_id == 0:
            self.append_system_message(message)
        else:
            self.append_message(sender_nickname, sender_id, message, is_self=False)

    def append_message(self, nickname: str, user_id: int, message: str, is_self: bool):
        color = ModernStyle.ACCENT if is_self else "#4ecdc4"
        align = "right" if is_self else "left"
        formatted = f"""
            <div style="text-align: {align}; margin: 8px 0;">
                <span style="color: {color}; font-weight: bold;">{nickname}({user_id})</span>
                <span style="color: {ModernStyle.TEXT_SECONDARY}; font-size: 11px;">:</span>
            </div>
            <div style="text-align: {align}; margin-bottom: 10px;">
                <span style="color: {ModernStyle.TEXT_PRIMARY};">{message}</span>
            </div>
        """
        self.chat_display.append(formatted)
        scrollbar = self.chat_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def append_system_message(self, message: str):
        formatted = f"""
            <div style="text-align: center; margin: 15px 0;">
                <span style="color: {ModernStyle.TEXT_SECONDARY}; font-style: italic; font-size: 12px;">{message}</span>
            </div>
        """
        self.chat_display.append(formatted)
        scrollbar = self.chat_display.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def handle_logout(self):
        self.socket_worker.send_data({
            'type': 'logout',
            'sender_id': self.user_id
        })
        self.logout.emit()


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("聊天室")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)

        self.socket_worker = SocketWorker()

        self.setup_ui()
        self.connect_to_server()

    def setup_ui(self):
        self.setStyleSheet(f"background-color: {ModernStyle.MAIN_BG};")

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout(central_widget)
        main_layout.setContentsMargins(50, 50, 50, 50)

        self.stacked_widget = QStackedWidget()

        self.login_window = LoginWindow(self.socket_worker)
        self.register_window = RegisterWindow(self.socket_worker)
        self.chat_window = ChatWindow(self.socket_worker)

        self.stacked_widget.addWidget(self.login_window)
        self.stacked_widget.addWidget(self.register_window)
        self.stacked_widget.addWidget(self.chat_window)

        main_layout.addWidget(self.stacked_widget)

        self.login_window.login_success.connect(self.on_login_success)
        self.login_window.switch_to_register.connect(lambda: self.stacked_widget.setCurrentWidget(self.register_window))
        self.register_window.register_success.connect(lambda: self.stacked_widget.setCurrentWidget(self.login_window))
        self.register_window.switch_to_login.connect(lambda: self.stacked_widget.setCurrentWidget(self.login_window))
        self.chat_window.logout.connect(self.on_logout)

    def connect_to_server(self):
        self.socket_worker.connect_to_server('127.0.0.1', 8888)
        self.socket_worker.connected.connect(self.on_connected)
        self.socket_worker.connection_failed.connect(self.on_connection_failed)

    def on_connected(self):
        print('[Client] 已连接到服务器')

    def on_connection_failed(self, error):
        QMessageBox.critical(self, "连接失败", f"无法连接到服务器: {error}")

    def on_login_success(self, user_id: int, nickname: str):
        self.chat_window.set_user_info(user_id, nickname)
        self.stacked_widget.setCurrentWidget(self.chat_window)

    def on_logout(self):
        self.chat_window.chat_display.clear()
        self.stacked_widget.setCurrentWidget(self.login_window)

    def closeEvent(self, event):
        self.socket_worker.stop()
        event.accept()


def main():
    import sys
    app = QApplication(sys.argv)
    app.setFont(QFont("Microsoft YaHei", 10))

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    main()

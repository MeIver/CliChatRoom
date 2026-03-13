import socket
import threading
import json
import os
import hashlib
from typing import Dict, Optional


class UserManager:
    """用户管理类 - 处理注册、登录验证和用户数据持久化"""

    def __init__(self, data_file: str = 'users.json'):
        self.data_file = os.path.join(os.path.dirname(__file__), data_file)
        self.users: Dict[str, dict] = {}
        self.online_users: Dict[str, int] = {}
        self.__load_users()

    def __load_users(self):
        """从文件加载用户数据"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.users = json.load(f)
            except Exception as e:
                print(f'[UserManager] 加载用户数据失败: {e}')
                self.users = {}

    def __save_users(self):
        """保存用户数据到文件"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.users, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'[UserManager] 保存用户数据失败: {e}')

    @staticmethod
    def __hash_password(password: str) -> str:
        """密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username: str, password: str, nickname: str) -> dict:
        """
        用户注册
        :return: {'success': bool, 'message': str}
        """
        if not username or not password or not nickname:
            return {'success': False, 'message': '用户名、密码和昵称不能为空'}

        if username in self.users:
            return {'success': False, 'message': '用户名已存在'}

        self.users[username] = {
            'password': self.__hash_password(password),
            'nickname': nickname
        }
        self.__save_users()
        return {'success': True, 'message': '注册成功'}

    def login(self, username: str, password: str) -> dict:
        """
        用户登录验证
        :return: {'success': bool, 'message': str, 'nickname': str}
        """
        if not username or not password:
            return {'success': False, 'message': '用户名和密码不能为空'}

        if username not in self.users:
            return {'success': False, 'message': '用户名不存在'}

        if self.users[username]['password'] != self.__hash_password(password):
            return {'success': False, 'message': '密码错误'}

        return {
            'success': True,
            'message': '登录成功',
            'nickname': self.users[username]['nickname']
        }

    def set_user_online(self, username: str, user_id: int):
        """设置用户在线"""
        self.online_users[username] = user_id

    def set_user_offline(self, username: str):
        """设置用户离线"""
        if username in self.online_users:
            del self.online_users[username]


class Server:
    """服务器类"""

    def __init__(self):
        self.__socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.__connections = list()
        self.__nicknames = list()
        self.__usernames = list()
        self.__user_manager = UserManager()

    def __user_thread(self, user_id: int):
        """用户子线程"""
        connection = self.__connections[user_id]
        nickname = self.__nicknames[user_id]
        username = self.__usernames[user_id]
        print(f'[Server] 用户 {user_id} {nickname} 加入聊天室')
        self.__broadcast(message=f'用户 {nickname}({user_id}) 加入聊天室')

        while True:
            try:
                buffer = connection.recv(1024).decode()
                if not buffer:
                    raise Exception('连接断开')

                obj = json.loads(buffer)
                msg_type = obj.get('type')

                if msg_type == 'broadcast':
                    self.__broadcast(obj['sender_id'], obj['message'])
                elif msg_type == 'logout':
                    print(f'[Server] 用户 {user_id} {nickname} 退出聊天室')
                    self.__broadcast(message=f'用户 {nickname}({user_id}) 退出聊天室')
                    self.__cleanup_user(user_id, username)
                    break
            except json.JSONDecodeError:
                pass
            except Exception as e:
                print(f'[Server] 连接失效: {connection.getsockname()} {connection.fileno()}, 错误: {e}')
                self.__cleanup_user(user_id, username)
                break

    def __cleanup_user(self, user_id: int, username: Optional[str]):
        """清理用户连接"""
        if self.__connections[user_id]:
            self.__connections[user_id].close()
            self.__connections[user_id] = None
        self.__nicknames[user_id] = None
        self.__usernames[user_id] = None
        if username:
            self.__user_manager.set_user_offline(username)

    def __broadcast(self, user_id: int = 0, message: str = ''):
        """广播消息"""
        for i in range(1, len(self.__connections)):
            if user_id != i and self.__connections[i]:
                try:
                    self.__connections[i].send(json.dumps({
                        'type': 'broadcast',
                        'sender_id': user_id,
                        'sender_nickname': self.__nicknames[user_id],
                        'message': message
                    }).encode())
                except Exception:
                    pass

    def __handle_auth(self, connection, obj: dict) -> tuple:
        """处理认证请求（注册/登录）"""
        if obj['type'] == 'register':
            result = self.__user_manager.register(
                obj['username'],
                obj['password'],
                obj['nickname']
            )
            connection.send(json.dumps({
                'type': 'register_response',
                'success': result['success'],
                'message': result['message']
            }).encode())
            return False, None, None

        elif obj['type'] == 'login':
            result = self.__user_manager.login(obj['username'], obj['password'])
            if result['success']:
                user_id = len(self.__connections)
                self.__connections.append(connection)
                self.__nicknames.append(result['nickname'])
                self.__usernames.append(obj['username'])
                self.__user_manager.set_user_online(obj['username'], user_id)

                connection.send(json.dumps({
                    'type': 'login_response',
                    'success': True,
                    'id': user_id,
                    'nickname': result['nickname']
                }).encode())

                thread = threading.Thread(target=self.__user_thread, args=(user_id,))
                thread.setDaemon(True)
                thread.start()
                return True, result['nickname'], obj['username']
            else:
                connection.send(json.dumps({
                    'type': 'login_response',
                    'success': False,
                    'message': result['message']
                }).encode())
                return False, None, None

        elif obj['type'] == 'anonymous_login':
            nickname = obj['nickname']
            user_id = len(self.__connections)
            self.__connections.append(connection)
            self.__nicknames.append(nickname)
            self.__usernames.append(None)

            connection.send(json.dumps({
                'type': 'login_response',
                'success': True,
                'id': user_id,
                'nickname': nickname
            }).encode())

            thread = threading.Thread(target=self.__user_thread, args=(user_id,))
            thread.setDaemon(True)
            thread.start()
            return True, nickname, None

        return False, None, None

    def __waitForLogin(self, connection):
        """等待用户认证"""
        try:
            buffer = connection.recv(1024).decode()
            obj = json.loads(buffer)
            self.__handle_auth(connection, obj)
        except json.JSONDecodeError:
            print(f'[Server] JSON解析错误: {connection.getsockname()}')
            connection.close()
        except Exception as e:
            print(f'[Server] 无法接受数据: {connection.getsockname()}, 错误: {e}')
            connection.close()

    def start(self):
        """启动服务器"""
        self.__socket.bind(('127.0.0.1', 8888))
        self.__socket.listen(10)
        print('[Server] 服务器正在运行......')

        self.__connections.clear()
        self.__nicknames.clear()
        self.__usernames.clear()
        self.__connections.append(None)
        self.__nicknames.append('System')
        self.__usernames.append(None)

        while True:
            connection, address = self.__socket.accept()
            print(f'[Server] 收到一个新连接 {connection.getsockname()} {connection.fileno()}')

            thread = threading.Thread(target=self.__waitForLogin, args=(connection,))
            thread.setDaemon(True)
            thread.start()

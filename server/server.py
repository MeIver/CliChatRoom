import socket
import threading
import json
import os
import hashlib


class Server:
    """
    服务器类
    """

    def __init__(self):
        """
        构造
        """
        self.__socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.__connections = list()
        self.__nicknames = list()
        self.__user_data = {}
        self.__data_file = 'users.json'
        self.__load_users()

    def __load_users(self):
        """
        加载用户数据
        """
        if os.path.exists(self.__data_file):
            try:
                with open(self.__data_file, 'r') as f:
                    self.__user_data = json.load(f)
            except Exception:
                self.__user_data = {}

    def __save_users(self):
        """
        保存用户数据
        """
        with open(self.__data_file, 'w') as f:
            json.dump(self.__user_data, f)

    def __hash_password(self, password):
        """
        密码哈希
        """
        return hashlib.sha256(password.encode()).hexdigest()

    def __register_user(self, username, password, nickname):
        """
        注册用户
        """
        if username in self.__user_data:
            return False, '用户名已存在'
        self.__user_data[username] = {
            'password': self.__hash_password(password),
            'nickname': nickname
        }
        self.__save_users()
        return True, '注册成功'

    def __verify_user(self, username, password):
        """
        验证用户登录
        """
        if username not in self.__user_data:
            return False, '用户名不存在'
        if self.__user_data[username]['password'] != self.__hash_password(password):
            return False, '密码错误'
        return True, self.__user_data[username]['nickname']

    def __user_thread(self, user_id):
        """
        用户子线程
        :param user_id: 用户id
        """
        connection = self.__connections[user_id]
        nickname = self.__nicknames[user_id]
        print('[Server] 用户', user_id, nickname, '加入聊天室')
        self.__broadcast(message='用户 ' + str(nickname) + '(' + str(user_id) + ')' + '加入聊天室')

        while True:
            try:
                buffer = connection.recv(1024).decode()
                obj = json.loads(buffer)
                if obj['type'] == 'broadcast':
                    self.__broadcast(obj['sender_id'], obj['message'])
                elif obj['type'] == 'logout':
                    print('[Server] 用户', user_id, nickname, '退出聊天室')
                    self.__broadcast(message='用户 ' + str(nickname) + '(' + str(user_id) + ')' + '退出聊天室')
                    self.__connections[user_id].close()
                    self.__connections[user_id] = None
                    self.__nicknames[user_id] = None
                    break
                else:
                    print('[Server] 无法解析json数据包:', connection.getsockname(), connection.fileno())
            except Exception as e:
                print('[Server] 连接失效:', connection.getsockname(), connection.fileno(), str(e))
                if self.__connections[user_id]:
                    self.__connections[user_id].close()
                    self.__connections[user_id] = None
                    self.__nicknames[user_id] = None
                break

    def __broadcast(self, user_id=0, message=''):
        """
        广播
        :param user_id: 用户id(0为系统)
        :param message: 广播内容
        """
        for i in range(1, len(self.__connections)):
            if user_id != i and self.__connections[i]:
                try:
                    self.__connections[i].send(json.dumps({
                        'sender_id': user_id,
                        'sender_nickname': self.__nicknames[user_id],
                        'message': message
                    }).encode())
                except Exception:
                    pass

    def __handle_connection(self, connection):
        """
        处理连接请求
        """
        try:
            buffer = connection.recv(1024).decode()
            obj = json.loads(buffer)
            
            if obj['type'] == 'register':
                success, msg = self.__register_user(
                    obj['username'], 
                    obj['password'], 
                    obj['nickname']
                )
                connection.send(json.dumps({
                    'success': success,
                    'message': msg
                }).encode())
                return
                
            elif obj['type'] == 'login':
                success, result = self.__verify_user(obj['username'], obj['password'])
                if success:
                    nickname = result
                    self.__connections.append(connection)
                    self.__nicknames.append(nickname)
                    user_id = len(self.__connections) - 1
                    connection.send(json.dumps({
                        'success': True,
                        'id': user_id,
                        'nickname': nickname
                    }).encode())
                    thread = threading.Thread(target=self.__user_thread, args=(user_id,))
                    thread.setDaemon(True)
                    thread.start()
                else:
                    connection.send(json.dumps({
                        'success': False,
                        'message': result
                    }).encode())
                return
                
            elif obj['type'] == 'anonymous_login':
                nickname = obj['nickname']
                self.__connections.append(connection)
                self.__nicknames.append(nickname)
                user_id = len(self.__connections) - 1
                connection.send(json.dumps({
                    'success': True,
                    'id': user_id,
                    'nickname': nickname
                }).encode())
                thread = threading.Thread(target=self.__user_thread, args=(user_id,))
                thread.setDaemon(True)
                thread.start()
                return
                
            else:
                print('[Server] 无法解析json数据包:', connection.getsockname(), connection.fileno())
        except Exception as e:
            print('[Server] 无法接受数据:', connection.getsockname(), connection.fileno(), str(e))

    def start(self):
        """
        启动服务器
        """
        self.__socket.bind(('127.0.0.1', 8888))
        self.__socket.listen(10)
        print('[Server] 服务器正在运行......')

        self.__connections.clear()
        self.__nicknames.clear()
        self.__connections.append(None)
        self.__nicknames.append('System')

        while True:
            connection, address = self.__socket.accept()
            print('[Server] 收到一个新连接', connection.getsockname(), connection.fileno())

            thread = threading.Thread(target=self.__handle_connection, args=(connection,))
            thread.setDaemon(True)
            thread.start()

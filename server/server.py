import socket
import threading
import json
from server.user_manager import UserManager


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
        self.__user_manager = UserManager()
        self.__registered_users = {}  # 记录已登录的注册用户 {user_id: username}
        self.__lock = threading.Lock()  # 线程锁，保护共享数据

    def __user_thread(self, user_id):
        """
        用户子线程
        :param user_id: 用户id
        """
        connection = self.__connections[user_id]
        nickname = self.__nicknames[user_id]
        print('[Server] 用户', user_id, nickname, '加入聊天室')
        self.__broadcast(message='用户 ' + str(nickname) + '(' + str(user_id) + ')' + '加入聊天室')

        # 侦听
        while True:
            # noinspection PyBroadException
            try:
                buffer = connection.recv(1024).decode()
                if not buffer:
                    break
                # 解析成json数据
                obj = json.loads(buffer)
                # 如果是广播指令
                if obj['type'] == 'broadcast':
                    self.__broadcast(obj['sender_id'], obj['message'])
                elif obj['type'] == 'logout':
                    print('[Server] 用户', user_id, nickname, '退出聊天室')
                    self.__broadcast(message='用户 ' + str(nickname) + '(' + str(user_id) + ')' + '退出聊天室')
                    with self.__lock:
                        self.__connections[user_id].close()
                        self.__connections[user_id] = None
                        self.__nicknames[user_id] = None
                        if user_id in self.__registered_users:
                            del self.__registered_users[user_id]
                    break
                else:
                    print('[Server] 无法解析json数据包:', connection.getsockname(), connection.fileno())
            except Exception:
                print('[Server] 连接失效:', connection.getsockname(), connection.fileno())
                with self.__lock:
                    if self.__connections[user_id]:
                        self.__connections[user_id].close()
                        self.__connections[user_id] = None
                        self.__nicknames[user_id] = None
                        if user_id in self.__registered_users:
                            del self.__registered_users[user_id]
                break

    def __broadcast(self, user_id=0, message=''):
        """
        广播
        :param user_id: 用户id(0为系统)
        :param message: 广播内容
        """
        with self.__lock:
            connections_copy = list(enumerate(self.__connections))
            nicknames_copy = list(self.__nicknames)

        for i, conn in connections_copy:
            if i > 0 and user_id != i and conn:
                try:
                    conn.send(json.dumps({
                        'sender_id': user_id,
                        'sender_nickname': nicknames_copy[user_id] if user_id < len(nicknames_copy) else 'System',
                        'message': message
                    }).encode())
                except Exception:
                    pass

    def __handle_register(self, connection, obj):
        """
        处理注册请求
        """
        username = obj.get('username', '')
        password = obj.get('password', '')
        nickname = obj.get('nickname', '')

        success, message = self.__user_manager.register(username, password, nickname)

        try:
            connection.send(json.dumps({
                'type': 'register_response',
                'success': success,
                'message': message
            }).encode())
        except Exception as e:
            print('[Server] 发送注册响应失败:', str(e))
        finally:
            # 注册完成后关闭连接
            connection.close()

    def __handle_login(self, connection, obj):
        """
        处理登录请求
        """
        login_type = obj.get('login_type', 'anonymous')

        if login_type == 'registered':
            # 注册用户登录
            username = obj.get('username', '')
            password = obj.get('password', '')

            success, message, nickname = self.__user_manager.login(username, password)

            if success:
                with self.__lock:
                    self.__connections.append(connection)
                    self.__nicknames.append(nickname)
                    user_id = len(self.__connections) - 1
                    self.__registered_users[user_id] = username

                try:
                    connection.send(json.dumps({
                        'type': 'login_response',
                        'success': True,
                        'id': user_id,
                        'nickname': nickname,
                        'message': message
                    }).encode())

                    # 开辟一个新的线程
                    thread = threading.Thread(target=self.__user_thread, args=(user_id,))
                    thread.setDaemon(True)
                    thread.start()
                except Exception as e:
                    print('[Server] 发送登录响应失败:', str(e))
                    with self.__lock:
                        self.__connections[user_id] = None
                        self.__nicknames[user_id] = None
                        if user_id in self.__registered_users:
                            del self.__registered_users[user_id]
                    connection.close()
            else:
                try:
                    connection.send(json.dumps({
                        'type': 'login_response',
                        'success': False,
                        'message': message
                    }).encode())
                except Exception as e:
                    print('[Server] 发送登录失败响应失败:', str(e))
                finally:
                    connection.close()

        else:
            # 匿名登录
            nickname = obj.get('nickname', '')

            # 检查昵称是否被注册用户使用
            if not self.__user_manager.check_nickname_available(nickname):
                try:
                    connection.send(json.dumps({
                        'type': 'login_response',
                        'success': False,
                        'message': '该昵称已被注册用户使用，请选择其他昵称'
                    }).encode())
                except Exception as e:
                    print('[Server] 发送响应失败:', str(e))
                finally:
                    connection.close()
                return

            with self.__lock:
                self.__connections.append(connection)
                self.__nicknames.append(nickname)
                user_id = len(self.__connections) - 1

            try:
                connection.send(json.dumps({
                    'type': 'login_response',
                    'success': True,
                    'id': user_id,
                    'nickname': nickname,
                    'message': '匿名登录成功'
                }).encode())

                # 开辟一个新的线程
                thread = threading.Thread(target=self.__user_thread, args=(user_id,))
                thread.setDaemon(True)
                thread.start()
            except Exception as e:
                print('[Server] 发送登录响应失败:', str(e))
                with self.__lock:
                    self.__connections[user_id] = None
                    self.__nicknames[user_id] = None
                connection.close()

    def __waitForLogin(self, connection):
        """
        等待客户端登录或注册
        """
        # noinspection PyBroadException
        try:
            buffer = connection.recv(1024).decode()
            if not buffer:
                connection.close()
                return

            # 解析成json数据
            obj = json.loads(buffer)

            if obj['type'] == 'register':
                self.__handle_register(connection, obj)
            elif obj['type'] == 'login':
                self.__handle_login(connection, obj)
            else:
                print('[Server] 无法解析json数据包:', connection.getsockname(), connection.fileno())
                connection.close()
        except Exception as e:
            print('[Server] 无法接受数据:', connection.getsockname(), connection.fileno(), str(e))
            connection.close()

    def start(self):
        """
        启动服务器
        """
        # 绑定端口
        self.__socket.bind(('127.0.0.1', 8888))
        # 启用监听
        self.__socket.listen(10)
        print('[Server] 服务器正在运行......')

        # 清空连接
        self.__connections.clear()
        self.__nicknames.clear()
        self.__connections.append(None)
        self.__nicknames.append('System')

        # 开始侦听
        while True:
            connection, address = self.__socket.accept()
            print('[Server] 收到一个新连接', address)

            thread = threading.Thread(target=self.__waitForLogin, args=(connection,))
            thread.setDaemon(True)
            thread.start()

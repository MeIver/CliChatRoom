import json
import os
import hashlib
from datetime import datetime


class UserManager:
    """
    用户管理类 - 处理用户注册、登录验证等功能
    """

    def __init__(self, data_file='users.json'):
        self.data_file = os.path.join(os.path.dirname(__file__), data_file)
        self.users = {}
        self.load_users()

    def load_users(self):
        """从文件加载用户数据"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.users = json.load(f)
            except Exception as e:
                print(f'[UserManager] 加载用户数据失败: {e}')
                self.users = {}
        else:
            self.users = {}

    def save_users(self):
        """保存用户数据到文件"""
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.users, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(f'[UserManager] 保存用户数据失败: {e}')
            return False

    def hash_password(self, password):
        """对密码进行哈希处理"""
        return hashlib.sha256(password.encode()).hexdigest()

    def register(self, username, password, nickname):
        """
        注册新用户
        :param username: 用户名
        :param password: 密码
        :param nickname: 昵称
        :return: (success, message)
        """
        if not username or not password or not nickname:
            return False, '用户名、密码和昵称不能为空'

        if len(username) < 3 or len(username) > 20:
            return False, '用户名长度必须在3-20个字符之间'

        if len(password) < 6:
            return False, '密码长度不能少于6个字符'

        if len(nickname) < 1 or len(nickname) > 20:
            return False, '昵称长度必须在1-20个字符之间'

        if username in self.users:
            return False, '用户名已存在'

        # 检查昵称是否已被注册用户使用
        for user_info in self.users.values():
            if user_info.get('nickname') == nickname:
                return False, '该昵称已被注册用户使用'

        self.users[username] = {
            'password': self.hash_password(password),
            'nickname': nickname,
            'created_at': datetime.now().isoformat(),
            'last_login': None
        }

        if self.save_users():
            return True, '注册成功'
        else:
            return False, '注册失败，请稍后重试'

    def login(self, username, password):
        """
        用户登录验证
        :param username: 用户名
        :param password: 密码
        :return: (success, message, nickname)
        """
        if not username or not password:
            return False, '用户名和密码不能为空', None

        if username not in self.users:
            return False, '用户名或密码错误', None

        user = self.users[username]
        if user['password'] != self.hash_password(password):
            return False, '用户名或密码错误', None

        # 更新最后登录时间
        self.users[username]['last_login'] = datetime.now().isoformat()
        self.save_users()

        return True, '登录成功', user['nickname']

    def check_nickname_available(self, nickname):
        """
        检查昵称是否可用（未被注册用户使用）
        :param nickname: 昵称
        :return: bool
        """
        for user_info in self.users.values():
            if user_info.get('nickname') == nickname:
                return False
        return True

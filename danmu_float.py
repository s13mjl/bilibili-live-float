import logging
logging.basicConfig(filename="debug.log", level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", encoding="utf-8")
log = logging.getLogger(__name__)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
哔哩哔哩直播间弹幕悬浮窗
只显示弹幕文字，不显示视频画面
需要登录B站账号获取cookie
"""
import os



import sys

import re

import json

import urllib.request

import urllib.parse

import http.cookiejar

import zlib

import struct

import time

import threading

from PyQt5.QtWidgets import (

    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,

    QLabel, QLineEdit, QPushButton, QSlider, QSizeGrip,

    QMessageBox, QSystemTrayIcon, QMenu, QAction, QGraphicsDropShadowEffect,

    QScrollArea, QShortcut, QCheckBox, QTabWidget, QSpacerItem, QSizePolicy, QDialog

)

from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QThread, QPoint

from PyQt5.QtGui import QCursor, QKeySequence, QPixmap, QImage, QIcon, QPainter, QColor, QFont, QBrush, QPen

import io




class QRCodeLoginDialog(QWidget):

    """B站扫码登录对话框"""

    

    login_success = pyqtSignal(str)  # 登录成功，发送cookie

    

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setWindowTitle("扫码登录 - B站弹幕悬浮窗")

        self.setWindowFlags(Qt.WindowStaysOnTopHint)

        self.setAttribute(Qt.WA_TranslucentBackground, False)

        self.setFixedSize(460, 380)

        self.drag_position = None

        

        self.init_ui()

        self.apply_style()

        

    def init_ui(self):

        self.container = QWidget(self)

        self.container.setObjectName("container")

        

        layout = QVBoxLayout(self)

        layout.setContentsMargins(10, 10, 10, 10)

        layout.addWidget(self.container)

        

        container_layout = QVBoxLayout(self.container)

        container_layout.setContentsMargins(25, 25, 25, 25)

        container_layout.setSpacing(15)

        

        # 标题栏

        title_layout = QHBoxLayout()

        title_label = QLabel("B站账号登录")

        title_label.setObjectName("title")

        title_layout.addWidget(title_label)

        title_layout.addStretch()

        

        close_btn = QPushButton("✕")

        close_btn.setObjectName("closeBtn")

        close_btn.setFixedSize(30, 30)

        close_btn.setCursor(QCursor(Qt.PointingHandCursor))

        close_btn.clicked.connect(self.close)

        title_layout.addWidget(close_btn)

        

        container_layout.addLayout(title_layout)

        

        # 提示

        tip = QLabel("点击下方按钮，Edge 将自动打开 B 站登录页")

        tip.setObjectName("tip")

        tip.setAlignment(Qt.AlignCenter)

        tip.setWordWrap(True)

        container_layout.addWidget(tip)

        

        # 状态

        self.status_label = QLabel("准备就绪")

        self.status_label.setObjectName("status")

        self.status_label.setAlignment(Qt.AlignCenter)

        container_layout.addWidget(self.status_label)

        # Edge 一键登录按钮

        self.edge_btn = QPushButton("使用 Edge 一键登录（推荐）")

        self.edge_btn.setObjectName("edgeBtn")

        self.edge_btn.setCursor(QCursor(Qt.PointingHandCursor))

        self.edge_btn.clicked.connect(self.open_edge_login)

        container_layout.addWidget(self.edge_btn)

        # 阴影

        shadow = QGraphicsDropShadowEffect(self)

        shadow.setBlurRadius(20)

        shadow.setColor(Qt.black)

        shadow.setOffset(0, 4)

        self.container.setGraphicsEffect(shadow)

        

    def apply_style(self):

        self.setStyleSheet("""

            #container {

                background-color: #2b2b2b;

                border-radius: 12px;

                border: 1px solid #3d3d3d;

            }

            #title {

                color: #fb7299;

                font-size: 16px;

                font-weight: bold;

            }

            #tip {

                color: #e0e0e0;

                font-size: 13px;

            }

                        #status {

                color: #888;

                font-size: 12px;

            }

            #edgeBtn {

                background-color: #fb7299;

                color: white;

                border: none;

                border-radius: 6px;

                padding: 8px 12px;

                font-size: 13px;

                font-weight: 500;

                margin-top: 4px;

            }

            #edgeBtn:hover {

                background-color: #fc8bab;

            }

            #edgeBtn:disabled {

                background-color: #555;

                color: #888;

            }

            #switchBtn {

                background-color: transparent;

                color: #fb7299;

                border: none;

                font-size: 12px;

            }

            #switchBtn:hover {

                color: #fc8bab;

                text-decoration: underline;

            }

            #closeBtn {

                background-color: transparent;

                color: #888;

                border: none;

                font-size: 16px;

            }

            #closeBtn:hover {

                color: #ff6b6b;

            }

        """)

        

    def open_edge_login(self):

        """启动 Edge 一键登录（B 站官方登录 + CDP 抓 cookie）"""

        self.edge_btn.setEnabled(False)

        self.edge_btn.setText("正在启动 Edge...")

        self.status_label.setText("正在启动 Edge，请稍候...")

        self.status_label.setStyleSheet("color: #fb7299;")

        # 启动后台线程

        self._edge_worker = _EdgeLoginWorker()

        self._edge_worker.status_msg.connect(self.on_edge_status)

        self._edge_worker.success.connect(self.on_edge_success)

        self._edge_worker.failed.connect(self.on_edge_failed)

        self._edge_worker.start()

    def on_edge_status(self, msg):

        """Edge 登录进度"""

        self.status_label.setText(msg)

        self.status_label.setStyleSheet("color: #fb7299;")

        # 前 20 字符显示在按钮上

        self.edge_btn.setText(msg[:20] + "..." if len(msg) > 20 else msg)

    def on_edge_success(self, cookie_str):

        """Edge 登录成功"""

        self.status_label.setText(f"Edge 登录成功，cookie {len(cookie_str)} 字符")

        self.status_label.setStyleSheet("color: #6cc;")

        self.login_success.emit(cookie_str)

        self.close()

    def on_edge_failed(self, err_msg):

        """Edge 登录失败"""

        self.status_label.setText(f"Edge 登录失败: {err_msg}")

        self.status_label.setStyleSheet("color: #ff6b6b;")

        self.edge_btn.setEnabled(True)

        self.edge_btn.setText("使用 Edge 一键登录（推荐）")


class _EdgeLoginWorker(QThread):

    """后台线程：启动 Edge、扫码、拿 cookie"""

    status_msg = pyqtSignal(str)

    success = pyqtSignal(str)

    failed = pyqtSignal(str)

    def run(self):

        try:

            # 跑前先 import 一次（PyInstaller 友好）

            import edge_login

            edge_login.LOG_PATH = os.path.join(os.path.dirname(__file__) or '.', 'edge_login.log')

            cookie_str, uid = edge_login.login_via_edge(

                port=9222,

                timeout_sec=180,

                on_status=lambda m: self.status_msg.emit(m)

            )

            self.success.emit(cookie_str)

        except Exception as e:

            import traceback

            tb = traceback.format_exc()

            try:

                with open('edge_login.log', 'a', encoding='utf-8') as f:

                    f.write(tb + '\n')

            except Exception:

                pass

            self.failed.emit(str(e))




    def on_edge_status(self, msg):

        """Edge 登录进度"""

        self.status_label.setText(msg)

        self.status_label.setStyleSheet("color: #fb7299;")

        # 前 20 字符显示在按钮上

        self.edge_btn.setText(msg[:20] + "..." if len(msg) > 20 else msg)

    def on_edge_success(self, cookie_str):

        """Edge 登录成功"""

        self.status_label.setText(f"Edge 登录成功，cookie {len(cookie_str)} 字符")

        self.status_label.setStyleSheet("color: #6cc;")

        self.login_success.emit(cookie_str)

        self.close()

    def on_edge_failed(self, err_msg):

        """Edge 登录失败"""

        self.status_label.setText(f"Edge 登录失败: {err_msg}")

        self.status_label.setStyleSheet("color: #ff6b6b;")

        self.edge_btn.setEnabled(True)

        self.edge_btn.setText("使用 Edge 一键登录（推荐）")



class DanmuItem(QWidget):

    """单条弹幕组件"""

    

    def __init__(self, username, text, user_color="#00a1d6", parent=None):

        super().__init__(parent)

        self.setObjectName("danmuItem")

        self.init_ui(username, text, user_color)

        

    def init_ui(self, username, text, user_color):

        # 整体卡片样式（毛玻璃 + 圆角）

        self.setStyleSheet("""

            QWidget#danmuItem {

                background-color: rgba(255, 255, 255, 10);

                border: 1px solid rgba(255, 255, 255, 18);

                border-radius: 10px;

                margin: 2px 4px;

            }

            QWidget#danmuItem:hover {

                background-color: rgba(255, 255, 255, 18);

                border: 1px solid rgba(251, 114, 153, 80);

            }

        """)

        layout = QHBoxLayout(self)

        layout.setContentsMargins(10, 6, 10, 6)

        layout.setSpacing(8)

        # 用户名（胶囊式）

        name_label = QLabel(username)

        name_label.setStyleSheet(f"""

            color: white;

            background-color: {user_color};

            border: none;

            border-radius: 9px;

            padding: 2px 8px;

            font-family: "Microsoft YaHei UI", "微软雅黑", "PingFang SC", sans-serif;

            font-size: 11px;

            font-weight: 600;

        """)

        name_label.setFixedHeight(18)

        name_label.setMaximumWidth(120)

        name_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(name_label)

        # 弹幕内容

        text_label = QLabel(text)

        text_label.setWordWrap(True)

        text_label.setStyleSheet("""

            color: #f5f5f5;

            font-family: "Microsoft YaHei UI", "微软雅黑", "PingFang SC", sans-serif;

            font-size: 14px;

            font-weight: 400;

            background: transparent;

            border: none;

            padding: 0px;

        """)

        layout.addWidget(text_label, 1)

        layout.addStretch()




class DanmuWebSocketThread(QThread):

    """弹幕接收线程"""

    

    danmu_received = pyqtSignal(str, str, str)

    connection_status = pyqtSignal(str)

    

    def __init__(self, room_id, cookie=""):

        super().__init__()

        self.room_id = str(room_id)

        self.cookie = cookie

        self.running = True

        self.ws = None

        self.reconnect_count = 0

        self.max_reconnect = 3

        self.uid = self._parse_uid_from_cookie(cookie)

        log.info(f"WebSocket init: room={self.room_id}, uid={self.uid}, cookie_has_sess={'SESSDATA' in (cookie or '')}, cookie_len={len(cookie or '')}")

    def _parse_uid_from_cookie(self, cookie):

        'parse uid from cookie'

        if not cookie:

            return 0

        import re as _re

        m = _re.search(r'DedeUserID(?:=|%3D)\s*([^;\s]+)', cookie, _re.IGNORECASE)

        if m:

            try:

                return int(m.group(1))

            except (ValueError, TypeError):

                return 0

        return 0

    def make_packet(self, data, operation):

        """构造B站弹幕协议数据包"""

        body = json.dumps(data).encode('utf-8')

        header = struct.pack('>IHHII', len(body) + 16, 16, 1, operation, 1)

        return header + body

    

    def parse_packet(self, data):

        """解析弹幕数据包"""

        if len(data) < 16:

            return []

        

        packets = []

        offset = 0

        while offset < len(data):

            if len(data) - offset < 16:

                break

            

            header = struct.unpack('>IHHII', data[offset:offset+16])

            packet_len, header_len, ver, op, seq = header

            

            if packet_len > len(data) - offset or packet_len < 16:

                break

            

            body = data[offset+header_len:offset+packet_len]

            

            if ver == 2 or ver == 3:

                try:

                    body = zlib.decompress(body)

                    packets.extend(self.parse_packet(body))

                except:

                    try:

                        import brotli

                        body = brotli.decompress(body)

                        packets.extend(self.parse_packet(body))

                    except:

                        pass

            else:

                packets.append((op, body))

            

            offset += packet_len

        

        return packets

    

    # WBI 签名缓存（避免每条弹幕都重新计算）

    _wbi_mixin_key = None

    _wbi_mixin_key_time = 0

    def _get_wbi_mixin_key(self):

        """获取 B 站 WBI 签名密钥（缓存 1 小时）"""

        import time as _t

        if self._wbi_mixin_key and (_t.time() - self._wbi_mixin_key_time) < 3600:

            return self._wbi_mixin_key

        try:

            url = 'https://api.bilibili.com/x/web-interface/nav'

            headers = {

                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

                'Cookie': self.cookie or '',

            }

            req = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(req, timeout=10) as r:

                data = json.loads(r.read().decode('utf-8'))

            wbi_img = data.get('data', {}).get('wbi_img', {})

            img_url = wbi_img.get('img_url', '')

            sub_url = wbi_img.get('sub_url', '')

            img_key = img_url.split('/')[-1].split('.')[0]

            sub_key = sub_url.split('/')[-1].split('.')[0]

            if not img_key or not sub_key:

                return None

            char_table = [

                46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,

                33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,

                61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,

                36, 20, 34, 44, 52

            ]

            raw_key = img_key + sub_key

            mixin_key = ''.join(raw_key[i] for i in char_table)[:32]

            self._wbi_mixin_key = mixin_key

            self._wbi_mixin_key_time = _t.time()

            log.info(f"WBI mixin_key 更新: {mixin_key[:16]}...")

            return mixin_key

        except Exception as e:

            log.error(f"获取 WBI 密钥失败: {e}")

            return None

    def _sign_wbi(self, params):

        """给 params 加上 wts 和 w_rid"""

        import time as _t

        import hashlib

        import urllib.parse

        mixin_key = self._get_wbi_mixin_key()

        if not mixin_key:

            return params

        params = dict(params)

        params['wts'] = int(_t.time())

        sorted_items = sorted(params.items())

        query = '&'.join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in sorted_items)

        w_rid = hashlib.md5((query + mixin_key).encode('utf-8')).hexdigest()

        params['w_rid'] = w_rid

        return params

    def get_danmu_info(self):

        """获取弹幕服务器信息（带 WBI 签名绕过 -352 风控）"""

        try:

            base_params = {'id': self.room_id, 'type': 0}

            signed_params = self._sign_wbi(base_params)

            query = '&'.join(f"{k}={urllib.parse.quote(str(v), safe='')}" for k, v in signed_params.items())

            url = f"https://api.live.bilibili.com/xlive/web-room/v1/index/getDanmuInfo?{query}"

            headers = {

                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

                'Referer': f'https://live.bilibili.com/{self.room_id}',

                'Origin': 'https://live.bilibili.com',

                'Accept': 'application/json'

            }

            if self.cookie:

                headers['Cookie'] = self.cookie

            log.info(f"getDanmuInfo URL: {url[:120]}...")

            req = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(req, timeout=10) as response:

                data = json.loads(response.read().decode('utf-8'))

                if data.get('code') == 0:

                    log.info(f"getDanmuInfo OK, data keys: {list(data.get('data', {}).keys())[:5]}")

                    return data.get('data', {})

                else:

                    code = data.get('code')

                    msg = data.get('message', '未知错误')

                    print(f"API错误: code={code}, msg={msg}")

                    log.error(f"getDanmuInfo FAIL: code={code}, msg={msg}, cookie_keys=" + str([x.split("=",1)[0] for x in (self.cookie or "").split("; ")]))

                    if code == -352:

                        print("  原因：B站拒绝未登录请求，需在 Cookie 中带 SESSDATA")

                    return None

        except Exception as e:

            print(f"获取弹幕服务器信息失败: {e}")

            return None

    

    def run(self):

        """主循环"""

        import websocket

        

        while self.running and self.reconnect_count < self.max_reconnect:

            try:

                self.connection_status.emit("获取服务器信息...")

                danmu_info = self.get_danmu_info()

                

                if not danmu_info:

                    self.reconnect_count += 1

                    if self.reconnect_count < self.max_reconnect:

                        self.connection_status.emit(f"获取失败，5秒后重试 ({self.reconnect_count}/{self.max_reconnect})")

                        time.sleep(5)

                    continue

                

                host_list = danmu_info.get('host_list', [])

                token = danmu_info.get('token', '')

                

                if not host_list:

                    self.reconnect_count += 1

                    if self.reconnect_count < self.max_reconnect:

                        self.connection_status.emit(f"无可用服务器，5秒后重试 ({self.reconnect_count}/{self.max_reconnect})")

                        time.sleep(5)

                    continue

                

                connected = False

                for host_info in host_list:

                    if not self.running:

                        return

                    

                    host = host_info.get('host', '')

                    wss_port = host_info.get('wss_port', 443)

                    ws_url = f"wss://{host}:{wss_port}/sub"

                    

                    log.info(f"ws try: {ws_url}, cookie_has_sess={"SESSDATA" in (self.cookie or "")}, cookie_len={len(self.cookie or "")}")

                    self.connection_status.emit(f"连接 {host}...")

                    

                    try:

                        headers = {

                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

                            'Origin': 'https://live.bilibili.com',

                        }

                        if self.cookie:

                            headers['Cookie'] = self.cookie

                            

                        self.ws = websocket.create_connection(

                            ws_url,

                            timeout=10,

                            header=headers

                        )

                        

                        auth_data = {

                            'uid': self.uid,

                            'roomid': int(self.room_id),

                            'protover': 3,

                            'platform': 'web',

                            'type': 2,

                            'key': token

                        }

                        log.info(f"auth sending: uid={self.uid}, room={auth_data['roomid']}, token_len={len(token)}")

                        self.ws.send(self.make_packet(auth_data, 7))

                        

                        try:

                            auth_resp = self.ws.recv()

                            packets = self.parse_packet(auth_resp)

                            for op, body in packets:

                                if op == 8:

                                    resp = json.loads(body.decode('utf-8'))

                                    if resp.get('code') == 0:

                                        self.connection_status.emit("已连接")

                                        log.info("ws connected")

                                        self.reconnect_count = 0

                                        connected = True

                                        self.start_heartbeat()

                                        self.receive_messages()

                                        if not self.running:

                                            return

                                        break

                                    else:

                                        print(f"认证失败: {resp}")

                                        log.error(f"auth fail: {resp}")

                        except Exception as e:

                            print(f"认证错误: {e}")

                            log.error(f"auth except: {e}")

                            

                    except Exception as e:

                        print(f"连接 {host} 失败: {e}")

                        continue

                    

                    if connected:

                        break

                

                if not connected:

                    self.reconnect_count += 1

                    if self.reconnect_count < self.max_reconnect:

                        self.connection_status.emit(f"所有服务器连接失败，10秒后重试 ({self.reconnect_count}/{self.max_reconnect})")

                        time.sleep(10)

                

            except Exception as e:

                print(f"线程错误: {e}")

                self.reconnect_count += 1

                if self.reconnect_count < self.max_reconnect:

                    time.sleep(5)

        

        log.error(f"reconnect exhausted. room={self.room_id}, cookie_has_sess={"SESSDATA" in (self.cookie or "")}, uid={self.uid}")

        if self.reconnect_count >= self.max_reconnect:

            if not self.cookie or 'SESSDATA' not in self.cookie:

                self.connection_status.emit("Cookie中缺SESSDATA，请用扫码登录")

            elif self.uid == 0:

                self.connection_status.emit("Cookie中缺DedeUserID，请重新扫码登录")

            else:

                self.connection_status.emit("连接失败：请检查房间号或网络")

    

    def start_heartbeat(self):

        """启动心跳线程"""

        def heartbeat():

            while self.running and self.ws:

                try:

                    self.ws.send(self.make_packet({}, 2))

                except:

                    break

                time.sleep(30)

        

        thread = threading.Thread(target=heartbeat, daemon=True)

        thread.start()

    

    def receive_messages(self):

        """接收消息"""

        while self.running and self.ws:

            try:

                data = self.ws.recv()

                if not data:

                    break

                

                packets = self.parse_packet(data)

                for op, body in packets:

                    if op == 5:

                        try:

                            msg = json.loads(body.decode('utf-8'))

                            cmd = msg.get('cmd', '')

                            

                            if cmd == 'DANMU_MSG':

                                info = msg.get('info', [])

                                if len(info) > 2:

                                    user_info = info[2]

                                    username = user_info[1] if len(user_info) > 1 else '未知'

                                    danmu_text = str(info[1]) if len(info) > 1 else ''

                                    

                                    if danmu_text:

                                        try:

                                            if isinstance(user_info[0], int):

                                                user_color = f"#{user_info[0]:06x}"

                                            else:

                                                user_color = "#00a1d6"

                                        except:

                                            user_color = "#00a1d6"

                                        

                                        self.danmu_received.emit(str(username), danmu_text, user_color)

                        except:

                            pass

                            

            except Exception as e:

                print(f"接收消息错误: {e}")

                break

        

        if self.running:

            self.connection_status.emit("连接已断开")

    

    def stop(self):

        """停止线程"""

        self.running = False

        if self.ws:

            try:

                self.ws.close()

            except:

                pass




class LiveRoomInputDialog(QDialog):

    """直播间输入对话框 - 使用 QDialog 支持模态"""

    

    room_selected = pyqtSignal(str, str)

    

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setWindowTitle("输入直播间")

        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.Dialog)

        self.setAttribute(Qt.WA_TranslucentBackground, False)

        self.setFixedSize(480, 340)

        self.drag_position = None

        self.init_ui()

        self.apply_style()

        

    def init_ui(self):

        self.container = QWidget(self)

        self.container.setObjectName("container")

        

        layout = QVBoxLayout(self)

        layout.setContentsMargins(10, 10, 10, 10)

        layout.addWidget(self.container)

        

        container_layout = QVBoxLayout(self.container)

        container_layout.setContentsMargins(25, 25, 25, 25)

        container_layout.setSpacing(15)

        

        title_layout = QHBoxLayout()

        title_label = QLabel("哔哩哔哩弹幕悬浮窗")

        title_label.setObjectName("title")

        title_layout.addWidget(title_label)

        title_layout.addStretch()

        

        close_btn = QPushButton("✕")

        close_btn.setObjectName("closeBtn")

        close_btn.setFixedSize(30, 30)

        close_btn.setCursor(QCursor(Qt.PointingHandCursor))

        close_btn.clicked.connect(self.close)

        title_layout.addWidget(close_btn)

        

        container_layout.addLayout(title_layout)

        

        input_label = QLabel("请输入直播间链接或房间号：")

        input_label.setObjectName("inputLabel")

        container_layout.addWidget(input_label)

        

        self.url_input = QLineEdit()

        self.url_input.setPlaceholderText("例如: https://live.bilibili.com/123456")

        self.url_input.setObjectName("urlInput")

        self.url_input.returnPressed.connect(self.on_confirm)

        container_layout.addWidget(self.url_input)

        

        btn_layout = QHBoxLayout()

        btn_layout.addStretch()

        

        self.confirm_btn = QPushButton("打开弹幕悬浮窗")

        self.confirm_btn.setObjectName("confirmBtn")

        self.confirm_btn.setCursor(QCursor(Qt.PointingHandCursor))

        self.confirm_btn.clicked.connect(self.on_confirm)

        btn_layout.addWidget(self.confirm_btn)

        

        container_layout.addLayout(btn_layout)

        

        tip_label = QLabel("只显示弹幕文字，不显示视频画面")

        tip_label.setObjectName("tipLabel")

        container_layout.addWidget(tip_label)

        

        shadow = QGraphicsDropShadowEffect(self)

        shadow.setBlurRadius(20)

        shadow.setColor(Qt.black)

        shadow.setOffset(0, 4)

        self.container.setGraphicsEffect(shadow)

        

    def apply_style(self):

        self.setStyleSheet("""

            #container {

                background-color: #2b2b2b;

                border-radius: 12px;

                border: 1px solid #3d3d3d;

            }

            #title {

                color: #fb7299;

                font-size: 16px;

                font-weight: bold;

            }

            #inputLabel {

                color: #e0e0e0;

                font-size: 13px;

            }

            #urlInput {

                background-color: #3d3d3d;

                border: 2px solid #4d4d4d;

                border-radius: 8px;

                padding: 10px;

                color: #ffffff;

                font-size: 13px;

            }

            #urlInput:focus {

                border-color: #fb7299;

            }

            #confirmBtn {

                background-color: #fb7299;

                color: white;

                border: none;

                border-radius: 8px;

                padding: 10px 30px;

                font-size: 14px;

                font-weight: bold;

            }

            #confirmBtn:hover {

                background-color: #fc8bab;

            }

            #confirmBtn:pressed {

                background-color: #e55a85;

            }

            #tipLabel {

                color: #888888;

                font-size: 11px;

            }

            #closeBtn {

                background-color: transparent;

                color: #888888;

                border: none;

                font-size: 16px;

            }

            #closeBtn:hover {

                color: #ff6b6b;

            }

        """)

        

    def extract_room_id(self, text):

        """从输入中提取房间号"""

        text = text.strip()

        if not text:

            return None

            

        url_pattern = r'live\.bilibili\.com[/:]?(\d+)'

        match = re.search(url_pattern, text)

        if match:

            return match.group(1)

        

        if text.isdigit():

            return text

            

        return None

    

    def get_room_info(self, room_id):

        """获取直播间信息"""

        try:

            url = f"https://api.live.bilibili.com/room/v1/Room/room_init?id={room_id}"

            headers = {

                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',

                'Referer': 'https://live.bilibili.com'

            }

            req = urllib.request.Request(url, headers=headers)

            with urllib.request.urlopen(req, timeout=5) as response:

                data = json.loads(response.read().decode('utf-8'))

                if data.get('code') == 0:

                    room_data = data.get('data', {})

                    real_room_id = room_data.get('room_id', room_id)

                    

                    url2 = f"https://api.live.bilibili.com/room/v1/Room/get_info?room_id={room_id}"

                    req2 = urllib.request.Request(url2, headers=headers)

                    try:

                        with urllib.request.urlopen(req2, timeout=5) as response2:

                            data2 = json.loads(response2.read().decode('utf-8'))

                            if data2.get('code') == 0:

                                info_data = data2.get('data', {})

                                return {

                                    'room_id': real_room_id,

                                    'title': info_data.get('title', f'直播间 {room_id}'),

                                    'live_status': info_data.get('live_status', 0)

                                }

                    except:

                        pass

                    

                    return {

                        'room_id': real_room_id,

                        'title': f'直播间 {room_id}',

                        'live_status': room_data.get('live_status', 0)

                    }

        except Exception as e:

            print(f"获取房间信息失败: {e}")

        return {'room_id': room_id, 'title': f'直播间 {room_id}', 'live_status': 0}

    

    def on_confirm(self):

        """确认按钮点击"""

        text = self.url_input.text()

        room_id = self.extract_room_id(text)

        

        if not room_id:

            QMessageBox.warning(self, "提示", 

                              "请输入有效的直播间链接或房间号！\n\n"

                              "支持的格式：\n"

                              "• https://live.bilibili.com/123456\n"

                              "• live.bilibili.com/123456\n"

                              "• 123456")

            return

        

        self.confirm_btn.setEnabled(False)

        self.confirm_btn.setText("加载中...")

        QApplication.processEvents()

        

        room_info = self.get_room_info(room_id)

        real_room_id = room_info.get('room_id', room_id)

        title = room_info.get('title', f'直播间 {room_id}')

        live_status = room_info.get('live_status', 0)

        

        self.confirm_btn.setEnabled(True)

        self.confirm_btn.setText("打开弹幕悬浮窗")

        

        if live_status != 1:

            reply = QMessageBox.question(

                self, "提示",

                f"该直播间当前未开播，是否继续？\n\n房间: {title}",

                QMessageBox.Yes | QMessageBox.No

            )

            if reply == QMessageBox.No:

                return

        

        self.room_selected.emit(str(real_room_id), title)

        # 兼容模态和非模态

        if self.isModal():

            self.accept()

        else:

            self.close()

    

    def mousePressEvent(self, event):

        if event.button() == Qt.LeftButton:

            self.drag_position = event.globalPos() - self.frameGeometry().topLeft()

            event.accept()

    

    def mouseMoveEvent(self, event):

        if event.buttons() == Qt.LeftButton and self.drag_position is not None:

            self.move(event.globalPos() - self.drag_position)

            event.accept()

    

    def mouseReleaseEvent(self, event):

        self.drag_position = None




class DanmuFloatWindow(QMainWindow):

    """弹幕悬浮窗 - 只显示弹幕文字，支持自由调整大小"""

    

    def __init__(self, room_id, room_title="哔哩哔哩直播间", cookie=""):

        super().__init__()

        self.room_id = room_id

        self.room_title = room_title

        self.cookie = cookie

        self.opacity = 1.0

        self.drag_position = None

        self.max_danmu_items = 200

        self.danmu_count = 0

        

        self.init_ui()

        self.apply_style()

        self.start_danmu_thread()

        

    def init_ui(self):

        # 窗口属性 - 无边框、置顶（任务栏可见）

        self.setWindowFlags(

            Qt.FramelessWindowHint |

            Qt.WindowStaysOnTopHint

        )

        # 设置窗口标题和图标（让 Windows 任务栏显示对应条目）

        self.setWindowTitle(f"哔哩哔哩弹幕悬浮窗 - {self.room_title}")

        self._app_icon = self._create_app_icon()

        self.setWindowIcon(self._app_icon)

        self.setAttribute(Qt.WA_TranslucentBackground)

        self.setMinimumSize(250, 300)  # 调小最小尺寸

        self.resize(400, 600)

        

        # 中央部件

        central_widget = QWidget()

        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)

        layout.setContentsMargins(0, 0, 0, 0)

        layout.setSpacing(0)

        

        # 标题栏

        self.title_bar = QWidget()

        self.title_bar.setObjectName("titleBar")

        self.title_bar.setFixedHeight(40)

        title_layout = QHBoxLayout(self.title_bar)

        title_layout.setContentsMargins(10, 0, 10, 0)

        title_layout.setSpacing(8)

        

        self.title_label = QLabel(f"💬 {self.room_title}")

        self.title_label.setObjectName("titleLabel")

        self.title_label.setMaximumWidth(200)

        self.title_label.setToolTip(self.room_title)

        title_layout.addWidget(self.title_label)

        

        self.status_label = QLabel("连接中...")

        self.status_label.setObjectName("statusLabel")

        title_layout.addWidget(self.status_label)

        title_layout.addStretch()

        

        self.opacity_slider = QSlider(Qt.Horizontal)

        self.opacity_slider.setObjectName("opacitySlider")

        self.opacity_slider.setRange(30, 100)

        self.opacity_slider.setValue(100)

        self.opacity_slider.setFixedWidth(60)

        self.opacity_slider.setToolTip("透明度")

        self.opacity_slider.valueChanged.connect(self.on_opacity_changed)

        title_layout.addWidget(self.opacity_slider)

        

        min_btn = QPushButton("—")

        min_btn.setObjectName("minBtn")

        min_btn.setFixedSize(32, 32)

        min_btn.setCursor(QCursor(Qt.PointingHandCursor))

        min_btn.clicked.connect(self.showMinimized)

        title_layout.addWidget(min_btn)

        

        close_btn = QPushButton("✕")

        close_btn.setObjectName("closeBtn")

        close_btn.setFixedSize(32, 32)

        close_btn.setCursor(QCursor(Qt.PointingHandCursor))

        close_btn.clicked.connect(self.close)

        title_layout.addWidget(close_btn)

        

        layout.addWidget(self.title_bar)

        

        # 弹幕列表区域

        scroll_area = QScrollArea()

        scroll_area.setObjectName("scrollArea")

        scroll_area.setWidgetResizable(True)

        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        

        self.danmu_container = QWidget()

        self.danmu_container.setObjectName("danmuContainer")

        self.danmu_layout = QVBoxLayout(self.danmu_container)

        self.danmu_layout.setContentsMargins(5, 5, 5, 5)

        self.danmu_layout.setSpacing(2)

        self.danmu_layout.addStretch()

        

        scroll_area.setWidget(self.danmu_container)

        layout.addWidget(scroll_area, 1)  # stretch=1 让滚动区域填充

        

        # 底部信息栏

        bottom_bar = QWidget()

        bottom_bar.setObjectName("bottomBar")

        bottom_bar.setFixedHeight(28)

        bottom_layout = QHBoxLayout(bottom_bar)

        bottom_layout.setContentsMargins(10, 0, 10, 0)

        bottom_layout.setSpacing(8)

        

        self.count_label = QLabel("弹幕: 0")

        self.count_label.setObjectName("countLabel")

        bottom_layout.addWidget(self.count_label)

        

        bottom_layout.addStretch()

        

        clear_btn = QPushButton("清空")

        clear_btn.setObjectName("clearBtn")

        clear_btn.setFixedHeight(22)

        clear_btn.setCursor(QCursor(Qt.PointingHandCursor))

        clear_btn.clicked.connect(self.clear_danmu)

        bottom_layout.addWidget(clear_btn)

        

        layout.addWidget(bottom_bar)

        

        # 调整大小手柄 - 放在右下角，使用网格布局让手柄可见

        grip_layout = QHBoxLayout()

        grip_layout.setContentsMargins(0, 0, 0, 0)

        grip_layout.addStretch()

        

        self.size_grip = QSizeGrip(self)

        self.size_grip.setObjectName("sizeGrip")

        self.size_grip.setFixedSize(20, 20)

        self.size_grip.setCursor(QCursor(Qt.SizeFDiagCursor))

        grip_layout.addWidget(self.size_grip)

        

        # 用一个widget包住grip以正确显示

        grip_widget = QWidget()

        grip_widget.setObjectName("gripContainer")

        grip_widget.setFixedHeight(20)

        grip_widget.setLayout(grip_layout)

        layout.addWidget(grip_widget)

        

        # 系统托盘

        self.init_tray()

        

        # 快捷键

        QShortcut(QKeySequence("Ctrl+W"), self).activated.connect(self.close)

        QShortcut(QKeySequence("Ctrl+M"), self).activated.connect(self.showMinimized)

        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self.clear_danmu)

        

    def _create_app_icon(self):

        """生成应用图标（任务栏 + 托盘共用），粉红圆角 + 白字 "B"，64x64"""

        from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QBrush, QPen

        size = 64

        pix = QPixmap(size, size)

        pix.fill(Qt.transparent)

        p = QPainter(pix)

        p.setRenderHint(QPainter.Antialiasing, True)

        p.setBrush(QBrush(QColor("#fb7299")))

        p.setPen(QPen(QColor("#fb7299"), 0))

        p.drawRoundedRect(2, 2, size - 4, size - 4, 12, 12)

        p.setPen(QColor("white"))

        f = QFont("Microsoft YaHei UI", 36)

        f.setBold(True)

        p.setFont(f)

        p.drawText(pix.rect(), Qt.AlignCenter, "B")

        p.end()

        return QIcon(pix)


    def _create_tray_icon(self):

        """生成托盘图标（32x32 系统托盘自适应到 16），粉红圆角 + 白字 "B"""

        from PyQt5.QtGui import QPixmap, QPainter, QColor, QFont, QBrush, QPen

        size = 32

        pix = QPixmap(size, size)

        pix.fill(Qt.transparent)

        p = QPainter(pix)

        p.setRenderHint(QPainter.Antialiasing, True)

        p.setBrush(QBrush(QColor("#fb7299")))

        p.setPen(QPen(QColor("#fb7299"), 0))

        p.drawRoundedRect(1, 1, size - 2, size - 2, 6, 6)

        p.setPen(QColor("white"))

        f = QFont("Microsoft YaHei UI", 18)

        f.setBold(True)

        p.setFont(f)

        p.drawText(pix.rect(), Qt.AlignCenter, "B")

        p.end()

        return pix


    def init_tray(self):

        """初始化系统托盘"""

        self.tray_icon = QSystemTrayIcon(self)

        # 托盘图标（粉红圆角 + 白字 "B"）

        tray_icon_img = self._create_tray_icon()

        self.tray_icon.setIcon(QIcon(tray_icon_img))

        self.tray_icon.setToolTip("哔哩哔哩弹幕悬浮窗")

        

        tray_menu = QMenu()

        show_action = QAction("显示", self)

        show_action.triggered.connect(self.show_window)

        tray_menu.addAction(show_action)

        

        hide_action = QAction("隐藏", self)

        hide_action.triggered.connect(self.hide)

        tray_menu.addAction(hide_action)

        

        tray_menu.addSeparator()

        

        clear_action = QAction("清空弹幕", self)

        clear_action.triggered.connect(self.clear_danmu)

        tray_menu.addAction(clear_action)

        

        tray_menu.addSeparator()

        

        quit_action = QAction("退出", self)

        quit_action.triggered.connect(self.quit_app)

        tray_menu.addAction(quit_action)

        

        self.tray_icon.setContextMenu(tray_menu)

        self.tray_icon.activated.connect(self.on_tray_activated)

        self.tray_icon.show()

        

    def show_window(self):

        """显示窗口"""

        self.show()

        self.raise_()

        self.activateWindow()

        

    def quit_app(self):

        """退出应用"""

        if hasattr(self, 'danmu_thread'):

            self.danmu_thread.stop()

            self.danmu_thread.wait()

        self.tray_icon.hide()

        QApplication.quit()

        

    def apply_style(self):

        self.setStyleSheet("""

            QMainWindow {

                background-color: transparent;

            }

            #titleBar {

                background-color: #2b2b2b;

                border-top-left-radius: 10px;

                border-top-right-radius: 10px;

            }

            #titleLabel {

                color: #ffffff;

                font-size: 13px;

                font-weight: 600;

                font-family: "Microsoft YaHei UI", "微软雅黑", "PingFang SC", sans-serif;

            }

            #statusLabel {

                color: #fb7299;

                font-size: 11px;

                font-family: "Microsoft YaHei UI", "微软雅黑", "PingFang SC", sans-serif;

            }

            #minBtn, #closeBtn {

                background-color: transparent;

                color: #e0e0e0;

                border: none;

                border-radius: 4px;

                font-size: 14px;

            }

            #minBtn:hover {

                background-color: #3d3d3d;

            }

            #closeBtn:hover {

                background-color: #ff6b6b;

                color: white;

            }

            #opacitySlider {

                background-color: transparent;

            }

            #opacitySlider::groove:horizontal {

                height: 4px;

                background: #4d4d4d;

                border-radius: 2px;

            }

            #opacitySlider::handle:horizontal {

                width: 12px;

                height: 12px;

                background: #fb7299;

                border-radius: 6px;

                margin: -4px 0;

            }

            #scrollArea {

                background-color: rgba(30, 30, 30, 220);

                border: none;

            }

            #danmuContainer {

                background-color: transparent;

            }

            #danmuItem {

                background-color: transparent;

                border-radius: 4px;

                padding: 0px;

            }

            #danmuItem:hover {

                background-color: rgba(255, 255, 255, 15);

            }

            #bottomBar {

                background-color: #2b2b2b;

            }

            #countLabel {

                color: #aaa;

                font-size: 11px;

                font-family: "Microsoft YaHei UI", "微软雅黑", "PingFang SC", sans-serif;

            }

            #clearBtn {

                background-color: #3d3d3d;

                color: #e0e0e0;

                border: none;

                border-radius: 3px;

                padding: 2px 8px;

                font-size: 11px;

            }

            #clearBtn:hover {

                background-color: #4d4d4d;

            }

            #gripContainer {

                background-color: #2b2b2b;

                border-bottom-left-radius: 10px;

                border-bottom-right-radius: 10px;

            }

            #sizeGrip {

                background-color: transparent;

                image: none;

            }

            QScrollBar:vertical {

                background-color: transparent;

                width: 8px;

                border-radius: 4px;

            }

            QScrollBar::handle:vertical {

                background-color: #4d4d4d;

                border-radius: 4px;

                min-height: 20px;

            }

            QScrollBar::handle:vertical:hover {

                background-color: #5d5d5d;

            }

            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {

                height: 0px;

            }

        """)

        

    def start_danmu_thread(self):

        """启动弹幕接收线程"""

        self.danmu_thread = DanmuWebSocketThread(self.room_id, self.cookie)

        self.danmu_thread.danmu_received.connect(self.on_danmu_received)

        self.danmu_thread.connection_status.connect(self.on_connection_status)

        self.danmu_thread.start()

        

    def on_danmu_received(self, username, text, user_color):

        """收到弹幕"""

        danmu_item = DanmuItem(username, text, user_color)

        

        self.danmu_layout.insertWidget(0, danmu_item)

        self.danmu_count += 1

        self.count_label.setText(f"弹幕: {self.danmu_count}")

        

        while self.danmu_layout.count() > self.max_danmu_items + 1:

            item = self.danmu_layout.takeAt(self.danmu_layout.count() - 2)

            if item.widget():

                item.widget().deleteLater()

        

    def on_connection_status(self, status):

        """连接状态更新"""

        self.status_label.setText(status)

        

    def clear_danmu(self):

        """清空弹幕"""

        while self.danmu_layout.count() > 1:

            item = self.danmu_layout.takeAt(0)

            if item.widget():

                item.widget().deleteLater()

        self.danmu_count = 0

        self.count_label.setText("弹幕: 0")

        

    def on_opacity_changed(self, value):

        """透明度改变"""

        self.opacity = value / 100.0

        self.setWindowOpacity(self.opacity)

        

    def on_tray_activated(self, reason):

        """托盘图标激活"""

        if reason == QSystemTrayIcon.DoubleClick:

            if self.isVisible():

                self.hide()

            else:

                self.show_window()

                

    def mousePressEvent(self, event):

        """鼠标按下事件"""

        if event.button() == Qt.LeftButton:

            if self.title_bar.geometry().contains(event.pos()):

                self.drag_position = event.globalPos() - self.frameGeometry().topLeft()

                event.accept()

            

    def mouseMoveEvent(self, event):

        """鼠标移动事件"""

        if event.buttons() == Qt.LeftButton and self.drag_position is not None:

            self.move(event.globalPos() - self.drag_position)

            event.accept()

            

    def mouseReleaseEvent(self, event):

        """鼠标释放事件"""

        self.drag_position = None

        

    def closeEvent(self, event):

        """关闭事件"""

        event.ignore()

        self.hide()

        self.tray_icon.showMessage(

            "哔哩哔哩弹幕悬浮窗",

            "程序已最小化到系统托盘，双击图标可恢复显示",

            QSystemTrayIcon.Information,

            2000

        )




class BilibiliDanmuFloatApp:

    """应用程序主类"""

    

    def __init__(self):

        self.app = QApplication(sys.argv)

        self.app.setQuitOnLastWindowClosed(False)

        self.app.setStyle('Fusion')

        

        self.cookie = ""

        self.float_window = None

        

        # 先显示登录界面

        self.show_login()

    def show_login(self):

        """打开扫码登录窗口"""

        self.open_qr_login()

    

    def open_qr_login(self):

        """打开扫码登录"""

        if hasattr(self, 'login_dialog') and self.login_dialog:

            self.login_dialog.close()

        self.login_dialog = QRCodeLoginDialog()

        self.login_dialog.login_success.connect(self.on_login_success)

        screen = self.app.primaryScreen().geometry()

        x = (screen.width() - self.login_dialog.width()) // 2

        y = (screen.height() - self.login_dialog.height()) // 2

        self.login_dialog.move(x, y)

        self.login_dialog.show()


        

    

    def on_login_success(self, cookie):

        """登录成功或切换登录方式"""

        def _olog(msg):

            try:

                with open("login_flow.log", "a", encoding="utf-8") as f:

                    f.write(msg + "\n")

            except: pass

        _olog(f"[on_login_success] entered, cookie={len(cookie) if cookie else 0}")

        print(f"[on_login_success] called, cookie length: {len(cookie) if cookie else 0}", flush=True)

        self.cookie = cookie

        if cookie:

            print("已登录B站账号")

        else:

            print("跳过登录（部分功能可能不可用）")

        

        # 显示房间输入对话框

        self.show_input_dialog()

        

    def show_input_dialog(self):

        """显示房间输入对话框 - 模态显示"""

        import traceback

        log_path = "login_flow.log"

        

        def _log(msg):

            try:

                with open(log_path, "a", encoding="utf-8") as f:

                    f.write(msg + "\n")

            except: pass

        

        _log("[show_input_dialog] entered")

        try:

            # 关闭之前的登录对话框

            if hasattr(self, 'login_dialog') and self.login_dialog:

                self.login_dialog.close()

            _log("[show_input_dialog] creating LiveRoomInputDialog")

            self.input_dialog = LiveRoomInputDialog()

            self.input_dialog.room_selected.connect(self.on_room_selected)

            _log("[show_input_dialog] dialog created")

            

            screen = self.app.primaryScreen().geometry()

            x = (screen.width() - self.input_dialog.width()) // 2

            y = (screen.height() - self.input_dialog.height()) // 2

            self.input_dialog.move(x, y)

            _log(f"[show_input_dialog] moved to ({x}, {y})")

            

            self.input_dialog.show()

            self.input_dialog.raise_()

            self.input_dialog.activateWindow()

            _log(f"[show_input_dialog] shown, visible={self.input_dialog.isVisible()}")

            

        except Exception as e:

            err = traceback.format_exc()

            _log(f"[show_input_dialog] ERROR: {e}")

            _log(err)

            QMessageBox.critical(self.main_window, "错误", f"显示房间输入框失败:\n{e}")

    def on_room_selected(self, room_id, room_title):

        """当选择直播间后"""

        self.float_window = DanmuFloatWindow(room_id, room_title, self.cookie)

        

        screen = self.app.primaryScreen().geometry()

        x = (screen.width() - self.float_window.width()) // 2

        y = (screen.height() - self.float_window.height()) // 2

        self.float_window.move(x, y)

        

        self.float_window.show()

        

    def run(self):

        """运行应用"""

        return self.app.exec_()




def main():

    """主函数"""

    app = BilibiliDanmuFloatApp()

    sys.exit(app.run())




if __name__ == "__main__":

    main()

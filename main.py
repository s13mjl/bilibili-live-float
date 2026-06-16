#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
哔哩哔哩直播间悬浮窗
支持输入直播间URL，以悬浮窗形式显示，可调整大小
"""

import sys
import re
import json
import urllib.request
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSlider, QSizeGrip,
    QMessageBox, QSystemTrayIcon, QMenu, QAction, QGraphicsDropShadowEffect,
    QShortcut
)
from PyQt5.QtCore import Qt, QUrl, QPoint, QSize, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal
from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage
from PyQt5.QtGui import QIcon, QFont, QCursor, QKeySequence


class CustomWebEnginePage(QWebEnginePage):
    """自定义WebEngine页面，处理弹窗等"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
    
    def acceptNavigationRequest(self, url, nav_type, is_main_frame):
        return True
    
    def createWindow(self, window_type):
        return self


class LiveRoomInputDialog(QWidget):
    """直播间输入对话框"""
    
    room_selected = pyqtSignal(str, str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(420, 220)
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
        title_label = QLabel("哔哩哔哩直播间悬浮窗")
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
        
        # 输入区域
        input_label = QLabel("请输入直播间链接或房间号：")
        input_label.setObjectName("inputLabel")
        container_layout.addWidget(input_label)
        
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("例如: https://live.bilibili.com/123456 或 123456")
        self.url_input.setObjectName("urlInput")
        self.url_input.returnPressed.connect(self.on_confirm)
        container_layout.addWidget(self.url_input)
        
        # 按钮区域
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.confirm_btn = QPushButton("打开直播间")
        self.confirm_btn.setObjectName("confirmBtn")
        self.confirm_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.confirm_btn.clicked.connect(self.on_confirm)
        btn_layout.addWidget(self.confirm_btn)
        
        container_layout.addLayout(btn_layout)
        
        # 提示信息
        tip_label = QLabel("支持 bilibili.com 链接或直接输入房间号")
        tip_label.setObjectName("tipLabel")
        container_layout.addWidget(tip_label)
        
        # 添加阴影效果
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
                color: #00a1d6;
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
                border-color: #00a1d6;
            }
            #confirmBtn {
                background-color: #00a1d6;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 30px;
                font-size: 14px;
                font-weight: bold;
            }
            #confirmBtn:hover {
                background-color: #00b5e5;
            }
            #confirmBtn:pressed {
                background-color: #0089b3;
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
            
        # 匹配完整URL
        url_pattern = r'live\.bilibili\.com[/:]?(\d+)'
        match = re.search(url_pattern, text)
        if match:
            return match.group(1)
        
        # 直接输入房间号
        if text.isdigit():
            return text
            
        return None
    
    def get_room_info(self, room_id):
        """获取直播间信息"""
        try:
            url = f"https://api.live.bilibili.com/room/v1/Room/get_info?room_id={room_id}"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://live.bilibili.com'
            }
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode('utf-8'))
                if data.get('code') == 0:
                    return data.get('data', {})
        except Exception as e:
            print(f"获取房间信息失败: {e}")
        return {}
    
    def on_confirm(self):
        """确认按钮点击"""
        text = self.url_input.text()
        room_id = self.extract_room_id(text)
        
        if not room_id:
            QMessageBox.warning(self, "提示", "请输入有效的直播间链接或房间号！\n\n"
                              "支持的格式：\n"
                              "• https://live.bilibili.com/123456\n"
                              "• live.bilibili.com/123456\n"
                              "• 123456")
            return
        
        # 获取房间信息
        self.confirm_btn.setEnabled(False)
        self.confirm_btn.setText("加载中...")
        QApplication.processEvents()
        
        room_info = self.get_room_info(room_id)
        title = room_info.get('title', f'直播间 {room_id}')
        
        self.confirm_btn.setEnabled(True)
        self.confirm_btn.setText("打开直播间")
        
        self.room_selected.emit(room_id, title)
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


class FloatWindow(QMainWindow):
    """悬浮窗主窗口"""
    
    def __init__(self, room_id, room_title="哔哩哔哩直播间"):
        super().__init__()
        self.room_id = room_id
        self.room_title = room_title
        self.is_pinned = True
        self.is_muted = False
        self.opacity = 1.0
        self.drag_position = None
        
        self.init_ui()
        self.apply_style()
        self.load_live_room()
        
    def init_ui(self):
        # 窗口属性
        self.setWindowFlags(
            Qt.FramelessWindowHint | 
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setMinimumSize(400, 300)
        self.resize(800, 600)
        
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
        
        # 标题图标和文字
        self.title_label = QLabel(f"📺 {self.room_title}")
        self.title_label.setObjectName("titleLabel")
        self.title_label.setMaximumWidth(300)
        self.title_label.setToolTip(self.room_title)
        title_layout.addWidget(self.title_label)
        title_layout.addStretch()
        
        # 置顶按钮
        self.pin_btn = QPushButton("📌")
        self.pin_btn.setObjectName("pinBtn")
        self.pin_btn.setFixedSize(32, 32)
        self.pin_btn.setToolTip("置顶 (Ctrl+T)")
        self.pin_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.pin_btn.clicked.connect(self.toggle_pin)
        title_layout.addWidget(self.pin_btn)
        
        # 静音按钮
        self.mute_btn = QPushButton("🔊")
        self.mute_btn.setObjectName("muteBtn")
        self.mute_btn.setFixedSize(32, 32)
        self.mute_btn.setToolTip("静音")
        self.mute_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.mute_btn.clicked.connect(self.toggle_mute)
        title_layout.addWidget(self.mute_btn)
        
        # 透明度滑块
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setObjectName("opacitySlider")
        self.opacity_slider.setRange(30, 100)
        self.opacity_slider.setValue(100)
        self.opacity_slider.setFixedWidth(80)
        self.opacity_slider.setToolTip("透明度")
        self.opacity_slider.valueChanged.connect(self.on_opacity_changed)
        title_layout.addWidget(self.opacity_slider)
        
        # 最小化按钮
        min_btn = QPushButton("—")
        min_btn.setObjectName("minBtn")
        min_btn.setFixedSize(32, 32)
        min_btn.setCursor(QCursor(Qt.PointingHandCursor))
        min_btn.clicked.connect(self.showMinimized)
        title_layout.addWidget(min_btn)
        
        # 关闭按钮
        close_btn = QPushButton("✕")
        close_btn.setObjectName("closeBtn")
        close_btn.setFixedSize(32, 32)
        close_btn.setCursor(QCursor(Qt.PointingHandCursor))
        close_btn.clicked.connect(self.close)
        title_layout.addWidget(close_btn)
        
        layout.addWidget(self.title_bar)
        
        # 浏览器视图
        self.web_view = QWebEngineView()
        self.web_view.setObjectName("webView")
        
        # 设置自定义页面
        self.custom_page = CustomWebEnginePage(self.web_view)
        self.web_view.setPage(self.custom_page)
        
        layout.addWidget(self.web_view)
        
        # 调整大小手柄
        self.size_grip = QSizeGrip(self)
        self.size_grip.setObjectName("sizeGrip")
        self.size_grip.setFixedSize(20, 20)
        
        # 创建一个容器来放置size grip
        grip_container = QWidget()
        grip_container.setObjectName("gripContainer")
        grip_layout = QHBoxLayout(grip_container)
        grip_layout.setContentsMargins(0, 0, 0, 0)
        grip_layout.addStretch()
        grip_layout.addWidget(self.size_grip)
        layout.addWidget(grip_container)
        
        # 系统托盘
        self.init_tray()
        
        # 快捷键
        self.init_shortcuts()
        
    def init_tray(self):
        """初始化系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)
        self.tray_icon.setToolTip("哔哩哔哩直播间悬浮窗")
        
        # 托盘菜单
        tray_menu = QMenu()
        show_action = QAction("显示", self)
        show_action.triggered.connect(self.show_window)
        tray_menu.addAction(show_action)
        
        hide_action = QAction("隐藏", self)
        hide_action.triggered.connect(self.hide)
        tray_menu.addAction(hide_action)
        
        tray_menu.addSeparator()
        
        quit_action = QAction("退出", self)
        quit_action.triggered.connect(QApplication.quit)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()
        
    def init_shortcuts(self):
        """初始化快捷键"""
        # Ctrl+W 关闭到托盘
        close_shortcut = QShortcut(QKeySequence("Ctrl+W"), self)
        close_shortcut.activated.connect(self.close)
        
        # Ctrl+M 最小化
        min_shortcut = QShortcut(QKeySequence("Ctrl+M"), self)
        min_shortcut.activated.connect(self.showMinimized)
        
        # Ctrl+T 置顶切换
        pin_shortcut = QShortcut(QKeySequence("Ctrl+T"), self)
        pin_shortcut.activated.connect(self.toggle_pin)
        
    def show_window(self):
        """显示窗口"""
        self.show()
        self.raise_()
        self.activateWindow()
        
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
                color: #e0e0e0;
                font-size: 13px;
                font-weight: bold;
            }
            #pinBtn, #muteBtn, #minBtn, #closeBtn {
                background-color: transparent;
                color: #e0e0e0;
                border: none;
                border-radius: 4px;
                font-size: 14px;
            }
            #pinBtn:hover, #muteBtn:hover, #minBtn:hover {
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
                background: #00a1d6;
                border-radius: 6px;
                margin: -4px 0;
            }
            #webView {
                background-color: #1a1a1a;
                border: none;
            }
            #gripContainer {
                background-color: #2b2b2b;
                border-bottom-left-radius: 10px;
                border-bottom-right-radius: 10px;
            }
            #sizeGrip {
                background-color: transparent;
            }
        """)
        
    def load_live_room(self):
        """加载直播间"""
        url = f"https://live.bilibili.com/{self.room_id}"
        self.web_view.load(QUrl(url))
        
    def toggle_pin(self):
        """切换置顶状态"""
        self.is_pinned = not self.is_pinned
        
        # 重新设置窗口标志
        flags = Qt.FramelessWindowHint | Qt.Tool
        if self.is_pinned:
            flags |= Qt.WindowStaysOnTopHint
            self.pin_btn.setText("📌")
            self.pin_btn.setToolTip("取消置顶 (Ctrl+T)")
        else:
            self.pin_btn.setText("📍")
            self.pin_btn.setToolTip("置顶 (Ctrl+T)")
        
        self.setWindowFlags(flags)
        self.show()
        
    def toggle_mute(self):
        """切换静音状态"""
        self.is_muted = not self.is_muted
        self.web_view.page().setAudioMuted(self.is_muted)
        
        if self.is_muted:
            self.mute_btn.setText("🔇")
            self.mute_btn.setToolTip("取消静音")
        else:
            self.mute_btn.setText("🔊")
            self.mute_btn.setToolTip("静音")
            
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
            # 检查是否在标题栏上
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
        # 最小化到托盘而不是关闭
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "哔哩哔哩直播间悬浮窗",
            "程序已最小化到系统托盘，双击图标可恢复显示",
            QSystemTrayIcon.Information,
            2000
        )


class BilibiliLiveFloatApp:
    """应用程序主类"""
    
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)
        
        # 设置应用样式
        self.app.setStyle('Fusion')
        
        # 显示输入对话框
        self.input_dialog = LiveRoomInputDialog()
        self.input_dialog.room_selected.connect(self.on_room_selected)
        
        # 居中显示
        screen = self.app.primaryScreen().geometry()
        x = (screen.width() - self.input_dialog.width()) // 2
        y = (screen.height() - self.input_dialog.height()) // 2
        self.input_dialog.move(x, y)
        
        self.input_dialog.show()
        
        self.float_window = None
        
    def on_room_selected(self, room_id, room_title):
        """当选择直播间后"""
        self.float_window = FloatWindow(room_id, room_title)
        
        # 居中显示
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
    app = BilibiliLiveFloatApp()
    sys.exit(app.run())


if __name__ == "__main__":
    main()

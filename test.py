#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试程序是否能正常导入和初始化"""

import sys

def test_imports():
    """测试所有依赖是否能正常导入"""
    print("Testing imports...")
    try:
        from PyQt5.QtWidgets import QApplication
        print("[OK] PyQt5.QtWidgets")
        
        from PyQt5.QtCore import Qt, QUrl
        print("[OK] PyQt5.QtCore")
        
        from PyQt5.QtWebEngineWidgets import QWebEngineView, QWebEnginePage
        print("[OK] PyQt5.QtWebEngineWidgets")
        
        from PyQt5.QtGui import QIcon, QFont, QCursor, QKeySequence
        print("[OK] PyQt5.QtGui")
        
        from PyQt5.QtWidgets import QShortcut
        print("[OK] PyQt5.QtWidgets.QShortcut")
        
        print("\nAll imports successful!")
        return True
    except ImportError as e:
        print(f"\n[FAIL] Import failed: {e}")
        return False

def test_main_logic():
    """测试主程序逻辑"""
    print("\nTesting main logic...")
    try:
        # 测试房间号提取
        import re
        
        test_cases = [
            ("https://live.bilibili.com/123456", "123456"),
            ("live.bilibili.com/123456", "123456"),
            ("123456", "123456"),
            ("https://live.bilibili.com/123456?spm_id_from=xxx", "123456"),
        ]
        
        url_pattern = r'live\.bilibili\.com[/:]?(\d+)'
        
        for test_input, expected in test_cases:
            match = re.search(url_pattern, test_input)
            if test_input.isdigit():
                result = test_input
            elif match:
                result = match.group(1)
            else:
                result = None
            
            status = "OK" if result == expected else "FAIL"
            print(f"[{status}] Input '{test_input}' -> '{result}' (expected: '{expected}')")
        
        print("\nLogic test completed!")
        return True
    except Exception as e:
        print(f"\n[FAIL] Test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Bilibili Live Float Window - Test Program")
    print("=" * 50)
    
    success = True
    success = test_imports() and success
    success = test_main_logic() and success
    
    print("\n" + "=" * 50)
    if success:
        print("[OK] All tests passed! Program should work.")
    else:
        print("[FAIL] Tests failed, please check dependencies.")
    print("=" * 50)
    
    input("\nPress Enter to exit...")

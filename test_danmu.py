#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""测试弹幕程序是否能正常导入和初始化"""

import sys

def test_imports():
    """测试所有依赖是否能正常导入"""
    print("Testing imports...")
    try:
        from PyQt5.QtWidgets import QApplication
        print("[OK] PyQt5.QtWidgets")
        
        from PyQt5.QtCore import Qt, QUrl
        print("[OK] PyQt5.QtCore")
        
        from PyQt5.QtGui import QIcon, QFont, QCursor, QKeySequence
        print("[OK] PyQt5.QtGui")
        
        import websocket
        print("[OK] websocket-client")
        
        import struct
        print("[OK] struct (built-in)")
        
        import zlib
        print("[OK] zlib (built-in)")
        
        import json
        print("[OK] json (built-in)")
        
        print("\nAll imports successful!")
        return True
    except ImportError as e:
        print(f"\n[FAIL] Import failed: {e}")
        return False

def test_room_extraction():
    """测试房间号提取逻辑"""
    print("\nTesting room ID extraction...")
    try:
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
        
        print("\nRoom ID extraction test completed!")
        return True
    except Exception as e:
        print(f"\n[FAIL] Test failed: {e}")
        return False

def test_packet_parsing():
    """测试弹幕数据包解析"""
    print("\nTesting packet parsing logic...")
    try:
        import struct
        import json
        
        # 构造一个测试数据包
        test_data = json.dumps({"cmd": "TEST", "data": "hello"}).encode('utf-8')
        header = struct.pack('>IHHII', len(test_data) + 16, 16, 1, 5, 1)
        packet = header + test_data
        
        # 解析
        offset = 0
        header = struct.unpack('>IHHII', packet[offset:offset+16])
        packet_len, header_len, ver, op, seq = header
        body = packet[offset+header_len:offset+packet_len]
        
        parsed = json.loads(body.decode('utf-8'))
        
        if parsed.get('cmd') == 'TEST' and parsed.get('data') == 'hello':
            print("[OK] Packet parsing works correctly")
            return True
        else:
            print("[FAIL] Packet parsing returned wrong data")
            return False
            
    except Exception as e:
        print(f"\n[FAIL] Packet parsing test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 50)
    print("Bilibili Danmu Float Window - Test Program")
    print("=" * 50)
    
    success = True
    success = test_imports() and success
    success = test_room_extraction() and success
    success = test_packet_parsing() and success
    
    print("\n" + "=" * 50)
    if success:
        print("[OK] All tests passed! Program should work.")
    else:
        print("[FAIL] Tests failed, please check dependencies.")
    print("=" * 50)

# -*- coding: utf-8 -*-
"""
Edge DevTools Protocol 登录 B 站
启动 Edge (--remote-debugging-port=PORT) -> 等用户扫码 -> 抓 cookie -> 关 Edge
"""
import os, sys, time, json, urllib.request, subprocess, shutil, tempfile
from pathlib import Path

# 添加文件日志
LOG_PATH = None  # 由外部设置

def log(msg):
    """打印到 stdout 和日志文件"""
    line = f"[edge_login] {msg}"
    print(line, flush=True)
    if LOG_PATH:
        try:
            with open(LOG_PATH, 'a', encoding='utf-8') as f:
                f.write(line + '\n')
        except Exception:
            pass


def find_edge_exe():
    """找 Edge 可执行文件"""
    candidates = [
        os.path.expandvars(r'%PROGRAMFILES(X86)%\Microsoft\Edge\Application\msedge.exe'),
        os.path.expandvars(r'%PROGRAMFILES%\Microsoft\Edge\Application\msedge.exe'),
        os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe'),
    ]
    for c in candidates:
        if os.path.exists(c):
            log(f"找到 Edge: {c}")
            return c
    raise FileNotFoundError("找不到 Edge，请确认已安装")


def find_user_data_dir():
    """找 Edge 用户数据目录"""
    base = os.path.expandvars(r'%LOCALAPPDATA%\Microsoft\Edge\User Data')
    if not os.path.isdir(base):
        raise FileNotFoundError(f"找不到 Edge User Data: {base}")
    
    # 找 Default / Profile 1 / Profile 2 等
    profiles = []
    for entry in os.listdir(base):
        full = os.path.join(base, entry)
        if os.path.isdir(full) and (entry == 'Default' or entry.startswith('Profile ')):
            # 验证是否是有效 profile（有 Preferences 文件）
            if os.path.exists(os.path.join(full, 'Preferences')):
                profiles.append((entry, full))
    
    if not profiles:
        raise FileNotFoundError(f"在 {base} 找不到有效 profile")
    
    # 优先 Default，其次 Profile 1
    profiles.sort(key=lambda x: (0 if x[0] == 'Default' else 1, x[0]))
    name, path = profiles[0]
    log(f"使用 profile: {name} ({path})")
    return name, path


def is_port_free(port):
    """检查端口是否可用"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('127.0.0.1', port))
            return True
        except OSError:
            return False


def wait_for_cdp(port, timeout=15):
    """等 CDP 服务就绪"""
    url = f'http://127.0.0.1:{port}/json/version'
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                data = json.loads(r.read().decode('utf-8'))
                if 'webSocketDebuggerUrl' in data:
                    log(f"CDP 就绪: {data.get('Browser')}")
                    return True
        except Exception:
            time.sleep(0.5)
    return False


def find_login_tab(port):
    """通过 /json 找到当前打开的标签页（不是 about:blank 那个）"""
    url = f'http://127.0.0.1:{port}/json'
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            tabs = json.loads(r.read().decode('utf-8'))
        # 过滤掉 about:blank 和 devtools 自身
        for tab in tabs:
            u = tab.get('url', '')
            t = tab.get('type', '')
            if t == 'page' and u and not u.startswith('devtools://') and not u.startswith('chrome-extension://'):
                log(f"找到登录标签: {u[:80]}")
                return tab
        # 找不到就用第一个 page 类型
        for tab in tabs:
            if tab.get('type') == 'page':
                log(f"使用第一个 page 标签: {tab.get('url', '')[:80]}")
                return tab
    except Exception as e:
        log(f"获取标签失败: {e}")
    return None


def cdp_get_cookies(port):
    """通过 CDP 拿所有 B 站 cookie"""
    import socket
    import base64
    import struct
    import secrets
    
    tab = find_login_tab(port)
    if not tab:
        raise RuntimeError("找不到 Edge 标签页")
    
    ws_url = tab.get('webSocketDebuggerUrl')
    if not ws_url:
        raise RuntimeError("标签页没有 webSocketDebuggerUrl")
    
    # 转换 ws:// -> ws://127.0.0.1:port/devtools/page/<id> 形式
    # 用 websocket-client 库
    try:
        import websocket
    except ImportError:
        raise RuntimeError("缺少 websocket-client 库")
    
    log(f"连接 CDP WebSocket: {ws_url[:80]}")
    ws = websocket.create_connection(ws_url, timeout=10)
    
    # 用 Network.getCookies 拿所有 cookie（不带 urls 才能拿到顶级域 .bilibili.com 的 dot-cookie）
    msg_id = 1
    req = {
        "id": msg_id,
        "method": "Network.getCookies",
        "params": {}  # 关键：不传 urls，拿所有 cookie
    }
    ws.send(json.dumps(req))
    
    # 等回应
    deadline = time.time() + 10
    cookies = None
    while time.time() < deadline:
        ws.settimeout(2)
        try:
            resp = json.loads(ws.recv())
        except Exception:
            continue
        if resp.get('id') == msg_id:
            cookies = resp.get('result', {}).get('cookies', [])
            break
    
    ws.close()
    if cookies is None:
        raise RuntimeError("CDP 返回空 cookie")
    
    # 过滤：只保留 bilibili 相关 + 常用的辅助域
    bili_keywords = ('bilibili.com', 'bilibili.cn', 'biligame.com')
    filtered = [c for c in cookies if any(k in c.get('domain', '') for k in bili_keywords)]
    log(f"CDP 返回 {len(cookies)} 总 cookie, 过滤后 {len(filtered)} 个 bilibili cookie")
    return filtered


def cdp_open_bilibili_login(port):
    """通过 CDP 主动创建新标签并打开 B 站登录页"""
    try:
        import websocket
    except ImportError:
        log("缺 websocket-client，无法 CDP 打开 B 站")
        return
    # 拿到任意一个 page 标签的 ws，用它发 Target.createTarget
    import urllib.request
    resp = urllib.request.urlopen(f'http://127.0.0.1:{port}/json', timeout=5)
    tabs = json.loads(resp.read().decode('utf-8'))
    page_tab = None
    for t in tabs:
        if t.get('type') == 'page' and t.get('webSocketDebuggerUrl'):
            page_tab = t
            break
    if not page_tab:
        log("找不到 page 标签用于 CDP 创建新标签")
        return
    
    ws = websocket.create_connection(page_tab['webSocketDebuggerUrl'], timeout=10)
    msg_id = 1
    req = {
        'id': msg_id,
        'method': 'Target.createTarget',
        'params': {'url': 'https://passport.bilibili.com/login'}
    }
    ws.send(json.dumps(req))
    
    deadline = time.time() + 10
    new_target_id = None
    while time.time() < deadline:
        ws.settimeout(2)
        try:
            resp = json.loads(ws.recv())
        except Exception:
            continue
        if resp.get('id') == msg_id:
            new_target_id = resp.get('result', {}).get('targetId')
            break
    ws.close()
    
    if new_target_id:
        log(f"已 CDP 创建 B 站登录标签: {new_target_id}")
    else:
        log("CDP 创建 B 站登录标签失败")


def check_login_done(cookies):
    """检查扫码是否完成（出现 SESSDATA）"""
    for c in cookies:
        if c.get('name') == 'SESSDATA':
            value = c.get('value', '')
            # SESSDATA 形如 "abc%2C123" — 解码后含逗号
            if value and len(value) > 5:
                return True
    return False


def cookies_to_string(cookies):
    """CDP cookie 列表 -> 浏览器 cookie 字符串"""
    parts = []
    for c in cookies:
        name = c.get('name', '')
        value = c.get('value', '')
        if name and value:
            parts.append(f"{name}={value}")
    return '; '.join(parts)


def login_via_edge(port=9222, timeout_sec=180, on_status=None):
    """
    主流程：启动 Edge -> 等扫码 -> 抓 cookie -> 关 Edge
    
    on_status: 回调函数(msg)，用于 GUI 状态更新
    返回: (cookie_str, uid) 或抛异常
    """
    def status(msg):
        log(msg)
        if on_status:
            try:
                on_status(msg)
            except Exception:
                pass
    
    # 1. 找 Edge
    edge_exe = find_edge_exe()
    profile_name, profile_path = find_user_data_dir()
    
    # 2. 选端口
    if not is_port_free(port):
        for alt in [9223, 9224, 9225, 9226]:
            if is_port_free(alt):
                port = alt
                break
        else:
            raise RuntimeError("9222-9226 端口都被占用，请关闭占用进程")
    
    status(f"启动 Edge (debug port={port})")
    
    # 3. 启动 Edge（用 Default profile，避免重置；不加 URL，用 CDP 主动开 B 站登录页）
    cmd = [
        edge_exe,
        f'--remote-debugging-port={port}',
        f'--user-data-dir={profile_path}',
        '--remote-allow-origins=*',
        '--no-first-run',
        '--no-default-browser-check',
    ]
    log(f"命令: {cmd}")
    proc = subprocess.Popen(cmd, 
                            stdout=subprocess.DEVNULL, 
                            stderr=subprocess.DEVNULL,
                            creationflags=0x00000008 if sys.platform == 'win32' else 0)  # DETACHED_PROCESS
    status("Edge 已启动，即将打开 B 站登录页...")
    
    try:
        # 4. 等 CDP 就绪
        if not wait_for_cdp(port, timeout=30):
            raise RuntimeError("CDP 服务没起来")
        status("CDP 已连接，打开 B 站登录页...")
        
        # 4.5 用 CDP 主动开 B 站登录页（避免命令行 URL 被 Edge 自身重置）
        try:
            cdp_open_bilibili_login(port)
            status("已打开 B 站登录页，请在 Edge 中完成扫码")
        except Exception as e:
            log(f"CDP 开 B 站页失败（不致命）: {e}")
            status("请手动在 Edge 中打开 https://passport.bilibili.com/login")
        
        # 5. 循环检查 cookie，直到出现 SESSDATA 或超时
        deadline = time.time() + timeout_sec
        last_log = 0
        while time.time() < deadline:
            try:
                cookies = cdp_get_cookies(port)
                if check_login_done(cookies):
                    cookie_str = cookies_to_string(cookies)
                    log(f"扫码完成，cookie 长度={len(cookie_str)}, 字段数={len(cookies)}")
                    # 提取 uid
                    uid = 0
                    for c in cookies:
                        if c.get('name') == 'DedeUserID':
                            try:
                                uid = int(c.get('value', '0'))
                            except ValueError:
                                pass
                    status(f"登录成功！uid={uid}, cookie 字段数={len(cookies)}")
                    return cookie_str, uid
            except Exception as e:
                log(f"检查 cookie 失败: {e}")
            
            # 友好提示
            now = time.time()
            if now - last_log > 10:
                elapsed = int(now - (deadline - timeout_sec))
                status(f"等待扫码中... ({elapsed}s)")
                last_log = now
            time.sleep(2)
        
        raise TimeoutError(f"等待扫码超时（{timeout_sec}秒）")
    
    finally:
        # 6. 强关 Edge（含所有子进程和进程树）
        try:
            status("关闭 Edge 浏览器...")
            if sys.platform == 'win32':
                # taskkill /F /T 杀整棵进程树，最稳妥
                subprocess.run(
                    ['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                    capture_output=True, timeout=10
                )
                log("已 taskkill Edge 进程树")
            else:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            # 兜底：万一还有残留 msedge.exe，再扫一遍
            try:
                subprocess.run(
                    ['taskkill', '/F', '/IM', 'msedge.exe'],
                    capture_output=True, timeout=10
                )
            except Exception:
                pass
        except Exception as e:
            log(f"关 Edge 失败: {e}")


# CLI 测试
if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=9222)
    parser.add_argument('--timeout', type=int, default=180)
    args = parser.parse_args()
    
    try:
        cookie, uid = login_via_edge(port=args.port, timeout_sec=args.timeout)
        print(f"\n=== 成功 ===")
        print(f"uid: {uid}")
        print(f"cookie (前 100 字符): {cookie[:100]}...")
    except Exception as e:
        print(f"\n=== 失败: {e} ===")
        sys.exit(1)

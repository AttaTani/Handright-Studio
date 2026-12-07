# coding: utf-8
import multiprocessing
import os
import socket
import sys
import threading
import time
import webbrowser
import uvicorn
import webview

from src.backend.main import app


def _resolve_log_dir(platform_name: str = sys.platform) -> str:
    if platform_name == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Local"
        )
        return os.path.join(base, "Handright Studio", "Logs")
    if platform_name == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Logs")
    xdg_state = os.environ.get("XDG_STATE_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "state"
    )
    return os.path.join(xdg_state, "Handright Studio")


def _ensure_std_streams():
    """在无控制台桌面模式下重定向 stdout/stderr，避免 uvicorn 日志格式化报错。"""
    if sys.stdout is None or sys.stderr is None:
        log_dir = _resolve_log_dir()
        os.makedirs(log_dir, exist_ok=True)
        log_file = open(
            os.path.join(log_dir, "HandrightStudio.log"),
            "a",
            encoding="utf-8",
            buffering=1,
        )
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file


def _find_available_port(preferred: int = 8000) -> int:
    for port in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return preferred


def _wait_for_server(host: str, port: int, timeout: float = 10.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex((host, port)) == 0:
                return True
        time.sleep(0.1)
    return False


def main():
    _ensure_std_streams()
    host = "127.0.0.1"
    port = _find_available_port(8000)

    config = uvicorn.Config(app, host=host, port=port, reload=False, log_level="info")
    server = uvicorn.Server(config)

    server_thread = threading.Thread(target=server.run, daemon=True)
    server_thread.start()

    _wait_for_server(host, port, timeout=10.0)

    url = f"http://{host}:{port}"
    try:
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.create_window(
            title="Handright Studio - 手写模拟器",
            url=url,
            width=1360,
            height=880,
            min_size=(1024, 680),
        )
        webview.start()
    except Exception as exc:
        print(f"[Handright Studio] Native WebView startup failed ({exc}); falling back to default browser: {url}")
        webbrowser.open(url)
        try:
            server_thread.join()
        except KeyboardInterrupt:
            pass

    server.should_exit = True


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()

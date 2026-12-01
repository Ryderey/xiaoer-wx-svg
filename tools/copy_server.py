#!/usr/bin/env python3
"""本地公众号文章复制服务：选择 HTML、预览、点击复制。"""
import argparse
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
PAGE = HERE / "copy_server.html"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if urlsplit(self.path).path not in ("/", "/index.html"):
            self.send_error(404)
            return
        try:
            body = PAGE.read_bytes()
        except OSError:
            self.send_error(500, "copy_server.html not found")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass


def main():
    ap = argparse.ArgumentParser(description="启动本地公众号文章复制页面")
    ap.add_argument("--port", type=int, default=0, help="端口；默认自动选择空闲端口")
    ap.add_argument("--no-browser", action="store_true", help="只启动服务，不自动打开浏览器")
    a = ap.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"✅ 本地复制服务已启动：{url}", flush=True)
    print("关闭此窗口或按 Ctrl+C 停止服务。", flush=True)
    if not a.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""一键复制最新文章并打开公众号后台。"""
import argparse
import ctypes
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WECHAT = "https://mp.weixin.qq.com/"


def latest_article(root=ROOT):
    files = list((root / "out").rglob("article.html"))
    return max(files, key=lambda p: p.stat().st_mtime) if files else None


def warn_local_images(html):
    if "file://" in html or 'href="assets/' in html:
        print("⚠️ 文章里有本地图片，粘贴后可能丢失；带图文章建议先用 --push 传到微信图床。")


def fallback(article):
    subprocess.run([sys.executable, str(HERE / "paste.py"), str(article)], check=True)


def main():
    ap = argparse.ArgumentParser(description="自动找到最新文章，复制富文本并打开公众号后台")
    ap.add_argument("article", nargs="?", help="article.html 路径；不填则用 out/ 下最新的一篇")
    ap.add_argument("--web", action="store_true", help="强制使用网页粘贴台")
    a = ap.parse_args()
    article = Path(a.article) if a.article else latest_article()
    if not article or not article.is_file():
        sys.exit("找不到 article.html；请先生成文章，或把路径作为参数传入。")
    html = article.read_text(encoding="utf-8")
    warn_local_images(html)
    if a.web or os.name != "nt" or not copy_html(html):
        fallback(article)
        return
    webbrowser.open(WECHAT)
    print(f"✅ 已复制 {article}，并打开公众号后台。直接 Ctrl+V 粘贴即可。")


def _cf_html(html):
    fragment = html.encode("utf-8")
    prefix = (b"Version:0.9\r\nStartHTML:%010d\r\nEndHTML:%010d\r\n"
              b"StartFragment:%010d\r\nEndFragment:%010d\r\n"
              b"StartSelection:%010d\r\nEndSelection:%010d\r\n")
    start = len(prefix % (0, 0, 0, 0, 0, 0))
    start_fragment = start + len(b"<html><body><!--StartFragment-->")
    end_fragment = start_fragment + len(fragment)
    end_html = end_fragment + len(b"<!--EndFragment--></body></html>")
    header = prefix % (start, end_html, start_fragment, end_fragment,
                       start_fragment, end_fragment)
    return header + b"<html><body><!--StartFragment-->" + fragment + b"<!--EndFragment--></body></html>"


def _set_clipboard_bytes(user32, kernel32, fmt, data):
    handle = kernel32.GlobalAlloc(0x0042, len(data) + 1)
    if not handle:
        return False
    ptr = kernel32.GlobalLock(handle)
    if not ptr:
        kernel32.GlobalFree(handle)
        return False
    ctypes.memmove(ptr, data, len(data))
    kernel32.GlobalUnlock(handle)
    if not user32.SetClipboardData(fmt, handle):
        kernel32.GlobalFree(handle)
        return False
    return True


def copy_html(html):
    if os.name != "nt":
        return False
    import ctypes
    import time
    from ctypes import wintypes

    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        user32.RegisterClipboardFormatW.argtypes = [wintypes.LPCWSTR]
        user32.RegisterClipboardFormatW.restype = wintypes.UINT
        user32.OpenClipboard.argtypes = [wintypes.HWND]
        user32.OpenClipboard.restype = wintypes.BOOL
        user32.EmptyClipboard.argtypes = []
        user32.EmptyClipboard.restype = wintypes.BOOL
        user32.CloseClipboard.argtypes = []
        user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        user32.SetClipboardData.restype = wintypes.HANDLE
        kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        kernel32.GlobalAlloc.restype = wintypes.HANDLE
        kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
        kernel32.GlobalLock.restype = wintypes.HANDLE
        kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]
        kernel32.GlobalFree.argtypes = [wintypes.HANDLE]
        fmt = user32.RegisterClipboardFormatW("HTML Format")
        if not fmt:
            return False
        for _ in range(10):
            if user32.OpenClipboard(None):
                break
            time.sleep(0.05)
        else:
            return False
        try:
            user32.EmptyClipboard()
            return _set_clipboard_bytes(user32, kernel32, fmt, _cf_html(html))
        finally:
            user32.CloseClipboard()
    except Exception:
        return False


if __name__ == "__main__":
    main()

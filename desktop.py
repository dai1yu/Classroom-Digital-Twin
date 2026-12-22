# -*- coding: utf-8 -*-
"""课堂教学数字孪生平台 —— 桌面窗口启动器

作用：把 Streamlit 页面装进一个原生桌面窗口（PyQt6 + QWebEngineView），
命令行 `python desktop.py` 或双击 exe 即可，不需要浏览器。

与 3D-Digital-Twin-main 里的同名文件同一套思路，针对本项目做了三点适配：
1. 源码里 three.js / OrbitControls 的 CDN 地址换成本地内嵌数据，断网也能渲染；
2. 操作演示视频改为本机静态托管（Streamlit 的 app/static 路由），不依赖 GitHub；
3. 主脚本是 课堂教学数字孪生平台.py。

打包成 exe 时本文件是入口脚本，见 build_win.spec。
"""

import base64
import json
import mimetypes
import uuid
from email.parser import BytesParser
from email.policy import default as email_policy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import re
import shutil
import subprocess
import signal
import socket
import sys
import tempfile
import threading
import time
import traceback
from urllib.parse import quote

APP_FILE = "课堂教学数字孪生平台.py"
WINDOW_TITLE = "课堂教学数字孪生平台"
VIDEO_FILE = "操作演示.mp4"
VIDEO_FILE_WEBM = "操作演示.webm"

CDN_THREE = "https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js"
CDN_ORBIT = (
    "https://cdn.jsdelivr.net/npm/three@0.160.0/examples/jsm/controls/OrbitControls.js"
)


def setup_webengine_env():
    """配置 Chromium 启动参数，必须在导入 QtWebEngine 之前调用。

    换机器后画面持续闪烁，绝大多数是这台机器的显卡驱动走 Chromium 的
    GPU 合成路径不稳（常见于老 Intel 核显、双显卡切换、远程桌面）。
    这里做两件事：
    1. 关掉"窗口被遮挡就停止渲染/恢复重绘"的计算，避免窗口被遮一下回来
       就整屏重绘一次；
    2. 留一个软件渲染开关（环境变量 TWIN_SOFTWARE=1），闪屏的机器用它兜底。
    """
    flags = [
        "--disable-features=CalculateNativeWinOcclusion",
        "--disable-backgrounding-occluded-windows",
        "--force-color-profile=srgb",
    ]
    if os.environ.get("TWIN_SOFTWARE", "") == "1":
        # 完全走 CPU 光栅化，画面最稳，3D 会慢一些
        flags += ["--disable-gpu", "--disable-gpu-compositing", "--use-angle=swiftshader"]
    old = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "").strip()
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (old + " " + " ".join(flags)).strip()


def res_dir():
    """资源目录：打包后是 _internal，源码运行时是脚本所在目录。"""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _log(text):
    try:
        path = os.path.join(tempfile.gettempdir(), "classroom_twin_app.log")
        with open(path, "a", encoding="utf-8") as f:
            f.write(text.rstrip() + "\n")
    except Exception:
        pass


def js_data_uri(path):
    with open(path, "rb") as f:
        return "data:text/javascript;base64," + base64.b64encode(f.read()).decode("ascii")


def prepare_static(out_dir):
    """把演示视频放到 Streamlit 的 app/static 目录，返回 (相对路径, MIME 类型)。

    QtWebEngine 是 Chromium 开源构建，不含 H.264 解码，MP4 会一直卡在
    readyState=0 放不出来；VP9/WebM 可以。所以优先用转好的 .webm。
    文件名含中文，URL 里需要转义。
    """
    root = res_dir()
    candidates = ((VIDEO_FILE_WEBM, "video/webm"), (VIDEO_FILE, "video/mp4"))

    for name, mime in candidates:
        src = os.path.join(root, name)
        if not os.path.isfile(src):
            continue

        static_dir = os.path.join(out_dir, "static")
        os.makedirs(static_dir, exist_ok=True)
        dst = os.path.join(static_dir, name)

        # 体积一致就跳过复制，避免每次启动都搬几十 MB
        need_copy = True
        if os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src):
            need_copy = False
        if need_copy:
            try:
                shutil.copyfile(src, dst)
            except Exception:
                _log("视频复制失败:\n" + traceback.format_exc())
                continue

        return "app/static/" + quote(name), mime

    return None, None


def prepare_app(port, resource_api_port):
    """改写源码：内嵌 three.js、把演示视频指向本机静态服务，写到临时目录。"""
    root = res_dir()
    src = os.path.join(root, APP_FILE)
    if not os.path.isfile(src):
        raise FileNotFoundError("找不到应用源码：%s" % src)

    with open(src, encoding="utf-8") as f:
        code = f.read()

    three = os.path.join(root, "web", "three.module.min.js")
    orbit = os.path.join(root, "web", "OrbitControls.js")
    if CDN_THREE in code and os.path.isfile(three):
        code = code.replace(CDN_THREE, js_data_uri(three))
    if CDN_ORBIT in code and os.path.isfile(orbit):
        code = code.replace(CDN_ORBIT, js_data_uri(orbit))

    code = code.replace("__RESOURCE_API_BASE__", "http://127.0.0.1:%d" % resource_api_port)

    out_dir = os.path.join(tempfile.gettempdir(), "classroom_twin_runtime")
    os.makedirs(out_dir, exist_ok=True)

    rel, mime = prepare_static(out_dir)
    if rel:
        local_video = "http://127.0.0.1:%d/%s" % (port, rel)
        # 把源码里 _VIDEO_URL = ( ... ) 那段多行赋值整体换成本机地址
        new_code, n = re.subn(
            r"_VIDEO_URL\s*=\s*\([^)]*\)",
            '_VIDEO_URL = "%s"' % local_video,
            code,
            count=1,
        )
        if n == 0:
            new_code, n = re.subn(
                r'_VIDEO_URL\s*=\s*(?:"[^"]*"|\'[^\']*\'|\(\s*(?:"[^"]*"\s*)+\))',
                '_VIDEO_URL = "%s"' % local_video,
                code,
                count=1,
            )
        if n:
            code = new_code
            # <source type="video/mp4"> 要与实际文件一致，否则浏览器会跳过该源
            if mime == "video/webm":
                code = code.replace('type="video/mp4"', 'type="video/webm"')
        else:
            _log("未能定位 _VIDEO_URL 赋值，视频仍走线上地址")

    out = os.path.join(out_dir, "app_runtime.py")
    with open(out, "w", encoding="utf-8") as f:
        f.write(code)
    return out



def prepare_secrets(out_dir):
    """把 .streamlit/secrets.toml 放到运行时脚本同级目录。

    Streamlit 按 主脚本目录/.streamlit/secrets.toml 查找 secrets，而主脚本被
    我们改写到临时目录，所以必须把登录账号配置一起搬过去，否则 st.secrets
    读不到 [login]，页面会直接停在"尚未正确配置登录账号"。
    """
    src = os.path.join(res_dir(), ".streamlit", "secrets.toml")
    if not os.path.isfile(src):
        _log("未找到 .streamlit/secrets.toml，登录账号将无法读取")
        return None
    target_dir = os.path.join(out_dir, ".streamlit")
    try:
        os.makedirs(target_dir, exist_ok=True)
        dst = os.path.join(target_dir, "secrets.toml")
        if not (os.path.isfile(dst) and os.path.getsize(dst) == os.path.getsize(src)):
            shutil.copyfile(src, dst)
        return dst
    except Exception:
        _log("secrets.toml 复制失败:\n" + traceback.format_exc())
        return None


def resource_data_dir():
    """持久化资源目录：源码模式放在项目目录，exe 模式放在 exe 同级目录。"""
    base = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(base, "resources")
    os.makedirs(os.path.join(root, "uploads"), exist_ok=True)
    return root



def get_ffmpeg_exe():
    """获取随 imageio-ffmpeg 安装的跨平台 FFmpeg。"""
    env_path = os.environ.get("TWIN_FFMPEG")
    if env_path and os.path.isfile(env_path):
        return env_path
    base = os.path.dirname(os.path.abspath(sys.executable)) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    for candidate in (os.path.join(base, "ffmpeg.exe"), os.path.join(base, "ffmpeg")):
        if os.path.isfile(candidate):
            return candidate
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def transcode_video_for_webengine(source_path, target_path):
    """为 Qt WebEngine 生成 VP8/WebM 兼容副本，原始上传文件保留。"""
    ffmpeg = get_ffmpeg_exe()
    if not ffmpeg:
        raise RuntimeError("缺少视频转换组件，请运行 python -m pip install -r requirements.txt")
    common = [ffmpeg, "-y", "-i", source_path, "-map", "0:v:0", "-map", "0:a:0?"]
    attempts = [
        common + ["-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "5", "-crf", "32", "-b:v", "0", "-c:a", "libvorbis", "-q:a", "4", target_path],
        common + ["-c:v", "libvpx-vp9", "-deadline", "realtime", "-cpu-used", "5", "-crf", "34", "-b:v", "0", "-c:a", "libopus", "-b:a", "96k", target_path],
    ]
    errors = []
    for command in attempts:
        try:
            if os.path.exists(target_path):
                os.remove(target_path)
            result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=600, check=False)
            if result.returncode == 0 and os.path.isfile(target_path) and os.path.getsize(target_path) > 0:
                return target_path
            errors.append(result.stderr.decode("utf-8", errors="replace")[-1000:])
        except Exception as exc:
            errors.append(str(exc))
    raise RuntimeError("FFmpeg 视频转换失败：" + " | ".join(errors)[-1500:])



def make_resource_handler(root):
    metadata_path = os.path.join(root, "resources.json")
    upload_dir = os.path.join(root, "uploads")

    def load_items():
        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (OSError, ValueError):
            return []

    def save_items(items):
        temp = metadata_path + ".tmp"
        with open(temp, "w", encoding="utf-8") as f:
            json.dump(items, f, ensure_ascii=False, indent=2)
        os.replace(temp, metadata_path)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            _log("ResourceAPI " + (fmt % args))

        def send_json(self, status, payload):
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers_cors()
            self.end_headers()
            self.wfile.write(raw)

        def end_headers_cors(self):
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Classroom-Role")
            self.send_header("Access-Control-Allow-Private-Network", "true")

        def do_OPTIONS(self):
            self.send_response(204)
            self.end_headers_cors()
            self.end_headers()

        def do_GET(self):
            if self.path == "/api/resources":
                items = load_items()
                return self.send_json(200, {"items": [{k:v for k,v in x.items() if k != "stored_name"} for x in items]})
            if self.path.startswith("/api/resource/"):
                rid = self.path.rsplit("/", 1)[-1].split("?", 1)[0]
                item = next((x for x in load_items() if x.get("id") == rid), None)
                if not item:
                    return self.send_json(404, {"error": "资源不存在"})
                # 兼容修复前已经上传的 MP4：第一次点开时自动生成桌面播放副本。
                if item.get("ext", "").lower() in {"mp4", "mov", "m4v"} and not item.get("playback_stored_name"):
                    source = os.path.abspath(os.path.join(upload_dir, item.get("stored_name", "")))
                    generated = item.get("id", "video") + "_playback.webm"
                    target = os.path.join(upload_dir, generated)
                    if os.path.isfile(source):
                        try:
                            transcode_video_for_webengine(source, target)
                            item["playback_stored_name"] = generated
                            save_items([item if x.get("id") == rid else x for x in load_items()])
                        except Exception:
                            _log("Legacy video transcode failed:\\n" + traceback.format_exc())
                            return self.send_json(500, {"error": "旧视频兼容转换失败，请重新上传或检查 imageio-ffmpeg 安装。"})
                path = os.path.abspath(os.path.join(upload_dir, item.get("stored_name", "")))
                if os.path.dirname(path) != os.path.abspath(upload_dir) or not os.path.isfile(path):
                    return self.send_json(404, {"error": "资源文件不存在"})
                if item.get("playback_stored_name"):
                    playback_path = os.path.abspath(os.path.join(upload_dir, item["playback_stored_name"]))
                    if os.path.dirname(playback_path) == os.path.abspath(upload_dir) and os.path.isfile(playback_path):
                        path = playback_path
                mime = "video/webm" if path.lower().endswith(".webm") else (item.get("mime") or mimetypes.guess_type(item.get("name", ""))[0] or "application/octet-stream")
                try:
                    size = os.path.getsize(path)
                    range_header = self.headers.get("Range", "")
                    start, end, status = 0, max(0, size - 1), 200
                    if range_header.startswith("bytes="):
                        try:
                            spec = range_header[6:].split(",", 1)[0].strip()
                            left, right = spec.split("-", 1)
                            if left:
                                start = int(left)
                                end = min(end, int(right)) if right else end
                            elif right:
                                suffix = int(right)
                                start = max(0, size - suffix)
                            if start > end or start >= size:
                                self.send_response(416)
                                self.send_header("Content-Range", "bytes */%d" % size)
                                self.end_headers_cors()
                                self.end_headers()
                                return
                            status = 206
                        except (ValueError, TypeError):
                            start, end, status = 0, max(0, size - 1), 200
                    length = max(0, end - start + 1)
                    self.send_response(status)
                    self.send_header("Content-Type", mime)
                    self.send_header("Content-Length", str(length))
                    self.send_header("Content-Disposition", "inline; filename*=UTF-8''" + quote(item.get("name", "resource")))
                    self.send_header("Accept-Ranges", "bytes")
                    if status == 206:
                        self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers_cors()
                    self.end_headers()
                    with open(path, "rb") as f:
                        f.seek(start)
                        remaining = length
                        while remaining:
                            chunk = f.read(min(1024 * 1024, remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                except (OSError, BrokenPipeError):
                    pass
                return
            return self.send_json(404, {"error": "接口不存在"})

        def do_POST(self):
            if self.path != "/api/upload":
                return self.send_json(404, {"error": "接口不存在"})
            if self.headers.get("X-Classroom-Role") != "teacher":
                return self.send_json(403, {"error": "仅教师可以上传资源"})
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length <= 0 or length > 1024 * 1024 * 1024:
                return self.send_json(413, {"error": "文件为空或超过 1 GB 限制"})
            try:
                body = self.rfile.read(length)
                content_type = self.headers.get("Content-Type", "")
                msg = BytesParser(policy=email_policy).parsebytes(
                    ("Content-Type: " + content_type + "\r\nMIME-Version: 1.0\r\n\r\n").encode("utf-8") + body
                )
                fields, uploaded = {}, None
                for part in msg.iter_parts():
                    name = part.get_param("name", header="content-disposition")
                    filename = part.get_filename()
                    payload = part.get_payload(decode=True) or b""
                    if filename is not None:
                        uploaded = (filename, part.get_content_type(), payload)
                    elif name:
                        fields[name] = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
                if not uploaded:
                    return self.send_json(400, {"error": "没有收到上传文件"})
                filename, mime, payload = uploaded
                safe_name = os.path.basename(filename.replace("\\", "/")).strip() or "resource.bin"
                ext = os.path.splitext(safe_name)[1].lower()
                allowed = {".mp4", ".webm", ".mov", ".m4v", ".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx", ".txt", ".jpg", ".jpeg", ".png"}
                if ext not in allowed:
                    return self.send_json(415, {"error": "不支持该文件格式"})
                rid = "res_" + uuid.uuid4().hex
                stored = rid + ext
                original_path = os.path.join(upload_dir, stored)
                with open(original_path, "wb") as f:
                    f.write(payload)
                playback_stored = None
                if ext in {".mp4", ".mov", ".m4v"}:
                    playback_stored = rid + "_playback.webm"
                    try:
                        transcode_video_for_webengine(original_path, os.path.join(upload_dir, playback_stored))
                    except Exception:
                        _log("Video transcode failed:\\n" + traceback.format_exc())
                        try:
                            os.remove(original_path)
                        except OSError:
                            pass
                        return self.send_json(500, {"error":"桌面播放器兼容转换失败。请先运行 python -m pip install -r requirements.txt，重启程序后重新上传。"})
                size = len(payload)
                item = {"id":rid,"title":(fields.get("title") or safe_name).strip() or safe_name,"name":safe_name,"ext":ext.lstrip("."),"size":("%.2f MB"%(size/1048576)) if size>=1048576 else ("%d KB"%max(1,round(size/1024))),"bytes":size,"date":time.strftime("%Y-%m-%d %H:%M:%S"),"mime":mime or mimetypes.guess_type(safe_name)[0] or "application/octet-stream","stored_name":stored,"playback_stored_name":playback_stored}
                items = load_items();items.append(item);save_items(items)
                return self.send_json(201, {"ok":True,"item":{k:v for k,v in item.items() if k!="stored_name"}})
            except Exception as exc:
                _log("Resource upload failed: " + traceback.format_exc())
                return self.send_json(500, {"error":"保存上传文件失败："+str(exc)})

        def do_DELETE(self):
            if self.headers.get("X-Classroom-Role") != "teacher":
                return self.send_json(403, {"error": "仅教师可以删除资源"})
            rid = self.path.rsplit("/", 1)[-1].split("?", 1)[0]
            items = load_items()
            item = next((x for x in items if x.get("id") == rid), None)
            if not item:
                return self.send_json(404, {"error": "资源不存在"})
            try:
                path = os.path.join(upload_dir, item.get("stored_name", ""))
                if os.path.isfile(path):
                    os.remove(path)
                playback = os.path.join(upload_dir, item.get("playback_stored_name") or "")
                if os.path.isfile(playback):
                    os.remove(playback)
                save_items([x for x in items if x.get("id") != rid])
                return self.send_json(200, {"ok": True})
            except OSError as exc:
                return self.send_json(500, {"error": str(exc)})

    return Handler


def start_resource_server(port):
    root = resource_data_dir()
    server = ThreadingHTTPServer(("127.0.0.1", port), make_resource_handler(root))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    _log("Resource API started on 127.0.0.1:%d; data=%s" % (port, root))
    return server


def pick_port(start=8501, tries=20):
    for port in range(start, start + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    return start


def wait_port(port, timeout=60.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            time.sleep(0.25)
    return False


def run_streamlit(script, port, secrets_path=None):
    """在后台线程里跑 Streamlit 服务（同进程，打包后也能用）。"""
    _orig_signal = signal.signal

    def _safe_signal(sig, handler):
        try:
            return _orig_signal(sig, handler)
        except (ValueError, OSError):
            return None

    signal.signal = _safe_signal

    try:
        from streamlit.web import bootstrap

        flags = {
            "server.port": port,
            "server.address": "127.0.0.1",
            "server.headless": True,
            "server.fileWatcherType": "none",
            "server.enableStaticServing": True,
            "browser.gatherUsageStats": False,
            "global.developmentMode": False,
            "theme.base": "dark",
        }
        # 直接告诉 Streamlit secrets 在哪里。它默认只按 当前工作目录/主脚本目录
        # 去找 .streamlit\secrets.toml，打包后主脚本在临时目录，容易扑空，
        # 表现为页面报"尚未正确配置登录账号"。
        if secrets_path and os.path.isfile(secrets_path):
            flags["secrets.files"] = [secrets_path]
        bootstrap.load_config_options(flags)
        bootstrap.run(script, False, [], flags)
    except Exception:
        _log("Streamlit 启动失败:\n" + traceback.format_exc())


def main():
    # --noconsole 打包后 stdout/stderr 为 None，先重定向，避免 print 崩
    if getattr(sys, "frozen", False):
        log_path = os.path.join(tempfile.gettempdir(), "classroom_twin_app.log")
        try:
            stream = open(log_path, "a", encoding="utf-8", buffering=1)
        except Exception:
            stream = None
        if stream is not None:
            if sys.stdout is None:
                sys.stdout = stream
            if sys.stderr is None:
                sys.stderr = stream

    port = pick_port()
    try:
        resource_api_port = pick_port(start=port + 1, tries=30)
        resource_server = start_resource_server(resource_api_port)
        script = prepare_app(port, resource_api_port)
        secrets_path = prepare_secrets(os.path.dirname(script))
        _log("secrets=%s" % secrets_path)
    except Exception:
        _log("资源准备失败:\n" + traceback.format_exc())
        raise

    threading.Thread(
        target=run_streamlit, args=(script, port, secrets_path), daemon=True
    ).start()
    if not wait_port(port):
        _log("Streamlit 端口 %s 未就绪" % port)

    # Chromium flags 必须在首次导入 QtWebEngine 之前设置，否则启动参数不会生效。
    # 之前 setup_webengine_env() 放在 QtWebEngine 导入之后，导致显卡合成相关设置太晚。
    setup_webengine_env()

    from PyQt6.QtCore import Qt, QTimer, QUrl
    from PyQt6.QtGui import QAction, QColor, QFont, QKeySequence
    from PyQt6.QtWidgets import (
        QApplication,
        QLabel,
        QMainWindow,
        QStackedWidget,
        QVBoxLayout,
        QWidget,
    )
    from PyQt6.QtWebEngineCore import QWebEngineScript
    from PyQt6.QtWebEngineWidgets import QWebEngineView

    zoom = float(os.environ.get("TWIN_ZOOM", "1.0") or 1.0)
    BG = "#06121b"

    # Streamlit 前端默认是白底骨架屏，加载时会先白一下再变深色，看起来就是闪屏。
    # 在所有 frame（含 components 的 iframe）里强制深色底，消掉白帧。
    DARK_CSS = """
    html, body, #root, .stApp, [data-testid="stAppViewContainer"],
    [data-testid="stHeader"], [data-testid="stMain"] {
        background-color: %s !important;
    }
    """ % BG

    open_windows = []

    class PopupSafeView(QWebEngineView):
        """页面里 target=_blank 的链接（如"打开 / 下载教师上传资源"）转给系统默认
        程序打开，而不是在程序内部再弹一个空窗口显示接口 JSON。"""

        def createWindow(self, _type):
            view = QWebEngineView()

            def _open(url):
                try:
                    if url.isValid() and url.toString():
                        import webbrowser

                        webbrowser.open(url.toString())
                except Exception:
                    _log("打开外部链接失败:\n" + traceback.format_exc())
                finally:
                    view.deleteLater()

            view.urlChanged.connect(_open)
            return view

    class Window(QMainWindow):
        def __init__(self):
            super().__init__()
            self._started_at = time.time()
            open_windows.append(self)
            self.setWindowTitle(WINDOW_TITLE)
            self.resize(1500, 940)
            # 保留 Ctrl+N 新建窗口快捷键，但不显示顶部“窗口”菜单文字
            new_window_action = QAction("新建窗口", self)
            new_window_action.setShortcut(QKeySequence("Ctrl+N"))
            new_window_action.triggered.connect(self.open_new_window)
            self.addAction(new_window_action)
            # 窗口与页面都用深色底，避免 WebEngine 首帧刷白造成的闪屏
            self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            self.setStyleSheet("QMainWindow{background:%s;}" % BG)
            self.view = PopupSafeView(self)
            # 不要给 QWebEngineView 设 QWidget 样式表：它会把背景刷到
            # WebEngine 内部的绘制层上，在部分显卡上表现为整屏闪白。
            # 背景统一用 page().setBackgroundColor + 窗口样式表控制。
            self.view.page().setBackgroundColor(QColor(BG))
            # 视口按不透明绘制，少一层透明合成，弱显卡上明显更稳
            self.view.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)

            script = QWebEngineScript()
            script.setName("dark-bg")
            script.setSourceCode(
                "(function(){var css=%r;function apply(){if(!document.documentElement)return false;"
                "var s=document.getElementById('twin-dark-background');if(!s){s=document.createElement('style');"
                "s.id='twin-dark-background';s.textContent=css;document.documentElement.appendChild(s);}return true;}"
                "if(!apply()){var o=new MutationObserver(function(){if(apply())o.disconnect();});"
                "o.observe(document,{childList:true,subtree:true});}})();"
                % DARK_CSS
            )
            # 尽可能在页面创建早期注入深色背景，减少 Streamlit/iframe 白底首帧。
            script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
            script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
            script.setRunsOnSubFrames(True)
            self.view.page().scripts().insert(script)

            self.setCentralWidget(self.view)
            self._retry = 0
            self._probe = 0
            self._shown = True
            self.view.loadFinished.connect(self._on_load_finished)
            try:
                self.view.page().windowCloseRequested.connect(
                    lambda: _log("JS 调用 window.close() -> windowCloseRequested")
                )
            except Exception:
                pass
            try:
                self.view.renderProcessTerminated.connect(self._on_render_process_terminated)
            except Exception:
                pass
            self.view.load(QUrl("http://127.0.0.1:%d" % port))

        def _reveal(self):
            """窗口一开始就显示，深色底由页面样式兜住；这里只做收尾动作。"""
            _log("page ready (probe=%d)" % self._probe)
            try:
                self.view.setFocus()
            except Exception:
                pass

        def open_new_window(self):
            """在同一 Streamlit 服务和同一 Qt WebEngine 配置下新建一个登录窗口。"""
            child = Window()
            child.show()
            QTimer.singleShot(90000, child._reveal)

        def _on_render_process_terminated(self, status, exit_code):
            _log("Qt WebEngine renderer terminated: status=%s exit_code=%s" % (status, exit_code))
            # 记录渲染进程异常，延迟恢复页面；不把普通帧率波动误判为崩溃。
            if not getattr(self, "_closing", False):
                QTimer.singleShot(1200, self.view.reload)

        def _on_load_finished(self, ok):
            if ok:
                self.view.setZoomFactor(zoom)
                # 别用固定延时猜：慢机器上 Streamlit 首包要十几秒，
                # 提前显示就会看到空白页面反复重绘，也就是"一直在闪"。
                QTimer.singleShot(300, self._probe_ready)
                return
            # 只有真的没加载出来才重试，避免正常加载后再刷新一次导致闪屏
            if self._retry < 1:
                self._retry += 1
                QTimer.singleShot(2000, self.view.reload)

        def _probe_ready(self):
            """页面就绪后确认一次（仅记录，窗口早已显示）。"""
            self.view.page().runJavaScript(
                "(function(){return !!(document.querySelector('[data-testid=\"stAppViewContainer\"]')"
                "||document.querySelector('.stApp')||document.getElementById('root'));})()",
                self._after_probe,
            )

        def _after_probe(self, ready):
            self._probe += 1
            if ready:
                self._reveal()
            elif self._probe < 80:  # 最长约 40 秒
                QTimer.singleShot(500, self._probe_ready)

        def event(self, e):
            try:
                from PyQt6.QtCore import QEvent

                if e.type() in (
                    QEvent.Type.WindowActivate,
                    QEvent.Type.WindowDeactivate,
                    QEvent.Type.Close,
                    QEvent.Type.Hide,
                    QEvent.Type.WindowStateChange,
                ):
                    _log("window event: %s visible=%s" % (e.type(), self.isVisible()))
            except Exception:
                pass
            return super().event(e)

        def closeEvent(self, event):
            started = getattr(self, "_started_at", None) or time.time()
            age = time.time() - started
            _log(
                "closeEvent spontaneous=%s visible=%s age=%.1fs"
                % (getattr(event, "spontaneous", lambda: "?")(), self.isVisible(), age)
            )
            # 启动初期偶尔会收到来源不明的 WM_CLOSE（占位窗口/WebEngine 首帧
            # 切换时尤甚），窗口刚出来就自己关掉。这种情况下忽略前两次，用户
            # 主动点关闭或者启动满 20 秒后的关闭请求照常处理。
            if getattr(event, "spontaneous", lambda: False)() and age < 20:
                self._stray_close = getattr(self, "_stray_close", 0) + 1
                if self._stray_close <= 2:
                    _log("忽略启动初期的异常关闭请求 #%d" % self._stray_close)
                    event.ignore()
                    return
            self._closing = True
            event.accept()
            try:
                open_windows.remove(self)
            except ValueError:
                pass
            if not open_windows:
                os._exit(0)

    # Qt 要求高 DPI 策略必须在 QApplication 创建之前设置。
    try:
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    except Exception:
        pass
    app = QApplication(sys.argv)
    # 关掉占位窗口不等于退出程序：主窗口显示得比占位窗口晚，
    # 否则会误判"最后一个窗口已关闭"直接退出（表现为窗口没出来就闪退）。
    app.setQuitOnLastWindowClosed(False)

    win = Window()
    win.show()
    # 兜底：最长等 90 秒，之后无论如何把页面切出来（首次运行/杀毒扫描可能很慢）
    QTimer.singleShot(90000, win._reveal)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

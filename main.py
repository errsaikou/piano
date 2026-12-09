import ctypes
from ctypes import wintypes
import json
import os
import threading
import time
import webview


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCORES_DIR = os.path.join(BASE_DIR, "曲谱")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

VK_LBUTTON = 0x01
GA_ROOT = 2
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_ASYNCWINDOWPOS = 0x4000
VALID_RESIZE_DIRS = {
    "left", "right", "top", "bottom",
    "top-left", "top-right", "bottom-left", "bottom-right",
}


class PianoApi:
    """暴露给前端 JS 的本地曲谱与配置读写接口"""

    def __init__(self):
        self._window = None
        self._resizing = False

    def _get_root_hwnd(self):
        user32 = ctypes.windll.user32
        hwnd = None
        if self._window is not None and getattr(self._window, "native", None) is not None:
            handle = getattr(self._window.native, "Handle", None)
            if handle is not None:
                hwnd = int(handle.ToInt64()) if hasattr(handle, "ToInt64") else int(handle)
        if not hwnd:
            hwnd = user32.GetForegroundWindow()
        if hwnd:
            root = user32.GetAncestor(hwnd, GA_ROOT)
            if root:
                hwnd = root
        return hwnd

    def start_resize(self, direction):
        """通过 Windows GetCursorPos + SetWindowPos 实现无边框窗口任意方向丝滑缩放"""
        direction = str(direction)
        if direction not in VALID_RESIZE_DIRS or self._resizing:
            return {"ok": False}

        user32 = ctypes.windll.user32
        hwnd = self._get_root_hwnd()
        if not hwnd:
            return {"ok": False}

        rect = wintypes.RECT()
        start_pt = wintypes.POINT()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return {"ok": False}
        if not user32.GetCursorPos(ctypes.byref(start_pt)):
            return {"ok": False}

        self._resizing = True
        start_left, start_top, start_right, start_bottom = rect.left, rect.top, rect.right, rect.bottom
        start_x, start_y = start_pt.x, start_pt.y
        min_w, min_h = 320, 400

        def _resize_loop():
            try:
                cur_pt = wintypes.POINT()
                last_bounds = (start_left, start_top, start_right - start_left, start_bottom - start_top)
                while user32.GetAsyncKeyState(VK_LBUTTON) & 0x8000:
                    if not user32.GetCursorPos(ctypes.byref(cur_pt)):
                        break
                    dx = cur_pt.x - start_x
                    dy = cur_pt.y - start_y

                    left, top, right, bottom = start_left, start_top, start_right, start_bottom
                    if "left" in direction:
                        left = min(start_left + dx, start_right - min_w)
                    if "right" in direction:
                        right = max(start_right + dx, start_left + min_w)
                    if "top" in direction:
                        top = min(start_top + dy, start_bottom - min_h)
                    if "bottom" in direction:
                        bottom = max(start_bottom + dy, start_top + min_h)

                    bounds = (left, top, right - left, bottom - top)
                    if bounds != last_bounds:
                        user32.SetWindowPos(
                            hwnd, 0, bounds[0], bounds[1], bounds[2], bounds[3],
                            SWP_NOZORDER | SWP_NOACTIVATE | SWP_ASYNCWINDOWPOS
                        )
                        last_bounds = bounds
                    time.sleep(0.008)
            finally:
                self._resizing = False

        threading.Thread(target=_resize_loop, daemon=True).start()
        return {"ok": True}

    def load_settings(self):
        """从本地 settings.json 读取用户配置（缩放、透明度、主题）"""
        if not os.path.isfile(SETTINGS_FILE):
            return {}
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def save_settings(self, settings):
        """将用户配置保存到本地 settings.json"""
        if not isinstance(settings, dict):
            return {"ok": False, "error": "invalid settings"}
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False, indent=2)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def list_scores(self):
        """扫描同级目录 曲谱/ 下的所有 .json 曲谱文件"""
        if not os.path.isdir(SCORES_DIR):
            os.makedirs(SCORES_DIR, exist_ok=True)
            return []

        results = []
        for fname in sorted(os.listdir(SCORES_DIR)):
            if not fname.lower().endswith(".json") or fname.lower() == "index.json":
                continue
            fpath = os.path.join(SCORES_DIR, fname)
            if not os.path.isfile(fpath):
                continue
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                name = data.get("name") or os.path.splitext(fname)[0]
                results.append({
                    "file": fname,
                    "name": name,
                    "timeSignature": data.get("timeSignature", "4/4"),
                    "keySignature": data.get("keySignature", 0),
                    "measureCount": len(data.get("measures", []))
                })
            except Exception as e:
                results.append({
                    "file": fname,
                    "name": f"{os.path.splitext(fname)[0]} (解析失败)",
                    "error": str(e)
                })
        return results

    def load_score(self, filename):
        """读取指定曲谱 JSON 内容"""
        safe_name = os.path.basename(filename)
        fpath = os.path.join(SCORES_DIR, safe_name)
        if not os.path.isfile(fpath):
            return {"error": f"找不到曲谱文件: {safe_name}"}
        try:
            with open(fpath, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            return {"error": f"读取或解析 JSON 失败: {e}"}


if __name__ == "__main__":
    api = PianoApi()
    # 无边框窗口加载本地 index.html
    window = webview.create_window(
        title="piano",          # 窗口标题（无边框时不显示）
        url="index.html",       # 你的 HTML 文件路径
        width=400,              # 初始宽度
        height=850,             # 初始高度
        min_size=(320, 400),    # 最小宽高，避免拖太小找不到窗口
        frameless=True,         # 关键：无边框
        resizable=True,         # 允许缩放窗口
        transparent=True,       # 允许窗口背景透明，实现半透明悬浮效果
        easy_drag=False,        # 禁用 pywebview 默认的全局拖拽，改用 CSS 进行精细化控制
        js_api=api              # 注入曲谱读取与窗口缩放 API
    )
    api._window = window

    webview.start()

import json
import os
import webview


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCORES_DIR = os.path.join(BASE_DIR, "曲谱")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")


class PianoApi:
    """暴露给前端 JS 的本地曲谱与配置读写接口"""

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
    # 无边框窗口加载本地 index.html
    webview.create_window(
        title="piano",          # 窗口标题（无边框时不显示）
        url="index.html",       # 你的 HTML 文件路径
        width=400,              # 初始宽度
        height=850,             # 初始高度
        frameless=True,         # 关键：无边框
        resizable=True,         # 允许缩放窗口
        transparent=True,       # 允许窗口背景透明，实现半透明悬浮效果
        easy_drag=False,        # 禁用 pywebview 默认的全局拖拽，改用 CSS 进行精细化控制
        js_api=PianoApi()       # 注入曲谱读取 API
    )

    webview.start()

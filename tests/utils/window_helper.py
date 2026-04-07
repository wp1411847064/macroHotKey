"""
窗口操作工具
用于查找、激活、操作 Windows 窗口
"""

import time
import win32gui
import win32con
import win32api
from typing import Optional, Callable, List, Tuple
import ctypes
from ctypes import wintypes


class WindowHelper:
    """Windows 窗口操作辅助类"""

    # 常用窗口类名
    CLASS_NOTEPAD = "Notepad"
    CLASS_NOTEPAD_PP = "Notepad++"
    CLASS_TERMINAL = "CASCADIA_HOSTING_WINDOW_CLASS"
    CLASS_VSCODE = "Chrome_WidgetWin_1"
    CLASS_CMD = "ConsoleWindowClass"

    @staticmethod
    def find_window(window_text: str = None, window_class: str = None) -> Optional[int]:
        """
        查找窗口句柄

        Args:
            window_text: 窗口标题文本
            window_class: 窗口类名

        Returns:
            窗口句柄，未找到返回 None
        """
        try:
            if window_class and window_text:
                hwnd = win32gui.FindWindow(window_class, window_text)
            elif window_class:
                hwnd = win32gui.FindWindow(window_class, None)
            elif window_text:
                hwnd = win32gui.FindWindow(None, window_text)
            else:
                return None

            return hwnd if hwnd != 0 else None
        except Exception:
            return None

    @staticmethod
    def find_windows_by_text(text: str) -> List[int]:
        """通过标题文本模糊查找所有匹配窗口"""
        results = []

        def callback(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if text.lower() in title.lower():
                    results.append(hwnd)
            return True

        win32gui.EnumWindows(callback, None)
        return results

    @staticmethod
    def find_macro_menu_windows() -> List[int]:
        """精确查找宏菜单窗口，避免匹配到包含 'Macro' 文本的其他窗口"""
        results = []

        def callback(hwnd, extra):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                if title == "MacroHotkey Macro Menu":
                    results.append(hwnd)
            return True

        win32gui.EnumWindows(callback, None)
        return results

    @staticmethod
    def wait_for_window(
        predicate: Callable[[int], bool],
        timeout: float = 5.0,
        interval: float = 0.1
    ) -> Optional[int]:
        """
        等待窗口出现

        Args:
            predicate: 窗口匹配函数
            timeout: 超时时间（秒）
            interval: 检查间隔（秒）

        Returns:
            窗口句柄，超时返回 None
        """
        start_time = time.time()
        while time.time() - start_time < timeout:
            def callback(hwnd, extra):
                if predicate(hwnd):
                    extra.append(hwnd)
                    return False  # 停止枚举
                return True

            results = []
            try:
                win32gui.EnumWindows(callback, results)
            except Exception:
                pass

            if results:
                return results[0]

            time.sleep(interval)

        return None

    @staticmethod
    def wait_for_window_by_title(
        title: str,
        timeout: float = 5.0,
        exact_match: bool = False
    ) -> Optional[int]:
        """等待指定标题的窗口出现"""
        def predicate(hwnd):
            window_text = win32gui.GetWindowText(hwnd)
            if exact_match:
                return window_text == title
            return title.lower() in window_text.lower()

        return WindowHelper.wait_for_window(predicate, timeout)

    @staticmethod
    def activate_window(hwnd: int) -> bool:
        """
        激活窗口（设为前台窗口）

        Args:
            hwnd: 窗口句柄

        Returns:
            是否成功
        """
        try:
            if not win32gui.IsWindow(hwnd):
                return False

            # 如果窗口最小化，恢复它
            if win32gui.IsIconic(hwnd):
                win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

            # 将窗口带到前台
            win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception as e:
            print(f"[警告] 激活窗口失败: {e}")
            return False

    @staticmethod
    def get_foreground_window() -> int:
        """获取当前前台窗口句柄"""
        return win32gui.GetForegroundWindow()

    @staticmethod
    def is_window_visible(hwnd: int) -> bool:
        """检查窗口是否可见"""
        try:
            return win32gui.IsWindowVisible(hwnd) != 0
        except Exception:
            return False

    @staticmethod
    def get_window_rect(hwnd: int) -> Optional[Tuple[int, int, int, int]]:
        """
        获取窗口矩形区域

        Returns:
            (left, top, right, bottom) 或 None
        """
        try:
            return win32gui.GetWindowRect(hwnd)
        except Exception:
            return None

    @staticmethod
    def get_window_size(hwnd: int) -> Optional[Tuple[int, int]]:
        """获取窗口大小 (width, height)"""
        rect = WindowHelper.get_window_rect(hwnd)
        if rect:
            return (rect[2] - rect[0], rect[3] - rect[1])
        return None

    @staticmethod
    def get_window_pos(hwnd: int) -> Optional[Tuple[int, int]]:
        """获取窗口位置 (x, y)"""
        rect = WindowHelper.get_window_rect(hwnd)
        if rect:
            return (rect[0], rect[1])
        return None

    @staticmethod
    def get_window_text(hwnd: int) -> str:
        """获取窗口标题文本"""
        try:
            return win32gui.GetWindowText(hwnd)
        except Exception:
            return ""

    @staticmethod
    def get_window_class(hwnd: int) -> str:
        """获取窗口类名"""
        try:
            return win32gui.GetClassName(hwnd)
        except Exception:
            return ""

    @staticmethod
    def get_window_style(hwnd: int) -> int:
        """获取窗口样式"""
        try:
            return win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
        except Exception:
            return 0

    @staticmethod
    def get_window_ex_style(hwnd: int) -> int:
        """获取窗口扩展样式"""
        try:
            return win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        except Exception:
            return 0

    @staticmethod
    def is_topmost(hwnd: int) -> bool:
        """检查窗口是否为置顶状态"""
        ex_style = WindowHelper.get_window_ex_style(hwnd)
        return (ex_style & win32con.WS_EX_TOPMOST) != 0

    @staticmethod
    def close_window(hwnd: int) -> bool:
        """关闭窗口"""
        try:
            win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
            return True
        except Exception:
            return False

    @staticmethod
    def close_notepad_window(hwnd: int) -> bool:
        """关闭记事本窗口，自动处理保存确认弹窗（不保存）"""
        if not WindowHelper.close_window(hwnd):
            return False

        # Windows 11 Notepad 的保存确认弹窗通常是 #32770 类名
        def predicate(h):
            if not win32gui.IsWindowVisible(h):
                return False
            title = WindowHelper.get_window_text(h)
            cls = win32gui.GetClassName(h)
            return ("#32770" in cls or "Notepad" in cls) and (
                "记事本" in title or "Notepad" in title or
                "Save" in title or "保存" in title
            )

        dlg = WindowHelper.wait_for_window(predicate, timeout=2.0)
        if dlg:
            WindowHelper.activate_window(dlg)
            time.sleep(0.1)
            # 发送 N 键选择 "不保存(N)" / "Don't Save"
            win32api.keybd_event(0x4E, 0, 0, 0)
            time.sleep(0.05)
            win32api.keybd_event(0x4E, 0, win32con.KEYEVENTF_KEYUP, 0)
            time.sleep(0.2)
        return True

    @staticmethod
    def create_notepad_window() -> int:
        """创建记事本窗口并返回句柄"""
        try:
            import subprocess
            subprocess.Popen(['notepad.exe'])
            time.sleep(1.0)

            # 先尝试通过标题查找
            hwnd = WindowHelper.wait_for_window_by_title("无标题", timeout=3.0)
            if hwnd:
                return hwnd

            # 备用：通过窗口类名查找 Notepad
            def predicate(hwnd):
                return win32gui.GetClassName(hwnd) == "Notepad" and win32gui.IsWindowVisible(hwnd)

            hwnd = WindowHelper.wait_for_window(predicate, timeout=3.0)
            return hwnd if hwnd else 0
        except Exception as e:
            print(f"[错误] 创建记事本窗口失败: {e}")
            return 0

    @staticmethod
    def get_window_content(hwnd: int) -> str:
        """
        获取窗口内容（文本）
        注意：这只能获取支持标准文本获取的控件内容
        """
        try:
            # 尝试获取编辑框内容
            edit_hwnd = win32gui.FindWindowEx(hwnd, 0, "Edit", None)
            if edit_hwnd:
                text_len = win32gui.SendMessage(edit_hwnd, win32con.WM_GETTEXTLENGTH, 0, 0)
                if text_len > 0:
                    # 使用 create_unicode_buffer 替代 PyMakeBuffer
                    import ctypes
                    buffer = ctypes.create_unicode_buffer(text_len + 1)
                    win32gui.SendMessage(edit_hwnd, win32con.WM_GETTEXT, text_len + 1, buffer)
                    return buffer.value
            return ""
        except Exception:
            return ""

    @staticmethod
    def enum_child_windows(hwnd: int) -> List[int]:
        """枚举所有子窗口"""
        children = []

        def callback(child_hwnd, extra):
            children.append(child_hwnd)
            return True

        win32gui.EnumChildWindows(hwnd, callback, None)
        return children

    @staticmethod
    def get_monitor_info() -> List[dict]:
        """获取所有显示器信息"""
        monitors = []

        for hmonitor, hdc, rect in win32api.EnumDisplayMonitors():
            info = {
                'handle': hmonitor,
                'rect': rect,
                'width': rect[2] - rect[0],
                'height': rect[3] - rect[1],
                'center_x': (rect[0] + rect[2]) // 2,
                'center_y': (rect[1] + rect[3]) // 2,
            }
            monitors.append(info)

        return monitors

    @staticmethod
    def get_cursor_pos() -> Tuple[int, int]:
        """获取鼠标光标位置"""
        return win32api.GetCursorPos()

    @staticmethod
    def set_cursor_pos(x: int, y: int):
        """设置鼠标光标位置"""
        win32api.SetCursorPos((x, y))

    @staticmethod
    def is_window_active(hwnd: int) -> bool:
        """检查窗口是否为当前活动窗口"""
        return WindowHelper.get_foreground_window() == hwnd

    @staticmethod
    def get_process_id(hwnd: int) -> Optional[int]:
        """获取窗口所属进程 ID"""
        try:
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            return pid
        except Exception:
            return None

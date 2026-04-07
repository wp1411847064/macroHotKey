"""
输入模拟工具
用于模拟键盘输入和组合键
"""

import time
import win32api
import win32gui
from typing import List, Tuple, Optional
import ctypes
from ctypes import wintypes

# SendInput API for reliable hotkey simulation
user32 = ctypes.windll.user32
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("ki", KEYBDINPUT),
    ]


def _send_input_keyboard(vk_code: int, flags: int = 0):
    """使用 SendInput 发送键盘事件"""
    inp = INPUT()
    inp.type = INPUT_KEYBOARD
    inp.ki = KEYBDINPUT(vk_code, 0, flags, 0, 0)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))


class InputSimulator:
    """Windows 输入模拟器"""

    # 虚拟键码映射表
    VK_MAP = {
        # 数字键
        '0': 0x30, '1': 0x31, '2': 0x32, '3': 0x33, '4': 0x34,
        '5': 0x35, '6': 0x36, '7': 0x37, '8': 0x38, '9': 0x39,

        # 字母键
        'a': 0x41, 'b': 0x42, 'c': 0x43, 'd': 0x44, 'e': 0x45,
        'f': 0x46, 'g': 0x47, 'h': 0x48, 'i': 0x49, 'j': 0x4A,
        'k': 0x4B, 'l': 0x4C, 'm': 0x4D, 'n': 0x4E, 'o': 0x4F,
        'p': 0x50, 'q': 0x51, 'r': 0x52, 's': 0x53, 't': 0x54,
        'u': 0x55, 'v': 0x56, 'w': 0x57, 'x': 0x58, 'y': 0x59,
        'z': 0x5A,

        # 功能键
        'f1': 0x70, 'f2': 0x71, 'f3': 0x72, 'f4': 0x73, 'f5': 0x74,
        'f6': 0x75, 'f7': 0x76, 'f8': 0x77, 'f9': 0x78, 'f10': 0x79,
        'f11': 0x7A, 'f12': 0x7B,

        # 控制键
        'enter': 0x0D,
        'return': 0x0D,
        'esc': 0x1B,
        'escape': 0x1B,
        'tab': 0x09,
        'space': 0x20,
        'backspace': 0x08,
        'delete': 0x2E,
        'insert': 0x2D,
        'home': 0x24,
        'end': 0x23,
        'pageup': 0x21,
        'pagedown': 0x22,

        # 方向键
        'left': 0x25,
        'up': 0x26,
        'right': 0x27,
        'down': 0x28,

        # 修饰键
        'shift': 0x10,
        'ctrl': 0x11,
        'control': 0x11,
        'alt': 0x12,
        'menu': 0x12,
        'lshift': 0xA0,
        'rshift': 0xA1,
        'lctrl': 0xA2,
        'rctrl': 0xA3,
        'lalt': 0xA4,
        'ralt': 0xA5,

        # 特殊符号
        'plus': 0xBB,      # +
        'minus': 0xBD,     # -
        'comma': 0xBC,     # ,
        'period': 0xBE,    # .
        'slash': 0xBF,     # /
        'semicolon': 0xBA, # ;
        'quote': 0xDE,     # '
        'lbracket': 0xDB,  # [
        'rbracket': 0xDD,  # ]
        'backslash': 0xDC, # \
        'grave': 0xC0,     # `
    }

    # 测试自动化消息常量（与 src/ui.ahk 中的 TEST_MENU_MSG 对应）
    TEST_MENU_MSG = 0x8000  # WM_APP
    TEST_TRAY_MSG = 0x8001  # 托盘菜单测试消息

    @classmethod
    def _find_menu_hwnd(cls, visible_only: bool = True) -> Optional[int]:
        """查找 AHK 宏菜单窗口句柄"""
        try:
            # 优先通过完整 ASCII 标题精确查找（避免中文编码问题）
            hwnd = win32gui.FindWindow(None, "MacroHotkey Macro Menu")
            if hwnd:
                if not visible_only or win32gui.IsWindowVisible(hwnd):
                    return hwnd
            # 备选：查找包含 "Macro" 的窗口
            def enum_callback(hwnd, results):
                if not visible_only or win32gui.IsWindowVisible(hwnd):
                    text = win32gui.GetWindowText(hwnd)
                    if "Macro" in text:
                        results.append(hwnd)
                return True
            results = []
            win32gui.EnumWindows(enum_callback, results)
            return results[0] if results else None
        except Exception:
            return None

    @classmethod
    def _post_menu_message(cls, wparam: int) -> bool:
        """向 AHK 宏菜单发送测试消息"""
        hwnd = cls._find_menu_hwnd()
        if not hwnd:
            return False
        try:
            ctypes.windll.user32.PostMessageW(hwnd, cls.TEST_MENU_MSG, wparam, 0)
            return True
        except Exception:
            return False

    @classmethod
    def _post_tray_message(cls, wparam: int) -> int:
        """向 AHK 主窗口发送托盘测试消息，返回结果"""
        try:
            # 查找 AHK 脚本的主窗口（隐藏窗口）
            def enum_callback(hwnd, results):
                class_name = win32gui.GetClassName(hwnd)
                if class_name == "AutoHotkey":
                    results.append(hwnd)
                return True
            results = []
            win32gui.EnumWindows(enum_callback, results)
            if not results:
                return -1
            # 使用第一个找到的 AutoHotkey 主窗口
            hwnd = results[0]
            # 使用 SendMessageTimeoutW 防止消息处理异常时无限阻塞
            SMTO_ABORTIFHUNG = 0x0002
            SMTO_BLOCK = 0x0001
            result = wintypes.LPARAM()
            ret = ctypes.windll.user32.SendMessageTimeoutW(
                hwnd, cls.TEST_TRAY_MSG, wparam, 0,
                SMTO_ABORTIFHUNG | SMTO_BLOCK, 3000, ctypes.byref(result)
            )
            if ret == 0:
                return -2  # 超时
            return result.value
        except Exception:
            return -1

    @classmethod
    def send_key(cls, key: str, interval: float = 0.05):
        """
        发送单个按键

        Args:
            key: 按键名称
            interval: 按键间隔
        """
        key = key.lower()
        vk_code = cls.VK_MAP.get(key, 0)

        if vk_code == 0:
            # 尝试直接获取字符的虚拟键码
            if len(key) == 1:
                vk_code = win32api.VkKeyScan(key)
                if vk_code != -1:
                    vk_code = vk_code & 0xFF

        if vk_code == 0:
            raise ValueError(f"未知的按键: {key}")

        # 发送按键按下
        _send_input_keyboard(vk_code, 0)
        time.sleep(interval)
        # 发送按键释放
        _send_input_keyboard(vk_code, KEYEVENTF_KEYUP)
        time.sleep(interval)

    @classmethod
    def send_hotkey(cls, *keys: str, interval: float = 0.05):
        """
        发送组合键

        Args:
            keys: 按键序列，如 'ctrl', 'c'
            interval: 按键间隔
        """
        # 按下所有键
        key_codes = []
        for key in keys:
            key = key.lower()
            vk_code = cls.VK_MAP.get(key, 0)
            if vk_code == 0:
                raise ValueError(f"未知的按键: {key}")
            key_codes.append(vk_code)

        # 依次按下
        for code in key_codes:
            _send_input_keyboard(code, 0)
            time.sleep(interval)

        # 逆序释放
        for code in reversed(key_codes):
            _send_input_keyboard(code, KEYEVENTF_KEYUP)
            time.sleep(interval)

    @classmethod
    def send_number(cls, num: int):
        """
        发送数字键（1-9 对应 1-9，0 对应 0）

        Args:
            num: 数字 0-9
        """
        # 如果 AHK 宏菜单可见，通过测试消息直接触发（避免 SendInput 无法触发 hook hotkey）
        if cls._post_menu_message(num if num != 0 else 10):
            return

        key = str(num)
        cls.send_key(key)

    @classmethod
    def send_text(cls, text: str, interval: float = 0.01):
        """
        发送文本字符串

        Args:
            text: 要发送的文本
            interval: 字符间隔
        """
        for char in text:
            if char == ' ':
                cls.send_key('space', interval)
            elif char.isalnum():
                cls.send_key(char, interval)
            elif char in cls.VK_MAP:
                cls.send_key(char, interval)
            else:
                # 尝试使用 VkKeyScan
                vk_code = win32api.VkKeyScan(char)
                if vk_code != -1:
                    vk = vk_code & 0xFF
                    shift_state = (vk_code >> 8) & 0xFF

                    if shift_state & 1:  # Shift
                        _send_input_keyboard(0x10, 0)

                    _send_input_keyboard(vk, 0)
                    time.sleep(interval)
                    _send_input_keyboard(vk, KEYEVENTF_KEYUP)
                    time.sleep(interval)

                    if shift_state & 1:
                        _send_input_keyboard(0x10, KEYEVENTF_KEYUP)
                        time.sleep(interval)

    @classmethod
    def send_special_key(cls, key_name: str, interval: float = 0.05):
        """
        发送特殊键（AHK 格式）

        Args:
            key_name: 特殊键名称，如 'Enter', 'Tab', 'Backspace'
            interval: 按键间隔
        """
        key_map = {
            'enter': 'enter', 'return': 'enter',
            'tab': 'tab',
            'space': 'space',
            'backspace': 'backspace', 'bs': 'backspace',
            'delete': 'delete', 'del': 'delete',
            'insert': 'insert', 'ins': 'insert',
            'home': 'home',
            'end': 'end',
            'pageup': 'pageup', 'pgup': 'pageup',
            'pagedown': 'pagedown', 'pgdn': 'pagedown',
            'up': 'up', 'down': 'down', 'left': 'left', 'right': 'right',
            'esc': 'esc', 'escape': 'esc',
        }

        key = key_map.get(key_name.lower(), key_name.lower())
        cls.send_key(key, interval)

    @classmethod
    def send_sequence(cls, sequence: List[str], interval: float = 0.1):
        """
        发送按键序列

        Args:
            sequence: 按键名称列表
            interval: 按键间隔
        """
        for key in sequence:
            cls.send_key(key, interval)

    @classmethod
    def alt_m(cls):
        """发送 Alt+M 组合键（唤出菜单）"""
        # 优先通过测试消息直接触发（避免 SendInput 无法触发 hook hotkey）
        hwnd = cls._find_menu_hwnd(visible_only=False)
        if hwnd:
            try:
                ctypes.windll.user32.PostMessageW(hwnd, cls.TEST_MENU_MSG, 99, 0)
                return
            except Exception:
                pass
        cls.send_hotkey('alt', 'm')

    @classmethod
    def esc(cls):
        """发送 ESC 键"""
        # 优先通过测试消息关闭 AHK 宏菜单
        if cls._post_menu_message(0):
            return
        cls.send_key('esc')

    @classmethod
    def press_key(cls, key: str):
        """按住某个键（不释放）"""
        vk_code = cls.VK_MAP.get(key.lower(), 0)
        if vk_code:
            _send_input_keyboard(vk_code, 0)

    @classmethod
    def release_key(cls, key: str):
        """释放某个键"""
        vk_code = cls.VK_MAP.get(key.lower(), 0)
        if vk_code:
            _send_input_keyboard(vk_code, KEYEVENTF_KEYUP)


class InputRecorder:
    """输入记录器（用于调试）"""

    def __init__(self):
        self.events = []

    def record_key(self, key: str, action: str = 'press'):
        """记录按键事件"""
        self.events.append({
            'time': time.time(),
            'key': key,
            'action': action
        })

    def get_events(self) -> List[dict]:
        """获取所有记录的事件"""
        return self.events

    def clear(self):
        """清空记录"""
        self.events = []

    def replay(self, simulator: InputSimulator = None):
        """重放记录的事件"""
        if not simulator:
            simulator = InputSimulator()

        for event in self.events:
            key = event['key']
            action = event['action']

            if action == 'press':
                simulator.send_key(key)
            elif action == 'hotkey':
                # 解析组合键
                keys = key.split('+')
                simulator.send_hotkey(*keys)

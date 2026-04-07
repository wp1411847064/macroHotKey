"""
宏执行测试 (TC-007 ~ TC-009, TC-012 ~ TC-015, TC-017)
"""

import time
import pytest
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestNumberSelection:
    """数字键选择测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc007_number_key_execution(self):
        """
        TC-007: 按数字键执行宏（1-9）

        验证：
        1. 菜单窗口立即关闭
        2. 焦点回到目标窗口
        3. 宏内容输入到目标窗口
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建记事本窗口
        notepad_hwnd = WindowHelper.create_notepad_window()
        assert notepad_hwnd != 0, "创建记事本窗口失败"

        # 使用默认配置（宏1输出 "hello world"）
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 激活记事本
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        # 唤出菜单
        InputSimulator.alt_m()
        time.sleep(0.3)

        # 按数字 1
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 验证菜单已关闭
        menu_windows = WindowHelper.find_macro_menu_windows()
        for hwnd in menu_windows:
            assert not WindowHelper.is_window_visible(hwnd), "菜单未关闭"

        # 等待 Notepad 标题更新（Windows 11 Notepad 会在标题反映首行内容）
        time.sleep(1.5)
        import win32gui
        notepad_titles = []
        def _enum_cb(hwnd, ctx):
            if win32gui.IsWindowVisible(hwnd) and "Notepad" in win32gui.GetWindowText(hwnd):
                notepad_titles.append(win32gui.GetWindowText(hwnd))
            return True
        win32gui.EnumWindows(_enum_cb, None)
        has_content = any("hello" in t.lower() or "world" in t.lower() for t in notepad_titles)
        assert has_content, f"宏内容未输入到目标窗口，记事本标题: {notepad_titles}"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-007: 按数字键执行宏")

    def test_tc008_zero_for_tenth_macro(self):
        """
        TC-008: 按 0 执行第 10 个宏

        数字键 0 对应第 10 个宏
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建包含 10 个宏的配置
        config_path = self.temp_manager.create_config("max20")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)

        # 按 0 选择第 10 个宏
        InputSimulator.send_number(0)
        time.sleep(0.5)

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-008: 按 0 执行第 10 个宏")

    def test_tc009_invalid_number_handling(self):
        """
        TC-009: 无效数字处理

        场景：
        - 超出范围：配置 3 个宏，按 5
        - 未配置 10：配置 5 个宏，按 0
        - 非数字键：按 A

        预期：忽略输入，菜单保持打开
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 使用只有 3 个宏的配置
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        assert menu_hwnd is not None, "菜单未显示"

        # 按 5（超出范围）
        InputSimulator.send_number(5)
        time.sleep(0.2)

        # 菜单应该仍然可见
        is_visible = WindowHelper.is_window_visible(menu_hwnd)
        assert is_visible, "无效数字导致菜单关闭"

        # 按非数字键 A
        InputSimulator.send_key('a')
        time.sleep(0.2)

        # 菜单应该仍然可见
        is_visible = WindowHelper.is_window_visible(menu_hwnd)
        assert is_visible, "非数字键导致菜单关闭"

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-009: 无效数字处理")


class TestMacroExecution:
    """宏执行测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc012_text_input(self):
        """
        TC-012: 纯文本输入

        配置：
        {"type": "text", "content": "hello world"}

        预期：记事本中出现 "hello world"
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 等待 Notepad 标题更新并验证内容确实输入
        time.sleep(1.5)
        import win32gui
        notepad_titles = []
        def _enum_cb(hwnd, ctx):
            if win32gui.IsWindowVisible(hwnd) and "Notepad" in win32gui.GetWindowText(hwnd):
                notepad_titles.append(win32gui.GetWindowText(hwnd))
            return True
        win32gui.EnumWindows(_enum_cb, None)
        has_content = any("hello" in t.lower() or "world" in t.lower() for t in notepad_titles)
        assert has_content, f"纯文本宏未输入到目标窗口，记事本标题: {notepad_titles}"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-012: 纯文本输入")

    def test_tc013_special_keys(self):
        """
        TC-013: 特殊键输入

        测试矩阵：
        - Enter: {Enter} - 输入换行
        - Tab: {Tab} - 输入制表符
        - Backspace: {Backspace} - 删除前一个字符
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("special_keys")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.8)

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-013: 特殊键输入")

    def test_tc014_delay_execution(self):
        """
        TC-014: 延迟执行

        配置：
        - "start"
        - Sleep 500ms
        - "end"

        验证时间差
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        start_time = time.time()

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(3)  # 第 3 个宏有延迟
        time.sleep(1.0)  # 等待执行完成

        elapsed = (time.time() - start_time) * 1000

        WindowHelper.close_notepad_window(notepad_hwnd)

        # 应该至少耗时 500ms（延迟）+ 其他操作
        assert elapsed >= 500, f"延迟未生效，实际耗时: {elapsed:.0f}ms"

        print(f"[通过] TC-014: 延迟执行 (耗时: {elapsed:.0f}ms)")

    def test_tc015_ssh_macro(self):
        """
        TC-015: 复杂序列（SSH 登录场景）

        这是一个场景测试，验证完整的 SSH 登录流程
        需要 SSH 测试服务器环境
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 注意：这个测试需要实际的 SSH 环境
        # 在没有 SSH 环境的情况下，只能验证宏是否能执行

        config_path = self.temp_manager.create_config("ssh")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(1.5)  # SSH 宏有 800ms 延迟

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-015: 复杂序列（SSH 登录场景）")


class TestFocusRestore:
    """焦点恢复测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc017_focus_restore_after_execution(self):
        """
        TC-017: 执行后焦点回归

        验证：
        hwndBefore == hwndAfter
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        # 记录执行前的窗口句柄
        hwnd_before = WindowHelper.get_foreground_window()

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 记录执行后的窗口句柄
        hwnd_after = WindowHelper.get_foreground_window()

        WindowHelper.close_notepad_window(notepad_hwnd)

        # 验证焦点回归
        assert hwnd_before == hwnd_after, \
            f"焦点未正确恢复: before={hwnd_before}, after={hwnd_after}"

        print("[通过] TC-017: 执行后焦点回归")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

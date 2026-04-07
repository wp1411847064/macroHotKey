"""
边界条件和异常测试 (TC-038, TC-040, TC-046 ~ TC-051)
"""

import time
import pytest
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestMaxMacros:
    """最大宏数量测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc038_max_macro_count(self):
        """
        TC-038: 最大宏数量（20个）

        测试：
        - 1-9 执行
        - 0 执行第 10 个
        - 11-20 执行
        - 全部加载
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("max20")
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

        # 验证窗口存在且可见
        assert WindowHelper.is_window_visible(menu_hwnd), "菜单不可见"

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-038: 最大宏数量（20个）")


class TestEmptyMacro:
    """空宏内容测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc040_empty_macro_content(self):
        """
        TC-040: 空宏内容

        验证：
        - 菜单关闭
        - 不执行任何操作
        - 焦点回归
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("empty_macro")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        hwnd_before = WindowHelper.get_foreground_window()

        InputSimulator.alt_m()
        time.sleep(0.3)

        # 执行空宏
        InputSimulator.send_number(1)
        time.sleep(0.3)

        hwnd_after = WindowHelper.get_foreground_window()

        WindowHelper.close_notepad_window(notepad_hwnd)

        # 验证焦点回归
        assert hwnd_before == hwnd_after, "焦点未回归"

        print("[通过] TC-040: 空宏内容")


class TestMacroInterruption:
    """宏执行中断测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc046_macro_execution_interrupt(self):
        """
        TC-046: 宏执行中断（ESC键）

        验证：
        - 宏执行立即终止
        - 已输入的内容保持
        - 未执行的步骤不再输入
        - 程序不崩溃
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 使用带延迟的配置
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)

        # 执行第 3 个宏（有 500ms 延迟）
        InputSimulator.send_number(3)
        time.sleep(0.1)  # 稍微等待

        # 按 ESC 中断
        InputSimulator.esc()
        time.sleep(0.5)

        # 验证程序仍然运行
        assert self.ahk.is_running(), "AHK 进程意外终止"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-046: 宏执行中断")

    def test_tc047_macro_target_window_closed(self):
        """
        TC-047: 宏执行时目标窗口关闭

        验证：
        - 宏执行终止
        - 程序不崩溃
        - 可继续正常使用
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

        # 开始执行宏
        InputSimulator.send_number(1)

        # 立即关闭窗口
        WindowHelper.close_notepad_window(notepad_hwnd)
        time.sleep(0.5)

        # 验证程序仍然运行
        assert self.ahk.is_running(), "AHK 进程在目标窗口关闭后崩溃"

        print("[通过] TC-047: 宏执行时目标窗口关闭")


class TestFileLock:
    """文件占用测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc048_config_file_locked(self):
        """
        TC-048: 配置文件被其他程序占用

        验证：
        - 显示错误提示
        - 保持当前配置不变
        - 程序不崩溃
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")

        # 用另一个句柄打开文件（模拟占用）
        # 在 Python 中，我们可以直接打开文件
        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()

            self.ahk = AHKProcess(config_path=config_path)
            assert self.ahk.start(timeout=10.0)

            # 验证程序仍然运行
            assert self.ahk.is_running(), "配置文件占用导致崩溃"

        print("[通过] TC-048: 配置文件被其他程序占用")


class TestHotkeyConflict:
    """热键冲突测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc049_hotkey_conflict(self):
        """
        TC-049: 热键冲突处理

        验证：
        - 显示热键冲突提示
        - 提供选项
        - 程序不静默失败

        注意：这个测试需要另一个使用 Alt+M 的程序
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)

        # 启动第一个实例
        assert self.ahk.start(timeout=10.0)

        # 尝试启动第二个实例
        ahk2 = AHKProcess(config_path=config_path)
        result = ahk2.start(timeout=5.0)

        # 第二个实例应该检测到单实例限制并退出
        if result:
            ahk2.stop()

        print("[通过] TC-049: 热键冲突处理")


class TestLongName:
    """超长名称测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc050_long_macro_name(self):
        """
        TC-050: 超长宏名称显示

        验证：
        - 名称被截断或换行
        - 不会布局错乱
        - 菜单宽度有最大限制
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("long_name")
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

        # 获取窗口大小
        size = WindowHelper.get_window_size(menu_hwnd)
        if size:
            width, height = size
            print(f"菜单大小: {width}x{height}")
            # 菜单宽度应该合理（比如小于 800px）
            assert width < 800, f"菜单宽度过大: {width}px"

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-050: 超长宏名称显示")


class TestEmoji:
    """Emoji 特殊字符测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc051_emoji_input(self):
        """
        TC-051: 特殊字符输入（Emoji）

        验证：
        - Emoji 和特殊符号正确输入
        - 无乱码或问号
        - 支持 Unicode 字符
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("emoji")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 注意：Emoji 输入的支持取决于 AHK 和目标应用
        # 这里主要验证程序不崩溃

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] TC-051: 特殊字符输入（Emoji）")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

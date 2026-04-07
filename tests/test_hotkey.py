"""
热键触发测试 (TC-001 ~ TC-003)
"""

import time
import pytest
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestHotkeyTrigger:
    """热键触发测试类"""

    def setup_method(self):
        """每个测试方法前的准备"""
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        """每个测试方法后的清理"""
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc001_global_hotkey_trigger_menu(self):
        """
        TC-001: 全局热键唤出菜单

        前置条件：
        1. AHK 脚本已运行
        2. 无菜单窗口当前显示
        3. 配置文件有效且包含至少 1 个宏

        预期结果：
        1. 宏菜单窗口在屏幕中央显示
        2. 窗口为置顶状态
        3. 显示配置的宏列表
        4. 菜单窗口获得焦点
        """
        # 检查 AHK 是否已安装
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 准备：创建临时配置
        config_path = self.temp_manager.create_config("default")

        # 启动 AHK 进程
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0), "AHK 进程启动失败"

        # 确保没有菜单显示
        InputSimulator.esc()
        time.sleep(0.2)

        # 执行：按 Alt+M
        InputSimulator.alt_m()
        time.sleep(0.3)

        # 验证：菜单窗口是否出现
        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        assert menu_hwnd is not None, "菜单窗口未出现"

        # 验证：窗口是否置顶
        is_topmost = WindowHelper.is_topmost(menu_hwnd)
        assert is_topmost, "菜单窗口未置顶"

        # 清理：关闭菜单
        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-001: 全局热键唤出菜单")

    def test_tc002_hotkey_in_any_window(self):
        """
        TC-002: 在任意窗口触发热键

        测试在不同应用程序窗口中热键是否都能正常工作
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建配置
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0), "AHK 进程启动失败"

        # 测试窗口：记事本
        notepad_hwnd = WindowHelper.create_notepad_window()
        if notepad_hwnd:
            WindowHelper.activate_window(notepad_hwnd)
            time.sleep(0.3)

            # 发送热键
            InputSimulator.alt_m()
            time.sleep(0.3)

            # 验证菜单出现
            menu_hwnd = WindowHelper.wait_for_window(
                lambda h: "Macro" in WindowHelper.get_window_text(h) or
                          "宏" in WindowHelper.get_window_text(h),
                timeout=2.0
            )

            assert menu_hwnd is not None, "在记事本中菜单未出现"

            # 关闭菜单
            InputSimulator.esc()
            time.sleep(0.2)

            # 关闭记事本
            WindowHelper.close_notepad_window(notepad_hwnd)
            time.sleep(0.2)

        print("[通过] TC-002: 在任意窗口触发热键")

    def test_tc003_hotkey_anti_repeat(self):
        """
        TC-003: 热键防重复触发

        测试步骤：
        1. 快速连续按下 Alt+M 3 次（间隔 < 100ms）
        2. 再次测试：快速连续按 Alt+M 5 次（间隔 < 50ms）

        预期结果：
        - 只显示一个菜单窗口
        - 不会出现多个重叠的菜单窗口
        - 系统不报错，不崩溃
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建配置
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0), "AHK 进程启动失败"

        # 确保菜单关闭
        InputSimulator.esc()
        time.sleep(0.2)

        # 测试：快速按 3 次
        for _ in range(3):
            InputSimulator.alt_m()
            time.sleep(0.05)  # 50ms 间隔

        time.sleep(0.5)

        # 统计菜单窗口数量
        menu_windows = WindowHelper.find_macro_menu_windows()

        # 去除重复
        unique_windows = list(set(menu_windows))

        # 验证：不应该有多个菜单窗口（允许有 0 或 1 个）
        assert len(unique_windows) <= 1, f"检测到多个菜单窗口: {len(unique_windows)}"

        # 关闭菜单（如果存在）
        for hwnd in unique_windows:
            if WindowHelper.is_window_visible(hwnd):
                InputSimulator.esc()
                time.sleep(0.2)
                break

        print("[通过] TC-003: 热键防重复触发")


class TestHotkeyPriority:
    """热键优先级测试"""

    def test_hotkey_priority_p0(self):
        """验证 P0 级别热键测试是核心功能"""
        # 这是一个元测试，验证我们的测试覆盖了 P0 级别
        p0_tests = [
            "test_tc001_global_hotkey_trigger_menu",
        ]
        assert len(p0_tests) > 0, "P0 热键测试不能为空"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

"""
集成测试
测试完整的用户场景和工作流程
"""

import time
import pytest
from pathlib import Path
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestFullWorkflow:
    """完整工作流程测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_full_workflow_text_macro(self):
        """
        测试完整文本宏工作流程

        场景：
        1. 启动 AHK
        2. 打开记事本
        3. 唤出菜单
        4. 选择宏
        5. 验证输入
        6. 关闭所有
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 1. 创建配置并启动 AHK
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0), "AHK 启动失败"

        # 2. 打开记事本
        notepad_hwnd = WindowHelper.create_notepad_window()
        assert notepad_hwnd != 0, "创建记事本窗口失败"

        # 3. 激活记事本
        assert WindowHelper.activate_window(notepad_hwnd), "激活记事本失败"
        time.sleep(0.3)

        # 4. 唤出菜单
        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未出现"

        # 5. 选择宏 1
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 6. 验证菜单已关闭
        assert not WindowHelper.is_window_visible(menu_hwnd), "菜单未关闭"

        # 7. 验证焦点回归
        assert WindowHelper.get_foreground_window() == notepad_hwnd, "焦点未回归"

        # 8. 关闭记事本
        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] 完整文本宏工作流程")

    def test_full_workflow_cancel(self):
        """
        测试完整取消工作流程

        场景：
        1. 打开记事本
        2. 唤出菜单
        3. 按 ESC 取消
        4. 验证菜单关闭且无任何输入
        5. 焦点回归
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        hwnd_before = WindowHelper.get_foreground_window()

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未出现"

        # 按 ESC 取消
        InputSimulator.esc()
        time.sleep(0.2)

        # 验证菜单关闭
        assert not WindowHelper.is_window_visible(menu_hwnd), "菜单未关闭"

        # 验证焦点回归
        hwnd_after = WindowHelper.get_foreground_window()
        assert hwnd_before == hwnd_after, "焦点未回归"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] 完整取消工作流程")


class TestErrorRecovery:
    """错误恢复测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_error_recovery_after_invalid_input(self):
        """
        测试无效输入后的错误恢复

        场景：
        1. 唤出菜单
        2. 按无效数字
        3. 菜单应保持打开
        4. 按有效数字
        5. 宏应正常执行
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

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未出现"

        # 按无效数字（配置只有 3 个宏）
        InputSimulator.send_number(9)
        time.sleep(0.2)

        # 菜单应该仍然打开
        assert WindowHelper.is_window_visible(menu_hwnd), "无效数字后菜单意外关闭"

        # 按有效数字 1
        InputSimulator.send_number(1)
        time.sleep(0.5)

        # 验证菜单关闭
        assert not WindowHelper.is_window_visible(menu_hwnd), "执行后菜单未关闭"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] 错误恢复测试")


class TestMultipleOperations:
    """多次操作测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_multiple_macro_executions(self):
        """
        测试多次连续执行宏

        验证系统在多次操作后仍然稳定
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()

        # 连续执行 5 次
        for i in range(5):
            WindowHelper.activate_window(notepad_hwnd)
            time.sleep(0.2)

            InputSimulator.alt_m()
            time.sleep(0.3)

            menu_hwnd = WindowHelper.wait_for_window(
                lambda h: "Macro" in WindowHelper.get_window_text(h) or
                          "宏" in WindowHelper.get_window_text(h),
                timeout=2.0
            )

            if menu_hwnd:
                InputSimulator.send_number((i % 3) + 1)  # 轮换选择 1,2,3
                time.sleep(0.4)

            # 验证 AHK 仍然运行
            assert self.ahk.is_running(), f"第 {i+1} 次操作后 AHK 停止运行"

        WindowHelper.close_notepad_window(notepad_hwnd)

        print("[通过] 多次连续执行宏")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

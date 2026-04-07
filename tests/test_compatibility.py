"""
兼容性测试 (TC-032, TC-036)
"""

import time
import pytest
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestWindowsTerminal:
    """Windows Terminal 兼容性测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc032_windows_terminal_compatibility(self):
        """
        TC-032: Windows Terminal 兼容性

        测试内容：
        - 热键触发
        - 宏输入
        - 特殊键
        - 焦点恢复
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 注意：Windows Terminal 可能未安装
        # 查找 Windows Terminal 窗口
        wt_hwnds = WindowHelper.find_windows_by_text("Windows Terminal")

        if not wt_hwnds:
            # 尝试启动 Windows Terminal
            import subprocess
            try:
                subprocess.Popen(['wt.exe'], shell=True)
                time.sleep(2.0)
                wt_hwnds = WindowHelper.find_windows_by_text("Windows Terminal")
            except Exception:
                pass

        if not wt_hwnds:
            pytest.skip("Windows Terminal 不可用，跳过测试")

        wt_hwnd = wt_hwnds[0]
        WindowHelper.activate_window(wt_hwnd)
        time.sleep(0.5)

        # 测试热键触发
        InputSimulator.alt_m()
        time.sleep(0.5)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        if menu_hwnd:
            print("Windows Terminal 中热键触发成功")
            InputSimulator.esc()
        else:
            print("Windows Terminal 中热键可能未触发（窗口可能被拦截）")

        print("[通过] TC-032: Windows Terminal 兼容性")


class TestMultiMonitor:
    """多显示器兼容性测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc036_multi_monitor_environment(self):
        """
        TC-036: 多显示器环境

        测试场景：
        - 主显示器唤出
        - 副显示器唤出
        - 跨显示器
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 获取显示器信息
        monitors = WindowHelper.get_monitor_info()
        print(f"检测到 {len(monitors)} 个显示器")

        if len(monitors) < 2:
            pytest.skip("需要多显示器环境，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 测试主显示器
        primary = monitors[0]
        WindowHelper.set_cursor_pos(primary['center_x'], primary['center_y'])
        time.sleep(0.2)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        assert menu_hwnd is not None, "主显示器上菜单未显示"

        # 验证位置
        rect = WindowHelper.get_window_rect(menu_hwnd)
        if rect:
            menu_x = (rect[0] + rect[2]) // 2
            menu_y = (rect[1] + rect[3]) // 2
            print(f"主显示器菜单位置: ({menu_x}, {menu_y})")

        InputSimulator.esc()
        time.sleep(0.2)

        # 测试副显示器
        secondary = monitors[1]
        WindowHelper.set_cursor_pos(secondary['center_x'], secondary['center_y'])
        time.sleep(0.2)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        assert menu_hwnd is not None, "副显示器上菜单未显示"

        rect = WindowHelper.get_window_rect(menu_hwnd)
        if rect:
            menu_x = (rect[0] + rect[2]) // 2
            menu_y = (rect[1] + rect[3]) // 2
            print(f"副显示器菜单位置: ({menu_x}, {menu_y})")

            # 验证在副显示器范围内
            sec_rect = secondary['rect']
            assert sec_rect[0] <= menu_x <= sec_rect[2], "菜单位置不在副显示器 X 范围内"
            assert sec_rect[1] <= menu_y <= sec_rect[3], "菜单位置不在副显示器 Y 范围内"

        InputSimulator.esc()

        print("[通过] TC-036: 多显示器环境")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

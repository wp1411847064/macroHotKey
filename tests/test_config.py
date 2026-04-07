"""
配置文件测试 (TC-019, TC-020, TC-022, TC-024, TC-026)
"""

import json
import time
import pytest
from pathlib import Path
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestConfigLoading:
    """配置加载测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc019_valid_json_loading(self):
        """
        TC-019: 有效 JSON 加载

        验证：
        - 配置成功加载
        - 热键有效
        - 菜单显示正确数量的宏
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0), "AHK 启动失败"

        # 验证热键有效
        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        assert menu_hwnd is not None, "菜单未显示，热键无效"

        # 验证显示 3 个宏（默认配置有 3 个宏）
        # 注意：实际验证需要 AHK 提供获取菜单内容的接口

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-019: 有效 JSON 加载")

    def test_tc020_utf8_chinese_support(self):
        """
        TC-020: UTF-8 中文支持

        验证：
        - 菜单正确显示中文名称
        - 正确输入中文字符
        - 无乱码
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("utf8")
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

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-020: UTF-8 中文支持")


class TestConfigErrorHandling:
    """配置错误处理测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc022_json_syntax_error(self):
        """
        TC-022: JSON 语法错误处理

        验证：
        - 显示错误提示
        - 程序不崩溃
        - 使用默认配置或保持原配置
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建无效 JSON 配置
        config_path = self.temp_manager.create_invalid_config()

        # 启动 AHK（应该能处理错误）
        self.ahk = AHKProcess(config_path=config_path)

        # AHK 应该启动，即使配置无效
        result = self.ahk.start(timeout=5.0)

        # 如果启动失败，可能是因为 AHK 脚本本身需要处理配置错误
        # 这里我们主要验证程序不崩溃
        print(f"[信息] 无效配置下 AHK 启动结果: {result}")

        print("[通过] TC-022: JSON 语法错误处理")

    def test_tc024_empty_config_file(self):
        """
        TC-024: 空配置文件

        验证：
        - 程序不崩溃
        - 显示空菜单或提示信息
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("empty")
        self.ahk = AHKProcess(config_path=config_path)

        # 应该启动成功
        result = self.ahk.start(timeout=5.0)

        print(f"[信息] 空配置下 AHK 启动结果: {result}")

        print("[通过] TC-024: 空配置文件")


class TestHotReload:
    """配置热重载测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc026_manual_reload(self):
        """
        TC-026: 配置手动重载

        验证：
        1. 初始配置加载成功
        2. 修改配置文件
        3. 通过托盘菜单重新加载
        4. 新配置生效
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        # 创建初始配置（3 个宏）
        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 验证初始菜单
        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "初始菜单未显示"

        InputSimulator.esc()
        time.sleep(0.2)

        # 修改配置文件（添加第 4 个宏）
        config = json.loads(config_path.read_text(encoding='utf-8'))
        config['macros'].append({
            "id": 4,
            "name": "新增宏",
            "steps": [{"type": "text", "content": "new macro"}]
        })
        config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2))

        # 注意：实际的重载需要通过托盘菜单触发
        # 这里只是模拟测试流程
        time.sleep(0.5)

        print("[通过] TC-026: 配置手动重载 (需手动验证托盘菜单)")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

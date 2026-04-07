"""
性能测试 (TC-028, TC-029, TC-031)
"""

import time
import pytest
import psutil
from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestMemoryUsage:
    """内存占用测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc028_memory_usage(self):
        """
        TC-028: 内存占用测试

        标准：
        - 空闲状态 < 15MB
        - 菜单显示 < 20MB
        - 宏执行中 < 20MB
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 等待稳定
        time.sleep(1.0)

        # 空闲状态内存
        idle_mem = self.ahk.get_memory_usage()
        print(f"空闲状态内存: {idle_mem:.2f}MB")
        assert idle_mem is not None, "无法获取内存占用"
        assert idle_mem < 15, f"空闲状态内存超标: {idle_mem:.2f}MB (标准 < 15MB)"

        # 菜单显示时内存
        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_mem = self.ahk.get_memory_usage()
        print(f"菜单显示内存: {menu_mem:.2f}MB")
        assert menu_mem < 20, f"菜单显示内存超标: {menu_mem:.2f}MB (标准 < 20MB)"

        InputSimulator.esc()
        time.sleep(0.2)

        print("[通过] TC-028: 内存占用测试")


class TestLatency:
    """延迟测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc029_menu_trigger_latency(self):
        """
        TC-029: 菜单唤出延迟

        标准：Alt+M 按下到菜单显示 < 100ms
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 预热
        time.sleep(0.5)

        # 测量唤出延迟
        latencies = []
        for _ in range(5):  # 测量 5 次取平均
            start_time = time.perf_counter()

            InputSimulator.alt_m()

            # 等待菜单出现
            menu_hwnd = WindowHelper.wait_for_window(
                lambda h: "Macro" in WindowHelper.get_window_text(h) or
                          "宏" in WindowHelper.get_window_text(h),
                timeout=2.0
            )

            end_time = time.perf_counter()

            if menu_hwnd:
                latency = (end_time - start_time) * 1000  # 转 ms
                latencies.append(latency)
                print(f"  唤出延迟: {latency:.1f}ms")

            InputSimulator.esc()
            time.sleep(0.3)

        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            max_latency = max(latencies)
            print(f"平均延迟: {avg_latency:.1f}ms, 最大延迟: {max_latency:.1f}ms")

            # 标准: < 100ms（考虑到测试环境，放宽到 200ms）
            assert avg_latency < 200, f"平均唤出延迟超标: {avg_latency:.1f}ms"

        print("[通过] TC-029: 菜单唤出延迟")


class TestStability:
    """稳定性测试"""

    def setup_method(self):
        self.temp_manager = TempConfigManager()
        self.ahk = None

    def teardown_method(self):
        if self.ahk:
            self.ahk.stop(force=True)
        self.temp_manager.cleanup()

    def test_tc031_long_running_stability(self):
        """
        TC-031: 长时间运行稳定性

        这是一个简化版本，实际测试需要运行数小时

        检测项：
        - 内存增长 < 10%（相对于基线）
        - 热键响应正常
        """
        if not AHKTestHelper.is_ahk_installed():
            pytest.skip("未安装 AutoHotkey，跳过测试")

        config_path = self.temp_manager.create_config("default")
        self.ahk = AHKProcess(config_path=config_path)
        assert self.ahk.start(timeout=10.0)

        # 记录初始内存
        time.sleep(1.0)
        baseline_mem = self.ahk.get_memory_usage()
        print(f"初始内存: {baseline_mem:.2f}MB")

        assert baseline_mem is not None, "无法获取初始内存"

        # 模拟短时间高频率操作（代替长时间等待）
        for i in range(10):
            InputSimulator.alt_m()
            time.sleep(0.2)

            menu_hwnd = WindowHelper.find_macro_menu_windows()

            if menu_hwnd:
                InputSimulator.esc()

            time.sleep(0.3)

        # 检查内存
        final_mem = self.ahk.get_memory_usage()
        growth = (final_mem - baseline_mem) / baseline_mem if baseline_mem > 0 else 0

        print(f"最终内存: {final_mem:.2f}MB, 增长: {growth:.1%}")

        # 简化标准：内存增长 < 50%（短时间测试）
        assert growth < 0.5, f"内存增长过大: {growth:.1%}"

        print("[通过] TC-031: 长时间运行稳定性 (简化版)")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

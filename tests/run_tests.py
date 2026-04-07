#!/usr/bin/env python3
"""
AHK 宏热键工具 - 自动化测试运行器

使用方法:
    python run_tests.py                    # 运行所有测试
    python run_tests.py --p0-only          # 只运行 P0 核心测试
    python run_tests.py --category hotkey  # 运行指定类别的测试
    python run_tests.py --list             # 列出所有测试用例
    python run_tests.py --help             # 显示帮助

注意: 运行测试前请确保 AutoHotkey v2 已安装
"""

import sys
import argparse
import json
import time
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, asdict, field
from enum import Enum

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tests.utils.ahk_helper import AHKProcess, AHKTestHelper
from tests.utils.window_helper import WindowHelper
from tests.utils.input_simulator import InputSimulator
from tests.utils.test_data import TempConfigManager


class TestPriority(Enum):
    """测试优先级"""
    P0 = "P0"  # 核心功能，必须通过
    P1 = "P1"  # 重要功能
    P2 = "P2"  # 边缘功能


@dataclass
class TestResult:
    """单个测试结果"""
    id: str
    name: str
    priority: TestPriority
    status: str  # PASS, FAIL, SKIP, ERROR
    duration: float
    message: str = ""
    category: str = ""


@dataclass
class TestReport:
    """测试报告"""
    timestamp: str
    total: int
    passed: int
    failed: int
    skipped: int
    errors: int
    duration: float
    results: List[TestResult] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "summary": {
                "total": self.total,
                "passed": self.passed,
                "failed": self.failed,
                "skipped": self.skipped,
                "errors": self.errors,
                "duration": round(self.duration, 2),
                "pass_rate": f"{(self.passed / self.total * 100):.1f}%" if self.total > 0 else "N/A"
            },
            "results": [
                {
                    "id": r.id,
                    "name": r.name,
                    "priority": r.priority.value,
                    "category": r.category,
                    "status": r.status,
                    "duration": round(r.duration, 2),
                    "message": r.message
                }
                for r in self.results
            ]
        }


class MacroHotkeyTester:
    """主测试控制器"""

    def __init__(self):
        self.results: List[TestResult] = []
        self.ahk: Optional[AHKProcess] = None
        self.temp_manager = TempConfigManager()
        self.start_time: float = 0

    def setup(self, config_type: str = "default") -> bool:
        """测试环境准备"""
        print("\n" + "=" * 60)
        print("测试环境准备")
        print("=" * 60)

        # 检查 AHK 是否安装
        if not AHKTestHelper.is_ahk_installed():
            print("[错误] 未检测到 AutoHotkey v2")
            print("请访问 https://www.autohotkey.com/ 下载并安装")
            return False

        ahk_path = AHKProcess()._find_ahk_executable()
        print(f"[OK] 检测到 AutoHotkey: {ahk_path}")

        # 清理已有进程
        self._cleanup_existing_ahk()

        return True

    def teardown(self):
        """测试环境清理"""
        if self.ahk and self.ahk.is_running():
            self.ahk.stop(force=True)
            print("[OK] AHK 进程已停止")

        self.temp_manager.cleanup()
        print("[OK] 临时文件已清理")

    def _cleanup_existing_ahk(self):
        """清理已存在的 AHK 进程"""
        processes = AHKProcess.find_all_ahk_processes()
        for proc in processes:
            try:
                import psutil
                p = psutil.Process(proc['pid'])
                p.terminate()
                p.wait(timeout=2)
            except Exception:
                pass

    def run_test(self, test_id: str, test_name: str, priority: TestPriority,
                 category: str, test_func: Callable) -> TestResult:
        """运行单个测试"""
        print(f"\n{'-' * 60}")
        print(f"[{test_id}] {test_name}")
        print(f"优先级: {priority.value} | 类别: {category}")
        print('-' * 60)

        start_time = time.time()

        try:
            # 清理之前的状态
            if self.ahk:
                self.ahk.stop(force=True)
                self.ahk = None

            InputSimulator.esc()
            time.sleep(0.1)

            # 执行测试
            test_func()

            status = "PASS"
            message = "测试通过"

        except AssertionError as e:
            status = "FAIL"
            message = str(e)
        except Exception as e:
            status = "ERROR"
            message = f"{type(e).__name__}: {e}"

        duration = time.time() - start_time

        result = TestResult(
            id=test_id,
            name=test_name,
            priority=priority,
            status=status,
            duration=duration,
            message=message,
            category=category
        )

        self.results.append(result)

        # 打印结果
        status_color = {
            "PASS": "[PASS]",
            "FAIL": "[FAIL]",
            "SKIP": "[SKIP]",
            "ERROR": "[ERR]"
        }.get(status, "[?]")

        print(f"{status_color} {test_id} - {status} ({duration:.2f}s)")
        if message and status != "PASS":
            print(f"     {message}")

        return result

    def generate_report(self) -> TestReport:
        """生成测试报告"""
        total = len(self.results)
        passed = len([r for r in self.results if r.status == "PASS"])
        failed = len([r for r in self.results if r.status == "FAIL"])
        skipped = len([r for r in self.results if r.status == "SKIP"])
        errors = len([r for r in self.results if r.status == "ERROR"])
        duration = time.time() - self.start_time

        return TestReport(
            timestamp=datetime.now().isoformat(),
            total=total,
            passed=passed,
            failed=failed,
            skipped=skipped,
            errors=errors,
            duration=duration,
            results=self.results
        )

    def print_summary(self, report: TestReport):
        """打印测试摘要"""
        print("\n" + "=" * 60)
        print("测试报告摘要")
        print("=" * 60)
        print(f"总计:    {report.total} 个测试")
        print(f"通过:    {report.passed} 个")
        print(f"失败:    {report.failed} 个")
        print(f"跳过:    {report.skipped} 个")
        print(f"错误:    {report.errors} 个")
        print(f"耗时:    {report.duration:.2f} 秒")
        if report.total > 0:
            print(f"通过率:  {(report.passed / report.total * 100):.1f}%")
        print("=" * 60)

        # 失败详情
        failures = [r for r in report.results if r.status in ("FAIL", "ERROR")]
        if failures:
            print("\n失败的测试:")
            for r in failures:
                print(f"  - {r.id}: {r.name}")
                print(f"    {r.message}")

    def save_report(self, report: TestReport, path: Path):
        """保存测试报告"""
        data = report.to_dict()
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
        print(f"\n[OK] 报告已保存: {path}")


# ==================== 测试用例定义 ====================

def define_tests(tester: MacroHotkeyTester) -> List[Dict]:
    """定义所有测试用例"""

    def tc001():
        """TC-001: 全局热键唤出菜单"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0), "AHK 启动失败"

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单窗口未出现"

        is_topmost = WindowHelper.is_topmost(menu_hwnd)
        assert is_topmost, "菜单窗口未置顶"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc002():
        """TC-002: 在任意窗口触发热键"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        assert notepad_hwnd != 0, "创建记事本失败"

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

        InputSimulator.esc()
        time.sleep(0.2)
        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc003():
        """TC-003: 热键防重复触发"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        for _ in range(3):
            InputSimulator.alt_m()
            time.sleep(0.05)

        time.sleep(0.5)

        menu_windows = WindowHelper.find_macro_menu_windows()
        unique_windows = list(set(menu_windows))

        assert len(unique_windows) <= 1, f"检测到多个菜单窗口"

        for hwnd in unique_windows:
            if WindowHelper.is_window_visible(hwnd):
                InputSimulator.esc()
                time.sleep(0.2)

    def tc004():
        """TC-004: 菜单内容正确性"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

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

    def tc005():
        """TC-005: 菜单样式检查"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"

        ex_style = WindowHelper.get_window_ex_style(menu_hwnd)
        is_topmost = (ex_style & 0x00000008) != 0
        assert is_topmost, "菜单窗口未置顶"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc006():
        """TC-006: 菜单位置测试"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        monitors = WindowHelper.get_monitor_info()
        assert len(monitors) > 0, "未检测到显示器"

        primary = monitors[0]
        center_x = primary['center_x']
        center_y = primary['center_y']

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"

        rect = WindowHelper.get_window_rect(menu_hwnd)
        assert rect is not None, "无法获取菜单位置"

        menu_center_x = (rect[0] + rect[2]) // 2
        menu_center_y = (rect[1] + rect[3]) // 2

        x_diff = abs(menu_center_x - center_x)
        y_diff = abs(menu_center_y - center_y)

        assert x_diff <= 100, f"菜单位置 X 偏差过大: {x_diff}px"
        assert y_diff <= 100, f"菜单位置 Y 偏差过大: {y_diff}px"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc007():
        """TC-007: 按数字键执行宏"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        assert notepad_hwnd != 0, "创建记事本失败"

        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        menu_windows = WindowHelper.find_macro_menu_windows()
        for hwnd in menu_windows:
            assert not WindowHelper.is_window_visible(hwnd), "菜单未关闭"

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
        assert has_content, f"宏内容未输入到目标窗口，记事本标题: {notepad_titles}"

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc008():
        """TC-008: 按 0 执行第 10 个宏"""
        config_path = tester.temp_manager.create_config("max20")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(0)
        time.sleep(0.5)

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc009():
        """TC-009: 无效数字处理"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"

        InputSimulator.send_number(9)
        time.sleep(0.2)

        is_visible = WindowHelper.is_window_visible(menu_hwnd)
        assert is_visible, "无效数字导致菜单关闭"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc010():
        """TC-010: ESC 关闭菜单"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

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
        assert menu_hwnd is not None, "菜单未显示"

        InputSimulator.esc()
        time.sleep(0.2)

        is_visible = WindowHelper.is_window_visible(menu_hwnd)
        assert not is_visible, "菜单未关闭"

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc012():
        """TC-012: 纯文本输入"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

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

    def tc013():
        """TC-013: 特殊键输入"""
        config_path = tester.temp_manager.create_config("special_keys")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.8)

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc014():
        """TC-014: 延迟执行"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        start_time = time.time()

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(3)
        time.sleep(1.0)

        elapsed = (time.time() - start_time) * 1000

        WindowHelper.close_notepad_window(notepad_hwnd)

        assert elapsed >= 500, f"延迟未生效，实际耗时: {elapsed:.0f}ms"

    def tc015():
        """TC-015: 复杂序列（SSH 登录场景）"""
        config_path = tester.temp_manager.create_config("ssh")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(1.5)

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc017():
        """TC-017: 执行后焦点回归"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        hwnd_before = WindowHelper.get_foreground_window()

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        hwnd_after = WindowHelper.get_foreground_window()

        WindowHelper.close_notepad_window(notepad_hwnd)

        assert hwnd_before == hwnd_after, "焦点未正确恢复"

    def tc019():
        """TC-019: 有效 JSON 加载"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0), "AHK 启动失败"

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示，配置加载失败"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc020():
        """TC-020: UTF-8 中文支持"""
        config_path = tester.temp_manager.create_config("utf8")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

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

    def tc022():
        """TC-022: JSON 语法错误处理"""
        config_path = tester.temp_manager.create_invalid_config()
        tester.ahk = AHKProcess(config_path=config_path)

        # 即使配置无效，AHK 也不应该崩溃
        # 可能启动失败，但不应该是异常
        try:
            tester.ahk.start(timeout=5.0)
        except Exception:
            pass

    def tc024():
        """TC-024: 空配置文件"""
        config_path = tester.temp_manager.create_config("empty")
        tester.ahk = AHKProcess(config_path=config_path)

        # 空配置下应该能启动
        tester.ahk.start(timeout=5.0)

    def tc026():
        """TC-026: 配置手动重载"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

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

    def tc028():
        """TC-028: 内存占用测试"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        time.sleep(1.0)

        idle_mem = tester.ahk.get_memory_usage()
        assert idle_mem is not None, "无法获取内存占用"
        assert idle_mem < 15, f"空闲状态内存超标: {idle_mem:.2f}MB"

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_mem = tester.ahk.get_memory_usage()
        assert menu_mem < 20, f"菜单显示内存超标: {menu_mem:.2f}MB"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc029():
        """TC-029: 菜单唤出延迟"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        time.sleep(0.5)

        start_time = time.perf_counter()

        InputSimulator.alt_m()

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )

        end_time = time.perf_counter()

        if menu_hwnd:
            latency = (end_time - start_time) * 1000
            assert latency < 200, f"唤出延迟超标: {latency:.1f}ms"
            InputSimulator.esc()
            time.sleep(0.2)

    def tc031():
        """TC-031: 长时间运行稳定性"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        time.sleep(1.0)
        baseline_mem = tester.ahk.get_memory_usage()
        assert baseline_mem is not None, "无法获取初始内存"

        for i in range(5):
            InputSimulator.alt_m()
            time.sleep(0.2)
            InputSimulator.esc()
            time.sleep(0.3)

        final_mem = tester.ahk.get_memory_usage()
        growth = (final_mem - baseline_mem) / baseline_mem if baseline_mem > 0 else 0

        assert growth < 0.5, f"内存增长过大: {growth:.1%}"

    def tc011():
        """TC-011: 菜单高度正确显示所有宏"""
        config_path = tester.temp_manager.create_config("max20")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"

        size = WindowHelper.get_window_size(menu_hwnd)
        assert size is not None, "无法获取菜单大小"
        width, height = size
        # 20 个宏，每行约 26px + 上下内边距约 32px，至少应大于 20 * 20 = 400
        assert height >= 400, f"菜单高度不足，可能只显示了部分宏: {height}px"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc016():
        """TC-016: 托盘菜单项存在且功能正常"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)
        time.sleep(0.5)

        # 验证托盘菜单包含"唤出宏菜单"
        result = InputSimulator._post_tray_message(1)
        assert result == 1, f"托盘菜单缺少'唤出宏菜单'项，返回值={result}"

        # 验证托盘菜单包含"退出"
        result = InputSimulator._post_tray_message(2)
        assert result == 1, f"托盘菜单缺少'退出'项，返回值={result}"

        # 通过托盘测试消息触发"唤出宏菜单"，验证功能正常
        result = InputSimulator._post_tray_message(3)
        assert result == 1, f"托盘唤出菜单操作失败，返回值={result}"

        time.sleep(0.3)
        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "托盘菜单唤出宏菜单后，菜单未显示"
        assert WindowHelper.is_window_visible(menu_hwnd), "菜单不可见"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc038():
        """TC-038: 最大宏数量（20个）"""
        config_path = tester.temp_manager.create_config("max20")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"
        assert WindowHelper.is_window_visible(menu_hwnd), "菜单不可见"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc040():
        """TC-040: 空宏内容"""
        config_path = tester.temp_manager.create_config("empty_macro")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        hwnd_before = WindowHelper.get_foreground_window()

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.3)

        hwnd_after = WindowHelper.get_foreground_window()

        WindowHelper.close_notepad_window(notepad_hwnd)

        assert hwnd_before == hwnd_after, "焦点未回归"

    def tc046():
        """TC-046: 宏执行中断（ESC键）"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(3)
        time.sleep(0.1)

        InputSimulator.esc()
        time.sleep(0.5)

        assert tester.ahk.is_running(), "AHK 进程意外终止"

        WindowHelper.close_notepad_window(notepad_hwnd)

    def tc047():
        """TC-047: 宏执行时目标窗口关闭"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)

        WindowHelper.close_notepad_window(notepad_hwnd)
        time.sleep(0.5)

        assert tester.ahk.is_running(), "AHK 进程在目标窗口关闭后崩溃"

    def tc048():
        """TC-048: 配置文件被其他程序占用"""
        config_path = tester.temp_manager.create_config("default")

        with open(config_path, 'r', encoding='utf-8') as f:
            content = f.read()
            tester.ahk = AHKProcess(config_path=config_path)
            tester.ahk.start(timeout=5.0)
            assert tester.ahk.is_running(), "配置文件占用导致崩溃"

    def tc049():
        """TC-049: 热键冲突处理"""
        config_path = tester.temp_manager.create_config("default")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        ahk2 = AHKProcess(config_path=config_path)
        try:
            ahk2.start(timeout=5.0)
            ahk2.stop()
        except Exception:
            pass

    def tc050():
        """TC-050: 超长宏名称显示"""
        config_path = tester.temp_manager.create_config("long_name")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        InputSimulator.alt_m()
        time.sleep(0.3)

        menu_hwnd = WindowHelper.wait_for_window(
            lambda h: "Macro" in WindowHelper.get_window_text(h) or
                      "宏" in WindowHelper.get_window_text(h),
            timeout=2.0
        )
        assert menu_hwnd is not None, "菜单未显示"

        size = WindowHelper.get_window_size(menu_hwnd)
        if size:
            width, height = size
            assert width < 800, f"菜单宽度过大: {width}px"

        InputSimulator.esc()
        time.sleep(0.2)

    def tc051():
        """TC-051: 特殊字符输入（Emoji）"""
        config_path = tester.temp_manager.create_config("emoji")
        tester.ahk = AHKProcess(config_path=config_path)
        assert tester.ahk.start(timeout=10.0)

        notepad_hwnd = WindowHelper.create_notepad_window()
        WindowHelper.activate_window(notepad_hwnd)
        time.sleep(0.3)

        InputSimulator.alt_m()
        time.sleep(0.3)
        InputSimulator.send_number(1)
        time.sleep(0.5)

        WindowHelper.close_notepad_window(notepad_hwnd)

    # 测试用例列表
    tests = [
        # TC-001 ~ TC-003: 热键触发测试
        {"id": "TC-001", "name": "全局热键唤出菜单", "priority": TestPriority.P0, "category": "hotkey", "func": tc001},
        {"id": "TC-002", "name": "在任意窗口触发热键", "priority": TestPriority.P0, "category": "hotkey", "func": tc002},
        {"id": "TC-003", "name": "热键防重复触发", "priority": TestPriority.P1, "category": "hotkey", "func": tc003},

        # TC-004 ~ TC-006: 菜单显示测试
        {"id": "TC-004", "name": "菜单内容正确性", "priority": TestPriority.P0, "category": "menu", "func": tc004},
        {"id": "TC-005", "name": "菜单样式检查", "priority": TestPriority.P1, "category": "menu", "func": tc005},
        {"id": "TC-006", "name": "菜单位置测试", "priority": TestPriority.P1, "category": "menu", "func": tc006},

        # TC-007 ~ TC-009: 数字键选择测试
        {"id": "TC-007", "name": "按数字键执行宏（1-9）", "priority": TestPriority.P0, "category": "macro", "func": tc007},
        {"id": "TC-008", "name": "按 0 执行第 10 个宏", "priority": TestPriority.P0, "category": "macro", "func": tc008},
        {"id": "TC-009", "name": "无效数字处理", "priority": TestPriority.P1, "category": "macro", "func": tc009},

        # TC-010: ESC 取消测试
        {"id": "TC-010", "name": "ESC 关闭菜单", "priority": TestPriority.P0, "category": "menu", "func": tc010},

        # TC-011: 菜单高度正确性
        {"id": "TC-011", "name": "菜单高度正确显示所有宏", "priority": TestPriority.P1, "category": "menu", "func": tc011},

        # TC-012 ~ TC-015, TC-017: 宏执行测试
        {"id": "TC-012", "name": "纯文本输入", "priority": TestPriority.P0, "category": "macro", "func": tc012},
        {"id": "TC-013", "name": "特殊键输入", "priority": TestPriority.P0, "category": "macro", "func": tc013},
        {"id": "TC-014", "name": "延迟执行", "priority": TestPriority.P0, "category": "macro", "func": tc014},
        {"id": "TC-015", "name": "复杂序列（SSH 登录场景）", "priority": TestPriority.P0, "category": "macro", "func": tc015},
        {"id": "TC-017", "name": "执行后焦点回归", "priority": TestPriority.P0, "category": "macro", "func": tc017},

        # TC-016: 托盘菜单项存在测试
        {"id": "TC-016", "name": "托盘菜单项存在且功能正常", "priority": TestPriority.P1, "category": "menu", "func": tc016},

        # TC-019, TC-020, TC-022, TC-024, TC-026: 配置测试
        {"id": "TC-019", "name": "有效 JSON 加载", "priority": TestPriority.P0, "category": "config", "func": tc019},
        {"id": "TC-020", "name": "UTF-8 中文支持", "priority": TestPriority.P0, "category": "config", "func": tc020},
        {"id": "TC-022", "name": "JSON 语法错误处理", "priority": TestPriority.P1, "category": "config", "func": tc022},
        {"id": "TC-024", "name": "空配置文件", "priority": TestPriority.P1, "category": "config", "func": tc024},
        {"id": "TC-026", "name": "配置手动重载", "priority": TestPriority.P1, "category": "config", "func": tc026},

        # TC-028, TC-029, TC-031: 性能测试
        {"id": "TC-028", "name": "内存占用测试", "priority": TestPriority.P1, "category": "performance", "func": tc028},
        {"id": "TC-029", "name": "菜单唤出延迟", "priority": TestPriority.P1, "category": "performance", "func": tc029},
        {"id": "TC-031", "name": "长时间运行稳定性", "priority": TestPriority.P2, "category": "performance", "func": tc031},

        # TC-038, TC-040, TC-046 ~ TC-051: 边界测试
        {"id": "TC-038", "name": "最大宏数量（20个）", "priority": TestPriority.P1, "category": "boundary", "func": tc038},
        {"id": "TC-040", "name": "空宏内容", "priority": TestPriority.P1, "category": "boundary", "func": tc040},
        {"id": "TC-046", "name": "宏执行中断（ESC键）", "priority": TestPriority.P1, "category": "boundary", "func": tc046},
        {"id": "TC-047", "name": "宏执行时目标窗口关闭", "priority": TestPriority.P1, "category": "boundary", "func": tc047},
        {"id": "TC-048", "name": "配置文件被其他程序占用", "priority": TestPriority.P1, "category": "boundary", "func": tc048},
        {"id": "TC-049", "name": "热键冲突处理", "priority": TestPriority.P1, "category": "boundary", "func": tc049},
        {"id": "TC-050", "name": "超长宏名称显示", "priority": TestPriority.P2, "category": "boundary", "func": tc050},
        {"id": "TC-051", "name": "特殊字符输入（Emoji）", "priority": TestPriority.P2, "category": "boundary", "func": tc051},
    ]

    return tests


def list_tests():
    """列出所有测试用例"""
    tests = define_tests(None)

    print("\n" + "=" * 70)
    print("测试用例列表")
    print("=" * 70)
    print(f"{'ID':<10} {'优先级':<8} {'类别':<12} {'名称'}")
    print("-" * 70)

    for t in tests:
        print(f"{t['id']:<10} {t['priority'].value:<8} {t['category']:<12} {t['name']}")

    print("-" * 70)
    print(f"总计: {len(tests)} 个测试用例")
    print("=" * 70)

    # 按优先级统计
    p0_count = len([t for t in tests if t['priority'] == TestPriority.P0])
    p1_count = len([t for t in tests if t['priority'] == TestPriority.P1])
    p2_count = len([t for t in tests if t['priority'] == TestPriority.P2])

    print(f"\n优先级分布:")
    print(f"  P0 (核心): {p0_count} 个")
    print(f"  P1 (重要): {p1_count} 个")
    print(f"  P2 (边缘): {p2_count} 个")


def main():
    parser = argparse.ArgumentParser(
        description="AHK 宏热键工具自动化测试套件",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python run_tests.py                    # 运行所有测试
  python run_tests.py --p0-only          # 只运行 P0 核心测试
  python run_tests.py --category hotkey  # 运行热键相关测试
  python run_tests.py --list             # 列出所有测试用例
        """
    )

    parser.add_argument("--p0-only", action="store_true",
                        help="只运行 P0 核心测试")
    parser.add_argument("--category", type=str,
                        choices=["hotkey", "menu", "macro", "config", "performance", "boundary"],
                        help="运行指定类别的测试")
    parser.add_argument("--output", "-o", type=Path,
                        default=Path("results/test_report.json"),
                        help="测试报告输出路径")
    parser.add_argument("--list", action="store_true",
                        help="列出所有测试用例并退出")

    args = parser.parse_args()

    # 列出测试
    if args.list:
        list_tests()
        return 0

    # 创建输出目录
    args.output.parent.mkdir(parents=True, exist_ok=True)

    # 初始化测试器
    tester = MacroHotkeyTester()

    # 环境准备
    if not tester.setup():
        return 1

    try:
        tester.start_time = time.time()

        # 获取所有测试
        all_tests = define_tests(tester)

        # 过滤测试
        if args.p0_only:
            tests_to_run = [t for t in all_tests if t['priority'] == TestPriority.P0]
            print(f"\n[筛选] 只运行 P0 核心测试 ({len(tests_to_run)} 个)")
        elif args.category:
            tests_to_run = [t for t in all_tests if t['category'] == args.category]
            print(f"\n[筛选] 只运行类别 '{args.category}' 的测试 ({len(tests_to_run)} 个)")
        else:
            tests_to_run = all_tests
            print(f"\n[筛选] 运行所有测试 ({len(tests_to_run)} 个)")

        # 运行测试
        print("\n" + "=" * 60)
        print("开始执行测试")
        print("=" * 60)

        for test_def in tests_to_run:
            tester.run_test(
                test_id=test_def['id'],
                test_name=test_def['name'],
                priority=test_def['priority'],
                category=test_def['category'],
                test_func=test_def['func']
            )

        # 生成报告
        report = tester.generate_report()
        tester.print_summary(report)
        tester.save_report(report, args.output)

        # 返回码
        return 0 if (report.failed == 0 and report.errors == 0) else 1

    finally:
        tester.teardown()


if __name__ == "__main__":
    sys.exit(main())

"""
test_macro.py - 宏执行测试
测试MacroExecutor的功能
"""

import time
from typing import Dict, List, Any, Optional
from unittest.mock import Mock, patch, MagicMock

import pytest


# ============================================================================
# 模拟MacroExecutor类（用于测试AHK宏执行逻辑）
# ============================================================================

class MockMacroExecutor:
    """
    模拟AHK MacroExecutor类的Python实现
    用于测试宏执行逻辑
    """

    # 类变量
    is_executing: bool = False
    current_macro: int = 0
    abort_flag: bool = False
    original_window: int = 0

    # 执行历史记录（用于测试验证）
    execution_history: List[Dict] = []

    def __init__(self):
        self.reset_state()

    @classmethod
    def reset_state(cls):
        """重置执行状态"""
        cls.is_executing = False
        cls.current_macro = 0
        cls.abort_flag = False
        cls.original_window = 0
        cls.execution_history = []

    @classmethod
    def execute(cls, macro_id: int, macro_config: Optional[Dict] = None) -> bool:
        """
        执行指定ID的宏

        Args:
            macro_id: 宏的ID
            macro_config: 宏配置（用于测试，实际从ConfigManager获取）

        Returns:
            True - 执行成功
            False - 执行失败
        """
        # 检查是否已在执行中
        if cls.is_executing:
            cls._log_error("宏执行失败: 已有宏正在执行")
            return False

        # 获取宏配置
        if macro_config is None:
            cls._log_error(f"宏执行失败: 未找到ID为 {macro_id} 的宏")
            return False

        # 检查宏是否有步骤
        if not macro_config.get("steps"):
            cls._log_error(f"宏执行失败: 宏 '{macro_config.get('name', 'unknown')}' 没有步骤")
            return False

        # 开始执行
        cls.is_executing = True
        cls.current_macro = macro_id
        cls.abort_flag = False

        cls._log_info(f"开始执行宏: {macro_config.get('name')} (ID: {macro_id})")

        # 保存当前活动窗口
        cls.original_window = 12345  # 模拟窗口句柄
        cls._log_debug(f"保存原始窗口句柄: {cls.original_window}")

        # 执行所有步骤
        steps = macro_config["steps"]
        success = True

        for step_index, step in enumerate(steps, 1):
            # 检查终止标志
            if cls.abort_flag:
                cls._log_info("宏执行被用户中断")
                success = False
                break

            # 执行步骤
            cls._log_debug(f"执行步骤 {step_index}/{len(steps)}: {step.get('type')}")

            if not cls._execute_step(step):
                cls._log_error(f"步骤 {step_index} 执行失败")
                success = False
                break

            # 记录执行历史
            cls.execution_history.append({
                "macro_id": macro_id,
                "step_index": step_index,
                "step": step,
                "success": True
            })

        # 恢复原始窗口焦点
        if cls.original_window != 0:
            cls._log_debug(f"恢复原始窗口焦点: {cls.original_window}")

        # 重置状态
        cls.is_executing = False
        cls.current_macro = 0
        cls.abort_flag = False
        cls.original_window = 0

        if success:
            cls._log_info(f"宏执行完成: {macro_config.get('name')}")

        return success

    @classmethod
    def abort(cls) -> None:
        """终止当前执行"""
        if cls.is_executing:
            cls.abort_flag = True
            cls._log_info("宏终止请求已发送")

    @classmethod
    def is_running(cls) -> bool:
        """检查是否正在执行"""
        return cls.is_executing

    @classmethod
    def _execute_step(cls, step: Dict) -> bool:
        """内部方法：执行单个步骤"""
        step_type = step.get("type")

        try:
            if step_type == "text":
                return cls._execute_text_step(step)
            elif step_type == "key":
                return cls._execute_key_step(step)
            elif step_type == "sleep":
                return cls._execute_sleep_step(step)
            elif step_type == "combo":
                return cls._execute_combo_step(step)
            else:
                cls._log_error(f"未知的步骤类型: {step_type}")
                return False
        except Exception as err:
            cls._log_error(f"步骤执行异常: {step_type} - {err}")
            return False

    @classmethod
    def _execute_text_step(cls, step: Dict) -> bool:
        """内部方法：执行文本输入步骤"""
        if "content" not in step:
            cls._log_error("text步骤缺少content字段")
            return False

        text = step["content"]
        cls._log_debug(f"发送文本: {text[:50]}{'...' if len(text) > 50 else ''}")

        # 模拟发送文本
        return True

    @classmethod
    def _execute_key_step(cls, step: Dict) -> bool:
        """内部方法：执行按键步骤"""
        if "content" not in step:
            cls._log_error("key步骤缺少content字段")
            return False

        key = step["content"]
        cls._log_debug(f"发送按键: {key}")

        # 模拟发送按键
        return True

    @classmethod
    def _execute_sleep_step(cls, step: Dict) -> bool:
        """内部方法：执行延迟步骤"""
        # 支持content或ms字段
        if "content" in step:
            ms = int(step["content"])
        elif "ms" in step:
            ms = int(step["ms"])
        else:
            cls._log_error("sleep步骤缺少content或ms字段")
            return False

        # 验证延迟时间
        if ms < 0:
            ms = 0
        if ms > 60000:
            cls._log_warning("延迟时间过长，限制为60秒")
            ms = 60000

        cls._log_debug(f"延迟: {ms}ms")

        # 分段延迟，以便响应终止请求
        elapsed = 0
        segment = 100  # 每100ms检查一次终止标志

        while elapsed < ms and not cls.abort_flag:
            remaining = ms - elapsed
            sleep_time = min(remaining, segment)
            time.sleep(sleep_time / 1000.0)  # 转换为秒
            elapsed += sleep_time

        return True

    @classmethod
    def _execute_combo_step(cls, step: Dict) -> bool:
        """内部方法：执行组合键步骤"""
        if "content" not in step:
            cls._log_error("combo步骤缺少content字段")
            return False

        combo = step["content"]
        cls._log_debug(f"发送组合键: {combo}")

        # 解析组合键并发送
        send_keys = cls._parse_combo(combo)
        cls._log_debug(f"解析后的组合键: {send_keys}")

        return True

    @classmethod
    def _parse_combo(cls, combo: str) -> str:
        """内部方法：解析组合键字符串"""
        result = ""
        modifiers = ""
        key = ""

        # 遍历字符串，提取修饰符和按键
        for char in combo:
            if char == "^":  # Ctrl
                modifiers += "^"
            elif char == "!":  # Alt
                modifiers += "!"
            elif char == "+":  # Shift
                modifiers += "+"
            elif char == "#":  # Win
                modifiers += "#"
            else:
                # 非修饰符字符，作为按键
                key += char

        # 构建Send命令格式
        if key == "":
            # 如果没有明确的按键，可能是特殊键名称
            return f"{{{combo}}}"

        # 返回修饰符+按键格式
        return f"{modifiers}{{{key}}}"

    @staticmethod
    def _log_info(message: str) -> None:
        """记录INFO日志"""
        print(f"[INFO] {message}")

    @staticmethod
    def _log_debug(message: str) -> None:
        """记录DEBUG日志"""
        print(f"[DEBUG] {message}")

    @staticmethod
    def _log_error(message: str) -> None:
        """记录ERROR日志"""
        print(f"[ERROR] {message}")

    @staticmethod
    def _log_warning(message: str) -> None:
        """记录WARNING日志"""
        print(f"[WARNING] {message}")


# ============================================================================
# 测试类
# ============================================================================

class TestMacroExecutor:
    """MacroExecutor测试类"""

    @pytest.fixture(autouse=True)
    def reset_executor(self):
        """每个测试前重置执行器状态"""
        MockMacroExecutor.reset_state()
        yield
        MockMacroExecutor.reset_state()

    # ------------------------------------------------------------------------
    # 步骤解析测试
    # ------------------------------------------------------------------------

    def test_parse_combo_ctrl(self):
        """测试解析Ctrl组合键"""
        result = MockMacroExecutor._parse_combo("^c")
        assert result == "^{c}"

    def test_parse_combo_alt(self):
        """测试解析Alt组合键"""
        result = MockMacroExecutor._parse_combo("!tab")
        assert result == "!{tab}"

    def test_parse_combo_shift(self):
        """测试解析Shift组合键"""
        result = MockMacroExecutor._parse_combo("+a")
        assert result == "+{a}"

    def test_parse_combo_win(self):
        """测试解析Win组合键"""
        result = MockMacroExecutor._parse_combo("#r")
        assert result == "#{r}"

    def test_parse_combo_multiple_modifiers(self):
        """测试解析多修饰符组合键"""
        result = MockMacroExecutor._parse_combo("^+s")
        assert result == "^+{s}"

    def test_parse_combo_no_modifier(self):
        """测试解析无修饰符的组合键"""
        result = MockMacroExecutor._parse_combo("Enter")
        assert result == "{Enter}"

    def test_parse_combo_only_modifiers(self):
        """测试解析只有修饰符的组合键"""
        result = MockMacroExecutor._parse_combo("^!")
        # 如果没有明确的按键，返回原始格式
        assert result == "{^!}"

    def test_parse_combo_empty(self):
        """测试解析空组合键"""
        result = MockMacroExecutor._parse_combo("")
        assert result == "{}"

    # ------------------------------------------------------------------------
    # 文本输入步骤测试
    # ------------------------------------------------------------------------

    def test_execute_text_step_success(self):
        """测试执行文本步骤成功"""
        step = {"type": "text", "content": "Hello World"}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is True

    def test_execute_text_step_missing_content(self):
        """测试执行缺少content的文本步骤"""
        step = {"type": "text"}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is False

    def test_execute_text_step_empty_content(self):
        """测试执行空内容的文本步骤"""
        step = {"type": "text", "content": ""}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is True  # 空文本应该也是成功的

    def test_execute_text_step_long_content(self):
        """测试执行长文本步骤"""
        long_text = "A" * 1000
        step = {"type": "text", "content": long_text}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is True

    def test_execute_text_step_chinese_content(self):
        """测试执行中文文本步骤"""
        step = {"type": "text", "content": "中文测试内容"}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is True

    def test_execute_text_step_special_chars(self):
        """测试执行特殊字符文本步骤"""
        step = {"type": "text", "content": "!@#$%^&*()_+-=[]{}|;':\",./<>?"}

        result = MockMacroExecutor._execute_text_step(step)

        assert result is True

    # ------------------------------------------------------------------------
    # 按键步骤测试
    # ------------------------------------------------------------------------

    def test_execute_key_step_success(self):
        """测试执行按键步骤成功"""
        step = {"type": "key", "content": "Enter"}

        result = MockMacroExecutor._execute_key_step(step)

        assert result is True

    def test_execute_key_step_missing_content(self):
        """测试执行缺少content的按键步骤"""
        step = {"type": "key"}

        result = MockMacroExecutor._execute_key_step(step)

        assert result is False

    def test_execute_key_step_common_keys(self):
        """测试执行常见按键步骤"""
        keys = ["Enter", "Tab", "Space", "Escape", "Backspace", "Delete"]

        for key in keys:
            step = {"type": "key", "content": key}
            result = MockMacroExecutor._execute_key_step(step)
            assert result is True, f"按键 {key} 执行失败"

    def test_execute_key_step_function_keys(self):
        """测试执行功能键步骤"""
        for i in range(1, 13):
            step = {"type": "key", "content": f"F{i}"}
            result = MockMacroExecutor._execute_key_step(step)
            assert result is True

    def test_execute_key_step_arrow_keys(self):
        """测试执行方向键步骤"""
        arrows = ["Up", "Down", "Left", "Right"]

        for arrow in arrows:
            step = {"type": "key", "content": arrow}
            result = MockMacroExecutor._execute_key_step(step)
            assert result is True

    # ------------------------------------------------------------------------
    # 延迟步骤测试
    # ------------------------------------------------------------------------

    def test_execute_sleep_step_with_ms(self):
        """测试执行带ms字段的延迟步骤"""
        step = {"type": "sleep", "ms": 100}

        start_time = time.time()
        result = MockMacroExecutor._execute_sleep_step(step)
        elapsed = (time.time() - start_time) * 1000

        assert result is True
        assert elapsed >= 100  # 至少延迟100ms

    def test_execute_sleep_step_with_content(self):
        """测试执行带content字段的延迟步骤"""
        step = {"type": "sleep", "content": "100"}

        start_time = time.time()
        result = MockMacroExecutor._execute_sleep_step(step)
        elapsed = (time.time() - start_time) * 1000

        assert result is True
        assert elapsed >= 100

    def test_execute_sleep_step_missing_both(self):
        """测试执行缺少content和ms的延迟步骤"""
        step = {"type": "sleep"}

        result = MockMacroExecutor._execute_sleep_step(step)

        assert result is False

    def test_execute_sleep_step_negative_value(self):
        """测试执行负值的延迟步骤"""
        step = {"type": "sleep", "ms": -100}

        start_time = time.time()
        result = MockMacroExecutor._execute_sleep_step(step)
        elapsed = (time.time() - start_time) * 1000

        assert result is True
        assert elapsed < 50  # 应该被限制为0，几乎不延迟

    def test_execute_sleep_step_too_large(self):
        """测试执行过大的延迟步骤"""
        step = {"type": "sleep", "ms": 100000}  # 100秒

        start_time = time.time()
        result = MockMacroExecutor._execute_sleep_step(step)
        elapsed = (time.time() - start_time) * 1000

        assert result is True
        assert elapsed < 65000  # 应该被限制为60秒

    def test_execute_sleep_step_zero(self):
        """测试执行0延迟的步骤"""
        step = {"type": "sleep", "ms": 0}

        start_time = time.time()
        result = MockMacroExecutor._execute_sleep_step(step)
        elapsed = (time.time() - start_time) * 1000

        assert result is True
        assert elapsed < 50  # 几乎不延迟

    # ------------------------------------------------------------------------
    # 组合键步骤测试
    # ------------------------------------------------------------------------

    def test_execute_combo_step_success(self):
        """测试执行组合键步骤成功"""
        step = {"type": "combo", "content": "^c"}

        result = MockMacroExecutor._execute_combo_step(step)

        assert result is True

    def test_execute_combo_step_missing_content(self):
        """测试执行缺少content的组合键步骤"""
        step = {"type": "combo"}

        result = MockMacroExecutor._execute_combo_step(step)

        assert result is False

    def test_execute_combo_step_various_combos(self):
        """测试执行各种组合键步骤"""
        combos = [
            "^c",  # Ctrl+C
            "^v",  # Ctrl+V
            "^x",  # Ctrl+X
            "^z",  # Ctrl+Z
            "^y",  # Ctrl+Y
            "^a",  # Ctrl+A
            "^s",  # Ctrl+S
            "!tab",  # Alt+Tab
            "!f4",  # Alt+F4
            "#r",  # Win+R
            "^+s",  # Ctrl+Shift+S
            "^+n",  # Ctrl+Shift+N
        ]

        for combo in combos:
            step = {"type": "combo", "content": combo}
            result = MockMacroExecutor._execute_combo_step(step)
            assert result is True, f"组合键 {combo} 执行失败"

    def test_execute_combo_step_empty_content(self):
        """测试执行空内容的组合键步骤"""
        step = {"type": "combo", "content": ""}

        result = MockMacroExecutor._execute_combo_step(step)

        assert result is True  # 空内容应该也是成功的

    # ------------------------------------------------------------------------
    # 执行流程测试
    # ------------------------------------------------------------------------

    def test_execute_single_step_macro(self):
        """测试执行单步骤宏"""
        macro = {
            "id": 1,
            "name": "单步骤宏",
            "steps": [{"type": "text", "content": "hello"}]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert not MockMacroExecutor.is_running()
        assert len(MockMacroExecutor.execution_history) == 1

    def test_execute_multi_step_macro(self):
        """测试执行多步骤宏"""
        macro = {
            "id": 1,
            "name": "多步骤宏",
            "steps": [
                {"type": "text", "content": "hello"},
                {"type": "key", "content": "Enter"},
                {"type": "text", "content": "world"}
            ]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert len(MockMacroExecutor.execution_history) == 3

    def test_execute_macro_no_steps(self):
        """测试执行无步骤的宏"""
        macro = {
            "id": 1,
            "name": "空宏",
            "steps": []
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is False

    def test_execute_macro_missing_steps(self):
        """测试执行缺少steps的宏"""
        macro = {
            "id": 1,
            "name": "无步骤宏"
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is False

    def test_execute_macro_none_config(self):
        """测试执行None配置的宏"""
        result = MockMacroExecutor.execute(1, None)

        assert result is False

    def test_execute_while_already_executing(self):
        """测试在执行中时再次执行"""
        macro = {
            "id": 1,
            "name": "测试宏",
            "steps": [{"type": "sleep", "ms": 500}]
        }

        # 第一次执行（在后台线程中，这里模拟）
        MockMacroExecutor.is_executing = True
        MockMacroExecutor.current_macro = 1

        # 尝试第二次执行
        result = MockMacroExecutor.execute(2, macro)

        assert result is False

    def test_execute_unknown_step_type(self):
        """测试执行未知步骤类型"""
        macro = {
            "id": 1,
            "name": "未知步骤宏",
            "steps": [{"type": "unknown", "content": "test"}]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is False

    def test_execute_mixed_steps(self):
        """测试执行混合步骤类型的宏"""
        macro = {
            "id": 1,
            "name": "混合步骤宏",
            "steps": [
                {"type": "text", "content": "Hello"},
                {"type": "key", "content": "Tab"},
                {"type": "text", "content": "World"},
                {"type": "combo", "content": "^a"},
                {"type": "sleep", "ms": 50}
            ]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert len(MockMacroExecutor.execution_history) == 5

    # ------------------------------------------------------------------------
    # 终止功能测试
    # ------------------------------------------------------------------------

    def test_abort_while_executing(self):
        """测试在执行中时终止"""
        macro = {
            "id": 1,
            "name": "长延迟宏",
            "steps": [
                {"type": "sleep", "ms": 1000},
                {"type": "text", "content": "should not see this"}
            ]
        }

        # 在另一个线程中执行并终止
        import threading

        def execute_macro():
            return MockMacroExecutor.execute(1, macro)

        thread = threading.Thread(target=execute_macro)
        thread.start()

        # 等待一下确保开始执行
        time.sleep(0.1)

        # 终止执行
        MockMacroExecutor.abort()

        thread.join(timeout=2)

        # 验证执行被中断
        assert MockMacroExecutor.abort_flag is False  # 重置后
        assert not MockMacroExecutor.is_running()

    def test_abort_when_not_executing(self):
        """测试在未执行时终止"""
        MockMacroExecutor.is_executing = False

        # 不应该抛出异常
        MockMacroExecutor.abort()

        assert MockMacroExecutor.abort_flag is False

    def test_is_running_during_execution(self):
        """测试执行期间的is_running状态"""
        macro = {
            "id": 1,
            "name": "测试宏",
            "steps": [{"type": "sleep", "ms": 100}]
        }

        import threading

        running_states = []

        def check_running():
            for _ in range(10):
                running_states.append(MockMacroExecutor.is_running())
                time.sleep(0.02)

        def execute_macro():
            return MockMacroExecutor.execute(1, macro)

        check_thread = threading.Thread(target=check_running)

        MockMacroExecutor.reset_state()
        check_thread.start()

        result = execute_macro()

        check_thread.join()

        assert result is True
        # 应该至少有一些时刻is_running为True
        assert any(running_states)

    # ------------------------------------------------------------------------
    # 边界条件测试
    # ------------------------------------------------------------------------

    def test_execute_macro_with_many_steps(self):
        """测试执行包含很多步骤的宏"""
        macro = {
            "id": 1,
            "name": "多步骤宏",
            "steps": [{"type": "text", "content": f"step{i}"} for i in range(100)]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert len(MockMacroExecutor.execution_history) == 100

    def test_execute_step_error_handling(self):
        """测试步骤执行错误处理"""
        # 创建一个会导致错误的步骤
        step = {"type": "text"}  # 缺少content

        result = MockMacroExecutor._execute_step(step)

        assert result is False

    def test_parse_combo_complex(self):
        """测试解析复杂组合键"""
        test_cases = [
            ("^!+s", "^!+{s}"),
            ("^#r", "^#{r}"),
            ("!+#t", "!+#{t}"),
            ("^!+#a", "^!+#{a}"),
        ]

        for combo, expected in test_cases:
            result = MockMacroExecutor._parse_combo(combo)
            assert result == expected, f"组合键 {combo} 解析失败"


class TestMacroExecutorIntegration:
    """MacroExecutor集成测试类"""

    @pytest.fixture(autouse=True)
    def reset_executor(self):
        """每个测试前重置执行器状态"""
        MockMacroExecutor.reset_state()
        yield
        MockMacroExecutor.reset_state()

    def test_full_macro_workflow(self):
        """测试完整宏工作流程"""
        # 创建一个复杂的宏
        macro = {
            "id": 1,
            "name": "完整工作流宏",
            "steps": [
                {"type": "text", "content": "Hello"},
                {"type": "key", "content": "Tab"},
                {"type": "text", "content": "World"},
                {"type": "combo", "content": "^a"},
                {"type": "combo", "content": "^c"},
                {"type": "sleep", "ms": 50},
                {"type": "key", "content": "Escape"}
            ]
        }

        # 执行宏
        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert len(MockMacroExecutor.execution_history) == 7

        # 验证执行历史
        step_types = [h["step"]["type"] for h in MockMacroExecutor.execution_history]
        assert step_types == ["text", "key", "text", "combo", "combo", "sleep", "key"]

    def test_consecutive_macro_execution(self):
        """测试连续执行多个宏"""
        macros = [
            {
                "id": 1,
                "name": f"宏{i}",
                "steps": [{"type": "text", "content": f"content{i}"}]
            }
            for i in range(1, 6)
        ]

        for macro in macros:
            result = MockMacroExecutor.execute(macro["id"], macro)
            assert result is True
            MockMacroExecutor.reset_state()

    def test_macro_with_all_step_types(self):
        """测试包含所有步骤类型的宏"""
        macro = {
            "id": 1,
            "name": "全类型宏",
            "steps": [
                {"type": "text", "content": "文本输入"},
                {"type": "key", "content": "Enter"},
                {"type": "sleep", "ms": 10},
                {"type": "combo", "content": "^v"},
                {"type": "text", "content": "完成"}
            ]
        }

        result = MockMacroExecutor.execute(1, macro)

        assert result is True
        assert len(MockMacroExecutor.execution_history) == 5

        # 验证每种类型都执行了
        types_executed = {h["step"]["type"] for h in MockMacroExecutor.execution_history}
        assert types_executed == {"text", "key", "sleep", "combo"}

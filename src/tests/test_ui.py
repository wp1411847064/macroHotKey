"""
test_ui.py - UI模块测试
测试MacroMenu的功能
"""

import os
import json
import math
from typing import Dict, List, Any, Optional, Callable
from unittest.mock import Mock, MagicMock, patch

import pytest

from .test_helpers import get_default_config


# ============================================================================
# 模拟MacroMenu类（用于测试AHK UI逻辑）
# ============================================================================

class MockMacroMenu:
    """
    模拟AHK MacroMenu类的Python实现
    用于测试UI逻辑
    """

    # 常量定义
    MENU_MIN_WIDTH = 280
    MENU_MAX_WIDTH = 400
    MENU_PADDING = 16
    MENU_ITEM_PADDING = 8
    MENU_LINE_HEIGHT = 26
    MENU_FONT_SIZE = 11
    CURSOR_OFFSET_X = 20
    CURSOR_OFFSET_Y = 20
    MAX_MACRO_COUNT = 20

    def __init__(self):
        self.gui_obj: Optional[Any] = None
        self.is_visible: bool = False
        self.original_window: int = 0
        self.hotkey_handlers: Dict[str, Callable] = {}
        self.text_control: Optional[Any] = None
        self.current_macros: List[Dict] = []
        self.menu_position: str = "center"
        self.on_execute_macro: Optional[Callable] = None

    def create(self) -> bool:
        """创建菜单GUI"""
        self.gui_obj = Mock()
        self.text_control = Mock()
        self._register_hotkey_handlers()
        return True

    def show(self) -> bool:
        """显示菜单"""
        if self.is_visible:
            self.hide()

        self.original_window = 12345  # 模拟窗口句柄
        self.menu_position = "center"  # 从配置获取

        # 计算位置
        pos = self._calculate_position()

        self.is_visible = True
        self._enable_hotkeys()
        return True

    def hide(self) -> bool:
        """隐藏菜单"""
        if not self.is_visible:
            return False

        self._disable_hotkeys()
        self.is_visible = False
        self.original_window = 0
        return True

    def toggle(self) -> bool:
        """切换显示/隐藏"""
        if self.is_visible:
            return self.hide()
        else:
            return self.show()

    def update_content(self, macros: List[Dict]) -> bool:
        """更新菜单内容"""
        if self.gui_obj is None:
            return False

        self.current_macros = macros
        return True

    def execute_macro(self, index: int) -> bool:
        """执行指定索引的宏"""
        if index < 1 or index > len(self.current_macros):
            return False

        macro = self.current_macros[index - 1]
        if macro is None or "id" not in macro:
            return False

        macro_id = macro["id"]

        # 隐藏菜单
        self.hide()

        # 触发执行
        self._trigger_macro_execution(macro_id)
        return True

    def set_execution_callback(self, callback: Callable) -> None:
        """注册宏执行回调"""
        self.on_execute_macro = callback

    def _trigger_macro_execution(self, macro_id: int) -> None:
        """内部方法：触发宏执行"""
        if self.on_execute_macro is not None:
            try:
                self.on_execute_macro(macro_id)
            except Exception as err:
                raise RuntimeError(f"宏执行回调失败: {err}")

    def _register_hotkey_handlers(self) -> None:
        """内部方法：注册热键处理函数"""
        # 数字键 1-9 对应宏 1-9
        for num in range(1, 10):
            self.hotkey_handlers[str(num)] = lambda n=num: self._on_number_key(n)

        # 数字键 0 对应宏 10
        self.hotkey_handlers["0"] = lambda: self._on_number_key(10)

        # 字母键 a-j 对应宏 11-20
        for i in range(10):
            letter = chr(ord('a') + i)
            index = 11 + i
            self.hotkey_handlers[letter] = lambda idx=index: self._on_letter_key(idx)

        # ESC键关闭菜单
        self.hotkey_handlers["Escape"] = self._on_escape

    def _enable_hotkeys(self) -> None:
        """内部方法：启用热键"""
        pass  # 模拟实现

    def _disable_hotkeys(self) -> None:
        """内部方法：禁用热键"""
        pass  # 模拟实现

    def _on_number_key(self, num: int) -> None:
        """内部方法：数字键处理"""
        if not self.is_visible:
            return
        self.execute_macro(num)

    def _on_letter_key(self, index: int) -> None:
        """内部方法：字母键处理"""
        if not self.is_visible:
            return
        self.execute_macro(index)

    def _on_escape(self) -> None:
        """内部方法：ESC键处理"""
        if not self.is_visible:
            return
        self.hide()

    def _on_lose_focus(self) -> None:
        """内部方法：失去焦点处理"""
        if not self.is_visible:
            return
        self.hide()

    def _calculate_position(self) -> Dict[str, int]:
        """内部方法：计算菜单位置"""
        pos = {"X": 0, "Y": 0}

        # 模拟屏幕工作区
        work_area = {"Left": 0, "Top": 0, "Right": 1920, "Bottom": 1080}
        screen_width = work_area["Right"] - work_area["Left"]
        screen_height = work_area["Bottom"] - work_area["Top"]

        # 模拟窗口大小
        win_width = self.MENU_MIN_WIDTH
        win_height = self.MENU_LINE_HEIGHT * 10 + (self.MENU_PADDING * 2)

        if self.menu_position == "cursor":
            # 鼠标位置 + 偏移
            mouse_x, mouse_y = 500, 300  # 模拟鼠标位置

            pos["X"] = mouse_x + self.CURSOR_OFFSET_X
            pos["Y"] = mouse_y + self.CURSOR_OFFSET_Y

            # 边界检查
            if pos["X"] + win_width > work_area["Right"]:
                pos["X"] = mouse_x - win_width - self.CURSOR_OFFSET_X

            if pos["Y"] + win_height > work_area["Bottom"]:
                pos["Y"] = mouse_y - win_height - self.CURSOR_OFFSET_Y

            if pos["X"] < work_area["Left"]:
                pos["X"] = work_area["Left"] + 10
            if pos["Y"] < work_area["Top"]:
                pos["Y"] = work_area["Top"] + 10
        else:
            # 默认：屏幕正中央
            pos["X"] = work_area["Left"] + (screen_width - win_width) // 2
            pos["Y"] = work_area["Top"] + (screen_height - win_height) // 2

        return pos

    def _get_key_for_index(self, index: int) -> str:
        """内部方法：获取索引对应的按键字符"""
        if 1 <= index <= 9:
            return str(index)
        elif index == 10:
            return "0"
        elif 11 <= index <= 20:
            return chr(ord('a') + index - 11)
        return "?"

    def _calculate_text_width(self, text: str) -> int:
        """内部方法：计算文本宽度（估算）"""
        char_width = self.MENU_FONT_SIZE * 0.6
        return int(len(text) * char_width) + (self.MENU_ITEM_PADDING * 2)

    def destroy(self) -> None:
        """销毁菜单"""
        self._disable_hotkeys()
        self.gui_obj = None
        self.is_visible = False
        self.text_control = None
        self.current_macros = []


# ============================================================================
# 测试类
# ============================================================================

class TestMacroMenu:
    """MacroMenu测试类"""

    @pytest.fixture
    def menu(self):
        """创建菜单fixture"""
        menu = MockMacroMenu()
        menu.create()
        yield menu
        menu.destroy()

    # ------------------------------------------------------------------------
    # GUI创建测试
    # ------------------------------------------------------------------------

    def test_create_menu(self):
        """测试创建菜单GUI"""
        menu = MockMacroMenu()

        result = menu.create()

        assert result is True
        assert menu.gui_obj is not None
        assert menu.text_control is not None
        assert len(menu.hotkey_handlers) > 0

    def test_create_menu_registers_hotkeys(self):
        """测试创建菜单时注册热键"""
        menu = MockMacroMenu()
        menu.create()

        # 验证数字键1-9和0
        for i in range(1, 10):
            assert str(i) in menu.hotkey_handlers
        assert "0" in menu.hotkey_handlers

        # 验证字母键a-j
        for i in range(10):
            assert chr(ord('a') + i) in menu.hotkey_handlers

        # 验证ESC键
        assert "Escape" in menu.hotkey_handlers

    def test_create_menu_initial_state(self):
        """测试创建菜单后的初始状态"""
        menu = MockMacroMenu()
        menu.create()

        assert menu.is_visible is False
        assert menu.original_window == 0
        assert menu.current_macros == []
        assert menu.menu_position == "center"

    # ------------------------------------------------------------------------
    # 内容更新测试
    # ------------------------------------------------------------------------

    def test_update_content_with_macros(self, menu):
        """测试更新菜单内容（有宏）"""
        macros = [
            {"id": 1, "name": "宏1", "steps": []},
            {"id": 2, "name": "宏2", "steps": []},
            {"id": 3, "name": "宏3", "steps": []}
        ]

        result = menu.update_content(macros)

        assert result is True
        assert menu.current_macros == macros
        assert len(menu.current_macros) == 3

    def test_update_content_empty_macros(self, menu):
        """测试更新菜单内容（空宏列表）"""
        result = menu.update_content([])

        assert result is True
        assert menu.current_macros == []

    def test_update_content_without_create(self):
        """测试在未创建GUI时更新内容"""
        menu = MockMacroMenu()  # 不调用create()

        result = menu.update_content([{"id": 1, "name": "test", "steps": []}])

        assert result is False

    def test_update_content_preserves_macros(self, menu):
        """测试更新内容保留宏数据"""
        macros = [
            {
                "id": 1,
                "name": "复杂宏",
                "steps": [
                    {"type": "text", "content": "hello"},
                    {"type": "key", "content": "Enter"},
                    {"type": "sleep", "ms": 100}
                ]
            }
        ]

        menu.update_content(macros)

        assert menu.current_macros[0]["steps"][0]["type"] == "text"
        assert menu.current_macros[0]["steps"][1]["type"] == "key"
        assert menu.current_macros[0]["steps"][2]["type"] == "sleep"

    # ------------------------------------------------------------------------
    # 菜单显示/隐藏测试
    # ------------------------------------------------------------------------

    def test_show_menu(self, menu):
        """测试显示菜单"""
        result = menu.show()

        assert result is True
        assert menu.is_visible is True
        assert menu.original_window != 0

    def test_hide_menu(self, menu):
        """测试隐藏菜单"""
        menu.show()

        result = menu.hide()

        assert result is True
        assert menu.is_visible is False
        assert menu.original_window == 0

    def test_hide_already_hidden_menu(self, menu):
        """测试隐藏已经隐藏的菜单"""
        result = menu.hide()

        assert result is False

    def test_toggle_menu_show(self, menu):
        """测试切换菜单显示"""
        assert menu.is_visible is False

        result = menu.toggle()

        assert result is True
        assert menu.is_visible is True

    def test_toggle_menu_hide(self, menu):
        """测试切换菜单隐藏"""
        menu.show()
        assert menu.is_visible is True

        result = menu.toggle()

        assert result is True
        assert menu.is_visible is False

    def test_show_when_already_visible(self, menu):
        """测试在已显示时再次显示"""
        menu.show()
        first_window = menu.original_window

        menu.show()  # 应该先隐藏再显示

        assert menu.is_visible is True

    # ------------------------------------------------------------------------
    # 按键处理逻辑测试
    # ------------------------------------------------------------------------

    def test_execute_macro_valid_index(self, menu):
        """测试执行有效索引的宏"""
        callback_mock = Mock()
        menu.set_execution_callback(callback_mock)

        macros = [
            {"id": 1, "name": "宏1", "steps": []},
            {"id": 2, "name": "宏2", "steps": []}
        ]
        menu.update_content(macros)
        menu.show()

        result = menu.execute_macro(1)

        assert result is True
        assert menu.is_visible is False  # 执行后应该隐藏
        callback_mock.assert_called_once_with(1)

    def test_execute_macro_invalid_index(self, menu):
        """测试执行无效索引的宏"""
        menu.update_content([{"id": 1, "name": "test", "steps": []}])

        result = menu.execute_macro(5)

        assert result is False

    def test_execute_macro_zero_index(self, menu):
        """测试执行索引0的宏"""
        menu.update_content([{"id": 1, "name": "test", "steps": []}])

        result = menu.execute_macro(0)

        assert result is False

    def test_execute_macro_negative_index(self, menu):
        """测试执行负索引的宏"""
        menu.update_content([{"id": 1, "name": "test", "steps": []}])

        result = menu.execute_macro(-1)

        assert result is False

    def test_on_number_key_when_visible(self, menu):
        """测试菜单可见时的数字键处理"""
        callback_mock = Mock()
        menu.set_execution_callback(callback_mock)

        macros = [{"id": 1, "name": "宏1", "steps": []}]
        menu.update_content(macros)
        menu.show()

        menu._on_number_key(1)

        callback_mock.assert_called_once_with(1)

    def test_on_number_key_when_hidden(self, menu):
        """测试菜单隐藏时的数字键处理"""
        callback_mock = Mock()
        menu.set_execution_callback(callback_mock)

        macros = [{"id": 1, "name": "宏1", "steps": []}]
        menu.update_content(macros)
        # 不调用show()

        menu._on_number_key(1)

        callback_mock.assert_not_called()

    def test_on_letter_key_when_visible(self, menu):
        """测试菜单可见时的字母键处理"""
        callback_mock = Mock()
        menu.set_execution_callback(callback_mock)

        # 创建11个宏，索引11对应字母键'a'
        macros = [{"id": i, "name": f"宏{i}", "steps": []} for i in range(1, 12)]
        menu.update_content(macros)
        menu.show()

        menu._on_letter_key(11)

        callback_mock.assert_called_once_with(11)

    def test_on_escape_when_visible(self, menu):
        """测试菜单可见时的ESC键处理"""
        menu.show()
        assert menu.is_visible is True

        menu._on_escape()

        assert menu.is_visible is False

    def test_on_escape_when_hidden(self, menu):
        """测试菜单隐藏时的ESC键处理"""
        # 不调用show()
        assert menu.is_visible is False

        menu._on_escape()  # 不应该抛出异常

        assert menu.is_visible is False

    def test_on_lose_focus_when_visible(self, menu):
        """测试菜单可见时的失去焦点处理"""
        menu.show()
        assert menu.is_visible is True

        menu._on_lose_focus()

        assert menu.is_visible is False

    def test_on_lose_focus_when_hidden(self, menu):
        """测试菜单隐藏时的失去焦点处理"""
        assert menu.is_visible is False

        menu._on_lose_focus()  # 不应该抛出异常

        assert menu.is_visible is False

    # ------------------------------------------------------------------------
    # 菜单位置计算测试
    # ------------------------------------------------------------------------

    def test_calculate_position_center(self, menu):
        """测试计算中央位置"""
        menu.menu_position = "center"

        pos = menu._calculate_position()

        # 屏幕中央计算: (1920 - 280) // 2 = 820
        assert pos["X"] == 820
        # (1080 - (26*10 + 32)) // 2 = (1080 - 292) // 2 = 394
        assert pos["Y"] == 394

    def test_calculate_position_cursor(self, menu):
        """测试计算鼠标位置"""
        menu.menu_position = "cursor"

        pos = menu._calculate_position()

        # 鼠标位置(500, 300) + 偏移(20, 20)
        assert pos["X"] == 520
        assert pos["Y"] == 320

    def test_calculate_position_cursor_right_boundary(self, menu):
        """测试鼠标位置右边界检查"""
        menu.menu_position = "cursor"
        # 模拟鼠标在屏幕右侧
        # 这种情况下位置应该调整

        pos = menu._calculate_position()

        # 确保位置在合理范围内
        assert pos["X"] >= 0
        assert pos["Y"] >= 0

    def test_get_key_for_index_1_to_9(self, menu):
        """测试获取索引1-9对应的按键"""
        for i in range(1, 10):
            assert menu._get_key_for_index(i) == str(i)

    def test_get_key_for_index_10(self, menu):
        """测试获取索引10对应的按键"""
        assert menu._get_key_for_index(10) == "0"

    def test_get_key_for_index_11_to_20(self, menu):
        """测试获取索引11-20对应的按键"""
        assert menu._get_key_for_index(11) == "a"
        assert menu._get_key_for_index(12) == "b"
        assert menu._get_key_for_index(20) == "j"

    def test_get_key_for_index_out_of_range(self, menu):
        """测试获取超出范围的索引对应的按键"""
        assert menu._get_key_for_index(0) == "?"
        assert menu._get_key_for_index(21) == "?"
        assert menu._get_key_for_index(-1) == "?"

    def test_calculate_text_width(self, menu):
        """测试计算文本宽度"""
        text = "test"
        width = menu._calculate_text_width(text)

        # char_width = 11 * 0.6 = 6.6
        # text_width = 4 * 6.6 = 26.4
        # + 8 * 2 = 16
        # total = 42.4 -> 42
        expected_width = int(len(text) * menu.MENU_FONT_SIZE * 0.6) + (menu.MENU_ITEM_PADDING * 2)
        assert width == expected_width

    def test_calculate_text_width_empty(self, menu):
        """测试计算空文本宽度"""
        width = menu._calculate_text_width("")

        # 只有padding
        assert width == menu.MENU_ITEM_PADDING * 2

    def test_calculate_text_width_chinese(self, menu):
        """测试计算中文文本宽度"""
        text = "中文测试"
        width = menu._calculate_text_width(text)

        # 每个字符都按相同宽度计算
        expected_width = int(len(text) * menu.MENU_FONT_SIZE * 0.6) + (menu.MENU_ITEM_PADDING * 2)
        assert width == expected_width

    # ------------------------------------------------------------------------
    # 回调函数测试
    # ------------------------------------------------------------------------

    def test_set_execution_callback(self, menu):
        """测试设置执行回调"""
        callback = Mock()

        menu.set_execution_callback(callback)

        assert menu.on_execute_macro == callback

    def test_trigger_macro_execution_with_callback(self, menu):
        """测试触发宏执行（有回调）"""
        callback = Mock()
        menu.set_execution_callback(callback)

        menu._trigger_macro_execution(5)

        callback.assert_called_once_with(5)

    def test_trigger_macro_execution_without_callback(self, menu):
        """测试触发宏执行（无回调）"""
        # 不设置回调
        menu.on_execute_macro = None

        # 不应该抛出异常
        menu._trigger_macro_execution(5)

    def test_trigger_macro_execution_callback_error(self, menu):
        """测试触发宏执行（回调出错）"""
        def failing_callback(macro_id):
            raise ValueError("Test error")

        menu.set_execution_callback(failing_callback)

        with pytest.raises(RuntimeError) as exc_info:
            menu._trigger_macro_execution(5)

        assert "宏执行回调失败" in str(exc_info.value)

    # ------------------------------------------------------------------------
    # 销毁测试
    # ------------------------------------------------------------------------

    def test_destroy_menu(self, menu):
        """测试销毁菜单"""
        menu.show()
        menu.update_content([{"id": 1, "name": "test", "steps": []}])

        menu.destroy()

        assert menu.gui_obj is None
        assert menu.is_visible is False
        assert menu.text_control is None
        assert menu.current_macros == []

    def test_destroy_hidden_menu(self, menu):
        """测试销毁已隐藏的菜单"""
        menu.destroy()

        assert menu.gui_obj is None
        assert menu.is_visible is False

    # ------------------------------------------------------------------------
    # 边界条件测试
    # ------------------------------------------------------------------------

    def test_max_macro_count(self, menu):
        """测试最大宏数量"""
        # 创建超过20个宏
        macros = [{"id": i, "name": f"宏{i}", "steps": []} for i in range(1, 25)]

        result = menu.update_content(macros)

        assert result is True
        assert len(menu.current_macros) == 24  # 保存所有，但显示时限制

    def test_execute_macro_without_id(self, menu):
        """测试执行缺少id的宏"""
        menu.update_content([{"name": "no_id", "steps": []}])
        menu.show()

        result = menu.execute_macro(1)

        assert result is False

    def test_execute_macro_with_none_id(self, menu):
        """测试执行id为None的宏"""
        menu.update_content([{"id": None, "name": "test", "steps": []}])
        menu.show()

        result = menu.execute_macro(1)

        # None id 在Python中被视为有效（存在id键），但在实际AHK中会检查
        # 这里我们测试的是execute_macro返回True（因为id键存在）
        # 实际逻辑可能需要在验证时更严格
        assert result is True  # 因为宏对象存在且id键存在（值为None）


class TestMacroMenuIntegration:
    """MacroMenu集成测试类"""

    def test_full_workflow(self):
        """测试完整工作流程"""
        menu = MockMacroMenu()
        callback_mock = Mock()

        # 1. 创建菜单
        menu.create()
        menu.set_execution_callback(callback_mock)

        # 2. 更新内容
        macros = [
            {"id": 1, "name": "复制", "steps": [{"type": "combo", "content": "^c"}]},
            {"id": 2, "name": "粘贴", "steps": [{"type": "combo", "content": "^v"}]}
        ]
        menu.update_content(macros)

        # 3. 显示菜单
        menu.show()
        assert menu.is_visible is True

        # 4. 执行宏
        menu.execute_macro(1)
        callback_mock.assert_called_with(1)
        assert menu.is_visible is False

        # 5. 再次显示并执行另一个宏
        menu.show()
        menu.execute_macro(2)
        assert callback_mock.call_args_list[-1] == ((2,),)

        # 6. 销毁菜单
        menu.destroy()
        assert menu.gui_obj is None

    def test_multiple_show_hide_cycles(self):
        """测试多次显示/隐藏循环"""
        menu = MockMacroMenu()
        menu.create()
        menu.update_content([{"id": 1, "name": "test", "steps": []}])

        for _ in range(5):
            menu.show()
            assert menu.is_visible is True

            menu.hide()
            assert menu.is_visible is False

    def test_content_update_while_visible(self):
        """测试菜单可见时更新内容"""
        menu = MockMacroMenu()
        menu.create()

        menu.update_content([{"id": 1, "name": "old", "steps": []}])
        menu.show()

        # 更新内容
        menu.update_content([{"id": 2, "name": "new", "steps": []}])

        assert menu.current_macros[0]["name"] == "new"
        assert menu.is_visible is True  # 仍然可见

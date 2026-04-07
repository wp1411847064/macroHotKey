"""
test_config.py - 配置管理测试
测试ConfigManager的功能
"""

import os
import json
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any

import pytest

from .test_helpers import (
    temp_config_file,
    temp_directory,
    get_default_config,
    get_valid_configs,
    get_invalid_configs,
    assert_file_exists,
    assert_valid_json
)


# ============================================================================
# 模拟ConfigManager类（用于测试AHK配置管理逻辑）
# ============================================================================

class MockConfigManager:
    """
    模拟AHK ConfigManager类的Python实现
    用于测试配置管理逻辑
    """

    DEFAULT_CONFIG = {
        "settings": {
            "hotkey": "!m",
            "menuPosition": "center",
            "theme": "dark"
        },
        "macros": [
            {
                "id": 1,
                "name": "测试宏",
                "steps": [
                    {"type": "text", "content": "hello"},
                    {"type": "key", "content": "Enter"}
                ]
            }
        ]
    }

    def __init__(self):
        self.config_path: str = ""
        self.config: Dict[str, Any] = {}
        self.last_modified: float = 0

    def initialize(self, config_path: str) -> None:
        """初始化配置路径"""
        self.config_path = config_path

    def load(self) -> bool:
        """加载并解析JSON配置文件"""
        # 检查配置文件是否存在
        if not os.path.isfile(self.config_path):
            self._create_default_config()

        # 读取配置文件
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config_text = f.read()
        except IOError as err:
            raise RuntimeError(f"无法读取配置文件: {self.config_path} - {err}")

        # 解析JSON
        try:
            self.config = json.loads(config_text)
        except json.JSONDecodeError as err:
            raise RuntimeError(f"JSON解析失败: {err}")

        # 验证配置结构
        self._validate_config()

        # 记录最后修改时间
        self.last_modified = os.path.getmtime(self.config_path)

        return True

    def reload(self) -> bool:
        """手动重载配置"""
        old_config = self.config.copy()

        try:
            self.load()
        except RuntimeError as err:
            # 恢复之前的配置
            self.config = old_config
            raise RuntimeError(f"配置重载失败: {err}")

        return True

    def get_settings(self) -> Dict:
        """获取设置对象"""
        return self.config.get("settings", {})

    def get_macros(self) -> list:
        """获取宏数组"""
        return self.config.get("macros", [])

    def get_macro_by_id(self, macro_id: int) -> Any:
        """根据ID获取宏"""
        macros = self.get_macros()
        for macro in macros:
            if macro.get("id") == macro_id:
                return macro
        return None

    def _create_default_config(self) -> None:
        """创建默认配置文件"""
        # 确保目录存在
        config_dir = os.path.dirname(self.config_path)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir)

        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.DEFAULT_CONFIG, f, ensure_ascii=False, indent=2)
        except IOError as err:
            raise RuntimeError(f"无法创建默认配置文件: {err}")

    def _validate_config(self) -> None:
        """验证配置结构"""
        # 验证settings部分
        if "settings" not in self.config:
            raise RuntimeError("配置缺少settings部分")

        settings = self.config["settings"]
        if not isinstance(settings, dict):
            raise RuntimeError("settings必须是对象类型")

        # 验证macros部分
        if "macros" not in self.config:
            raise RuntimeError("配置缺少macros部分")

        macros = self.config["macros"]
        if not isinstance(macros, list):
            raise RuntimeError("macros必须是数组类型")

        # 验证每个宏的结构
        for macro in macros:
            if "id" not in macro:
                raise RuntimeError("宏配置缺少id字段")
            if "name" not in macro:
                raise RuntimeError("宏配置缺少name字段")
            if "steps" not in macro:
                raise RuntimeError("宏配置缺少steps字段")
            if not isinstance(macro["steps"], list):
                raise RuntimeError("宏steps必须是数组类型")

            # 验证每个步骤
            for step in macro["steps"]:
                if "type" not in step:
                    raise RuntimeError("步骤缺少type字段")
                if "content" not in step and "ms" not in step:
                    raise RuntimeError("步骤缺少content或ms字段")

                step_type = step["type"]
                if step_type not in ["text", "key", "sleep", "combo"]:
                    raise RuntimeError(f"未知的步骤类型: {step_type}")


# ============================================================================
# 测试类
# ============================================================================

class TestConfigManager:
    """ConfigManager测试类"""

    # ------------------------------------------------------------------------
    # 配置文件加载测试
    # ------------------------------------------------------------------------

    def test_load_existing_config(self, temp_dir):
        """测试加载已存在的配置文件"""
        config_path = os.path.join(temp_dir, "test_config.json")

        # 创建测试配置文件
        test_config = get_default_config()
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(test_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        result = manager.load()

        assert result is True
        assert manager.config == test_config
        assert manager.last_modified > 0

    def test_load_nonexistent_config_creates_default(self, temp_dir):
        """测试加载不存在的配置文件时创建默认配置"""
        config_path = os.path.join(temp_dir, "nonexistent", "config.json")

        manager = MockConfigManager()
        manager.initialize(config_path)

        result = manager.load()

        assert result is True
        assert os.path.isfile(config_path)
        assert manager.config == MockConfigManager.DEFAULT_CONFIG

    def test_load_empty_directory(self, temp_dir):
        """测试在空目录中加载配置"""
        config_path = os.path.join(temp_dir, "macros.json")

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        assert_file_exists(config_path)
        loaded_config = assert_valid_json(config_path)
        assert "settings" in loaded_config
        assert "macros" in loaded_config

    # ------------------------------------------------------------------------
    # JSON解析测试
    # ------------------------------------------------------------------------

    def test_parse_valid_json(self, temp_dir):
        """测试解析有效的JSON"""
        config_path = os.path.join(temp_dir, "config.json")

        valid_config = {
            "settings": {"hotkey": "!m"},
            "macros": [{"id": 1, "name": "test", "steps": []}]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(valid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        assert manager.config == valid_config

    def test_parse_invalid_json_raises_error(self, temp_dir):
        """测试解析无效的JSON时抛出错误"""
        config_path = os.path.join(temp_dir, "config.json")

        with open(config_path, 'w', encoding='utf-8') as f:
            f.write("{invalid json content}")

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "JSON解析失败" in str(exc_info.value)

    def test_parse_empty_json_raises_error(self, temp_dir):
        """测试解析空的JSON时抛出错误"""
        config_path = os.path.join(temp_dir, "config.json")

        with open(config_path, 'w', encoding='utf-8') as f:
            f.write("")

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "JSON解析失败" in str(exc_info.value)

    # ------------------------------------------------------------------------
    # 默认配置创建测试
    # ------------------------------------------------------------------------

    def test_default_config_structure(self):
        """测试默认配置结构"""
        default_config = MockConfigManager.DEFAULT_CONFIG

        assert "settings" in default_config
        assert "macros" in default_config
        assert isinstance(default_config["settings"], dict)
        assert isinstance(default_config["macros"], list)

        # 验证默认设置
        settings = default_config["settings"]
        assert settings.get("hotkey") == "!m"
        assert settings.get("menuPosition") == "center"
        assert settings.get("theme") == "dark"

        # 验证默认宏
        macros = default_config["macros"]
        assert len(macros) == 1
        assert macros[0]["id"] == 1
        assert macros[0]["name"] == "测试宏"
        assert len(macros[0]["steps"]) == 2

    def test_create_default_config_file(self, temp_dir):
        """测试创建默认配置文件"""
        config_path = os.path.join(temp_dir, "new_config.json")

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager._create_default_config()

        assert_file_exists(config_path)

        with open(config_path, 'r', encoding='utf-8') as f:
            content = json.load(f)

        assert content == MockConfigManager.DEFAULT_CONFIG

    def test_default_config_has_required_fields(self):
        """测试默认配置包含所有必需字段"""
        default = MockConfigManager.DEFAULT_CONFIG

        # settings必需字段
        assert "hotkey" in default["settings"]
        assert "menuPosition" in default["settings"]

        # 宏必需字段
        for macro in default["macros"]:
            assert "id" in macro
            assert "name" in macro
            assert "steps" in macro

            # 步骤必需字段
            for step in macro["steps"]:
                assert "type" in step

    # ------------------------------------------------------------------------
    # 配置验证测试（有效/无效配置）
    # ------------------------------------------------------------------------

    @pytest.mark.parametrize("config", get_valid_configs())
    def test_validate_valid_configs(self, config, temp_dir):
        """测试验证多种有效配置"""
        config_path = os.path.join(temp_dir, "config.json")

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        # 不应该抛出异常
        result = manager.load()
        assert result is True

    @pytest.mark.parametrize("config,expected_error", get_invalid_configs())
    def test_validate_invalid_configs(self, config, expected_error, temp_dir):
        """测试验证无效配置时抛出适当错误"""
        config_path = os.path.join(temp_dir, "config.json")

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert expected_error in str(exc_info.value)

    def test_validate_missing_settings(self, temp_dir):
        """测试验证缺少settings的配置"""
        config_path = os.path.join(temp_dir, "config.json")

        invalid_config = {"macros": []}

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(invalid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "settings" in str(exc_info.value)

    def test_validate_missing_macros(self, temp_dir):
        """测试验证缺少macros的配置"""
        config_path = os.path.join(temp_dir, "config.json")

        invalid_config = {"settings": {}}

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(invalid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "macros" in str(exc_info.value)

    def test_validate_invalid_step_type(self, temp_dir):
        """测试验证无效的步骤类型"""
        config_path = os.path.join(temp_dir, "config.json")

        invalid_config = {
            "settings": {},
            "macros": [{
                "id": 1,
                "name": "test",
                "steps": [{"type": "invalid_type", "content": "test"}]
            }]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(invalid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "未知的步骤类型" in str(exc_info.value)

    def test_validate_macro_missing_id(self, temp_dir):
        """测试验证缺少id的宏"""
        config_path = os.path.join(temp_dir, "config.json")

        invalid_config = {
            "settings": {},
            "macros": [{"name": "test", "steps": []}]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(invalid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "id" in str(exc_info.value)

    def test_validate_step_missing_content_and_ms(self, temp_dir):
        """测试验证缺少content和ms的步骤"""
        config_path = os.path.join(temp_dir, "config.json")

        invalid_config = {
            "settings": {},
            "macros": [{
                "id": 1,
                "name": "test",
                "steps": [{"type": "text"}]
            }]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(invalid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)

        with pytest.raises(RuntimeError) as exc_info:
            manager.load()

        assert "content或ms" in str(exc_info.value)

    # ------------------------------------------------------------------------
    # 配置重载测试
    # ------------------------------------------------------------------------

    def test_reload_config_success(self, temp_dir):
        """测试成功重载配置"""
        config_path = os.path.join(temp_dir, "config.json")

        # 创建初始配置
        initial_config = {
            "settings": {"hotkey": "!m"},
            "macros": [{"id": 1, "name": "initial", "steps": []}]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(initial_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        # 修改配置文件
        updated_config = {
            "settings": {"hotkey": "!n"},
            "macros": [
                {"id": 1, "name": "updated", "steps": []},
                {"id": 2, "name": "new", "steps": []}
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(updated_config, f)

        # 重载配置
        result = manager.reload()

        assert result is True
        assert manager.config == updated_config
        assert manager.get_settings()["hotkey"] == "!n"
        assert len(manager.get_macros()) == 2

    def test_reload_config_failure_restores_old(self, temp_dir):
        """测试重载失败时恢复旧配置"""
        config_path = os.path.join(temp_dir, "config.json")

        # 创建有效配置
        valid_config = {
            "settings": {"hotkey": "!m"},
            "macros": [{"id": 1, "name": "test", "steps": []}]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(valid_config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        # 保存旧配置
        old_config = manager.config.copy()

        # 将配置文件替换为无效内容
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write("invalid json")

        # 重载应该失败
        with pytest.raises(RuntimeError):
            manager.reload()

        # 验证配置恢复到旧值
        assert manager.config == old_config

    def test_reload_updates_last_modified(self, temp_dir):
        """测试重载更新最后修改时间"""
        config_path = os.path.join(temp_dir, "config.json")

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(get_default_config(), f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        initial_modified = manager.last_modified

        # 等待一小段时间确保修改时间不同
        import time
        time.sleep(0.1)

        # 修改并重载
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(get_default_config(), f)

        manager.reload()

        assert manager.last_modified > initial_modified

    # ------------------------------------------------------------------------
    # UTF-8中文支持测试
    # ------------------------------------------------------------------------

    def test_utf8_chinese_content(self, temp_dir):
        """测试UTF-8中文内容"""
        config_path = os.path.join(temp_dir, "config.json")

        chinese_config = {
            "settings": {
                "hotkey": "!m",
                "menuPosition": "center"
            },
            "macros": [
                {
                    "id": 1,
                    "name": "中文宏名称",
                    "steps": [
                        {"type": "text", "content": "这是中文输入内容"},
                        {"type": "key", "content": "Enter"}
                    ]
                },
                {
                    "id": 2,
                    "name": "混合Macro名称123",
                    "steps": [
                        {"type": "text", "content": "混合内容ABC中文"}
                    ]
                }
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(chinese_config, f, ensure_ascii=False, indent=2)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macros = manager.get_macros()
        assert macros[0]["name"] == "中文宏名称"
        assert macros[0]["steps"][0]["content"] == "这是中文输入内容"
        assert macros[1]["name"] == "混合Macro名称123"

    def test_utf8_special_characters(self, temp_dir):
        """测试UTF-8特殊字符"""
        config_path = os.path.join(temp_dir, "config.json")

        special_config = {
            "settings": {"hotkey": "!m"},
            "macros": [
                {
                    "id": 1,
                    "name": "特殊字符!@#$%^&*()",
                    "steps": [
                        {"type": "text", "content": "日本語テキスト"},
                        {"type": "text", "content": "한국어텍스트"},
                        {"type": "text", "content": "Emoji"}
                    ]
                }
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(special_config, f, ensure_ascii=False, indent=2)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macros = manager.get_macros()
        assert "特殊字符" in macros[0]["name"]
        assert macros[0]["steps"][0]["content"] == "日本語テキスト"
        assert macros[0]["steps"][1]["content"] == "한국어텍스트"

    def test_default_config_contains_chinese(self):
        """测试默认配置包含中文"""
        default_config = MockConfigManager.DEFAULT_CONFIG

        # 验证默认配置中的中文内容
        assert "测试宏" in str(default_config)

    # ------------------------------------------------------------------------
    # 配置查询测试
    # ------------------------------------------------------------------------

    def test_get_settings(self, temp_dir):
        """测试获取设置"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {
                "hotkey": "!n",
                "menuPosition": "cursor",
                "theme": "light"
            },
            "macros": []
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        settings = manager.get_settings()
        assert settings["hotkey"] == "!n"
        assert settings["menuPosition"] == "cursor"
        assert settings["theme"] == "light"

    def test_get_macros(self, temp_dir):
        """测试获取宏列表"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {},
            "macros": [
                {"id": 1, "name": "macro1", "steps": []},
                {"id": 2, "name": "macro2", "steps": []},
                {"id": 3, "name": "macro3", "steps": []}
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macros = manager.get_macros()
        assert len(macros) == 3
        assert macros[0]["id"] == 1
        assert macros[1]["name"] == "macro2"

    def test_get_macro_by_id_found(self, temp_dir):
        """测试根据ID获取存在的宏"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {},
            "macros": [
                {"id": 1, "name": "macro1", "steps": []},
                {"id": 5, "name": "macro5", "steps": []}
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macro = manager.get_macro_by_id(5)
        assert macro is not None
        assert macro["name"] == "macro5"

    def test_get_macro_by_id_not_found(self, temp_dir):
        """测试根据ID获取不存在的宏"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {},
            "macros": [
                {"id": 1, "name": "macro1", "steps": []}
            ]
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macro = manager.get_macro_by_id(999)
        assert macro is None

    def test_get_empty_macros(self, temp_dir):
        """测试获取空的宏列表"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {},
            "macros": []
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        macros = manager.get_macros()
        assert macros == []

    def test_get_empty_settings(self, temp_dir):
        """测试获取空的设置"""
        config_path = os.path.join(temp_dir, "config.json")

        config = {
            "settings": {},
            "macros": []
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config, f)

        manager = MockConfigManager()
        manager.initialize(config_path)
        manager.load()

        settings = manager.get_settings()
        assert settings == {}

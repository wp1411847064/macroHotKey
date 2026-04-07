"""
测试数据生成器
用于生成各种测试配置和数据
"""

import json
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any
import shutil


class TestDataGenerator:
    """测试数据生成器"""

    @staticmethod
    def create_default_config() -> Dict[str, Any]:
        """创建默认测试配置"""
        return {
            "settings": {
                "hotkey": "!m",
                "menuPosition": "center",
                "theme": "dark"
            },
            "macros": [
                {
                    "id": 1,
                    "name": "测试宏1",
                    "steps": [
                        {"type": "text", "content": "hello world"}
                    ]
                },
                {
                    "id": 2,
                    "name": "测试宏2",
                    "steps": [
                        {"type": "text", "content": "test input"},
                        {"type": "key", "content": "Enter"}
                    ]
                },
                {
                    "id": 3,
                    "name": "延迟测试宏",
                    "steps": [
                        {"type": "text", "content": "start"},
                        {"type": "sleep", "ms": 500},
                        {"type": "text", "content": "end"}
                    ]
                }
            ]
        }

    @staticmethod
    def create_ssh_login_macro() -> Dict[str, Any]:
        """创建 SSH 登录测试宏"""
        return {
            "id": 1,
            "name": "SSH 登录测试",
            "steps": [
                {"type": "text", "content": "root"},
                {"type": "key", "content": "Enter"},
                {"type": "sleep", "ms": 800},
                {"type": "text", "content": "password123"},
                {"type": "key", "content": "Enter"}
            ]
        }

    @staticmethod
    def create_special_keys_macro() -> Dict[str, Any]:
        """创建特殊键测试宏"""
        return {
            "id": 1,
            "name": "特殊键测试",
            "steps": [
                {"type": "text", "content": "line1"},
                {"type": "key", "content": "Enter"},
                {"type": "text", "content": "line2"},
                {"type": "key", "content": "Tab"},
                {"type": "text", "content": "indented"},
                {"type": "key", "content": "Backspace"}
            ]
        }

    @staticmethod
    def create_utf8_macro() -> Dict[str, Any]:
        """创建 UTF-8 中文测试宏"""
        return {
            "id": 1,
            "name": "中文测试_生产环境",
            "steps": [
                {"type": "text", "content": "用户名：管理员"},
                {"type": "key", "content": "Enter"},
                {"type": "text", "content": "密码：测试密码123"}
            ]
        }

    @staticmethod
    def create_emoji_macro() -> Dict[str, Any]:
        """创建 Emoji 测试宏"""
        return {
            "id": 1,
            "name": "Emoji测试",
            "steps": [
                {"type": "text", "content": "测试Emoji: 🚀 💻 👍"},
                {"type": "key", "content": "Enter"},
                {"type": "text", "content": "测试特殊符号: ©®™ §¶"}
            ]
        }

    @staticmethod
    def create_max_macros_config(count: int = 20) -> Dict[str, Any]:
        """创建最大数量宏配置"""
        macros = []
        for i in range(1, count + 1):
            macros.append({
                "id": i,
                "name": f"宏{i}",
                "steps": [
                    {"type": "text", "content": f"output{i}"}
                ]
            })

        return {
            "settings": {
                "hotkey": "!m",
                "menuPosition": "center",
                "theme": "dark"
            },
            "macros": macros
        }

    @staticmethod
    def create_empty_macro() -> Dict[str, Any]:
        """创建空内容宏"""
        return {
            "id": 1,
            "name": "空宏",
            "steps": []
        }

    @staticmethod
    def create_long_name_macro() -> Dict[str, Any]:
        """创建超长名称宏"""
        return {
            "id": 1,
            "name": "这是一个非常长的宏名称，测试菜单显示时是否能够正确处理超长文本，是否会被截断或换行显示",
            "steps": [
                {"type": "text", "content": "test"}
            ]
        }

    @staticmethod
    def create_invalid_json() -> str:
        """创建无效 JSON（语法错误）"""
        return '''{
            "macros": [
                {
                    "id": 1
                    "name": "缺少逗号"
                }
            ]
        }'''

    @staticmethod
    def create_empty_config() -> Dict[str, Any]:
        """创建空配置"""
        return {}

    @staticmethod
    def create_no_macros_config() -> Dict[str, Any]:
        """创建无宏配置"""
        return {
            "settings": {
                "hotkey": "!m",
                "menuPosition": "center",
                "theme": "dark"
            },
            "macros": []
        }

    def write_config_to_temp(self, config: Dict[str, Any]) -> Path:
        """
        将配置写入临时文件

        Args:
            config: 配置字典

        Returns:
            临时文件路径
        """
        temp_dir = tempfile.mkdtemp()
        config_path = Path(temp_dir) / "macros.json"
        config_path.write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )
        return config_path


class TempConfigManager:
    """临时配置管理器"""

    def __init__(self):
        self.temp_dirs: List[Path] = []
        self.generator = TestDataGenerator()

    def create_config(self, config_type: str = "default") -> Path:
        """
        创建指定类型的临时配置文件

        Args:
            config_type: 配置类型
                - default: 默认配置
                - ssh: SSH 登录宏
                - special_keys: 特殊键测试
                - utf8: 中文测试
                - emoji: Emoji 测试
                - max20: 20 个宏
                - empty_macro: 空宏
                - long_name: 超长名称
                - empty: 空配置
                - no_macros: 无宏配置

        Returns:
            配置文件路径
        """
        config_map = {
            "default": self.generator.create_default_config(),
            "ssh": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_ssh_login_macro()]
            },
            "special_keys": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_special_keys_macro()]
            },
            "utf8": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_utf8_macro()]
            },
            "emoji": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_emoji_macro()]
            },
            "max20": self.generator.create_max_macros_config,
            "empty_macro": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_empty_macro()]
            },
            "long_name": lambda: {
                "settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"},
                "macros": [self.generator.create_long_name_macro()]
            },
            "empty": self.generator.create_empty_config,
            "no_macros": self.generator.create_no_macros_config,
        }

        config = config_map.get(config_type, self.generator.create_default_config)

        if callable(config):
            config = config()

        temp_dir = tempfile.mkdtemp()
        self.temp_dirs.append(Path(temp_dir))

        config_path = Path(temp_dir) / "macros.json"
        config_path.write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )

        return config_path

    def create_invalid_config(self) -> Path:
        """创建包含无效 JSON 的配置文件"""
        temp_dir = tempfile.mkdtemp()
        self.temp_dirs.append(Path(temp_dir))

        config_path = Path(temp_dir) / "macros.json"
        config_path.write_text(
            self.generator.create_invalid_json(),
            encoding='utf-8'
        )
        return config_path

    def cleanup(self):
        """清理所有临时目录"""
        for temp_dir in self.temp_dirs:
            try:
                shutil.rmtree(temp_dir)
            except Exception:
                pass
        self.temp_dirs = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()

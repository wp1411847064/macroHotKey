"""
AHK宏热键工具测试包

测试模块:
- test_config.py: 配置管理测试
- test_ui.py: UI模块测试
- test_macro.py: 宏执行测试
- test_helpers.py: 辅助工具和fixtures

运行测试:
    pytest
    pytest -v
    pytest -m unit
    pytest -m integration
    pytest --cov=src
"""

__version__ = "1.0.0"
__all__ = [
    "test_config",
    "test_ui",
    "test_macro",
    "test_helpers",
]

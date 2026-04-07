"""
conftest.py - pytest配置和共享fixtures
"""

import os
import sys
import pytest

# 添加src目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def pytest_configure(config):
    """pytest配置钩子"""
    config.addinivalue_line("markers", "slow: marks tests as slow")
    config.addinivalue_line("markers", "integration: marks tests as integration tests")
    config.addinivalue_line("markers", "unit: marks tests as unit tests")
    config.addinivalue_line("markers", "ahk: marks tests that require AutoHotkey")


def pytest_collection_modifyitems(config, items):
    """修改测试项集合"""
    # 自动添加标记
    for item in items:
        # 如果测试没有标记，添加unit标记
        if not any(marker.name in ["unit", "integration", "slow"] for marker in item.own_markers):
            item.add_marker(pytest.mark.unit)


@pytest.fixture
def temp_dir():
    """临时目录fixture"""
    import tempfile
    import shutil
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="session")
def test_dir():
    """测试目录路径"""
    return os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="session")
def src_dir():
    """源代码目录路径"""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

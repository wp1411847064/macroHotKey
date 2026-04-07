"""
pytest 配置文件
提供共享的 fixtures 和配置
"""

import pytest
import tempfile
import shutil
import json
from pathlib import Path
import sys

# 添加项目路径
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from tests.utils.ahk_helper import AHKProcess
from tests.utils.test_data import TestDataGenerator


@pytest.fixture(scope="session")
def project_root():
    """返回项目根目录"""
    return PROJECT_ROOT


@pytest.fixture(scope="function")
def temp_config():
    """创建临时配置文件的 fixture"""
    temp_dir = tempfile.mkdtemp()
    config_path = Path(temp_dir) / "macros.json"
    generator = TestDataGenerator()
    config = generator.create_default_config()
    config_path.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding='utf-8'
    )
    yield config_path
    shutil.rmtree(temp_dir)


@pytest.fixture(scope="function")
def temp_config_manager():
    """提供临时配置管理器"""
    from tests.utils.test_data import TempConfigManager
    manager = TempConfigManager()
    yield manager
    manager.cleanup()


@pytest.fixture(scope="function")
def ahk_process(request):
    """启动 AHK 进程的 fixture"""
    process = None

    def _start(config_path=None):
        nonlocal process
        process = AHKProcess(config_path=config_path)
        if not process.start(timeout=10.0):
            pytest.skip("无法启动 AHK 进程")
        return process

    yield _start

    if process:
        process.stop(force=True)


@pytest.fixture(scope="function")
def notepad_window():
    """创建记事本窗口的 fixture"""
    from tests.utils.window_helper import WindowHelper
    import time

    hwnd = WindowHelper.create_notepad_window()
    if hwnd == 0:
        pytest.skip("无法创建记事本窗口")

    yield hwnd

    WindowHelper.close_window(hwnd)
    time.sleep(0.2)


# 导入 json 用于 temp_config fixture
import json


def pytest_configure(config):
    """配置 pytest"""
    config.addinivalue_line(
        "markers", "p0: 标记 P0 核心测试"
    )
    config.addinivalue_line(
        "markers", "p1: 标记 P1 重要测试"
    )
    config.addinivalue_line(
        "markers", "p2: 标记 P2 边缘测试"
    )
    config.addinivalue_line(
        "markers", "needs_ahk: 需要 AutoHotkey 已安装"
    )


def pytest_collection_modifyitems(config, items):
    """修改测试项"""
    for item in items:
        # 自动添加 needs_ahk 标记给所有测试
        item.add_marker(pytest.mark.needs_ahk)

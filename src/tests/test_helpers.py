"""
test_helpers.py - 辅助工具和fixtures
为AHK宏热键工具提供测试辅助函数和pytest fixtures
"""

import os
import json
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Generator, Any
from contextlib import contextmanager

import pytest


# ============================================================================
# AHK可执行文件路径处理
# ============================================================================

# 可能的AHK可执行文件路径
AHK_POSSIBLE_PATHS = [
    r"C:\Program Files\AutoHotkey\v2\AutoHotkey.exe",
    r"C:\Program Files\AutoHotkey\AutoHotkey.exe",
    r"C:\Program Files (x86)\AutoHotkey\v2\AutoHotkey.exe",
    r"C:\Program Files (x86)\AutoHotkey\AutoHotkey.exe",
]


def find_ahk_executable() -> Optional[str]:
    """
    查找AHK可执行文件路径

    搜索顺序:
    1. 环境变量 AUTOHOTKEY_PATH
    2. 预定义的可能路径
    3. 系统PATH环境变量

    Returns:
        AHK可执行文件的完整路径，如果未找到则返回None
    """
    # 1. 检查环境变量
    env_path = os.environ.get("AUTOHOTKEY_PATH")
    if env_path and os.path.isfile(env_path):
        return env_path

    # 2. 检查预定义路径
    for path in AHK_POSSIBLE_PATHS:
        if os.path.isfile(path):
            return path

    # 3. 在PATH中查找
    try:
        result = subprocess.run(
            ["where", "AutoHotkey.exe"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            paths = result.stdout.strip().split("\n")
            for path in paths:
                path = path.strip()
                if os.path.isfile(path):
                    return path
    except (subprocess.SubprocessError, FileNotFoundError):
        pass

    return None


def get_ahk_version(ahk_path: str) -> Optional[str]:
    """
    获取AHK可执行文件的版本

    Args:
        ahk_path: AHK可执行文件路径

    Returns:
        版本字符串，如果获取失败则返回None
    """
    if not os.path.isfile(ahk_path):
        return None

    try:
        # 获取文件版本信息
        result = subprocess.run(
            ["powershell", "-Command",
             f"(Get-ItemProperty '{ahk_path}').VersionInfo.FileVersion"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            version = result.stdout.strip()
            return version if version else None
    except subprocess.SubprocessError:
        pass

    return None


# ============================================================================
# AHK进程控制工具
# ============================================================================

class AHKProcessManager:
    """AHK进程管理器"""

    def __init__(self, ahk_path: Optional[str] = None):
        self.ahk_path = ahk_path or find_ahk_executable()
        self.running_processes: List[subprocess.Popen] = []

    def is_available(self) -> bool:
        """检查AHK是否可用"""
        return self.ahk_path is not None and os.path.isfile(self.ahk_path)

    def run_script(self, script_path: str, timeout: int = 5) -> subprocess.CompletedProcess:
        """
        运行AHK脚本并返回结果

        Args:
            script_path: 脚本路径
            timeout: 超时时间（秒）

        Returns:
            CompletedProcess对象
        """
        if not self.is_available():
            raise RuntimeError("AHK可执行文件未找到")

        if not os.path.isfile(script_path):
            raise FileNotFoundError(f"脚本文件不存在: {script_path}")

        result = subprocess.run(
            [self.ahk_path, "/script", script_path],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        return result

    def start_script(self, script_path: str) -> subprocess.Popen:
        """
        启动AHK脚本（非阻塞）

        Args:
            script_path: 脚本路径

        Returns:
            Popen对象
        """
        if not self.is_available():
            raise RuntimeError("AHK可执行文件未找到")

        process = subprocess.Popen(
            [self.ahk_path, "/script", script_path],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        self.running_processes.append(process)
        return process

    def terminate_all(self):
        """终止所有正在运行的AHK进程"""
        for process in self.running_processes:
            try:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
            except Exception:
                pass
        self.running_processes.clear()

    def find_ahk_processes(self) -> List[Dict[str, Any]]:
        """
        查找系统中运行的AHK进程

        Returns:
            进程信息列表
        """
        processes = []
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 "Get-Process | Where-Object {$_.ProcessName -like '*AutoHotkey*'} | "
                 "Select-Object ProcessName, Id, Path | ConvertTo-Json"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                import json
                data = json.loads(result.stdout)
                if isinstance(data, dict):
                    processes.append(data)
                elif isinstance(data, list):
                    processes.extend(data)
        except (subprocess.SubprocessError, json.JSONDecodeError):
            pass
        return processes


# ============================================================================
# 配置文件临时生成工具
# ============================================================================

@contextmanager
def temp_config_file(config_data: Optional[Dict] = None, suffix: str = ".json") -> Generator[str, None, None]:
    """
    创建临时配置文件

    Args:
        config_data: 配置数据字典，如果为None则使用默认配置
        suffix: 文件后缀名

    Yields:
        临时文件的完整路径
    """
    if config_data is None:
        config_data = get_default_config()

    temp_file = tempfile.NamedTemporaryFile(
        mode='w',
        suffix=suffix,
        delete=False,
        encoding='utf-8'
    )

    try:
        json.dump(config_data, temp_file, ensure_ascii=False, indent=2)
        temp_file.close()
        yield temp_file.name
    finally:
        try:
            os.unlink(temp_file.name)
        except FileNotFoundError:
            pass


@contextmanager
def temp_ahk_script(script_content: str, suffix: str = ".ahk") -> Generator[str, None, None]:
    """
    创建临时AHK脚本文件

    Args:
        script_content: 脚本内容
        suffix: 文件后缀名

    Yields:
        临时文件的完整路径
    """
    temp_file = tempfile.NamedTemporaryFile(
        mode='w',
        suffix=suffix,
        delete=False,
        encoding='utf-8'
    )

    try:
        temp_file.write(script_content)
        temp_file.close()
        yield temp_file.name
    finally:
        try:
            os.unlink(temp_file.name)
        except FileNotFoundError:
            pass


@contextmanager
def temp_directory() -> Generator[str, None, None]:
    """
    创建临时目录

    Yields:
        临时目录的完整路径
    """
    temp_dir = tempfile.mkdtemp()
    try:
        yield temp_dir
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)


def get_default_config() -> Dict:
    """
    获取默认配置

    Returns:
        默认配置字典
    """
    return {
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


def get_valid_configs() -> List[Dict]:
    """
    获取多种有效配置（用于参数化测试）

    Returns:
        有效配置列表
    """
    return [
        # 基本配置
        {
            "settings": {"hotkey": "!m", "menuPosition": "center"},
            "macros": [{"id": 1, "name": "测试", "steps": []}]
        },
        # 多宏配置
        {
            "settings": {"hotkey": "!m", "menuPosition": "cursor"},
            "macros": [
                {"id": 1, "name": "宏1", "steps": [{"type": "text", "content": "test1"}]},
                {"id": 2, "name": "宏2", "steps": [{"type": "key", "content": "Enter"}]},
                {"id": 3, "name": "宏3", "steps": [{"type": "sleep", "ms": 100}]}
            ]
        },
        # 中文配置
        {
            "settings": {"hotkey": "!m", "menuPosition": "center"},
            "macros": [{"id": 1, "name": "中文测试宏", "steps": [{"type": "text", "content": "中文内容"}]}]
        },
        # 组合键配置
        {
            "settings": {"hotkey": "!m"},
            "macros": [{
                "id": 1,
                "name": "组合键宏",
                "steps": [
                    {"type": "combo", "content": "^c"},
                    {"type": "combo", "content": "!tab"}
                ]
            }]
        }
    ]


def get_invalid_configs() -> List[tuple]:
    """
    获取无效配置及其预期错误（用于参数化测试）

    Returns:
        (配置, 预期错误关键词) 元组列表
    """
    return [
        # 缺少settings
        ({"macros": []}, "settings"),
        # 缺少macros
        ({"settings": {}}, "macros"),
        # settings类型错误
        ({"settings": "invalid", "macros": []}, "settings"),
        # macros类型错误
        ({"settings": {}, "macros": "invalid"}, "macros"),
        # 宏缺少id
        ({"settings": {}, "macros": [{"name": "test", "steps": []}]}, "id"),
        # 宏缺少name
        ({"settings": {}, "macros": [{"id": 1, "steps": []}]}, "name"),
        # 宏缺少steps
        ({"settings": {}, "macros": [{"id": 1, "name": "test"}]}, "steps"),
        # steps类型错误
        ({"settings": {}, "macros": [{"id": 1, "name": "test", "steps": "invalid"}]}, "steps"),
        # 步骤缺少type
        ({"settings": {}, "macros": [{"id": 1, "name": "test", "steps": [{"content": "test"}]}]}, "type"),
        # 步骤未知type
        ({"settings": {}, "macros": [{"id": 1, "name": "test", "steps": [{"type": "unknown", "content": "test"}]}]}, "未知的步骤类型"),
    ]


# ============================================================================
# 窗口操作辅助函数
# ============================================================================

class WindowHelper:
    """窗口操作辅助类"""

    @staticmethod
    def get_active_window_title() -> Optional[str]:
        """获取当前活动窗口标题"""
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 "(Get-Process | Where-Object {$_.MainWindowHandle -eq (Get-ForegroundWindow)}).MainWindowTitle"],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0:
                return result.stdout.strip() or None
        except subprocess.SubprocessError:
            pass
        return None

    @staticmethod
    def find_window_by_title(title_pattern: str) -> Optional[int]:
        """
        根据标题模式查找窗口

        Args:
            title_pattern: 窗口标题模式（支持通配符）

        Returns:
            窗口句柄，如果未找到则返回None
        """
        try:
            result = subprocess.run(
                ["powershell", "-Command",
                 f"(Get-Process | Where-Object {{$_.MainWindowTitle -like '*{title_pattern}*'}}).Id"],
                capture_output=True,
                text=True,
                timeout=2
            )
            if result.returncode == 0 and result.stdout.strip():
                try:
                    return int(result.stdout.strip().split("\n")[0])
                except ValueError:
                    pass
        except subprocess.SubprocessError:
            pass
        return None

    @staticmethod
    def is_window_visible(hwnd: int) -> bool:
        """检查窗口是否可见"""
        # 简化实现，避免复杂的PowerShell命令
        # 实际测试中可以使用mock
        return hwnd != 0


# ============================================================================
# pytest Fixtures
# ============================================================================

@pytest.fixture(scope="session")
def ahk_path() -> Optional[str]:
    """AHK可执行文件路径fixture"""
    return find_ahk_executable()


@pytest.fixture(scope="session")
def ahk_available(ahk_path) -> bool:
    """AHK是否可用的fixture"""
    return ahk_path is not None and os.path.isfile(ahk_path)


@pytest.fixture
def ahk_manager() -> Generator[AHKProcessManager, None, None]:
    """AHK进程管理器fixture"""
    manager = AHKProcessManager()
    yield manager
    manager.terminate_all()


@pytest.fixture
def temp_config() -> Generator[str, None, None]:
    """临时配置文件fixture"""
    with temp_config_file() as config_path:
        yield config_path


@pytest.fixture
def temp_dir() -> Generator[str, None, None]:
    """临时目录fixture"""
    with temp_directory() as dir_path:
        yield dir_path


@pytest.fixture
def default_config() -> Dict:
    """默认配置fixture"""
    return get_default_config()


@pytest.fixture
def window_helper() -> WindowHelper:
    """窗口辅助工具fixture"""
    return WindowHelper()


@pytest.fixture
def src_dir() -> str:
    """源代码目录fixture"""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# ============================================================================
# 断言辅助函数
# ============================================================================

def assert_json_equal(actual: str, expected: Dict) -> None:
    """
    断言JSON字符串等于预期字典

    Args:
        actual: JSON字符串
        expected: 预期字典
    """
    actual_dict = json.loads(actual)
    assert actual_dict == expected


def assert_file_contains(file_path: str, expected_content: str) -> None:
    """
    断言文件包含指定内容

    Args:
        file_path: 文件路径
        expected_content: 预期内容
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    assert expected_content in content


def assert_file_exists(file_path: str) -> None:
    """
    断言文件存在

    Args:
        file_path: 文件路径
    """
    assert os.path.isfile(file_path), f"文件不存在: {file_path}"


def assert_valid_json(file_path: str) -> Dict:
    """
    断言文件是有效的JSON并返回解析后的数据

    Args:
        file_path: 文件路径

    Returns:
        解析后的JSON数据
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        return json.load(f)

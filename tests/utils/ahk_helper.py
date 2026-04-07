"""
AHK 进程管理工具
用于启动、停止和管理 AutoHotkey 进程
"""

import subprocess
import psutil
import time
import os
import shutil
import tempfile
from pathlib import Path
from typing import Optional, List, Dict
import win32api
import win32con
import win32process


class AHKProcess:
    """AHK 进程管理器 - 负责启动、停止和监控 AHK 进程"""

    # 常见 AHK 安装路径
    COMMON_PATHS = [
        Path(r"C:\Program Files\AutoHotkey\v2\AutoHotkey.exe"),
        Path(r"C:\Program Files\AutoHotkey\AutoHotkey.exe"),
        Path(r"C:\Program Files (x86)\AutoHotkey\v2\AutoHotkey.exe"),
        Path(r"C:\Program Files (x86)\AutoHotkey\AutoHotkey.exe"),
        Path(r"C:\tools\AutoHotkey\AutoHotkey.exe"),
    ]

    def __init__(self, script_path: Path = None, config_path: Path = None):
        """
        初始化 AHK 进程管理器

        Args:
            script_path: AHK 脚本路径
            config_path: 配置文件路径
        """
        self.script_path = script_path
        self.config_path = config_path
        self.process: Optional[subprocess.Popen] = None
        self.pid: Optional[int] = None
        self.ahk_exe: Optional[Path] = None
        self.temp_dir: Optional[Path] = None

    def _find_ahk_executable(self) -> Path:
        """查找 AutoHotkey 可执行文件"""
        # 首先检查环境变量
        ahk_path = os.environ.get('AUTOHOTKEY_PATH')
        if ahk_path and Path(ahk_path).exists():
            return Path(ahk_path)

        # 检查常见路径
        for path in self.COMMON_PATHS:
            if path.exists():
                return path

        # 尝试在 PATH 中查找
        try:
            result = subprocess.run(['where', 'AutoHotkey.exe'],
                                    capture_output=True, text=True)
            if result.returncode == 0:
                path = Path(result.stdout.strip().split('\n')[0])
                if path.exists():
                    return path
        except Exception:
            pass

        raise RuntimeError(
            "未找到 AutoHotkey.exe。请确保已安装 AHK v2，或设置 AUTOHOTKEY_PATH 环境变量。\n"
            "常见安装路径: https://www.autohotkey.com/"
        )

    def _kill_existing(self):
        """结束已存在的同名脚本进程"""
        # 部署模式下寻找 main.ahk，否则使用当前脚本名
        script_name = self.script_path.name if self.script_path else "main.ahk"
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmdline = proc.info.get('cmdline', [])
                if cmdline and script_name in ' '.join(str(c) for c in cmdline):
                    proc.terminate()
                    proc.wait(timeout=2)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.TimeoutExpired):
                try:
                    proc.kill()
                    proc.wait(timeout=1)
                except Exception:
                    pass

    def _deploy_script(self) -> Optional[Path]:
        """如果只有 config_path 没有 script_path，部署 main.ahk 到临时目录"""
        if self.script_path:
            return self.script_path

        if not self.config_path:
            return None

        # 定位项目根目录（ahk_helper.py 在 tests/utils/ 下）
        project_root = Path(__file__).parent.parent.parent
        src_dir = project_root / "src"
        if not src_dir.exists():
            print(f"[错误] 找不到 src 目录: {src_dir}")
            return None

        # 创建临时目录
        self.temp_dir = Path(tempfile.mkdtemp(prefix="ahk_test_"))

        # 复制所有 .ahk 文件到临时目录
        for ahk_file in src_dir.glob("*.ahk"):
            shutil.copy2(ahk_file, self.temp_dir / ahk_file.name)

        # 复制配置文件为 macros.json
        shutil.copy2(self.config_path, self.temp_dir / "macros.json")

        return self.temp_dir / "main.ahk"

    def start(self, timeout: float = 10.0) -> bool:
        """
        启动 AHK 脚本

        Args:
            timeout: 等待启动超时时间（秒）

        Returns:
            启动是否成功
        """
        self._kill_existing()

        try:
            self.ahk_exe = self._find_ahk_executable()
        except RuntimeError as e:
            print(f"[错误] {e}")
            return False

        # 自动部署脚本
        script_to_run = self._deploy_script()
        if self.config_path and not script_to_run:
            return False

        # 构建命令行和工作目录
        cmd = [str(self.ahk_exe)]
        cwd = None
        if script_to_run:
            cmd.append(str(script_to_run))
            cmd.append("--test")
            cwd = script_to_run.parent

        try:
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding='utf-8',
                cwd=cwd
            )
            self.pid = self.process.pid

            # 等待进程就绪
            return self._wait_for_ready(timeout)
        except Exception as e:
            print(f"[错误] 启动 AHK 失败: {e}")
            return False

    def _wait_for_ready(self, timeout: float) -> bool:
        """等待进程就绪"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.process.poll() is not None:
                # 进程已退出
                stdout, stderr = self.process.communicate()
                print(f"[错误] AHK 进程异常退出\nstdout: {stdout}\nstderr: {stderr}")
                return False

            # 检查进程是否存在且可访问
            try:
                proc = psutil.Process(self.pid)
                if proc.status() != psutil.STATUS_ZOMBIE:
                    time.sleep(0.5)
                    return True
            except psutil.NoSuchProcess:
                return False
            time.sleep(0.1)

        return False

    def stop(self, force: bool = False, timeout: float = 5.0) -> bool:
        """
        停止 AHK 进程

        Args:
            force: 是否强制终止
            timeout: 等待超时时间

        Returns:
            停止是否成功
        """
        if not self.process:
            self._cleanup_temp_dir()
            return True

        try:
            if force:
                self.process.kill()
            else:
                self.process.terminate()

            self.process.wait(timeout=timeout)

            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()

            return True
        except Exception as e:
            print(f"[警告] 停止进程失败: {e}")
            return False
        finally:
            self.process = None
            self.pid = None
            self._cleanup_temp_dir()

    def _cleanup_temp_dir(self):
        """清理临时目录"""
        if self.temp_dir and self.temp_dir.exists():
            try:
                shutil.rmtree(self.temp_dir)
            except Exception:
                pass
            self.temp_dir = None

    def is_running(self) -> bool:
        """检查进程是否仍在运行"""
        return self.process is not None and self.process.poll() is None

    def get_memory_usage(self) -> Optional[float]:
        """
        获取内存占用（MB）

        Returns:
            内存占用 MB，如果进程不存在返回 None
        """
        if not self.pid:
            return None

        try:
            proc = psutil.Process(self.pid)
            return proc.memory_info().rss / 1024 / 1024
        except psutil.NoSuchProcess:
            return None

    def get_cpu_percent(self) -> Optional[float]:
        """
        获取 CPU 占用百分比

        Returns:
            CPU 百分比，如果进程不存在返回 None
        """
        if not self.pid:
            return None

        try:
            proc = psutil.Process(self.pid)
            return proc.cpu_percent(interval=0.5)
        except psutil.NoSuchProcess:
            return None

    @staticmethod
    def find_all_ahk_processes() -> List[Dict]:
        """查找所有 AHK 进程"""
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if 'autohotkey' in proc.info['name'].lower():
                    processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cmdline': proc.info.get('cmdline', [])
                    })
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        return processes

    def send_command(self, command: str) -> bool:
        """
        向 AHK 进程发送命令（通过窗口消息）

        Args:
            command: 命令字符串

        Returns:
            发送是否成功
        """
        # 这里可以通过命名管道或窗口消息实现
        # 暂时返回 False，需要 AHK 端配合
        return False


class AHKTestHelper:
    """AHK 测试辅助类"""

    @staticmethod
    def is_ahk_installed() -> bool:
        """检查是否安装了 AHK"""
        try:
            AHKProcess()._find_ahk_executable()
            return True
        except RuntimeError:
            return False

    @staticmethod
    def get_ahk_version() -> Optional[str]:
        """获取 AHK 版本"""
        try:
            ahk = AHKProcess()
            exe_path = ahk._find_ahk_executable()
            # 获取文件版本信息
            info = win32api.GetFileVersionInfo(str(exe_path), "\\")
            ms = info['FileVersionMS']
            ls = info['FileVersionLS']

            # 使用 ctypes 进行位操作
            from ctypes import c_ulong
            def hiword(dword):
                return c_ulong(dword).value >> 16
            def loword(dword):
                return c_ulong(dword).value & 0xFFFF

            version = f"{hiword(ms)}.{loword(ms)}.{hiword(ls)}.{loword(ls)}"
            return version
        except Exception:
            return None

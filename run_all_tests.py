#!/usr/bin/env python3
"""
AHK 宏热键工具 - 测试入口脚本

这是一个简单的入口脚本，实际测试逻辑在 tests/run_tests.py 中
"""

import sys
from pathlib import Path

# 添加 tests 目录到路径
sys.path.insert(0, str(Path(__file__).parent / "tests"))

from tests.run_tests import main

if __name__ == "__main__":
    sys.exit(main())

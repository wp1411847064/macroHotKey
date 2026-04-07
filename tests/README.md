# AHK 宏热键工具 - 自动化测试套件

## 测试覆盖范围

本测试套件覆盖以下测试用例（共 31 个）：

### 热键触发测试 (3个)
- TC-001: 全局热键唤出菜单 (P0)
- TC-002: 在任意窗口触发热键 (P0)
- TC-003: 热键防重复触发 (P1)

### 菜单显示测试 (4个)
- TC-004: 菜单内容正确性 (P0)
- TC-005: 菜单样式检查 (P1)
- TC-006: 菜单位置测试 (P1)
- TC-010: ESC 关闭菜单 (P0)

### 数字键选择测试 (3个)
- TC-007: 按数字键执行宏（1-9）(P0)
- TC-008: 按 0 执行第 10 个宏 (P0)
- TC-009: 无效数字处理 (P1)

### 宏执行测试 (5个)
- TC-012: 纯文本输入 (P0)
- TC-013: 特殊键输入 (P0)
- TC-014: 延迟执行 (P0)
- TC-015: 复杂序列（SSH 登录场景）(P0)
- TC-017: 执行后焦点回归 (P0)

### 配置文件测试 (5个)
- TC-019: 有效 JSON 加载 (P0)
- TC-020: UTF-8 中文支持 (P0)
- TC-022: JSON 语法错误处理 (P1)
- TC-024: 空配置文件 (P1)
- TC-026: 配置手动重载 (P1)

### 性能测试 (3个)
- TC-028: 内存占用测试 (P1)
- TC-029: 菜单唤出延迟 (P1)
- TC-031: 长时间运行稳定性 (P2)

### 边界条件测试 (8个)
- TC-038: 最大宏数量（20个）(P1)
- TC-040: 空宏内容 (P1)
- TC-046: 宏执行中断（ESC键）(P1)
- TC-047: 宏执行时目标窗口关闭 (P1)
- TC-048: 配置文件被其他程序占用 (P1)
- TC-049: 热键冲突处理 (P1)
- TC-050: 超长宏名称显示 (P2)
- TC-051: 特殊字符输入（Emoji）(P2)

## 使用方法

### 1. 列出所有测试用例
```bash
cd tests
python run_tests.py --list
```

### 2. 运行所有测试
```bash
cd tests
python run_tests.py
```

### 3. 只运行 P0 核心测试
```bash
cd tests
python run_tests.py --p0-only
```

### 4. 运行指定类别的测试
```bash
cd tests
python run_tests.py --category hotkey    # 热键测试
cd tests
python run_tests.py --category menu      # 菜单测试
cd tests
python run_tests.py --category macro     # 宏执行测试
cd tests
python run_tests.py --category config    # 配置测试
cd tests
python run_tests.py --category performance  # 性能测试
cd tests
python run_tests.py --category boundary  # 边界测试
```

### 5. 使用 pytest 运行测试
```bash
# 运行所有测试
cd tests
python -m pytest

# 运行特定测试文件
cd tests
python -m pytest test_hotkey.py -v

# 运行特定测试类
cd tests
python -m pytest test_hotkey.py::TestHotkeyTrigger -v

# 运行特定测试方法
cd tests
python -m pytest test_hotkey.py::TestHotkeyTrigger::test_tc001_global_hotkey_trigger_menu -v
```

## 目录结构

```
tests/
├── run_tests.py          # 主测试运行器（推荐）
├── conftest.py           # pytest 配置
├── README.md             # 本文档
├── utils/                # 测试工具类
│   ├── __init__.py
│   ├── ahk_helper.py     # AHK 进程管理
│   ├── window_helper.py  # 窗口操作工具
│   ├── input_simulator.py # 输入模拟
│   └── test_data.py      # 测试数据生成器
├── test_hotkey.py        # 热键测试 (TC-001~003)
├── test_menu.py          # 菜单测试 (TC-004~006, TC-010)
├── test_macro.py         # 宏执行测试 (TC-007~009, TC-012~015, TC-017)
├── test_config.py        # 配置测试 (TC-019, TC-020, TC-022, TC-024, TC-026)
├── test_performance.py   # 性能测试 (TC-028, TC-029, TC-031)
├── test_compatibility.py # 兼容性测试 (TC-032, TC-036)
├── test_boundary.py      # 边界测试 (TC-038, TC-040, TC-046~051)
├── test_integration.py   # 集成测试
└── results/              # 测试结果输出目录
```

## 环境要求

1. **Python 3.8+**
2. **AutoHotkey v2** - 用于被测程序
   - 下载地址: https://www.autohotkey.com/
3. **Python 依赖包**:
   - pywin32 - Windows API 访问
   - psutil - 进程管理
   - pytest - 测试框架（可选）

### 安装依赖
```bash
pip install pywin32 psutil pytest
```

## 测试输出

测试完成后会生成 JSON 格式的报告，保存在 `tests/results/test_report.json`。

报告示例：
```json
{
  "timestamp": "2026-04-03T17:30:00",
  "summary": {
    "total": 31,
    "passed": 28,
    "failed": 2,
    "skipped": 1,
    "errors": 0,
    "duration": 45.23,
    "pass_rate": "90.3%"
  },
  "results": [...]
}
```

## 注意事项

1. **AHK 未安装**: 如果没有安装 AutoHotkey，测试会被自动跳过（SKIP），而不会报错。

2. **Windows 权限**: 某些测试可能需要管理员权限（如操作某些系统窗口）。

3. **测试干扰**: 测试过程中会模拟键盘输入，请避免在测试期间操作鼠标键盘。

4. **多显示器**: 多显示器测试需要实际的多显示器环境。

5. **Windows Terminal**: Windows Terminal 兼容性测试需要已安装 Windows Terminal。

## 问题排查

### 测试全部被跳过
- 检查 AutoHotkey 是否已安装
- 检查 `C:\Program Files\AutoHotkey\v2\AutoHotkey.exe` 是否存在

### 窗口操作失败
- 确保以正常权限运行（不要以管理员权限运行测试）
- 关闭可能干扰的其他应用程序

### 热键无响应
- 检查是否有其他程序占用了 Alt+M 热键
- 尝试重启测试

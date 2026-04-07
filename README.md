# AHK 宏热键工具

使用 AutoHotkey v2 编写的一个小工具，通过全局热键（默认 `Alt+M`）唤出宏菜单，一键执行预定义的文本输入、按键、组合键或延迟操作序列。

---

## 目录结构

| 路径 | 说明 |
|------|------|
| `src/` | 源代码 |
| `tests/` | 系统测试与自动化测试框架 |
| `docs/` | 文档目录（预留） |
| `run_all_tests.py` | 一键运行所有测试（含 src 单元测试 + 系统级集成测试） |
| `*.md` | 项目文档 |

---

## 核心源代码 (`src/`)

| 文件 | 作用 |
|------|------|
| `main.ahk` | 程序入口。负责初始化路径、日志、配置、UI、热键、托盘菜单，并注册宏执行回调。 |
| `macro.ahk` | 宏执行模块（`MacroExecutor` 类）。解析配置中的 `steps`，依次执行文本输入、按键、延迟、组合键，并处理 ESC 中断与焦点恢复。 |
| `ui.ahk` | 菜单 UI 模块（`MacroMenu` 类）。负责创建/显示/隐藏宏菜单窗口、渲染宏列表、处理数字键选择（1-9, 0, a-j）。 |
| `hotkey.ahk` | 热键管理模块（`HotkeyManager` 类）。注册/注销全局热键（Alt+M）及菜单内的数字热键，处理焦点保护与重复触发。 |
| `config.ahk` | 配置管理模块（`ConfigManager` 类）。加载 `macros.json`，支持 JSON 解析、配置验证、手动重载，缺失时自动生成默认配置。 |
| `json.ahk` | JSON 解析器。AHK v2 轻量级 JSON 加载库，被 `config.ahk` 依赖。 |
| `utils.ahk` | 通用工具模块。包含窗口操作（激活、获取句柄、发送文本/按键）、日志初始化、单实例检查（Mutex）等底层函数。 |
| `macros.json` | 默认宏配置文件示例。 |
| `config/macros.json` | 另一份配置模板/示例。 |
| `README.md` | 源码目录说明。 |
| `单元自测报告.md` | 单元测试结果记录。 |

## 自动化系统测试 (`tests/`)

| 文件 | 作用 |
|------|------|
| `run_tests.py` | 主测试运行器。内置 33 个自动化测试用例，覆盖热键、菜单、宏执行、配置、性能、边界条件，输出 JSON 报告。 |
| `test_hotkey.py` | 热键触发测试（TC-001 ~ TC-003）。验证全局热键唤出菜单、任意窗口触发、防重复触发。 |
| `test_menu.py` | 菜单显示测试（TC-004 ~ TC-006, TC-010 等）。验证菜单内容、样式、位置、ESC 关闭、托盘菜单项。 |
| `test_macro.py` | 宏执行测试（TC-007 ~ TC-009, TC-012 ~ TC-015, TC-017）。验证数字键执行、纯文本/特殊键/延迟输入、焦点回归。 |
| `test_integration.py` | 集成测试。验证完整工作流（打开记事本 → 唤出菜单 → 执行宏 → 验证输入 → 关闭）。 |
| `test_boundary.py` | 边界与异常测试（TC-038, TC-040, TC-046 ~ TC-051）。验证最大宏数量、空宏、ESC 中断、窗口关闭、文件占用、热键冲突、超长名称、Emoji。 |
| `test_config.py` | 配置加载测试。验证有效 JSON、UTF-8 中文、语法错误处理、空配置、手动重载。 |
| `test_compatibility.py` | 兼容性测试。 |
| `test_performance.py` | 性能测试（内存占用、唤出延迟、长时间稳定性）。 |
| `conftest.py` | pytest 共享 fixtures。 |
| `README.md` | 测试目录说明。 |

### 测试辅助工具 (`tests/utils/`)

| 文件 | 作用 |
|------|------|
| `ahk_helper.py` | AHK 进程管理。负责查找 AHK 可执行文件、启动/停止 AHK 脚本、查询进程状态与内存占用。 |
| `window_helper.py` | Windows API 封装。创建/关闭记事本、获取窗口句柄与样式、检测窗口可见性、显示器信息、焦点切换，自动处理记事本“保存”确认弹窗。 |
| `input_simulator.py` | 输入模拟。模拟 Alt+M、ESC、数字键、字母键、托盘菜单消息等。 |
| `test_data.py` | 临时配置管理。在运行时为不同测试场景生成临时 `macros.json`。 |

## 源码内单元测试 (`src/tests/`)

| 文件 | 作用 |
|------|------|
| `test_config.py` | 配置管理模块单元测试。 |
| `test_helpers.py` | 工具函数单元测试。 |
| `test_macro.py` | 宏执行器单元测试。 |
| `test_ui.py` | UI 模块单元测试。 |
| `conftest.py` | pytest fixtures。 |
| `pytest.ini` | pytest 配置。 |
| `README.md` | 单元测试说明。 |

---

## 项目文档

| 文件 | 作用 |
|------|------|
| `需求文档.md` | 产品需求定义。 |
| `开发设计文档.md` | 开发阶段的设计决策、模块划分、接口定义。 |
| `测试用例文档.md` | 全部测试用例的详细定义与预期结果。 |
| `README.md` | 本文件，项目总体说明。 |

---

## 快速开始

### 1. 环境要求
- **AutoHotkey v2.0+** 已安装。

### 2. 直接运行脚本
```cmd
AutoHotkey.exe src\main.ahk
```

### 3. 编译为独立 EXE
若目标电脑未安装 AHK，可编译成单文件 exe：
```cmd
Ahk2Exe.exe /in "src\main.ahk" /out "MacroHotkey.exe" /base "AutoHotkey64.exe" /silent
```
编译后的 exe 可单独分发。首次运行时若同目录没有 `macros.json`，程序会自动生成一份默认配置。

### 4. 运行全部测试
```cmd
python run_all_tests.py
```
或只运行 pytest 单元测试：
```cmd
pytest src/tests
```

---

## 配置文件 (`macros.json`)

程序启动时会读取脚本同目录下的 `macros.json`。若不存在，则自动生成默认配置。

```json
{
  "settings": {
    "hotkey": "!m",
    "menuPosition": "center",
    "theme": "dark"
  },
  "macros": [
    {
      "id": 1,
      "name": "问候",
      "steps": [
        { "type": "text", "content": "hello world" },
        { "type": "key", "content": "Enter" }
      ]
    }
  ]
}
```

### 步骤类型
- `text`：输入文本内容
- `key`：发送单个按键（如 `Enter`, `Tab`, `Backspace`）
- `sleep`：延迟（单位毫秒，可用 `content` 或 `ms` 字段）
- `combo`：组合键（如 `^c` 表示 Ctrl+C，`!tab` 表示 Alt+Tab）

---

## 使用方式

- `Alt+M` — 唤出宏菜单
- `1-9` — 执行第 1-9 个宏
- `0` — 执行第 10 个宏
- `a-j` — 执行第 11-20 个宏
- `Esc` — 关闭菜单（执行中按 Esc 可中断宏）
- 托盘图标 — 右键显示菜单（唤出菜单 / 重载配置 / 关于 / 退出）

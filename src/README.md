# AHK宏热键工具

基于AutoHotkey v2开发的宏快捷键工具，替代MobaXterm的宏功能，实现Windows Terminal等应用的快速SSH登录自动化。

## 功能特性

- **全局热键**：`Alt+M` 在任何窗口唤出宏菜单
- **一键执行**：按数字键1-9,0执行第1-10个宏，按a-j执行第11-20个宏
- **多种输入类型**：支持文本、按键、延迟、组合键
- **配置热重载**：通过托盘菜单重新加载配置，无需重启
- **深色主题**：极客风格的无边框菜单界面
- **单实例运行**：防止多开，后台轻量驻留

## 文件结构

```
src/
├── main.ahk           # 程序入口
├── utils.ahk          # 工具函数（日志、窗口操作、单实例检查）
├── config.ahk         # 配置管理（JSON加载、验证）
├── macro.ahk          # 宏执行引擎
├── ui.ahk             # 菜单UI显示和交互
├── hotkey.ahk         # 热键注册和管理
├── config/
│   └── macros.json    # 用户配置文件
└── tests/             # Python单元测试
    ├── test_config.py
    ├── test_macro.py
    ├── test_ui.py
    └── test_helpers.py
```

## 运行要求

- Windows 10/11
- AutoHotkey v2.0+

## 使用方法

### 1. 直接运行

```bash
# 使用AutoHotkey v2运行
"C:\Program Files\AutoHotkey\v2\AutoHotkey.exe" main.ahk
```

### 2. 基本操作

- `Alt+M`：唤出宏菜单
- `1-9, 0`：执行第1-10个宏
- `a-j`：执行第11-20个宏
- `ESC`：关闭菜单
- 托盘图标左键：唤出菜单
- 托盘图标右键：功能菜单（重载配置/关于/退出）

## 配置文件

配置文件 `config/macros.json`：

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
      "name": "SSH登录",
      "steps": [
        {"type": "text", "content": "root"},
        {"type": "key", "content": "Enter"},
        {"type": "sleep", "ms": 500},
        {"type": "text", "content": "password"},
        {"type": "key", "content": "Enter"}
      ]
    }
  ]
}
```

### Step类型说明

| 类型 | 字段 | 示例 | 说明 |
|------|------|------|------|
| text | content | `"hello"` | 直接输入文本 |
| key | content | `"Enter"`, `"Tab"` | 发送单个按键 |
| sleep | ms | `500` | 延迟指定毫秒 |
| combo | content | `"^c"`, `"!tab"` | 组合键（^=Ctrl, !=Alt, +=Shift, #=Win） |

### 菜单位置

- `"center"`：屏幕正中央
- `"cursor"`：鼠标位置+偏移(20,20)，自动调整不超出屏幕

## 单元测试

### 运行测试

```bash
cd tests
pip install pytest
pytest -v
```

### 测试覆盖

- `test_config.py`：配置加载、JSON解析、验证
- `test_macro.py`：步骤执行、宏流程
- `test_ui.py`：GUI创建、内容更新、位置计算

## 代码规范

- 使用4个空格缩进
- 全局变量：PascalCase，带`g_`前缀
- 局部变量：camelCase
- 常量：UPPER_SNAKE_CASE
- 类名：PascalCase
- 方法名：PascalCase
- 私有方法：下划线前缀

## 日志文件

日志位于 `logs/app.log`，记录程序运行状态和错误信息。

## 注意事项

1. 配置文件使用UTF-8编码，支持中文
2. 密码以明文存储在配置文件中，请注意安全
3. UAC提权窗口无法输入（系统限制）
4. 部分安全软件可能误报键盘记录行为

## 版本信息

- 版本：1.0.0
- AHK版本：v2.0+
- 创建日期：2026-04-03

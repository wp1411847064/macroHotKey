# AHK宏热键工具单元测试

本目录包含AHK宏热键工具的Python单元测试代码。

## 测试文件说明

| 文件 | 说明 |
|------|------|
| `test_config.py` | 配置管理测试 - 测试ConfigManager的功能 |
| `test_ui.py` | UI模块测试 - 测试MacroMenu的功能 |
| `test_macro.py` | 宏执行测试 - 测试MacroExecutor的功能 |
| `test_helpers.py` | 辅助工具和fixtures - 提供测试辅助函数 |
| `conftest.py` | pytest配置和共享fixtures |
| `pytest.ini` | pytest运行配置 |

## 运行测试

### 运行所有测试
```bash
pytest
```

### 运行特定测试文件
```bash
pytest test_config.py
pytest test_ui.py
pytest test_macro.py
```

### 运行特定测试类
```bash
pytest test_config.py::TestConfigManager
```

### 运行特定测试方法
```bash
pytest test_config.py::TestConfigManager::test_load_existing_config
```

### 显示详细输出
```bash
pytest -v
```

### 显示测试覆盖率
```bash
pytest --cov=.
```

## 测试内容

### test_config.py - 配置管理测试

- 配置文件加载测试
- JSON解析测试
- 默认配置创建测试
- 配置验证测试（有效/无效配置）
- 配置重载测试
- UTF-8中文支持测试
- 配置查询测试（get_settings, get_macros, get_macro_by_id）

### test_ui.py - UI模块测试

- GUI创建测试
- 内容更新测试
- 菜单显示/隐藏测试
- 按键处理逻辑测试（数字键、字母键、ESC键）
- 菜单位置计算测试（居中、鼠标位置）
- 回调函数测试
- 边界条件测试

### test_macro.py - 宏执行测试

- 步骤解析测试（组合键解析）
- 文本输入步骤测试
- 按键步骤测试
- 延迟步骤测试
- 组合键步骤测试
- 执行流程测试
- 终止功能测试
- 边界条件测试

### test_helpers.py - 辅助工具

- AHK进程查找/控制工具
- 配置文件临时生成工具
- 窗口操作辅助函数
- pytest fixtures定义

## AHK可执行文件路径处理

测试框架会按以下顺序查找AHK可执行文件：
1. 环境变量 `AUTOHOTKEY_PATH`
2. 预定义路径：
   - `C:\Program Files\AutoHotkey\v2\AutoHotkey.exe`
   - `C:\Program Files\AutoHotkey\AutoHotkey.exe`
   - `C:\Program Files (x86)\AutoHotkey\v2\AutoHotkey.exe`
   - `C:\Program Files (x86)\AutoHotkey\AutoHotkey.exe`
3. 系统PATH环境变量

## 测试标记

- `unit` - 单元测试（默认）
- `integration` - 集成测试
- `slow` - 慢速测试
- `ahk` - 需要AutoHotkey的测试

## 注意事项

1. 测试使用Python模拟类来测试AHK逻辑，不需要实际运行AHK环境
2. 部分测试涉及文件系统操作，使用临时目录和文件
3. 延迟相关的测试可能需要较长时间（包含sleep步骤）

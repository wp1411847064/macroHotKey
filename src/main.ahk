; main.ahk - AHK宏热键工具入口文件
; 负责程序初始化和主流程控制

#Requires AutoHotkey v2.0
#SingleInstance Off  ; 由mutex控制单实例

; ============================================================================
; 全局常量
; ============================================================================

APP_NAME := "MacroHotkey"
APP_VERSION := "1.0.0"
CONFIG_FILENAME := "macros.json"

; 测试自动化消息常量
TEST_TRAY_MSG := 0x8001

; 托盘菜单创建状态（AHK v2.0.19 的 A_TrayMenu 不支持 .Has() 方法）
global g_TrayMenuCreated := false

; ============================================================================
; 包含依赖模块
; ============================================================================

#include utils.ahk
#include json.ahk
#include config.ahk
#include macro.ahk
#include ui.ahk
#include hotkey.ahk

; ============================================================================
; 主初始化函数
; ============================================================================

Main() {
    ; 检测测试模式参数
    local isTestMode := false
    for arg in A_Args {
        if (arg = "--test") {
            isTestMode := true
            break
        }
    }

    ; 1. 单实例检查（测试模式下跳过）
    if (!isTestMode && !EnsureSingleInstance()) {
        ExitApp()
    }

    ; 2. 初始化路径
    InitPaths()

    ; 3. 初始化日志
    InitLogger()

    ; 4. 加载配置
    try {
        ConfigManager.Initialize(g_ConfigPath)
        ConfigManager.Load()
        LogInfo("配置加载成功")
    } catch as err {
        LogError("配置加载失败: " . err.Message)
        MsgBox("配置加载失败: " . err.Message, APP_NAME, "IconX")
        ExitApp()
    }

    ; 5. 创建UI
    try {
        MacroMenu.Create()
        LogInfo("UI创建成功")
    } catch as err {
        LogError("UI创建失败: " . err.Message)
        MsgBox("UI创建失败: " . err.Message, APP_NAME, "IconX")
        ExitApp()
    }

    ; 6. 注册热键
    try {
        HotkeyManager.SetMainHotkey("!m")
        LogInfo("热键注册成功")
    } catch as err {
        LogError("热键注册失败: " . err.Message)
        MsgBox("热键注册失败: " . err.Message, APP_NAME, "IconX")
        ExitApp()
    }

    ; 7. 创建托盘菜单
    CreateTrayMenu()

    ; 注册托盘测试自动化消息
    OnMessage(TEST_TRAY_MSG, _OnTestTrayMessage)

    ; 8. 记录启动日志
    LogInfo("========================================")
    LogInfo(APP_NAME . " v" . APP_VERSION . " 启动成功")
    LogInfo("配置文件: " . g_ConfigPath)
    LogInfo("主热键: Alt+M")
    LogInfo("========================================")

    ; 设置宏执行回调
    MacroMenu.SetExecutionCallback(_OnMacroExecute)
}

; ============================================================================
; 托盘菜单
; ============================================================================

CreateTrayMenu() {
    ; 清空默认菜单
    A_TrayMenu.Delete()

    ; 添加菜单项
    A_TrayMenu.Add("唤出宏菜单", _TrayShowMenu)
    A_TrayMenu.Add()
    A_TrayMenu.Add("重新加载配置", _TrayReloadConfig)
    A_TrayMenu.Add("关于", _TrayAbout)
    A_TrayMenu.Add()
    A_TrayMenu.Add("退出", _TrayExit)

    ; 设置托盘图标提示
    A_IconTip := APP_NAME . " v" . APP_VERSION . "`nAlt+M 唤出菜单"

    ; 设置托盘左键单击处理
    ; 注意：AHK v2中通过OnMessage处理托盘消息
    OnMessage(0x404, _OnTrayMessage)

    global g_TrayMenuCreated
    g_TrayMenuCreated := true

    LogDebug("托盘菜单创建完成")
}

; 托盘消息处理（左键单击 / 右键菜单）
_OnTrayMessage(wParam, lParam, msg, hwnd) {
    ; WM_LBUTTONUP = 0x202
    if (lParam = 0x202) {
        ShowMacroMenu()
        return 0
    }
    ; WM_RBUTTONUP = 0x205，显式弹出托盘菜单（AHK v2 在此处返回0并不一定能唤起默认菜单）
    if (lParam = 0x205) {
        A_TrayMenu.Show()
        return 0
    }
    return 1
}

; 托盘菜单：唤出宏菜单
_TrayShowMenu(*) {
    ShowMacroMenu()
}

; 托盘菜单：重新加载配置
_TrayReloadConfig(*) {
    LogInfo("用户请求重新加载配置")
    try {
        ConfigManager.Reload()
        ; 更新UI内容
        MacroMenu.UpdateContent(ConfigManager.GetMacros())
        LogInfo("配置重新加载成功")
        ShowInfo("配置已重新加载", APP_NAME)
    } catch as err {
        LogError("配置重新加载失败: " . err.Message)
        ShowError("配置重新加载失败: " . err.Message, APP_NAME)
    }
}

; 托盘菜单：关于
_TrayAbout(*) {
    local aboutText := APP_NAME . " v" . APP_VERSION . "`n`n"
    aboutText .= "AHK宏热键工具`n`n"
    aboutText .= "快捷键:`n"
    aboutText .= "  Alt+M - 唤出宏菜单`n"
    aboutText .= "  1-9,0 - 执行对应宏`n"
    aboutText .= "  a-j   - 执行第11-20个宏`n"
    aboutText .= "  ESC   - 关闭菜单`n`n"
    aboutText .= "配置文件: " . CONFIG_FILENAME

    MsgBox(aboutText, "关于 " . APP_NAME, "IconI")
}

; 托盘菜单：退出
_TrayExit(*) {
    LogInfo("用户请求退出程序")
    ExitApp()
}

; 测试自动化消息处理（托盘菜单）
_OnTestTrayMessage(wParam, lParam, msg, hwnd) {
    global g_TrayMenuCreated
    if (wParam = 1) {
        ; 查询是否已创建托盘菜单
        return g_TrayMenuCreated ? 1 : 0
    } else if (wParam = 2) {
        ; 查询是否已创建托盘菜单
        return g_TrayMenuCreated ? 1 : 0
    } else if (wParam = 3) {
        ; 触发"唤出宏菜单"
        _TrayShowMenu()
        return 1
    } else if (wParam = 4) {
        ; 触发"重新加载配置"
        _TrayReloadConfig()
        return 1
    } else if (wParam = 5) {
        ; 触发"关于"
        _TrayAbout()
        return 1
    }
    return 0
}

; ============================================================================
; 热键回调函数
; ============================================================================

; 主热键回调（Alt+M）
_OnMainHotkey(*) {
    LogDebug("主热键触发")
    ToggleMacroMenu()
}

; 宏执行回调
_OnMacroExecute(macroId) {
    LogInfo("执行宏 ID: " . macroId)

    ; 检查是否正在执行其他宏
    if (IsMacroRunning()) {
        ShowError("已有宏正在执行，请等待完成", APP_NAME)
        return
    }

    ; 执行宏
    try {
        ExecuteMacro(macroId)
    } catch as err {
        LogError("宏执行异常: " . err.Message)
        ShowError("宏执行失败: " . err.Message, APP_NAME)
    }
}

; ============================================================================
; 脚本启动
; ============================================================================

Main()

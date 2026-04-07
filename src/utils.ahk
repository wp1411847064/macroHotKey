; utils.ahk - 工具函数模块
; 提供日志、单实例检查、路径初始化、窗口工具等通用功能

#Requires AutoHotkey v2.0

; ============================================================================
; 全局常量
; ============================================================================

; 日志级别常量
LOG_LEVEL_DEBUG := "DEBUG"
LOG_LEVEL_INFO := "INFO"
LOG_LEVEL_ERROR := "ERROR"

; 默认日志级别
DEFAULT_LOG_LEVEL := LOG_LEVEL_INFO

; Mutex名称（用于单实例检查）
MUTEX_NAME := "MacroHotkey_SingleInstance"

; 配置文件名
CONFIG_FILENAME := "macros.json"

; ============================================================================
; 全局变量
; ============================================================================

g_ScriptDir := ""          ; 脚本所在目录
g_ConfigPath := ""         ; 配置文件完整路径
g_LogPath := ""            ; 日志文件完整路径
g_LogLevel := ""           ; 当前日志级别
g_hMutex := 0              ; Mutex句柄（用于单实例检查）
g_OriginalWindow := 0      ; 菜单唤出前的活动窗口句柄

; ============================================================================
; 日志功能
; ============================================================================

; 初始化日志系统
; 参数:
;   logLevel - 日志级别 (DEBUG, INFO, ERROR)，默认为 INFO
InitLogger(logLevel := "") {
    global g_LogPath, g_LogLevel, g_ScriptDir

    ; 设置日志级别
    g_LogLevel := logLevel != "" ? logLevel : DEFAULT_LOG_LEVEL

    ; 确保日志目录存在
    local logDir := g_ScriptDir . "\logs"
    if (!DirExist(logDir)) {
        DirCreate(logDir)
    }

    ; 设置日志文件路径
    g_LogPath := logDir . "\app.log"

    ; 写入启动日志
    LogInfo("========================================")
    LogInfo("日志系统初始化完成")
    LogInfo("日志级别: " . g_LogLevel)
}

; 写入DEBUG级别日志
; 参数:
;   message - 日志消息
LogDebug(message) {
    global g_LogLevel
    if (g_LogLevel = LOG_LEVEL_DEBUG) {
        _WriteLog(LOG_LEVEL_DEBUG, message)
    }
}

; 写入INFO级别日志
; 参数:
;   message - 日志消息
LogInfo(message) {
    _WriteLog(LOG_LEVEL_INFO, message)
}

; 写入ERROR级别日志
; 参数:
;   message - 日志消息
LogError(message) {
    _WriteLog(LOG_LEVEL_ERROR, message)
}

; 内部函数：写入日志到文件
; 参数:
;   level - 日志级别
;   message - 日志消息
_WriteLog(level, message) {
    global g_LogPath

    local timestamp := FormatTime(A_Now, "yyyy-MM-dd HH:mm:ss")
    local logLine := timestamp . " [" . level . "] " . message . "`n"

    try {
        FileAppend(logLine, g_LogPath, "UTF-8")
    } catch as err {
        ; 日志写入失败时，静默处理（避免无限循环）
    }
}

; ============================================================================
; 单实例检查
; ============================================================================

; 确保只有一个实例在运行
; 使用Windows Mutex机制实现
; 返回值:
;   true - 当前是唯一实例，可以继续运行
;   false - 已有实例在运行
EnsureSingleInstance() {
    global g_hMutex, MUTEX_NAME

    ; 尝试创建Mutex
    g_hMutex := DllCall("CreateMutex", "Ptr", 0, "Int", 1, "Str", MUTEX_NAME, "Ptr")

    ; 检查是否已存在（ERROR_ALREADY_EXISTS = 183）
    if (A_LastError = 183) {
        MsgBox("应用程序已在运行", "MacroHotkey", "Icon!")
        return false
    }

    ; 注册退出时清理Mutex
    OnExit(_CleanupMutex)

    return true
}

; 内部函数：清理Mutex资源
; 此函数由OnExit自动调用
_CleanupMutex(exitReason, exitCode) {
    global g_hMutex

    if (g_hMutex != 0) {
        DllCall("CloseHandle", "Ptr", g_hMutex)
        g_hMutex := 0
    }
}

; ============================================================================
; 路径初始化
; ============================================================================

; 初始化所有路径相关的全局变量
; 必须在脚本启动时调用
InitPaths() {
    global g_ScriptDir, g_ConfigPath

    ; 获取脚本所在目录
    g_ScriptDir := A_ScriptDir
    if (g_ScriptDir = "") {
        g_ScriptDir := A_WorkingDir
    }

    ; 设置配置文件路径
    g_ConfigPath := g_ScriptDir . "\" . CONFIG_FILENAME

    ; 初始化日志系统
    InitLogger()

    LogDebug("路径初始化完成")
    LogDebug("脚本目录: " . g_ScriptDir)
    LogDebug("配置文件: " . g_ConfigPath)
}

; ============================================================================
; 窗口工具函数
; ============================================================================

; 获取当前活动窗口的句柄
; 返回值:
;   活动窗口的句柄（整数），如果没有活动窗口则返回0
GetActiveWindow() {
    return WinExist("A")
}

; 激活指定窗口
; 参数:
;   hwnd - 窗口句柄
; 返回值:
;   true - 激活成功
;   false - 激活失败
ActivateWindow(hwnd) {
    if (hwnd = 0 || !WinExist(hwnd)) {
        return false
    }

    try {
        WinActivate(hwnd)
        return true
    } catch as err {
        LogError("激活窗口失败: " . err.Message)
        return false
    }
}

; 等待窗口出现
; 参数:
;   winTitle - 窗口标题（支持AHK的WinTitle格式）
;   timeout - 超时时间（毫秒），默认5000ms
; 返回值:
;   窗口句柄 - 窗口出现
;   0 - 超时
WaitForWindow(winTitle, timeout := 5000) {
    local startTime := A_TickCount

    loop {
        local hwnd := WinExist(winTitle)
        if (hwnd) {
            return hwnd
        }

        if ((A_TickCount - startTime) > timeout) {
            return 0
        }

        Sleep(100)
    }
}

; 等待窗口激活
; 参数:
;   winTitle - 窗口标题
;   timeout - 超时时间（毫秒），默认5000ms
; 返回值:
;   true - 窗口已激活
;   false - 超时
WaitForWindowActive(winTitle, timeout := 5000) {
    local startTime := A_TickCount

    loop {
        if (WinActive(winTitle)) {
            return true
        }

        if ((A_TickCount - startTime) > timeout) {
            return false
        }

        Sleep(100)
    }
}

; 等待窗口关闭
; 参数:
;   winTitle - 窗口标题
;   timeout - 超时时间（毫秒），默认5000ms
; 返回值:
;   true - 窗口已关闭
;   false - 超时
WaitForWindowClose(winTitle, timeout := 5000) {
    local startTime := A_TickCount

    loop {
        if (!WinExist(winTitle)) {
            return true
        }

        if ((A_TickCount - startTime) > timeout) {
            return false
        }

        Sleep(100)
    }
}

; 检查窗口是否可见
; 参数:
;   hwnd - 窗口句柄
; 返回值:
;   true - 窗口可见
;   false - 窗口不可见或句柄无效
IsWindowVisible(hwnd) {
    if (hwnd = 0) {
        return false
    }

    return DllCall("IsWindowVisible", "Ptr", hwnd, "Int")
}

; 获取窗口标题
; 参数:
;   hwnd - 窗口句柄
; 返回值:
;   窗口标题字符串，失败返回空字符串
GetWindowTitle(hwnd) {
    if (hwnd = 0) {
        return ""
    }

    try {
        return WinGetTitle(hwnd)
    } catch as err {
        return ""
    }
}

; 获取窗口类名
; 参数:
;   hwnd - 窗口句柄
; 返回值:
;   窗口类名字符串，失败返回空字符串
GetWindowClass(hwnd) {
    if (hwnd = 0) {
        return ""
    }

    try {
        return WinGetClass(hwnd)
    } catch as err {
        return ""
    }
}

; 获取窗口进程名
; 参数:
;   hwnd - 窗口句柄
; 返回值:
;   进程名字符串，失败返回空字符串
GetWindowProcessName(hwnd) {
    if (hwnd = 0) {
        return ""
    }

    try {
        return WinGetProcessName(hwnd)
    } catch as err {
        return ""
    }
}

; 保存当前活动窗口句柄
; 通常在显示菜单前调用，以便后续恢复焦点
SaveOriginalWindow() {
    global g_OriginalWindow
    g_OriginalWindow := GetActiveWindow()
    LogDebug("保存原始窗口句柄: " . g_OriginalWindow)
}

; 恢复之前保存的窗口焦点
; 返回值:
;   true - 恢复成功
;   false - 恢复失败
RestoreOriginalWindow() {
    global g_OriginalWindow

    if (g_OriginalWindow = 0) {
        return false
    }

    local result := ActivateWindow(g_OriginalWindow)
    if (result) {
        LogDebug("恢复原始窗口焦点: " . g_OriginalWindow)
    } else {
        LogError("恢复原始窗口焦点失败: " . g_OriginalWindow)
    }

    ; 清空保存的句柄
    g_OriginalWindow := 0
    return result
}

; ============================================================================
; 其他工具函数
; ============================================================================

; 获取屏幕尺寸
; 返回值:
;   包含Width和Height的对象
GetScreenSize() {
    local left, top, right, bottom
    MonitorGetWorkArea(1, &left, &top, &right, &bottom)
    return {
        Width: right - left,
        Height: bottom - top
    }
}

; 获取主显示器工作区尺寸
; 返回值:
;   包含Left, Top, Right, Bottom的对象
GetPrimaryWorkArea() {
    local left, top, right, bottom
    MonitorGetWorkArea(1, &left, &top, &right, &bottom)
    return {
        Left: left,
        Top: top,
        Right: right,
        Bottom: bottom
    }
}

; 确保值在指定范围内
; 参数:
;   value - 要限制的值
;   minVal - 最小值
;   maxVal - 最大值
; 返回值:
;   限制后的值
Clamp(value, minVal, maxVal) {
    if (value < minVal) {
        return minVal
    }
    if (value > maxVal) {
        return maxVal
    }
    return value
}

; 延迟执行（非阻塞）
; 参数:
;   ms - 延迟毫秒数
Sleep(ms) {
    DllCall("Sleep", "UInt", ms)
}

; 获取当前时间戳字符串
; 格式: yyyy-MM-dd HH:mm:ss
GetTimestamp() {
    return FormatTime(A_Now, "yyyy-MM-dd HH:mm:ss")
}

; 生成唯一ID
; 返回值:
;   基于时间戳和随机数的唯一字符串
GenerateUniqueId() {
    return A_Now . A_MSec . Random(1000, 9999)
}

; 安全地发送按键（带错误处理）
; 参数:
;   keys - 要发送的按键字符串
; 返回值:
;   true - 发送成功
;   false - 发送失败
SafeSend(keys) {
    try {
        Send(keys)
        return true
    } catch as err {
        LogError("发送按键失败: " . keys . " - " . err.Message)
        return false
    }
}

; 安全地发送文本（带错误处理）
; 参数:
;   text - 要发送的文本
; 返回值:
;   true - 发送成功
;   false - 发送失败
SafeSendText(text) {
    try {
        SendText(text)
        return true
    } catch as err {
        LogError("发送文本失败: " . text . " - " . err.Message)
        return false
    }
}

; 显示错误提示
; 参数:
;   message - 错误消息
;   title - 标题（可选）
ShowError(message, title := "错误") {
    LogError(message)
    MsgBox(message, title, "IconX")
}

; 显示信息提示
; 参数:
;   message - 消息内容
;   title - 标题（可选）
ShowInfo(message, title := "提示") {
    LogInfo(message)
    MsgBox(message, title, "IconI")
}

; 显示确认对话框
; 参数:
;   message - 消息内容
;   title - 标题（可选）
; 返回值:
;   true - 用户点击"是"
;   false - 用户点击"否"
ShowConfirm(message, title := "确认") {
    local result := MsgBox(message, title, "Icon? YesNo")
    return (result = "Yes")
}

; 检查文件是否存在
; 参数:
;   path - 文件路径
; 返回值:
;   true - 文件存在
;   false - 文件不存在
FileExists(path) {
    return FileExist(path) != ""
}

; 读取文本文件内容
; 参数:
;   path - 文件路径
;   encoding - 编码（默认UTF-8）
; 返回值:
;   文件内容字符串，失败返回空字符串
ReadTextFile(path, encoding := "UTF-8") {
    try {
        return FileRead(path, encoding)
    } catch as err {
        LogError("读取文件失败: " . path . " - " . err.Message)
        return ""
    }
}

; 写入文本到文件
; 参数:
;   path - 文件路径
;   content - 内容字符串
;   encoding - 编码（默认UTF-8）
; 返回值:
;   true - 写入成功
;   false - 写入失败
WriteTextFile(path, content, encoding := "UTF-8") {
    try {
        ; 确保目录存在
        local dir := RegExReplace(path, "\\[^\\]+$", "")
        if (dir != "" && !DirExist(dir)) {
            DirCreate(dir)
        }

        FileDelete(path)
        FileAppend(content, path, encoding)
        return true
    } catch as err {
        LogError("写入文件失败: " . path . " - " . err.Message)
        return false
    }
}

; 获取脚本版本信息
; 返回值:
;   版本号字符串
GetVersion() {
    return "1.0.0"
}

; 获取应用程序名称
; 返回值:
;   应用程序名称字符串
GetAppName() {
    return "MacroHotkey"
}

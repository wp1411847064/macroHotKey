; hotkey.ahk - 热键管理模块
; 负责热键的注册、注销、暂停和恢复管理

#Requires AutoHotkey v2.0

#include utils.ahk

; ============================================================================
; 常量定义
; ============================================================================

; 默认主热键
DEFAULT_MAIN_HOTKEY := "!m"

; 热键冲突处理选项
HOTKEY_CONFLICT_RETRY := 1
HOTKEY_CONFLICT_EDIT_CONFIG := 2
HOTKEY_CONFLICT_EXIT := 3

; 防重复触发延迟（毫秒）
HOTKEY_DEBOUNCE_MS := 300

; ============================================================================
; HotkeyManager类 - 热键管理器
; ============================================================================

class HotkeyManager {
    static RegisteredHotkeys := Map()   ; 已注册热键映射表: {热键字符串: 回调函数}
    static IsSuspended := false          ; 是否暂停所有热键
    static MainHotkey := ""              ; 当前主热键配置
    static LastTriggerTime := 0          ; 上次触发时间（用于防重复触发）

    ; ========================================================================
    ; 初始化热键管理器
    ; ========================================================================
    static Initialize() {
        this.RegisteredHotkeys := Map()
        this.IsSuspended := false
        this.MainHotkey := DEFAULT_MAIN_HOTKEY
        this.LastTriggerTime := 0

        LogDebug("HotkeyManager初始化完成")
    }

    ; ========================================================================
    ; 注册热键
    ; 参数:
    ;   hotkey - 热键字符串（AHK格式，如"!m"表示Alt+M）
    ;   callback - 回调函数对象
    ; 返回值:
    ;   true - 注册成功
    ;   false - 注册失败
    ; ========================================================================
    static Register(keyStr, callback) {
        if (keyStr = "" || callback = 0) {
            LogError("注册热键失败: 无效参数")
            return false
        }

        ; 检查是否已存在相同热键
        if (this.RegisteredHotkeys.Has(keyStr)) {
            LogDebug("热键已存在，先注销: " . keyStr)
            this.Unregister(keyStr)
        }

        ; 尝试注册热键（注意：参数名不能叫 hotkey，否则会遮蔽全局 Hotkey 函数）
        try {
            Hotkey(keyStr, callback)
            this.RegisteredHotkeys[keyStr] := callback
            LogInfo("热键注册成功: " . keyStr)
            return true
        } catch as err {
            LogError("热键注册失败: " . keyStr . " - " . err.Message)
            return false
        }
    }

    ; ========================================================================
    ; 注销指定热键
    ; 参数:
    ;   hotkey - 热键字符串
    ; 返回值:
    ;   true - 注销成功或热键不存在
    ;   false - 注销失败
    ; ========================================================================
    static Unregister(keyStr) {
        if (!this.RegisteredHotkeys.Has(keyStr)) {
            return true
        }

        try {
            Hotkey(keyStr, "Off")
            this.RegisteredHotkeys.Delete(keyStr)
            LogDebug("热键已注销: " . keyStr)
            return true
        } catch as err {
            LogError("热键注销失败: " . keyStr . " - " . err.Message)
            return false
        }
    }

    ; ========================================================================
    ; 注销所有热键
    ; ========================================================================
    static UnregisterAll() {
        local count := 0
        for hotkey, callback in this.RegisteredHotkeys {
            try {
                Hotkey(hotkey, "Off")
                count++
            } catch as err {
                LogError("注销热键时出错: " . hotkey . " - " . err.Message)
            }
        }

        this.RegisteredHotkeys.Clear()
        LogInfo("已注销所有热键，共 " . count . " 个")
    }

    ; ========================================================================
    ; 暂停所有热键
    ; ========================================================================
    static Suspend() {
        if (this.IsSuspended) {
            return
        }

        try {
            Suspend(true)
            this.IsSuspended := true
            LogInfo("热键已暂停")
        } catch as err {
            LogError("暂停热键失败: " . err.Message)
        }
    }

    ; ========================================================================
    ; 恢复所有热键
    ; ========================================================================
    static Resume() {
        if (!this.IsSuspended) {
            return
        }

        try {
            Suspend(false)
            this.IsSuspended := false
            LogInfo("热键已恢复")
        } catch as err {
            LogError("恢复热键失败: " . err.Message)
        }
    }

    ; ========================================================================
    ; 切换暂停状态
    ; ========================================================================
    static ToggleSuspend() {
        if (this.IsSuspended) {
            this.Resume()
        } else {
            this.Suspend()
        }
    }

    ; ========================================================================
    ; 设置并注册主热键
    ; 参数:
    ;   hotkey - 热键字符串（如"!m"）
    ; 返回值:
    ;   true - 设置成功
    ;   false - 设置失败
    ; ========================================================================
    static SetMainHotkey(keyStr) {
        if (keyStr = "") {
            LogError("主热键不能为空")
            return false
        }

        ; 如果已有主热键，先注销
        if (this.MainHotkey != "" && this.MainHotkey != keyStr) {
            this.Unregister(this.MainHotkey)
        }

        this.MainHotkey := keyStr

        ; 尝试注册新主热键
        if (this.Register(keyStr, ObjBindMethod(this, "_OnMainHotkeyWrapper"))) {
            LogInfo("主热键已设置为: " . keyStr)
            return true
        } else {
            ; 注册失败，处理冲突
            return this._HandleRegistrationFailure(keyStr)
        }
    }

    ; ========================================================================
    ; 获取当前主热键
    ; ========================================================================
    static GetMainHotkey() {
        return this.MainHotkey
    }

    ; ========================================================================
    ; 检查是否已暂停
    ; ========================================================================
    static IsHotkeySuspended() {
        return this.IsSuspended
    }

    ; ========================================================================
    ; 主热键回调函数（包装器）
    ; 提供防重复触发保护
    ; ========================================================================
    static _OnMainHotkeyWrapper(*) {
        ; 防重复触发检查
        local currentTime := A_TickCount
        if (currentTime - this.LastTriggerTime < HOTKEY_DEBOUNCE_MS) {
            LogDebug("主热键被忽略（防重复触发）")
            return
        }
        this.LastTriggerTime := currentTime

        ; 调用实际处理函数
        this.OnMainHotkey()
    }

    ; ========================================================================
    ; 主热键处理函数
    ; 显示/隐藏宏菜单
    ; ========================================================================
    static OnMainHotkey() {
        LogDebug("主热键被触发")

        ; 切换菜单显示状态
        try {
            MacroMenu.Toggle()
        } catch as err {
            LogError("切换菜单失败: " . err.Message)
            ShowError("无法显示菜单: " . err.Message)
        }
    }

    ; ========================================================================
    ; 处理热键注册失败
    ; 显示对话框让用户选择：重试/修改配置/退出
    ; 参数:
    ;   hotkey - 注册失败的热键
    ; 返回值:
    ;   true - 问题已解决
    ;   false - 用户选择退出或无法解决
    ; ========================================================================
    static _HandleRegistrationFailure(keyStr) {
        local message := "无法注册热键: " . keyStr . "`n`n"
        message .= "可能的原因:`n"
        message .= "- 该热键已被其他程序占用`n"
        message .= "- 热键格式不正确`n"
        message .= "- 系统权限不足`n`n"
        message .= "请选择操作:"

        local title := "热键冲突 - " . GetAppName()

        ; 显示自定义对话框
        local result := this._ShowConflictDialog(message, title)

        switch result {
            case HOTKEY_CONFLICT_RETRY:
                ; 重试注册
                LogInfo("用户选择重试注册热键")
                Sleep(500)  ; 短暂延迟后重试
                if (this.Register(keyStr, ObjBindMethod(this, "_OnMainHotkeyWrapper"))) {
                    return true
                } else {
                    ; 再次失败，递归处理
                    return this._HandleRegistrationFailure(keyStr)
                }

            case HOTKEY_CONFLICT_EDIT_CONFIG:
                ; 打开配置文件让用户修改
                LogInfo("用户选择修改配置")
                this._OpenConfigForEdit()

                ; 尝试使用默认热键继续
                if (keyStr != DEFAULT_MAIN_HOTKEY) {
                    ShowInfo("将尝试使用默认热键 " . DEFAULT_MAIN_HOTKEY . " 启动")
                    return this.SetMainHotkey(DEFAULT_MAIN_HOTKEY)
                }
                return false

            case HOTKEY_CONFLICT_EXIT:
                ; 退出程序
                LogInfo("用户选择退出程序")
                ExitApp()
                return false

            default:
                return false
        }
    }

    ; ========================================================================
    ; 显示热键冲突处理对话框
    ; 参数:
    ;   message - 消息内容
    ;   title - 对话框标题
    ; 返回值:
    ;   HOTKEY_CONFLICT_RETRY / HOTKEY_CONFLICT_EDIT_CONFIG / HOTKEY_CONFLICT_EXIT
    ; ========================================================================
    static _ShowConflictDialog(message, title) {
        ; 创建自定义GUI对话框
        local dialog := Gui()
        dialog.Title := title
        dialog.Opt("+AlwaysOnTop +Owner")

        ; 添加图标和消息
        dialog.AddText("w400", message)

        ; 添加按钮
        local btnRetry := dialog.AddButton("w100", "重试(&R)")
        local btnEdit := dialog.AddButton("w100 x+10", "修改配置(&E)")
        local btnExit := dialog.AddButton("w100 x+10 Default", "退出(&X)")

        ; 存储用户选择
        local userChoice := HOTKEY_CONFLICT_EXIT

        ; 绑定按钮事件
        btnRetry.OnEvent("Click", (*) => (userChoice := HOTKEY_CONFLICT_RETRY, dialog.Destroy()))
        btnEdit.OnEvent("Click", (*) => (userChoice := HOTKEY_CONFLICT_EDIT_CONFIG, dialog.Destroy()))
        btnExit.OnEvent("Click", (*) => (userChoice := HOTKEY_CONFLICT_EXIT, dialog.Destroy()))

        ; 显示对话框并等待
        dialog.Show("Center")

        ; 等待对话框关闭
        while (WinExist(title)) {
            Sleep(100)
        }

        return userChoice
    }

    ; ========================================================================
    ; 打开配置文件进行编辑
    ; ========================================================================
    static _OpenConfigForEdit() {
        local configPath := g_ConfigPath

        if (configPath = "" || !FileExist(configPath)) {
            ShowError("配置文件不存在: " . configPath)
            return
        }

        try {
            Run("notepad.exe " . Chr(34) . configPath . Chr(34))
            LogInfo("已打开配置文件: " . configPath)
        } catch as err {
            LogError("打开配置文件失败: " . err.Message)
            ShowError("无法打开配置文件，请手动编辑: " . configPath)
        }
    }

    ; ========================================================================
    ; 销毁热键管理器
    ; 清理所有资源
    ; ========================================================================
    static Destroy() {
        this.UnregisterAll()
        this.RegisteredHotkeys := Map()
        this.MainHotkey := ""
        this.IsSuspended := false
        LogDebug("HotkeyManager已销毁")
    }
}

; ============================================================================
; 便捷函数（全局函数接口）
; ============================================================================

; 初始化热键管理器
InitHotkeyManager() {
    return HotkeyManager.Initialize()
}

; 注册热键
RegisterHotkey(keyStr, callback) {
    return HotkeyManager.Register(keyStr, callback)
}

; 注销热键
UnregisterHotkey(keyStr) {
    return HotkeyManager.Unregister(keyStr)
}

; 注销所有热键
UnregisterAllHotkeys() {
    return HotkeyManager.UnregisterAll()
}

; 暂停所有热键
SuspendHotkeys() {
    return HotkeyManager.Suspend()
}

; 恢复所有热键
ResumeHotkeys() {
    return HotkeyManager.Resume()
}

; 设置主热键
SetMainHotkey(keyStr) {
    return HotkeyManager.SetMainHotkey(keyStr)
}

; 获取主热键
GetMainHotkey() {
    return HotkeyManager.GetMainHotkey()
}

; 销毁热键管理器
DestroyHotkeyManager() {
    return HotkeyManager.Destroy()
}

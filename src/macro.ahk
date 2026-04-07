; macro.ahk - 宏执行模块
; 负责宏的执行、步骤处理和终止控制

#Requires AutoHotkey v2.0
#Warn VarUnset, Off

; ============================================================================
; MacroExecutor类 - 宏执行器
; ============================================================================

class MacroExecutor {
    ; 静态成员
    static IsExecuting := false      ; 是否正在执行
    static CurrentMacro := 0           ; 当前执行的宏ID
    static AbortFlag := false          ; 终止标志
    static OriginalWindow := 0         ; 保存原活动窗口

    ; ------------------------------------------------------------------------
    ; 执行指定ID的宏
    ; 参数:
    ;   macroId - 宏的ID
    ; 返回值:
    ;   true - 执行成功
    ;   false - 执行失败
    ; ------------------------------------------------------------------------
    static Execute(macroId) {
        ; 检查是否已在执行中
        if (this.IsExecuting) {
            LogError("宏执行失败: 已有宏正在执行")
            return false
        }

        ; 获取宏配置
        local macro := ConfigManager.GetMacroById(macroId)
        if (macro = 0) {
            LogError("宏执行失败: 未找到ID为 " . macroId . " 的宏")
            return false
        }

        ; 检查宏是否有步骤
        if (!macro.Has("steps") || macro["steps"].Length = 0) {
            LogError("宏执行失败: 宏 '" . macro["name"] . "' 没有步骤")
            return false
        }

        ; 开始执行
        this.IsExecuting := true
        this.CurrentMacro := macroId
        this.AbortFlag := false

        LogInfo("开始执行宏: " . macro["name"] . " (ID: " . macroId . ")")

        ; 保存当前活动窗口
        this.OriginalWindow := GetActiveWindow()
        LogDebug("保存原始窗口句柄: " . this.OriginalWindow)

        ; 注册ESC键中断
        try {
            Hotkey("Escape", _MacroAbortHandler, "On")
        } catch as err {
            LogError("ESC热键注册失败: " . err.Message)
        }

        ; 执行所有步骤
        local steps := macro["steps"]
        local stepIndex := 0
        local success := true

        for step in steps {
            stepIndex += 1

            ; 检查终止标志
            if (this.AbortFlag) {
                LogInfo("宏执行被用户中断")
                success := false
                break
            }

            ; 执行步骤
            LogDebug("执行步骤 " . stepIndex . "/" . steps.Length . ": " . step["type"])

            if (!this._ExecuteStep(step)) {
                LogError("步骤 " . stepIndex . " 执行失败")
                success := false
                break
            }

            ; 短暂延迟，避免操作过快
            Sleep(50)
        }

        ; 注销ESC键中断
        try {
            Hotkey("Escape", _MacroAbortHandler, "Off")
        } catch as err {
            ; ignore
        }

        ; 恢复原始窗口焦点
        if (this.OriginalWindow != 0) {
            if (ActivateWindow(this.OriginalWindow)) {
                LogDebug("恢复原始窗口焦点: " . this.OriginalWindow)
            } else {
                LogError("恢复原始窗口焦点失败: " . this.OriginalWindow)
            }
        }

        ; 重置状态
        this.IsExecuting := false
        this.CurrentMacro := 0
        this.AbortFlag := false
        this.OriginalWindow := 0

        if (success) {
            LogInfo("宏执行完成: " . macro["name"])
        }

        return success
    }

    ; ------------------------------------------------------------------------
    ; 终止当前执行
    ; ------------------------------------------------------------------------
    static Abort() {
        if (this.IsExecuting) {
            this.AbortFlag := true
            LogInfo("宏终止请求已发送")
        }
    }

    ; ------------------------------------------------------------------------
    ; 检查是否正在执行
    ; 返回值:
    ;   true - 正在执行
    ;   false - 未在执行
    ; ------------------------------------------------------------------------
    static IsRunning() {
        return this.IsExecuting
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：执行单个步骤
    ; 参数:
    ;   step - 步骤对象，包含type和content/ms字段
    ; 返回值:
    ;   true - 执行成功
    ;   false - 执行失败
    ; ------------------------------------------------------------------------
    static _ExecuteStep(step) {
        local stepType := step["type"]

        try {
            switch stepType {
                case "text":
                    return this._ExecuteTextStep(step)
                case "key":
                    return this._ExecuteKeyStep(step)
                case "sleep":
                    return this._ExecuteSleepStep(step)
                case "combo":
                    return this._ExecuteComboStep(step)
                default:
                    LogError("未知的步骤类型: " . stepType)
                    return false
            }
        } catch as err {
            LogError("步骤执行异常: " . stepType . " - " . err.Message)
            return false
        }
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：执行文本输入步骤
    ; ------------------------------------------------------------------------
    static _ExecuteTextStep(step) {
        if (!step.Has("content")) {
            LogError("text步骤缺少content字段")
            return false
        }

        local text := step["content"]
        LogDebug("发送文本: " . SubStr(text, 1, 50) . (StrLen(text) > 50 ? "..." : ""))

        return SafeSendText(text)
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：执行按键步骤
    ; ------------------------------------------------------------------------
    static _ExecuteKeyStep(step) {
        if (!step.Has("content")) {
            LogError("key步骤缺少content字段")
            return false
        }

        local key := step["content"]
        LogDebug("发送按键: " . key)

        return SafeSend("{" . key . "}")
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：执行延迟步骤
    ; ------------------------------------------------------------------------
    static _ExecuteSleepStep(step) {
        local ms := 0

        ; 支持content或ms字段
        if (step.Has("content")) {
            ms := Integer(step["content"])
        } else if (step.Has("ms")) {
            ms := Integer(step["ms"])
        } else {
            LogError("sleep步骤缺少content或ms字段")
            return false
        }

        ; 验证延迟时间
        if (ms < 0) {
            ms := 0
        }
        if (ms > 60000) {
            LogWarning("延迟时间过长，限制为60秒")
            ms := 60000
        }

        LogDebug("延迟: " . ms . "ms")

        ; 分段延迟，以便响应终止请求
        local elapsed := 0
        local segment := 100  ; 每100ms检查一次终止标志

        while (elapsed < ms && !this.AbortFlag) {
            local remaining := ms - elapsed
            local sleepTime := remaining < segment ? remaining : segment
            Sleep(sleepTime)
            elapsed += sleepTime
        }

        return true
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：执行组合键步骤
    ; 支持的格式:
    ;   ^c  - Ctrl+C
    ;   #r  - Win+R
    ;   !f4 - Alt+F4
    ;   +a  - Shift+A
    ;   ^+s - Ctrl+Shift+S
    ; ------------------------------------------------------------------------
    static _ExecuteComboStep(step) {
        if (!step.Has("content")) {
            LogError("combo步骤缺少content字段")
            return false
        }

        local combo := step["content"]
        LogDebug("发送组合键: " . combo)

        ; 解析组合键并发送
        local sendKeys := this._ParseCombo(combo)
        return SafeSend(sendKeys)
    }

    ; ------------------------------------------------------------------------
    ; 内部方法：解析组合键字符串
    ; 参数:
    ;   combo - 组合键字符串，如"^c", "!tab", "^+s"
    ; 返回值:
    ;   解析后的Send命令格式
    ; ------------------------------------------------------------------------
    static _ParseCombo(combo) {
        local result := ""
        local modifiers := ""
        local key := ""

        ; 遍历字符串，提取修饰符和按键
        local i := 1
        while (i <= StrLen(combo)) {
            local char := SubStr(combo, i, 1)

            switch char {
                case "^":  ; Ctrl
                    modifiers .= "^"
                case "!":  ; Alt
                    modifiers .= "!"
                case "+":  ; Shift
                    modifiers .= "+"
                case "#":  ; Win
                    modifiers .= "#"
                default:
                    ; 非修饰符字符，作为按键
                    key .= char
            }

            i += 1
        }

        ; 构建Send命令格式
        if (key = "") {
            ; 如果没有明确的按键，可能是特殊键名称
            ; 如 "^c" 已经包含按键
            return "{" . combo . "}"
        }

        ; 返回修饰符+按键格式
        return modifiers . "{" . key . "}"
    }
}

; ============================================================================
; 全局函数
; ============================================================================

; 宏终止处理函数（供Hotkey调用）
_MacroAbortHandler(*) {
    MacroExecutor.Abort()
}

; 执行宏的便捷函数
; 参数:
;   macroId - 宏的ID
; 返回值:
;   true - 执行成功
;   false - 执行失败
ExecuteMacro(macroId) {
    return MacroExecutor.Execute(macroId)
}

; 终止当前宏执行的便捷函数
AbortMacro() {
    MacroExecutor.Abort()
}

; 检查是否有宏正在执行的便捷函数
IsMacroRunning() {
    return MacroExecutor.IsRunning()
}

; 日志警告函数（辅助）
LogWarning(message) {
    LogInfo("[警告] " . message)
}

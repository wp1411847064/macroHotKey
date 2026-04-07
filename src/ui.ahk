; ui.ahk - 宏菜单UI模块
; 负责宏菜单的UI显示和交互

#Requires AutoHotkey v2.0

#include utils.ahk

; ============================================================================
; 常量定义
; ============================================================================

; 窗口样式常量
WS_EX_TOPMOST := 0x00000008
WS_EX_TOOLWINDOW := 0x00000080
WS_EX_NOACTIVATE := 0x08000000
WS_POPUP := 0x80000000
WS_VISIBLE := 0x10000000
WS_BORDER := 0x00800000

; 颜色常量
MENU_BG_COLOR := "1e1e1e"
MENU_TEXT_COLOR := "d4d4d4"
MENU_HIGHLIGHT_COLOR := "264f78"

; 字体常量
MENU_FONT_NAME := "Consolas"
MENU_FONT_SIZE := 11
MENU_LINE_HEIGHT := 26

; 窗口尺寸常量
MENU_MIN_WIDTH := 280
MENU_MAX_WIDTH := 400
MENU_PADDING := 16
MENU_ITEM_PADDING := 8

; 菜单位置偏移（cursor模式）
CURSOR_OFFSET_X := 20
CURSOR_OFFSET_Y := 20

; 最大宏数量
MAX_MACRO_COUNT := 20

; 测试自动化消息（WM_APP）
TEST_MENU_MSG := 0x8000

; ============================================================================
; MacroMenu类 - 宏菜单管理
; ============================================================================

class MacroMenu {
    static GuiObj := 0              ; GUI对象
    static IsVisible := false       ; 是否可见
    static OriginalWindow := 0      ; 原活动窗口句柄
    static HotkeyHandlers := Map()  ; 热键处理函数映射
    static TextControl := 0         ; 文本显示控件
    static CurrentMacros := []      ; 当前显示的宏列表
    static MenuPosition := "center" ; 菜单位置配置
    static CurrentWidth := 0        ; 当前窗口宽度
    static CurrentHeight := 0       ; 当前窗口高度

    ; ========================================================================
    ; 创建菜单GUI
    ; ========================================================================
    static Create() {
        ; 创建GUI对象
        this.GuiObj := Gui()
        this.GuiObj.Title := "MacroHotkey Macro Menu"

        ; 设置窗口样式：无边框、置顶、工具窗口
        this.GuiObj.Opt("+AlwaysOnTop -Caption +ToolWindow +Border")

        ; 设置背景颜色
        this.GuiObj.BackColor := MENU_BG_COLOR

        ; 创建文本显示控件
        this.TextControl := this.GuiObj.AddText(
            "w" . MENU_MIN_WIDTH . " x" . MENU_PADDING . " y" . MENU_PADDING,
            ""
        )

        ; 设置文本控件样式
        this.TextControl.SetFont(
            "s" . MENU_FONT_SIZE . " c" . MENU_TEXT_COLOR,
            MENU_FONT_NAME
        )

        ; 注册测试自动化消息处理
        OnMessage(TEST_MENU_MSG, ObjBindMethod(this, "_OnTestMessage"))

        ; 注册热键处理函数
        this._RegisterHotkeyHandlers()

        LogDebug("MacroMenu GUI创建完成")
        return true
    }

    ; ========================================================================
    ; 显示菜单
    ; ========================================================================
    static Show() {
        ; 如果菜单已在显示，先隐藏
        if (this.IsVisible) {
            this.Hide()
        }

        ; 保存当前活动窗口
        this.OriginalWindow := GetActiveWindow()
        LogDebug("保存原始窗口句柄: " . this.OriginalWindow)

        ; 获取配置中的菜单位置
        local settings := ConfigManager.GetSettings()
        this.MenuPosition := settings.Has("menuPosition")
            ? settings["menuPosition"]
            : "center"

        ; 先更新内容（设置实际窗口大小）
        this.UpdateContent(ConfigManager.GetMacros())

        ; 再计算窗口位置（根据实际大小居中）
        local pos := this._CalculatePosition()

        ; 显示窗口（显式指定宽高，防止 AutoSize 覆盖）
        this.GuiObj.Show(
            "x" . pos.X . " y" . pos.Y . " w" . this.CurrentWidth . " h" . this.CurrentHeight . " NoActivate"
        )

        this.IsVisible := true

        ; 启用热键处理
        this._EnableHotkeys()

        LogDebug("菜单已显示，位置: (" . pos.X . ", " . pos.Y . ")")
        return true
    }

    ; ========================================================================
    ; 隐藏菜单
    ; ========================================================================
    static Hide() {
        if (!this.IsVisible || this.GuiObj = 0) {
            return false
        }

        ; 禁用热键处理
        this._DisableHotkeys()

        ; 隐藏窗口
        this.GuiObj.Hide()
        this.IsVisible := false

        ; 恢复原始窗口焦点
        if (this.OriginalWindow != 0) {
            ActivateWindow(this.OriginalWindow)
            this.OriginalWindow := 0
        }

        LogDebug("菜单已隐藏")
        return true
    }

    ; ========================================================================
    ; 切换显示/隐藏
    ; ========================================================================
    static Toggle() {
        if (this.IsVisible) {
            return this.Hide()
        } else {
            return this.Show()
        }
    }

    ; ========================================================================
    ; 更新菜单内容
    ; 参数:
    ;   macros - 宏数组
    ; ========================================================================
    static UpdateContent(macros) {
        if (this.GuiObj = 0) {
            LogError("GUI对象未创建")
            return false
        }

        ; 保存当前宏列表
        this.CurrentMacros := macros

        ; 构建显示文本
        local displayText := ""
        local maxWidth := MENU_MIN_WIDTH
        local macroCount := 0

        for macro in macros {
            macroCount++
            if (macroCount > MAX_MACRO_COUNT) {
                break
            }

            local key := this._GetKeyForIndex(macroCount)
            local name := macro.Has("name") ? macro["name"] : "未命名宏"
            local line := "[" . key . "] " . name

            displayText .= line . "`n"

            ; 计算最大宽度
            local lineWidth := this._CalculateTextWidth(line)
            if (lineWidth > maxWidth) {
                maxWidth := lineWidth
            }
        }

        ; 如果没有宏，显示提示
        if (macroCount = 0) {
            displayText := "[无可用宏]`n请检查配置文件"
        }

        ; 更新文本控件
        this.TextControl.Value := displayText

        ; 调整窗口大小
        local totalWidth := maxWidth + (MENU_PADDING * 2)
        local totalHeight := (macroCount * MENU_LINE_HEIGHT) + (MENU_PADDING * 2)

        if (macroCount = 0) {
            totalHeight := MENU_LINE_HEIGHT * 2 + (MENU_PADDING * 2)
        }

        ; 限制最大宽度
        if (totalWidth > MENU_MAX_WIDTH) {
            totalWidth := MENU_MAX_WIDTH
        }

        ; 调整控件和窗口大小（控件高度需要同步，否则文本被截断）
        this.TextControl.Move(,, totalWidth - (MENU_PADDING * 2), totalHeight - (MENU_PADDING * 2))
        this.GuiObj.Move(,, totalWidth, totalHeight)

        ; 保存当前尺寸供位置计算使用
        this.CurrentWidth := totalWidth
        this.CurrentHeight := totalHeight

        LogDebug("菜单内容已更新，宏数量: " . macroCount)
        return true
    }

    ; ========================================================================
    ; 执行指定索引的宏
    ; 参数:
    ;   index - 宏索引（1-20）
    ; ========================================================================
    static ExecuteMacro(index) {
        ; 检查索引是否有效
        if (index < 1 || index > this.CurrentMacros.Length) {
            LogDebug("无效的宏索引: " . index)
            return false
        }

        ; 获取宏对象
        local macro := this.CurrentMacros[index]
        if (macro = 0 || !macro.Has("id")) {
            LogError("无效的宏对象")
            return false
        }

        local macroId := macro["id"]
        LogInfo("执行宏 [" . index . "] ID=" . macroId . " 名称=" . macro["name"])

        ; 隐藏菜单（会恢复焦点）
        this.Hide()

        ; 等待焦点恢复完成，避免SendText发到错误的窗口
        Sleep(150)

        ; 触发宏执行（通过回调或事件）
        ; 实际执行由macro.ahk模块处理
        this._TriggerMacroExecution(macroId)

        return true
    }

    ; ========================================================================
    ; 注册宏执行回调
    ; 参数:
    ;   callback - 回调函数，接收macroId参数
    ; ========================================================================
    static SetExecutionCallback(callback) {
        this.OnExecuteMacro := callback
    }

    static OnExecuteMacro := 0  ; 执行回调函数

    ; ========================================================================
    ; 内部方法：触发宏执行
    ; ========================================================================
    static _TriggerMacroExecution(macroId) {
        if (this.OnExecuteMacro != 0) {
            try {
                ; AHK v2 中通过 this.Property(args) 调用函数引用会隐式传入 this
                ; 必须先解引用到局部变量再调用
                local callback := this.OnExecuteMacro
                callback(macroId)
            } catch as err {
                LogError("宏执行回调失败: " . err.Message)
            }
        }
    }

    ; ========================================================================
    ; 内部方法：注册热键处理函数
    ; ========================================================================
    static _RegisterHotkeyHandlers() {
        ; 数字键 1-9 对应宏 1-9
        Loop 9 {
            local num := A_Index
            this.HotkeyHandlers[String(num)] := ObjBindMethod(this, "_OnNumberKey", num)
        }

        ; 数字键 0 对应宏 10
        this.HotkeyHandlers["0"] := ObjBindMethod(this, "_OnNumberKey", 10)

        ; 字母键 a-j 对应宏 11-20
        Loop 10 {
            local letter := Chr(Ord("a") + A_Index - 1)
            local index := 10 + A_Index
            this.HotkeyHandlers[letter] := ObjBindMethod(this, "_OnLetterKey", index)
        }

        ; ESC键关闭菜单
        this.HotkeyHandlers["Escape"] := ObjBindMethod(this, "_OnEscape")

        LogDebug("热键处理函数已注册")
    }

    ; ========================================================================
    ; 内部方法：启用热键
    ; ========================================================================
    static _EnableHotkeys() {
        ; 使用动态热键，仅在菜单显示时生效
        ; 不加 ~ 前缀，拦截按键本身，避免数字/字母穿透到目标窗口
        for key, handler in this.HotkeyHandlers {
            try {
                Hotkey(key, handler, "On")
            } catch as err {
                LogError("注册热键失败: " . key . " - " . err.Message)
            }
        }

        LogDebug("热键已启用")
    }

    ; ========================================================================
    ; 内部方法：禁用热键
    ; ========================================================================
    static _DisableHotkeys() {
        ; 禁用所有动态热键
        for key, handler in this.HotkeyHandlers {
            try {
                Hotkey(key, handler, "Off")
            } catch as err {
                ; 忽略禁用时的错误
            }
        }

        LogDebug("热键已禁用")
    }

    ; ========================================================================
    ; 内部方法：数字键处理
    ; ========================================================================
    static _OnNumberKey(num, *) {
        if (!this.IsVisible) {
            return
        }

        LogDebug("数字键按下: " . num)
        this.ExecuteMacro(num)
    }

    ; ========================================================================
    ; 内部方法：字母键处理
    ; ========================================================================
    static _OnLetterKey(index, *) {
        if (!this.IsVisible) {
            return
        }

        LogDebug("字母键按下，索引: " . index)
        this.ExecuteMacro(index)
    }

    ; ========================================================================
    ; 内部方法：ESC键处理
    ; ========================================================================
    static _OnEscape(*) {
        if (!this.IsVisible) {
            return
        }

        LogDebug("ESC键按下，关闭菜单")
        this.Hide()
    }

    ; ========================================================================
    ; 内部方法：测试自动化消息处理
    ; ========================================================================
    static _OnTestMessage(wParam, lParam, msg, hwnd) {
        if (wParam = 99) {
            this.Toggle()
            return 1
        }

        if (!this.IsVisible) {
            return 0
        }

        if (wParam = 0) {
            LogDebug("测试消息：关闭菜单")
            this.Hide()
            return 1
        } else if (wParam >= 1 && wParam <= 20) {
            LogDebug("测试消息：执行宏索引 " . wParam)
            this.ExecuteMacro(wParam)
            return 1
        }

        return 0
    }

    ; ========================================================================
    ; 内部方法：失去焦点处理
    ; ========================================================================
    static _OnLoseFocus(*) {
        if (!this.IsVisible) {
            return
        }

        LogDebug("菜单失去焦点，自动关闭")
        this.Hide()
    }

    ; ========================================================================
    ; 内部方法：计算菜单位置
    ; ========================================================================
    static _CalculatePosition() {
        local pos := { X: 0, Y: 0 }

        ; 获取主显示器工作区
        local workArea := GetPrimaryWorkArea()
        local screenWidth := workArea.Right - workArea.Left
        local screenHeight := workArea.Bottom - workArea.Top

        ; 获取窗口当前大小（优先使用实际大小）
        local winWidth := (this.CurrentWidth > 0) ? this.CurrentWidth : MENU_MIN_WIDTH
        local winHeight := (this.CurrentHeight > 0) ? this.CurrentHeight : (MENU_LINE_HEIGHT * 10 + (MENU_PADDING * 2))

        if (this.MenuPosition = "cursor") {
            ; 鼠标位置 + 偏移
            local mouseX := 0
            local mouseY := 0
            MouseGetPos(&mouseX, &mouseY)

            pos.X := mouseX + CURSOR_OFFSET_X
            pos.Y := mouseY + CURSOR_OFFSET_Y

            ; 确保不超出屏幕右边界
            if (pos.X + winWidth > workArea.Right) {
                pos.X := mouseX - winWidth - CURSOR_OFFSET_X
            }

            ; 确保不超出屏幕下边界
            if (pos.Y + winHeight > workArea.Bottom) {
                pos.Y := mouseY - winHeight - CURSOR_OFFSET_Y
            }

            ; 确保不超出屏幕左边界和上边界
            if (pos.X < workArea.Left) {
                pos.X := workArea.Left + 10
            }
            if (pos.Y < workArea.Top) {
                pos.Y := workArea.Top + 10
            }
        } else {
            ; 默认：屏幕正中央
            pos.X := workArea.Left + (screenWidth - winWidth) // 2
            pos.Y := workArea.Top + (screenHeight - winHeight) // 2
        }

        return pos
    }

    ; ========================================================================
    ; 内部方法：获取索引对应的按键字符
    ; ========================================================================
    static _GetKeyForIndex(index) {
        if (index >= 1 && index <= 9) {
            return String(index)
        } else if (index = 10) {
            return "0"
        } else if (index >= 11 && index <= 20) {
            return Chr(Ord("a") + index - 11)
        }
        return "?"
    }

    ; ========================================================================
    ; 内部方法：计算文本宽度（估算）
    ; ========================================================================
    static _CalculateTextWidth(text) {
        ; 使用平均字符宽度估算
        ; Consolas是等宽字体，每个字符约等于字体大小的0.6倍像素宽度
        local charWidth := MENU_FONT_SIZE * 0.6
        return Integer(StrLen(text) * charWidth) + (MENU_ITEM_PADDING * 2)
    }

    ; ========================================================================
    ; 销毁菜单
    ; ========================================================================
    static Destroy() {
        ; 禁用热键
        this._DisableHotkeys()

        ; 销毁GUI
        if (this.GuiObj != 0) {
            this.GuiObj.Destroy()
            this.GuiObj := 0
        }

        this.IsVisible := false
        this.TextControl := 0
        this.CurrentMacros := []

        LogDebug("MacroMenu已销毁")
    }
}

; ============================================================================
; 便捷函数（全局函数接口）
; ============================================================================

; 创建菜单
CreateMacroMenu() {
    return MacroMenu.Create()
}

; 显示菜单
ShowMacroMenu() {
    return MacroMenu.Show()
}

; 隐藏菜单
HideMacroMenu() {
    return MacroMenu.Hide()
}

; 切换菜单显示
ToggleMacroMenu() {
    return MacroMenu.Toggle()
}

; 更新菜单内容
UpdateMacroMenuContent(macros) {
    return MacroMenu.UpdateContent(macros)
}

; 设置宏执行回调
SetMacroExecutionCallback(callback) {
    return MacroMenu.SetExecutionCallback(callback)
}

; 销毁菜单
DestroyMacroMenu() {
    return MacroMenu.Destroy()
}

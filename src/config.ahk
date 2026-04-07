; config.ahk - 配置管理模块
; 负责配置文件的加载、解析和管理

#Requires AutoHotkey v2.0

class ConfigManager {
    static ConfigPath := ""
    static Config := Map()
    static LastModified := 0

    ; 默认配置
    static DEFAULT_CONFIG := '{"settings": {"hotkey": "!m", "menuPosition": "center", "theme": "dark"}, "macros": [{"id": 1, "name": "测试宏", "steps": [{"type": "text", "content": "hello"}, {"type": "key", "content": "Enter"}]}]}'

    ; 初始化配置路径
    static Initialize(configPath) {
        this.ConfigPath := configPath
    }

    ; 加载并解析JSON配置文件
    static Load() {
        local configText

        ; 检查配置文件是否存在
        if (!FileExist(this.ConfigPath)) {
            ; 创建默认配置
            this._CreateDefaultConfig()
        }

        ; 读取配置文件
        try {
            configText := FileRead(this.ConfigPath, "UTF-8")
        } catch as err {
            throw Error("无法读取配置文件: " . this.ConfigPath . " - " . err.Message)
        }

        ; 解析JSON
        try {
            this.Config := JSON.Load(configText)
        } catch as err {
            throw Error("JSON解析失败: " . err.Message)
        }

        ; 验证配置结构
        this._ValidateConfig()

        ; 记录最后修改时间
        this.LastModified := FileGetTime(this.ConfigPath)

        return true
    }

    ; 手动重载配置
    static Reload() {
        local oldConfig := this.Config.Clone()

        try {
            this.Load()
        } catch as err {
            ; 恢复之前的配置
            this.Config := oldConfig
            throw Error("配置重载失败: " . err.Message)
        }

        return true
    }

    ; 获取设置对象
    static GetSettings() {
        if (!this.Config.Has("settings")) {
            return Map()
        }
        return this.Config["settings"]
    }

    ; 获取宏数组
    static GetMacros() {
        if (!this.Config.Has("macros")) {
            return []
        }
        return this.Config["macros"]
    }

    ; 根据ID获取宏
    static GetMacroById(id) {
        local macros := this.GetMacros()
        local macro

        for macro in macros {
            if (macro.Has("id") && macro["id"] = id) {
                return macro
            }
        }

        return 0  ; 返回0表示未找到
    }

    ; 创建默认配置文件
    static _CreateDefaultConfig() {
        local dir := DirExist(this.ConfigPath) ? "" : DirCreate(RegExReplace(this.ConfigPath, "\\[^\\]+$"))

        try {
            FileDelete(this.ConfigPath)
            FileAppend(this.DEFAULT_CONFIG, this.ConfigPath, "UTF-8")
        } catch as err {
            throw Error("无法创建默认配置文件: " . err.Message)
        }
    }

    ; 验证配置结构
    static _ValidateConfig() {
        ; 验证settings部分
        if (!this.Config.Has("settings")) {
            throw Error("配置缺少settings部分")
        }

        local settings := this.Config["settings"]
        if (Type(settings) != "Object" && Type(settings) != "Map") {
            throw Error("settings必须是对象类型")
        }

        ; 验证macros部分
        if (!this.Config.Has("macros")) {
            throw Error("配置缺少macros部分")
        }

        local macros := this.Config["macros"]
        if (Type(macros) != "Array") {
            throw Error("macros必须是数组类型")
        }

        ; 验证每个宏的结构
        local macro
        for macro in macros {
            if (!macro.Has("id")) {
                throw Error("宏配置缺少id字段")
            }
            if (!macro.Has("name")) {
                throw Error("宏配置缺少name字段")
            }
            if (!macro.Has("steps")) {
                throw Error("宏配置缺少steps字段")
            }
            if (Type(macro["steps"]) != "Array") {
                throw Error("宏steps必须是数组类型")
            }

            ; 验证每个步骤
            local step
            for step in macro["steps"] {
                if (!step.Has("type")) {
                    throw Error("步骤缺少type字段")
                }
                if (!step.Has("content") && !step.Has("ms")) {
                    throw Error("步骤缺少content或ms字段")
                }

                local stepType := step["type"]
                if (stepType != "text" && stepType != "key" && stepType != "sleep" && stepType != "combo") {
                    throw Error("未知的步骤类型: " . stepType)
                }
            }
        }
    }
}

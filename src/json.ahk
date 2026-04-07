; json.ahk - Minimal JSON parser for AHK v2.0
; Provides JSON.Load compatible with config.ahk usage

class JSON {
    static Load(text) {
        local pos := 1
        return this._ParseValue(text, &pos)
    }

    static _SkipWhitespace(text, &pos) {
        while (pos <= StrLen(text)) {
            local ch := SubStr(text, pos, 1)
            if (ch = " " || ch = "`t" || ch = "`r" || ch = "`n") {
                pos++
            } else {
                break
            }
        }
    }

    static _ParseValue(text, &pos) {
        this._SkipWhitespace(text, &pos)
        local ch := SubStr(text, pos, 1)
        if (ch = "{") {
            return this._ParseObject(text, &pos)
        } else if (ch = "[") {
            return this._ParseArray(text, &pos)
        } else if (ch = Chr(34)) {
            return this._ParseString(text, &pos)
        } else if (ch = "t") {
            pos += 4
            return true
        } else if (ch = "f") {
            pos += 5
            return false
        } else if (ch = "n") {
            pos += 4
            return ""
        } else {
            return this._ParseNumber(text, &pos)
        }
    }

    static _ParseObject(text, &pos) {
        local obj := Map()
        pos++
        loop {
            this._SkipWhitespace(text, &pos)
            if (SubStr(text, pos, 1) = "}") {
                pos++
                return obj
            }
            local key := this._ParseString(text, &pos)
            this._SkipWhitespace(text, &pos)
            if (SubStr(text, pos, 1) != ":") {
                throw Error("Expected ':' in JSON object")
            }
            pos++
            local val := this._ParseValue(text, &pos)
            obj[key] := val
            this._SkipWhitespace(text, &pos)
            local ch := SubStr(text, pos, 1)
            if (ch = "}") {
                pos++
                return obj
            } else if (ch = ",") {
                pos++
            } else {
                throw Error("Expected ',' or '}' in JSON object")
            }
        }
    }

    static _ParseArray(text, &pos) {
        local arr := []
        pos++
        loop {
            this._SkipWhitespace(text, &pos)
            if (SubStr(text, pos, 1) = "]") {
                pos++
                return arr
            }
            arr.Push(this._ParseValue(text, &pos))
            this._SkipWhitespace(text, &pos)
            local ch := SubStr(text, pos, 1)
            if (ch = "]") {
                pos++
                return arr
            } else if (ch = ",") {
                pos++
            } else {
                throw Error("Expected ',' or ']' in JSON array")
            }
        }
    }

    static _ParseString(text, &pos) {
        local result := ""
        local q := Chr(34)
        pos++
        loop {
            if (pos > StrLen(text)) {
                throw Error("Unterminated string in JSON")
            }
            local ch := SubStr(text, pos, 1)
            if (ch = q) {
                pos++
                return result
            } else if (ch = "\") {
                pos++
                local esc := SubStr(text, pos, 1)
                if (esc = q) {
                    result .= q , pos++
                } else if (esc = "\") {
                    result .= "\" , pos++
                } else if (esc = "/") {
                    result .= "/" , pos++
                } else if (esc = "b") {
                    result .= "`b" , pos++
                } else if (esc = "f") {
                    result .= "`f" , pos++
                } else if (esc = "n") {
                    result .= "`n" , pos++
                } else if (esc = "r") {
                    result .= "`r" , pos++
                } else if (esc = "t") {
                    result .= "`t" , pos++
                } else if (esc = "u") {
                    pos++
                    local hex := SubStr(text, pos, 4)
                    result .= Chr(Integer("0x" . hex))
                    pos += 4
                } else {
                    result .= esc
                    pos++
                }
            } else {
                result .= ch
                pos++
            }
        }
    }

    static _ParseNumber(text, &pos) {
        local start := pos
        if (SubStr(text, pos, 1) = "-") {
            pos++
        }
        while (pos <= StrLen(text)) {
            local ch := SubStr(text, pos, 1)
            if (InStr("0123456789", ch)) {
                pos++
            } else {
                break
            }
        }
        if (SubStr(text, pos, 1) = ".") {
            pos++
            while (pos <= StrLen(text)) {
                local ch := SubStr(text, pos, 1)
                if (InStr("0123456789", ch)) {
                    pos++
                } else {
                    break
                }
            }
        }
        local numStr := SubStr(text, start, pos - start)
        if (numStr = "" || numStr = "-") {
            local badCh := SubStr(text, pos, 1)
            throw Error("Invalid JSON number at pos " . pos . ", char='" . badCh . "'")
        }
        if (InStr(numStr, ".")) {
            return Float(numStr)
        }
        return Integer(numStr)
    }
}

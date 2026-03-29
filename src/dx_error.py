# =============================================================================
# DxError - 大雄语错误处理系统
# 编译原理知识点：错误类型分类、错误捕获、友好提示设计
# =============================================================================

class DxError(Exception):
    """大雄语基础异常类，所有错误的父类"""
    def __init__(self, message, line=None):
        self.line = line
        self.message = message
        line_info = f"，行号 {line}" if line is not None else ""
        full_msg = f"【大雄异常】{message}{line_info}"
        super().__init__(full_msg)

    def __str__(self):
        line_info = f"，行号 {self.line}" if self.line is not None else ""
        return f"【大雄异常】{self.message}{line_info}"


class DxSyntaxError(DxError):
    """语法错误：词法/语法分析阶段发现的不合法语法"""
    def __init__(self, message, line=None):
        super().__init__(f"语法错误：{message}", line)


class DxTypeError(DxError):
    """类型错误：运行时数据类型不匹配"""
    def __init__(self, message, line=None):
        super().__init__(f"类型错误：{message}", line)


class DxRuntimeError(DxError):
    """运行时错误：程序执行过程中出现的异常"""
    def __init__(self, message, line=None):
        super().__init__(f"运行时错误：{message}", line)


class DxNameError(DxError):
    """名称错误：变量/函数未定义"""
    def __init__(self, message, line=None):
        super().__init__(f"名称错误：{message}", line)


class DxIndexError(DxError):
    """索引错误：列表/字典访问越界或键不存在"""
    def __init__(self, message, line=None):
        super().__init__(f"索引错误：{message}", line)


class DxRecursionError(DxError):
    """递归深度超限错误"""
    def __init__(self, message="递归深度超过限制（最大100层），请检查递归逻辑", line=None):
        super().__init__(f"递归错误：{message}", line)


class DxReturnSignal(Exception):
    """函数返回信号（非错误，用于控制函数返回流程）"""
    def __init__(self, value):
        self.value = value


class DxBreakSignal(Exception):
    """break跳出循环信号（非错误）"""
    pass


class DxContinueSignal(Exception):
    """continue跳过本次循环信号（非错误）"""
    pass


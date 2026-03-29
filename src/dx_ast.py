# =============================================================================
# DxAst - 大雄语抽象语法树（AST）节点定义
# 编译原理知识点：AST节点设计、树的遍历与操作
# 核心作用：用结构化的树形数据表示程序的逻辑，供虚拟机遍历执行
# =============================================================================


class AstNode:
    """所有 AST 节点的基类"""
    pass


# ------------------------------------------------------------------
# 程序根节点
# ------------------------------------------------------------------

class ProgramNode(AstNode):
    """程序根节点：包含大雄启动...大雄结束之间的所有语句"""
    def __init__(self, statements):
        self.statements = statements  # List[AstNode] 语句列表

    def __repr__(self):
        return f'ProgramNode({len(self.statements)} stmts)'


# ------------------------------------------------------------------
# 语句节点
# ------------------------------------------------------------------

class VarDefNode(AstNode):
    """变量定义节点：设 name 为 value"""
    def __init__(self, name, value, line=None):
        self.name = name      # str 变量名
        self.value = value    # AstNode 表达式节点
        self.line = line

    def __repr__(self):
        return f'VarDef({self.name} = {self.value})'


class AssignNode(AstNode):
    """赋值节点：name op= value（支持 = += -= *= /=）"""
    def __init__(self, name, op, value, line=None, index_expr=None):
        self.name = name          # str 变量名
        self.op = op              # str 赋值运算符
        self.value = value        # AstNode 表达式节点
        self.index_expr = index_expr  # 列表/字典下标赋值时的索引表达式
        self.line = line

    def __repr__(self):
        return f'Assign({self.name} {self.op} {self.value})'


class PrintNode(AstNode):
    """打印节点：印 expr1, expr2, ..."""
    def __init__(self, values, line=None):
        self.values = values  # List[AstNode] 要打印的表达式列表
        self.line = line

    def __repr__(self):
        return f'Print({self.values})'


class InputNode(AstNode):
    """输入节点：取 name (提示语) (类型)"""
    def __init__(self, name, prompt=None, cast_type=None, line=None):
        self.name = name          # str 接收输入的变量名
        self.prompt = prompt      # AstNode | None 提示语表达式
        self.cast_type = cast_type  # str | None 类型转换（整数/浮点/字符串）
        self.line = line


class IfNode(AstNode):
    """条件判断节点：若 cond 则 body 不然若... 否则..."""
    def __init__(self, condition, body, elif_list=None, else_body=None, line=None):
        self.condition = condition    # AstNode 主条件表达式
        self.body = body              # List[AstNode] 主体语句
        self.elif_list = elif_list or []  # List[(cond, body)] elif 分支列表
        self.else_body = else_body or []  # List[AstNode] else 语句
        self.line = line

    def __repr__(self):
        return f'If({self.condition})'


class WhileNode(AstNode):
    """while 循环节点：当 cond 则 body 结束"""
    def __init__(self, condition, body, line=None):
        self.condition = condition  # AstNode 循环条件
        self.body = body            # List[AstNode] 循环体
        self.line = line

    def __repr__(self):
        return f'While({self.condition})'


class ForNode(AstNode):
    """for 循环节点：循 var 在 iter 则 body 结束"""
    def __init__(self, var_name, iter_expr, body, line=None):
        self.var_name = var_name    # str 循环变量名
        self.iter_expr = iter_expr  # AstNode 可遍历的表达式
        self.body = body            # List[AstNode] 循环体
        self.line = line

    def __repr__(self):
        return f'For({self.var_name} in {self.iter_expr})'


class FuncDefNode(AstNode):
    """函数定义节点：函 name(params) { body }"""
    def __init__(self, name, params, body, line=None):
        self.name = name      # str 函数名
        self.params = params  # List[str] 参数名列表
        self.body = body      # List[AstNode] 函数体语句
        self.line = line

    def __repr__(self):
        return f'FuncDef({self.name}({self.params}))'


class ReturnNode(AstNode):
    """归（return）节点"""
    def __init__(self, value=None, line=None):
        self.value = value  # AstNode | None 返回值表达式
        self.line = line

    def __repr__(self):
        return f'Return({self.value})'


class BreakNode(AstNode):
    """中断（break）节点"""
    def __init__(self, line=None):
        self.line = line


class ContinueNode(AstNode):
    """跳过（continue）节点"""
    def __init__(self, line=None):
        self.line = line


class SwitchNode(AstNode):
    """雄选（switch）节点：多分支条件判断"""
    def __init__(self, expr, cases, default_body=None, line=None):
        self.expr = expr                  # AstNode 匹配表达式
        self.cases = cases                # List[(value_expr, body)] 情况分支
        self.default_body = default_body or []  # List[AstNode] 默认分支
        self.line = line


class TryCatchNode(AstNode):
    """尼古守护（try-catch）节点：捕获运行时错误"""
    def __init__(self, try_body, catch_var, catch_body, line=None):
        self.try_body = try_body      # List[AstNode] 被守护的代码块
        self.catch_var = catch_var    # str | None 捕获的错误变量名
        self.catch_body = catch_body  # List[AstNode] 捕获后执行的代码
        self.line = line


class GlobalDeclNode(AstNode):
    """全局变量声明节点：全局 name"""
    def __init__(self, name, line=None):
        self.name = name
        self.line = line


# ------------------------------------------------------------------
# 表达式节点
# ------------------------------------------------------------------

class BinaryOpNode(AstNode):
    """二元运算节点：left op right（如 a + b、x > y）"""
    def __init__(self, left, op, right, line=None):
        self.left = left    # AstNode 左操作数
        self.op = op        # str 运算符
        self.right = right  # AstNode 右操作数
        self.line = line

    def __repr__(self):
        return f'BinOp({self.left} {self.op} {self.right})'


class UnaryOpNode(AstNode):
    """一元运算节点：op expr（如 !真、-5）"""
    def __init__(self, op, expr, line=None):
        self.op = op      # str 运算符
        self.expr = expr  # AstNode 操作数
        self.line = line

    def __repr__(self):
        return f'UnaryOp({self.op}{self.expr})'


class LiteralNode(AstNode):
    """字面量节点：数字、字符串、布尔值、空值"""
    def __init__(self, value, type_, line=None):
        self.value = value   # 实际 Python 值
        self.type_ = type_   # str 类型标识（int/float/string/bool/null）
        self.line = line

    def __repr__(self):
        return f'Literal({repr(self.value)})'


class IdentifierNode(AstNode):
    """标识符节点：变量名或函数名"""
    def __init__(self, name, line=None):
        self.name = name  # str 标识符名称
        self.line = line

    def __repr__(self):
        return f'Identifier({self.name})'


class FuncCallNode(AstNode):
    """函数调用节点：name(args)"""
    def __init__(self, name, args, line=None):
        self.name = name    # str 函数名
        self.args = args    # List[AstNode] 实参表达式列表
        self.line = line

    def __repr__(self):
        return f'FuncCall({self.name}({self.args}))'


class IndexAccessNode(AstNode):
    """下标访问节点：expr[index]（列表/字典/字符串访问）"""
    def __init__(self, expr, index, line=None):
        self.expr = expr    # AstNode 被访问的对象
        self.index = index  # AstNode 索引/键表达式
        self.line = line

    def __repr__(self):
        return f'IndexAccess({self.expr}[{self.index}])'


class ListNode(AstNode):
    """列表字面量节点：[elem1, elem2, ...]"""
    def __init__(self, elements, line=None):
        self.elements = elements  # List[AstNode] 元素表达式列表
        self.line = line

    def __repr__(self):
        return f'List({self.elements})'


class DictNode(AstNode):
    """字典字面量节点：{key1: val1, key2: val2, ...}"""
    def __init__(self, items, line=None):
        self.items = items  # List[(key_expr, val_expr)] 键值对列表
        self.line = line

    def __repr__(self):
        return f'Dict({self.items})'


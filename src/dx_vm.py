# =============================================================================
# DxVM - 大雄语虚拟机（解释执行引擎）
# 编译原理知识点：栈式执行环境、作用域链、函数调用栈、递归实现
# 核心任务：遍历 AST，执行每个节点的语义，管理作用域与函数调用
# =============================================================================

from .dx_ast import (
    ProgramNode, VarDefNode, AssignNode, PrintNode, InputNode,
    IfNode, WhileNode, ForNode, FuncDefNode, ReturnNode,
    BreakNode, ContinueNode, SwitchNode, TryCatchNode, GlobalDeclNode,
    BinaryOpNode, UnaryOpNode, LiteralNode, IdentifierNode,
    FuncCallNode, IndexAccessNode, ListNode, DictNode
)
from .dx_error import (
    DxError, DxRuntimeError, DxTypeError, DxNameError,
    DxIndexError, DxRecursionError,
    DxReturnSignal, DxBreakSignal, DxContinueSignal
)
from .dx_std import build_stdlib, dx_value_to_str


# 递归最大深度限制
MAX_RECURSION_DEPTH = 100


# ------------------------------------------------------------------
# 作用域（Scope）：存储变量的字典，支持链式查找
# 编译原理：作用域链（Scope Chain），实现词法作用域
# ------------------------------------------------------------------

class Scope:
    def __init__(self, parent=None, name="global"):
        self.vars = {}          # 当前作用域的变量字典
        self.parent = parent    # 父作用域（作用域链向上查找）
        self.name = name        # 作用域名称（调试用）
        self.globals = set()    # 在此作用域中声明为全局的变量名集合

    def get(self, name):
        """查找变量：当前作用域 → 父作用域（作用域链查找）"""
        if name in self.vars:
            return self.vars[name]
        if self.parent:
            return self.parent.get(name)
        raise DxNameError(f"变量 '{name}' 未定义")

    def set(self, name, value):
        """在当前作用域设置变量（定义新变量用）"""
        self.vars[name] = value

    def assign(self, name, value):
        """
        赋值操作：先在作用域链中找到变量所在层，再修改
        若声明为全局，则直接写入全局作用域
        """
        # 声明为全局变量，直接写入全局作用域
        if name in self.globals:
            scope = self
            while scope.parent is not None:
                scope = scope.parent
            scope.vars[name] = value
            return
        # 在作用域链中查找已存在的变量
        scope = self
        while scope is not None:
            if name in scope.vars:
                scope.vars[name] = value
                return
            scope = scope.parent
        # 未找到则在当前作用域创建（允许隐式声明）
        self.vars[name] = value

    def declare_global(self, name):
        """声明某变量为全局变量"""
        self.globals.add(name)


# ------------------------------------------------------------------
# DxVM - 大雄语虚拟机主体
# ------------------------------------------------------------------

class DxVM:
    """
    大雄语虚拟机：树遍历解释器（Tree-walking Interpreter）
    直接遍历 AST 并执行每个节点的语义
    """

    def __init__(self):
        # 全局作用域（程序启动时创建）
        self.global_scope = Scope(name="global")
        # 将标准库函数注册到全局作用域
        for name, func in build_stdlib().items():
            self.global_scope.set(name, func)
        # 当前调用深度（用于递归限制）
        self.call_depth = 0
        # 用户自定义函数存储（FuncDefNode）
        self.functions = {}

    def run(self, ast):
        """执行整个程序（入口）"""
        self.execute(ast, self.global_scope)

    # ------------------------------------------------------------------
    # 核心调度：根据节点类型调用对应执行方法
    # 编译原理：访问者模式（Visitor Pattern）遍历 AST
    # ------------------------------------------------------------------

    def execute(self, node, scope):
        """执行一个 AST 节点，返回其执行结果"""
        t = type(node)

        if t is ProgramNode:    return self.exec_program(node, scope)
        if t is VarDefNode:     return self.exec_var_def(node, scope)
        if t is AssignNode:     return self.exec_assign(node, scope)
        if t is PrintNode:      return self.exec_print(node, scope)
        if t is InputNode:      return self.exec_input(node, scope)
        if t is IfNode:         return self.exec_if(node, scope)
        if t is WhileNode:      return self.exec_while(node, scope)
        if t is ForNode:        return self.exec_for(node, scope)
        if t is FuncDefNode:    return self.exec_func_def(node, scope)
        if t is ReturnNode:     return self.exec_return(node, scope)
        if t is BreakNode:      raise DxBreakSignal()
        if t is ContinueNode:   raise DxContinueSignal()
        if t is SwitchNode:     return self.exec_switch(node, scope)
        if t is TryCatchNode:   return self.exec_try_catch(node, scope)
        if t is GlobalDeclNode: return self.exec_global_decl(node, scope)
        if t is BinaryOpNode:   return self.eval_binary_op(node, scope)
        if t is UnaryOpNode:    return self.eval_unary_op(node, scope)
        if t is LiteralNode:    return node.value
        if t is IdentifierNode: return self.eval_identifier(node, scope)
        if t is FuncCallNode:   return self.eval_func_call(node, scope)
        if t is IndexAccessNode:return self.eval_index_access(node, scope)
        if t is ListNode:       return self.eval_list(node, scope)
        if t is DictNode:       return self.eval_dict(node, scope)

        raise DxRuntimeError(f"未知的 AST 节点类型：{type(node).__name__}")

    # ------------------------------------------------------------------
    # 语句执行方法
    # ------------------------------------------------------------------

    def exec_program(self, node, scope):
        """执行程序根节点：依次执行所有语句"""
        for stmt in node.statements:
            self.execute(stmt, scope)

    def exec_var_def(self, node, scope):
        """执行变量定义：设 name 为 value"""
        value = self.execute(node.value, scope)
        scope.set(node.name, value)
        return value

    def exec_assign(self, node, scope):
        """执行赋值语句：name op= value 或 name[idx] op= value"""
        value = self.execute(node.value, scope)

        # 下标赋值：list[idx] = val 或 dict[key] = val
        if node.index_expr is not None:
            container = scope.get(node.name)
            index = self.execute(node.index_expr, scope)
            if not isinstance(container, (list, dict)):
                raise DxTypeError(
                    f"下标赋值：'{node.name}' 不是列表或字典", node.line
                )
            if node.op == '=':
                container[index] = value
            elif node.op == '+=':
                container[index] = container[index] + value
            elif node.op == '-=':
                container[index] = container[index] - value
            elif node.op == '*=':
                container[index] = container[index] * value
            elif node.op == '/=':
                container[index] = container[index] / value
            return container[index]

        # 普通赋值
        if node.op == '=':
            scope.assign(node.name, value)
        else:
            old = scope.get(node.name)
            if node.op == '+=': new_val = old + value
            elif node.op == '-=': new_val = old - value
            elif node.op == '*=': new_val = old * value
            elif node.op == '/=':
                if value == 0:
                    raise DxRuntimeError("除以零错误", node.line)
                new_val = old / value
            elif node.op == '^=': new_val = old ** value
            elif node.op == '%=':
                if value == 0:
                    raise DxRuntimeError("取余除以零错误", node.line)
                new_val = old % value
            else:
                raise DxRuntimeError(f"未知赋值运算符：{node.op}", node.line)
            scope.assign(node.name, new_val)
        return scope.get(node.name)

    def exec_print(self, node, scope):
        """执行打印语句：印 expr1, expr2, ..."""
        parts = []
        for expr in node.values:
            val = self.execute(expr, scope)
            parts.append(dx_value_to_str(val))
        print(" ".join(parts))
        return None

    def exec_input(self, node, scope):
        """执行输入语句：取 name (提示语)"""
        prompt_str = ""
        if node.prompt is not None:
            prompt_str = dx_value_to_str(self.execute(node.prompt, scope))
        raw = input(prompt_str)
        # 类型转换
        if node.cast_type == '整数':
            try:
                val = int(raw)
            except ValueError:
                raise DxTypeError(f"输入内容 '{raw}' 无法转换为整数", node.line)
        elif node.cast_type == '浮点':
            try:
                val = float(raw)
            except ValueError:
                raise DxTypeError(f"输入内容 '{raw}' 无法转换为浮点数", node.line)
        else:
            val = raw
        scope.assign(node.name, val)
        return val

    def exec_if(self, node, scope):
        """执行条件判断语句"""
        cond = self.execute(node.condition, scope)
        if self._is_truthy(cond):
            for stmt in node.body:
                self.execute(stmt, scope)
            return None
        for elif_cond, elif_body in node.elif_list:
            if self._is_truthy(self.execute(elif_cond, scope)):
                for stmt in elif_body:
                    self.execute(stmt, scope)
                return None
        for stmt in node.else_body:
            self.execute(stmt, scope)
        return None

    def exec_while(self, node, scope):
        """执行 while 循环语句"""
        while self._is_truthy(self.execute(node.condition, scope)):
            try:
                for stmt in node.body:
                    self.execute(stmt, scope)
            except DxBreakSignal:
                break
            except DxContinueSignal:
                continue
        return None

    def exec_for(self, node, scope):
        """执行 for 循环语句：循 var 在 iter 则 body 结束"""
        iterable = self.execute(node.iter_expr, scope)
        if not isinstance(iterable, (list, str, dict)):
            raise DxTypeError(
                f"for 循环的遍历对象必须是列表、字符串或字典，实际为 {type(iterable).__name__}",
                node.line
            )
        # 字典遍历 key
        if isinstance(iterable, dict):
            iterable = list(iterable.keys())
        try:
            for item in iterable:
                scope.set(node.var_name, item)
                try:
                    for stmt in node.body:
                        self.execute(stmt, scope)
                except DxContinueSignal:
                    continue
        except DxBreakSignal:
            pass
        return None

    def exec_func_def(self, node, scope):
        """执行函数定义：将函数节点存入当前作用域"""
        # 函数作为一等值存储（闭包捕获定义时的作用域）
        scope.set(node.name, ('__func__', node, scope))
        return None

    def exec_return(self, node, scope):
        """执行归（return）语句：抛出返回信号"""
        value = self.execute(node.value, scope) if node.value is not None else None
        raise DxReturnSignal(value)

    def exec_switch(self, node, scope):
        """执行雄选（switch）多分支语句"""
        expr_val = self.execute(node.expr, scope)
        for case_val_node, case_body in node.cases:
            case_val = self.execute(case_val_node, scope)
            if expr_val == case_val:
                try:
                    for stmt in case_body:
                        self.execute(stmt, scope)
                except DxBreakSignal:
                    pass
                return None
        # 默认分支
        for stmt in node.default_body:
            self.execute(stmt, scope)
        return None

    def exec_try_catch(self, node, scope):
        """执行尼古守护（try-catch）错误捕获块"""
        try:
            for stmt in node.try_body:
                self.execute(stmt, scope)
        except DxError as e:
            # 将错误信息存入捕获变量
            if node.catch_var:
                scope.set(node.catch_var, str(e))
            for stmt in node.catch_body:
                self.execute(stmt, scope)
        return None

    def exec_global_decl(self, node, scope):
        """执行全局变量声明"""
        scope.declare_global(node.name)
        return None

    # ------------------------------------------------------------------
    # 表达式求值方法
    # ------------------------------------------------------------------

    def eval_identifier(self, node, scope):
        """求值标识符：从作用域链查找变量"""
        try:
            val = scope.get(node.name)
            return val
        except DxNameError:
            raise DxNameError(f"变量 '{node.name}' 未定义", node.line)

    def eval_func_call(self, node, scope):
        """
        求值函数调用
        编译原理：函数调用栈（Call Stack）管理，每次调用创建新作用域
        """
        # 先从作用域查找函数
        try:
            func_val = scope.get(node.name)
        except DxNameError:
            raise DxNameError(f"函数 '{node.name}' 未定义", node.line)

        # 计算实参
        args = [self.execute(arg, scope) for arg in node.args]

        # 内置函数（Python callable）
        if callable(func_val):
            return func_val(args)

        # 用户定义函数（元组：('__func__', FuncDefNode, 定义时作用域)）
        if isinstance(func_val, tuple) and func_val[0] == '__func__':
            _, func_node, closure_scope = func_val
            return self._call_user_func(func_node, args, closure_scope, node.line)

        raise DxTypeError(f"'{node.name}' 不是函数", node.line)

    def _call_user_func(self, func_node, args, closure_scope, line=None):
        """
        调用用户定义函数
        编译原理：创建新的局部作用域，绑定参数，执行函数体，恢复调用栈
        """
        # 递归深度检查
        self.call_depth += 1
        if self.call_depth > MAX_RECURSION_DEPTH:
            self.call_depth -= 1
            raise DxRecursionError(line=line)

        # 检查参数数量
        if len(args) != len(func_node.params):
            raise DxRuntimeError(
                f"函数 '{func_node.name}' 需要 {len(func_node.params)} 个参数，"
                f"实际传入 {len(args)} 个",
                line
            )

        # 创建函数局部作用域（父作用域为定义时的闭包作用域）
        local_scope = Scope(parent=closure_scope, name=f"func:{func_node.name}")
        # 绑定形参到实参
        for param, val in zip(func_node.params, args):
            local_scope.set(param, val)

        # 执行函数体，捕获 return 信号
        ret_val = None
        try:
            for stmt in func_node.body:
                self.execute(stmt, local_scope)
        except DxReturnSignal as ret:
            ret_val = ret.value
        finally:
            self.call_depth -= 1

        return ret_val

    def eval_binary_op(self, node, scope):
        """
        求值二元运算表达式
        编译原理：运算符语义映射，类型检查
        """
        # 短路求值：逻辑运算先不求右操作数
        if node.op == '&&':
            left = self.execute(node.left, scope)
            if not self._is_truthy(left):
                return False
            return self._is_truthy(self.execute(node.right, scope))
        if node.op == '||':
            left = self.execute(node.left, scope)
            if self._is_truthy(left):
                return True
            return self._is_truthy(self.execute(node.right, scope))

        left = self.execute(node.left, scope)
        right = self.execute(node.right, scope)
        op = node.op
        line = node.line

        try:
            if op == '+':  return self._op_add(left, right, line)
            if op == '-':  return self._check_num(left, right, op, line) and (left - right)
            if op == '*':  return self._op_mul(left, right, line)
            if op == '/':  return self._op_div(left, right, line)
            if op == '%':  return self._op_mod(left, right, line)
            if op == '^':  return left ** right
            if op == '>':  return left > right
            if op == '<':  return left < right
            if op == '==': return left == right
            if op == '!=': return left != right
            if op == '>=': return left >= right
            if op == '<=': return left <= right
        except DxError:
            raise
        except TypeError as e:
            raise DxTypeError(f"运算 '{op}' 类型不匹配：{left!r} 和 {right!r}", line)
        except ZeroDivisionError:
            raise DxRuntimeError("除以零错误", line)

        raise DxRuntimeError(f"未知运算符：{op}", line)

    def _op_add(self, left, right, line):
        """加法：数字相加，字符串拼接，列表合并"""
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return left + right
        if isinstance(left, str) and isinstance(right, str):
            return left + right
        if isinstance(left, list) and isinstance(right, list):
            return left + right
        # 字符串 + 非字符串：自动转换
        if isinstance(left, str):
            return left + dx_value_to_str(right)
        raise DxTypeError(
            f"加法运算类型不匹配：{dx_value_to_str(left)} ({type(left).__name__}) "
            f"和 {dx_value_to_str(right)} ({type(right).__name__})",
            line
        )

    def _op_mul(self, left, right, line):
        """乘法：数字相乘，字符串重复"""
        if isinstance(left, (int, float)) and isinstance(right, (int, float)):
            return left * right
        if isinstance(left, str) and isinstance(right, int):
            return left * right
        if isinstance(left, list) and isinstance(right, int):
            return left * right
        raise DxTypeError(
            f"乘法运算类型不匹配：{type(left).__name__} * {type(right).__name__}",
            line
        )

    def _op_div(self, left, right, line):
        """除法：数字相除"""
        if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
            raise DxTypeError(f"除法运算须为数字类型", line)
        if right == 0:
            raise DxRuntimeError("除以零错误", line)
        result = left / right
        # 若结果为整数则返回 int
        if result == int(result) and isinstance(left, int) and isinstance(right, int):
            return int(result)
        return result

    def _op_mod(self, left, right, line):
        """取余"""
        if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
            raise DxTypeError(f"取余运算须为数字类型", line)
        if right == 0:
            raise DxRuntimeError("取余除以零错误", line)
        return left % right

    def _check_num(self, left, right, op, line):
        """检查两个操作数是否均为数字"""
        if not isinstance(left, (int, float)) or not isinstance(right, (int, float)):
            raise DxTypeError(
                f"运算符 '{op}' 要求数字类型，"
                f"实际为 {type(left).__name__} 和 {type(right).__name__}",
                line
            )
        return True

    def eval_unary_op(self, node, scope):
        """求值一元运算"""
        val = self.execute(node.expr, scope)
        if node.op == '-':
            if not isinstance(val, (int, float)):
                raise DxTypeError(f"负号运算须为数字，实际为 {type(val).__name__}", node.line)
            return -val
        if node.op == '!':
            return not self._is_truthy(val)
        raise DxRuntimeError(f"未知一元运算符：{node.op}", node.line)

    def eval_index_access(self, node, scope):
        """求值下标访问：expr[index]"""
        container = self.execute(node.expr, scope)
        index = self.execute(node.index, scope)
        try:
            return container[index]
        except (IndexError, KeyError):
            raise DxIndexError(
                f"访问越界或键不存在：{dx_value_to_str(container)}[{dx_value_to_str(index)}]",
                node.line
            )
        except TypeError:
            raise DxTypeError(
                f"不支持下标访问：{type(container).__name__}[{type(index).__name__}]",
                node.line
            )

    def eval_list(self, node, scope):
        """求值列表字面量"""
        return [self.execute(elem, scope) for elem in node.elements]

    def eval_dict(self, node, scope):
        """求值字典字面量"""
        result = {}
        for key_node, val_node in node.items:
            key = self.execute(key_node, scope)
            val = self.execute(val_node, scope)
            result[key] = val
        return result

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------

    def _is_truthy(self, val):
        """
        大雄语的真值判断规则：
        - 假、空、0、0.0、空字符串、空列表、空字典 → 假
        - 其余 → 真
        """
        if val is None:        return False
        if isinstance(val, bool): return val
        if isinstance(val, (int, float)): return val != 0
        if isinstance(val, (str, list, dict)): return len(val) > 0
        return True


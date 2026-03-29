# =============================================================================
# DxParser - 大雄语语法分析器（递归下降解析）
# 编译原理知识点：上下文无关语法、递归下降解析、表达式优先级、AST构建
# 核心任务：接收 Token 序列，验证语法合法性，构建 AST
# =============================================================================

from .dx_lexer import (
    TT_KEYWORD, TT_IDENTIFIER, TT_INT, TT_FLOAT,
    TT_STRING, TT_BOOL, TT_NULL, TT_OPERATOR, TT_SYMBOL, TT_EOF
)
from .dx_ast import (
    ProgramNode, VarDefNode, AssignNode, PrintNode, InputNode,
    IfNode, WhileNode, ForNode, FuncDefNode, ReturnNode,
    BreakNode, ContinueNode, SwitchNode, TryCatchNode, GlobalDeclNode,
    BinaryOpNode, UnaryOpNode, LiteralNode, IdentifierNode,
    FuncCallNode, IndexAccessNode, ListNode, DictNode
)
from .dx_error import DxSyntaxError


class DxParser:
    """
    大雄语语法分析器（递归下降解析法）
    输入：DxLexer 生成的 Token 列表
    输出：AST 根节点（ProgramNode）
    """

    def __init__(self, tokens):
        self.tokens = tokens      # 完整 Token 列表
        self.pos = 0              # 当前 Token 下标
        self.current = tokens[0]  # 当前 Token

    # ------------------------------------------------------------------
    # 基础辅助方法
    # ------------------------------------------------------------------

    def advance(self):
        """消费当前 Token，前进到下一个（编译原理：Token 流消费）"""
        self.pos += 1
        if self.pos < len(self.tokens):
            self.current = self.tokens[self.pos]
        return self.current

    def peek(self, offset=1):
        """预看后方第 offset 个 Token，不消费"""
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return self.tokens[-1]  # EOF

    def expect(self, type_, value=None):
        """
        断言当前 Token 符合预期，消费并返回它；不符合则抛出语法错误
        编译原理：Token 期望匹配（预测分析的关键操作）
        """
        tok = self.current
        if tok.type != type_:
            raise DxSyntaxError(
                f"预期 {type_}({value!r})，实际遇到 {tok.type}({tok.value!r})",
                tok.line
            )
        if value is not None and tok.value != value:
            raise DxSyntaxError(
                f"预期关键字 '{value}'，实际遇到 '{tok.value}'",
                tok.line
            )
        self.advance()
        return tok

    def match(self, type_, value=None):
        """若当前 Token 匹配则消费并返回 True，否则返回 False"""
        tok = self.current
        if tok.type != type_:
            return False
        if value is not None and tok.value != value:
            return False
        self.advance()
        return True

    def check(self, type_, value=None):
        """检查当前 Token 是否匹配，不消费"""
        if self.current.type != type_:
            return False
        if value is not None and self.current.value != value:
            return False
        return True

    def is_eof(self):
        return self.current.type == TT_EOF

    # ------------------------------------------------------------------
    # 程序入口
    # ------------------------------------------------------------------

    def parse(self):
        """
        解析整个程序
        语法规则：program → 大雄启动 statement* 大雄结束 EOF
        """
        self.expect(TT_KEYWORD, '大雄启动')
        statements = []
        while not (self.check(TT_KEYWORD, '大雄结束') or self.is_eof()):
            stmt = self.parse_statement()
            if stmt is not None:
                statements.append(stmt)
        self.expect(TT_KEYWORD, '大雄结束')
        return ProgramNode(statements)

    # ------------------------------------------------------------------
    # 语句解析（Statement Parsing）
    # ------------------------------------------------------------------

    def parse_statement(self):
        """
        解析单条语句，通过当前 Token 类型做分发
        编译原理：预测分析（LL(1) 风格，依据 FIRST 集选择产生式）
        """
        tok = self.current
        line = tok.line

        if tok.type == TT_KEYWORD:
            kw = tok.value
            if kw == '设':       return self.parse_var_def()
            if kw == '印':       return self.parse_print()
            if kw == '取':       return self.parse_input()
            if kw == '若':       return self.parse_if()
            if kw == '当':       return self.parse_while()
            if kw == '循':       return self.parse_for()
            if kw == '函':       return self.parse_func_def()
            if kw == '归':       return self.parse_return()
            if kw == '中断':     self.advance(); return BreakNode(line)
            if kw == '跳过':     self.advance(); return ContinueNode(line)
            if kw == '雄选':     return self.parse_switch()
            if kw == '尼古守护': return self.parse_try_catch()
            if kw == '全局':     return self.parse_global_decl()
            # 其他关键字在此作为语句出现属于错误
            raise DxSyntaxError(f"不能作为语句开头的关键字：'{kw}'", line)

        if tok.type == TT_IDENTIFIER:
            # 区分：赋值语句 vs 函数调用语句
            return self.parse_assign_or_call_stmt()

        raise DxSyntaxError(
            f"无法识别的语句，遇到 {tok.type}({tok.value!r})", line
        )

    # ------------------------------------------------------------------
    # 变量定义：设 name 为 expr
    # ------------------------------------------------------------------

    def parse_var_def(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '设')
        name_tok = self.expect(TT_IDENTIFIER)
        self.expect(TT_KEYWORD, '为')
        value = self.parse_expression()
        return VarDefNode(name_tok.value, value, line)

    # ------------------------------------------------------------------
    # 赋值语句 / 函数调用语句（均以 IDENTIFIER 开头）
    # ------------------------------------------------------------------

    def parse_assign_or_call_stmt(self):
        """
        处理以标识符开头的语句：
          - 赋值：name = expr / name += expr / name[idx] = expr
          - 函数调用：name(args)
        """
        line = self.current.line
        name_tok = self.expect(TT_IDENTIFIER)
        name = name_tok.value

        # 下标赋值：name[idx] = expr
        if self.check(TT_SYMBOL, '['):
            self.advance()  # 跳过 [
            index_expr = self.parse_expression()
            self.expect(TT_SYMBOL, ']')
            op_tok = self.current
            if op_tok.type == TT_OPERATOR and op_tok.value in ('=', '+=', '-=', '*=', '/='):
                self.advance()
                value = self.parse_expression()
                return AssignNode(name, op_tok.value, value, line, index_expr=index_expr)
            raise DxSyntaxError(f"下标赋值缺少赋值运算符", line)

        # 普通赋值
        if self.current.type == TT_OPERATOR and self.current.value in ('=', '+=', '-=', '*=', '/=', '^=', '%='):
            op = self.current.value
            self.advance()
            value = self.parse_expression()
            return AssignNode(name, op, value, line)

        # 函数调用语句（把调用结果丢弃）
        if self.check(TT_SYMBOL, '('):
            self.advance()  # 跳过 (
            args = self.parse_arg_list()
            self.expect(TT_SYMBOL, ')')
            return FuncCallNode(name, args, line)

        raise DxSyntaxError(f"标识符 '{name}' 后面应跟赋值运算符或函数调用括号", line)

    # ------------------------------------------------------------------
    # 打印语句：印 expr (, expr)*
    # ------------------------------------------------------------------

    def parse_print(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '印')
        values = [self.parse_expression()]
        while self.check(TT_SYMBOL, ','):
            self.advance()
            values.append(self.parse_expression())
        return PrintNode(values, line)

    # ------------------------------------------------------------------
    # 输入语句：取 name ("提示语") (整数/浮点/字符串)
    # ------------------------------------------------------------------

    def parse_input(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '取')
        name_tok = self.expect(TT_IDENTIFIER)
        prompt = None
        cast_type = None
        if self.check(TT_SYMBOL, '('):
            self.advance()
            if not self.check(TT_SYMBOL, ')'):
                prompt = self.parse_expression()
            self.expect(TT_SYMBOL, ')')
        # 可选类型注解：整数 / 浮点 / 字符串
        if self.current.type == TT_KEYWORD and self.current.value in ('整数', '浮点', '字符串'):
            cast_type = self.current.value
            self.advance()
        return InputNode(name_tok.value, prompt, cast_type, line)

    # ------------------------------------------------------------------
    # 条件语句：若 cond 则 body (不然若 cond 则 body)* (否则 body)? 结束
    # ------------------------------------------------------------------

    def parse_if(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '若')
        condition = self.parse_expression()
        self.expect(TT_KEYWORD, '则')
        body = self.parse_block(['不然若', '否则', '结束'])

        elif_list = []
        while self.check(TT_KEYWORD, '不然若'):
            self.advance()
            elif_cond = self.parse_expression()
            self.expect(TT_KEYWORD, '则')
            elif_body = self.parse_block(['不然若', '否则', '结束'])
            elif_list.append((elif_cond, elif_body))

        else_body = []
        if self.check(TT_KEYWORD, '否则'):
            self.advance()
            else_body = self.parse_block(['结束'])

        self.expect(TT_KEYWORD, '结束')
        return IfNode(condition, body, elif_list, else_body, line)

    # ------------------------------------------------------------------
    # while 循环：当 cond 则 body 结束
    # ------------------------------------------------------------------

    def parse_while(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '当')
        condition = self.parse_expression()
        self.expect(TT_KEYWORD, '则')
        body = self.parse_block(['结束'])
        self.expect(TT_KEYWORD, '结束')
        return WhileNode(condition, body, line)

    # ------------------------------------------------------------------
    # for 循环：循 var 在 iter 则 body 结束
    # ------------------------------------------------------------------

    def parse_for(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '循')
        var_tok = self.expect(TT_IDENTIFIER)
        self.expect(TT_KEYWORD, '在')
        iter_expr = self.parse_expression()
        self.expect(TT_KEYWORD, '则')
        body = self.parse_block(['结束'])
        self.expect(TT_KEYWORD, '结束')
        return ForNode(var_tok.value, iter_expr, body, line)

    # ------------------------------------------------------------------
    # 函数定义：函 name (p1, p2, ...) { body }
    # ------------------------------------------------------------------

    def parse_func_def(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '函')
        name_tok = self.expect(TT_IDENTIFIER)
        self.expect(TT_SYMBOL, '(')
        params = []
        if not self.check(TT_SYMBOL, ')'):
            params.append(self.expect(TT_IDENTIFIER).value)
            while self.check(TT_SYMBOL, ','):
                self.advance()
                params.append(self.expect(TT_IDENTIFIER).value)
        self.expect(TT_SYMBOL, ')')
        self.expect(TT_SYMBOL, '{')
        body = self.parse_block(['}'])
        self.expect(TT_SYMBOL, '}')
        return FuncDefNode(name_tok.value, params, body, line)

    # ------------------------------------------------------------------
    # 返回语句：归 expr?
    # ------------------------------------------------------------------

    def parse_return(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '归')
        # 若下一个 Token 是语句终止符则无返回值
        if self._is_stmt_terminator():
            return ReturnNode(None, line)
        value = self.parse_expression()
        return ReturnNode(value, line)

    def _is_stmt_terminator(self):
        """判断当前 Token 是否是语句终止符（块结束标记、EOF等）"""
        tok = self.current
        if tok.type == TT_EOF:
            return True
        if tok.type == TT_KEYWORD and tok.value in ('结束', '大雄结束', '不然若', '否则', '捕获', '}'):
            return True
        if tok.type == TT_SYMBOL and tok.value == '}':
            return True
        return False

    # ------------------------------------------------------------------
    # 雄选（switch）：雄选 expr 情况 val 则 body (情况 val 则 body)* (默认 body)? 结束
    # ------------------------------------------------------------------

    def parse_switch(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '雄选')
        expr = self.parse_expression()
        cases = []
        default_body = []
        while self.check(TT_KEYWORD, '情况'):
            self.advance()
            case_val = self.parse_expression()
            self.expect(TT_KEYWORD, '则')
            case_body = self.parse_block(['情况', '默认', '结束'])
            cases.append((case_val, case_body))
        if self.check(TT_KEYWORD, '默认'):
            self.advance()
            default_body = self.parse_block(['结束'])
        self.expect(TT_KEYWORD, '结束')
        return SwitchNode(expr, cases, default_body, line)

    # ------------------------------------------------------------------
    # 尼古守护（try-catch）
    # ------------------------------------------------------------------

    def parse_try_catch(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '尼古守护')
        try_body = self.parse_block(['捕获'])
        self.expect(TT_KEYWORD, '捕获')
        catch_var = None
        if self.check(TT_SYMBOL, '('):
            self.advance()
            catch_var = self.expect(TT_IDENTIFIER).value
            self.expect(TT_SYMBOL, ')')
        catch_body = self.parse_block(['结束'])
        self.expect(TT_KEYWORD, '结束')
        return TryCatchNode(try_body, catch_var, catch_body, line)

    # ------------------------------------------------------------------
    # 全局变量声明
    # ------------------------------------------------------------------

    def parse_global_decl(self):
        line = self.current.line
        self.expect(TT_KEYWORD, '全局')
        name_tok = self.expect(TT_IDENTIFIER)
        return GlobalDeclNode(name_tok.value, line)

    # ------------------------------------------------------------------
    # 代码块解析：解析一组语句直到遇到 stop_keywords 之一
    # ------------------------------------------------------------------

    def parse_block(self, stop_keywords):
        """
        解析代码块（一组语句），直到遇到 stop_keywords 中的关键字或 EOF
        编译原理：块结构识别，用 FOLLOW 集控制解析终止
        """
        stmts = []
        while not self.is_eof():
            # 检查是否遇到块终止关键字
            if self.current.type == TT_KEYWORD and self.current.value in stop_keywords:
                break
            if self.current.type == TT_SYMBOL and self.current.value in stop_keywords:
                break
            stmt = self.parse_statement()
            if stmt is not None:
                stmts.append(stmt)
        return stmts

    # ------------------------------------------------------------------
    # 表达式解析（分层，保证运算优先级）
    # 优先级从低到高：赋值 < 逻辑 < 比较 < 加减 < 乘除 < 一元 < 后缀
    # ------------------------------------------------------------------

    def parse_expression(self):
        """表达式入口（最低优先级：逻辑运算）"""
        return self.parse_logical()

    def parse_logical(self):
        """
        解析逻辑运算：&& 和 ||
        编译原理：左结合二元运算，通过循环处理同优先级运算符
        """
        left = self.parse_comparison()
        while self.current.type == TT_OPERATOR and self.current.value in ('&&', '||'):
            op = self.current.value
            line = self.current.line
            self.advance()
            right = self.parse_comparison()
            left = BinaryOpNode(left, op, right, line)
        return left

    def parse_comparison(self):
        """
        解析比较运算：> < == != >= <=
        """
        left = self.parse_additive()
        while self.current.type == TT_OPERATOR and self.current.value in ('>', '<', '==', '!=', '>=', '<='):
            op = self.current.value
            line = self.current.line
            self.advance()
            right = self.parse_additive()
            left = BinaryOpNode(left, op, right, line)
        return left

    def parse_additive(self):
        """
        解析加减运算：+ -
        """
        left = self.parse_term()
        while self.current.type == TT_OPERATOR and self.current.value in ('+', '-'):
            op = self.current.value
            line = self.current.line
            self.advance()
            right = self.parse_term()
            left = BinaryOpNode(left, op, right, line)
        return left

    def parse_term(self):
        """
        解析乘除取余运算：* / %
        """
        left = self.parse_power()
        while self.current.type == TT_OPERATOR and self.current.value in ('*', '/', '%'):
            op = self.current.value
            line = self.current.line
            self.advance()
            right = self.parse_power()
            left = BinaryOpNode(left, op, right, line)
        return left

    def parse_power(self):
        """
        解析次方运算：^（右结合）
        编译原理：右结合运算通过递归实现
        """
        base = self.parse_unary()
        if self.current.type == TT_OPERATOR and self.current.value == '^':
            line = self.current.line
            self.advance()
            exp = self.parse_power()  # 右递归 → 右结合
            return BinaryOpNode(base, '^', exp, line)
        return base

    def parse_unary(self):
        """
        解析一元运算：- 取负、! 取反
        """
        tok = self.current
        if tok.type == TT_OPERATOR and tok.value == '-':
            self.advance()
            expr = self.parse_unary()
            return UnaryOpNode('-', expr, tok.line)
        if tok.type == TT_OPERATOR and tok.value == '!':
            self.advance()
            expr = self.parse_unary()
            return UnaryOpNode('!', expr, tok.line)
        return self.parse_postfix()

    def parse_postfix(self):
        """
        解析后缀操作：下标访问 expr[index]（链式）
        编译原理：左结合后缀运算
        """
        expr = self.parse_primary()
        while self.check(TT_SYMBOL, '['):
            line = self.current.line
            self.advance()  # 跳过 [
            index = self.parse_expression()
            self.expect(TT_SYMBOL, ']')
            expr = IndexAccessNode(expr, index, line)
        return expr

    def parse_primary(self):
        """
        解析基本单元（因子）：字面量、标识符、函数调用、括号表达式、列表、字典
        编译原理：递归下降解析的叶节点，对应文法的 terminal
        """
        tok = self.current
        line = tok.line

        # 整数字面量
        if tok.type == TT_INT:
            self.advance()
            return LiteralNode(tok.value, 'int', line)

        # 浮点数字面量
        if tok.type == TT_FLOAT:
            self.advance()
            return LiteralNode(tok.value, 'float', line)

        # 字符串字面量
        if tok.type == TT_STRING:
            self.advance()
            return LiteralNode(tok.value, 'string', line)

        # 布尔值字面量
        if tok.type == TT_BOOL:
            self.advance()
            return LiteralNode(tok.value, 'bool', line)

        # 空值字面量
        if tok.type == TT_NULL:
            self.advance()
            return LiteralNode(None, 'null', line)

        # 括号表达式：(expr)
        if tok.type == TT_SYMBOL and tok.value == '(':
            self.advance()
            expr = self.parse_expression()
            self.expect(TT_SYMBOL, ')')
            return expr

        # 列表字面量：[elem, elem, ...]
        if tok.type == TT_SYMBOL and tok.value == '[':
            return self.parse_list_literal()

        # 字典字面量：{key: val, ...}
        if tok.type == TT_SYMBOL and tok.value == '{':
            return self.parse_dict_literal()

        # 标识符：变量名 或 函数调用
        if tok.type == TT_IDENTIFIER:
            self.advance()
            # 函数调用：name(args)
            if self.check(TT_SYMBOL, '('):
                self.advance()  # 跳过 (
                args = self.parse_arg_list()
                self.expect(TT_SYMBOL, ')')
                return FuncCallNode(tok.value, args, line)
            # 普通变量
            return IdentifierNode(tok.value, line)

        raise DxSyntaxError(
            f"无法解析的表达式，遇到 {tok.type}({tok.value!r})", line
        )

    # ------------------------------------------------------------------
    # 列表 / 字典字面量解析
    # ------------------------------------------------------------------

    def parse_list_literal(self):
        """解析列表字面量：[elem1, elem2, ...]"""
        line = self.current.line
        self.expect(TT_SYMBOL, '[')
        elements = []
        if not self.check(TT_SYMBOL, ']'):
            elements.append(self.parse_expression())
            while self.check(TT_SYMBOL, ','):
                self.advance()
                # 允许尾逗号
                if self.check(TT_SYMBOL, ']'):
                    break
                elements.append(self.parse_expression())
        self.expect(TT_SYMBOL, ']')
        return ListNode(elements, line)

    def parse_dict_literal(self):
        """解析字典字面量：{key: val, ...}"""
        line = self.current.line
        self.expect(TT_SYMBOL, '{')
        items = []
        if not self.check(TT_SYMBOL, '}'):
            key = self.parse_expression()
            self.expect(TT_SYMBOL, ':')
            val = self.parse_expression()
            items.append((key, val))
            while self.check(TT_SYMBOL, ','):
                self.advance()
                if self.check(TT_SYMBOL, '}'):
                    break
                key = self.parse_expression()
                self.expect(TT_SYMBOL, ':')
                val = self.parse_expression()
                items.append((key, val))
        self.expect(TT_SYMBOL, '}')
        return DictNode(items, line)

    # ------------------------------------------------------------------
    # 实参列表解析
    # ------------------------------------------------------------------

    def parse_arg_list(self):
        """解析函数调用实参列表：expr (, expr)*"""
        args = []
        if self.check(TT_SYMBOL, ')'):
            return args
        args.append(self.parse_expression())
        while self.check(TT_SYMBOL, ','):
            self.advance()
            if self.check(TT_SYMBOL, ')'):
                break
            args.append(self.parse_expression())
        return args


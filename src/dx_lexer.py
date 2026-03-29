# =============================================================================
# DxLexer - 大雄语词法分析器
# 编译原理知识点：Tokenization（分词）、关键字识别、字面量解析、注释处理
# 核心任务：将源码文本拆分为一系列 Token（最小语义单元），供语法分析器使用
# =============================================================================

from .dx_error import DxSyntaxError

# ---- Token 类型常量定义 ----
TT_KEYWORD    = 'KEYWORD'      # 关键字（若、循、函、印 等）
TT_IDENTIFIER = 'IDENTIFIER'  # 标识符（变量名、函数名）
TT_INT        = 'NUMBER_INT'  # 整数字面量
TT_FLOAT      = 'NUMBER_FLOAT'# 浮点数字面量
TT_STRING     = 'STRING'      # 字符串字面量
TT_BOOL       = 'BOOL'        # 布尔值 真/假
TT_NULL       = 'NULL'        # 空值
TT_OPERATOR   = 'OPERATOR'    # 运算符 + - * / % ^ > < == != >= <= && || !
TT_SYMBOL     = 'SYMBOL'      # 符号 ( ) [ ] { } , : .
TT_EOF        = 'EOF'         # 源码结束标记

# ---- 大雄语关键字集合 ----
KEYWORDS = {
    '大雄启动', '大雄结束',  # 程序入口/出口
    '设', '为',              # 变量定义
    '印',                    # 打印输出
    '取',                    # 控制台输入
    '若', '则', '不然若', '否则',  # 条件判断
    '当',                    # while循环
    '循', '在',              # for循环
    '函',                    # 函数定义
    '归',                    # 函数返回
    '中断',                  # break
    '跳过',                  # continue
    '雄选', '情况', '默认',  # switch风格多分支
    '尼古守护', '捕获',      # 错误处理
    '结束',                  # 块结束标记
    '真', '假',              # 布尔值（同时也作关键字）
    '空',                    # 空值
    '全局',                  # 声明全局变量
}


class Token:
    """Token 数据结构，包含类型、值、行号"""
    def __init__(self, type_, value, line):
        self.type = type_    # Token 类型（使用上方常量）
        self.value = value   # Token 的实际值
        self.line = line     # 所在行号（用于错误提示）

    def __repr__(self):
        return f'Token({self.type}, {repr(self.value)}, line={self.line})'


def is_chinese(ch):
    """判断字符是否为中文字符（用于标识符/关键字识别）"""
    return '\u4e00' <= ch <= '\u9fff' or '\u3000' <= ch <= '\u303f'


def is_id_start(ch):
    """判断字符是否可作为标识符起始（字母、中文、下划线）"""
    return ch.isalpha() or is_chinese(ch) or ch == '_'


def is_id_part(ch):
    """判断字符是否可作为标识符的一部分（字母、数字、中文、下划线）"""
    return ch.isalnum() or is_chinese(ch) or ch == '_'


class DxLexer:
    """
    大雄语词法分析器
    输入：源码字符串
    输出：Token 列表
    """

    def __init__(self, text):
        self.text = text          # 原始源码文本
        self.pos = 0              # 当前字符位置指针
        self.line = 1             # 当前行号（从1开始）
        # 当前字符（若源码为空则为 None）
        self.current_char = self.text[0] if text else None

    # ------------------------------------------------------------------
    # 基础字符操作
    # ------------------------------------------------------------------

    def advance(self):
        """前进一个字符，遇到换行符则行号 +1（编译原理：词法分析的字符读取驱动）"""
        if self.current_char == '\n':
            self.line += 1
        self.pos += 1
        if self.pos >= len(self.text):
            self.current_char = None  # 已到达文本末尾
        else:
            self.current_char = self.text[self.pos]

    def peek(self, offset=1):
        """向前预看 offset 个字符，不移动指针（用于识别双字符运算符）"""
        peek_pos = self.pos + offset
        if peek_pos >= len(self.text):
            return None
        return self.text[peek_pos]

    # ------------------------------------------------------------------
    # 空白与注释跳过
    # ------------------------------------------------------------------

    def skip_whitespace(self):
        """跳过所有空白字符（空格、制表符、换行符）"""
        while self.current_char is not None and self.current_char in ' \t\r\n':
            self.advance()

    def skip_single_line_comment(self):
        """跳过单行注释（# 开头，到行末结束）"""
        while self.current_char is not None and self.current_char != '\n':
            self.advance()

    def skip_multi_line_comment(self):
        """跳过多行注释（/* 开头，*/ 结尾）"""
        self.advance()  # 跳过 /
        self.advance()  # 跳过 *
        while self.current_char is not None:
            if self.current_char == '*' and self.peek() == '/':
                self.advance()  # 跳过 *
                self.advance()  # 跳过 /
                return
            self.advance()
        raise DxSyntaxError("多行注释未正确关闭，缺少 */", self.line)

    # ------------------------------------------------------------------
    # 各类 Token 的解析方法
    # ------------------------------------------------------------------

    def parse_number(self):
        """
        解析数字字面量（整数/浮点数）
        编译原理：字面量识别，通过有限状态机逐字符读取数字
        """
        num_str = ''
        is_float = False
        start_line = self.line

        # 处理负号（负数情况由表达式层处理，这里只处理纯数字）
        while self.current_char is not None and self.current_char.isdigit():
            num_str += self.current_char
            self.advance()

        # 遇到小数点 → 浮点数
        if self.current_char == '.' and self.peek() is not None and self.peek().isdigit():
            is_float = True
            num_str += '.'
            self.advance()
            while self.current_char is not None and self.current_char.isdigit():
                num_str += self.current_char
                self.advance()

        # 科学计数法 e/E
        if self.current_char in ('e', 'E'):
            is_float = True
            num_str += self.current_char
            self.advance()
            if self.current_char in ('+', '-'):
                num_str += self.current_char
                self.advance()
            while self.current_char is not None and self.current_char.isdigit():
                num_str += self.current_char
                self.advance()

        if is_float:
            return Token(TT_FLOAT, float(num_str), start_line)
        else:
            return Token(TT_INT, int(num_str), start_line)

    def parse_string(self):
        """
        解析字符串字面量（双引号包裹，支持转义字符）
        编译原理：字符串识别，处理转义序列
        """
        start_line = self.line
        self.advance()  # 跳过开头的双引号 "
        result = ''
        escape_map = {
            'n': '\n', 't': '\t', 'r': '\r',
            '\\': '\\', '"': '"', "'": "'"
        }

        while self.current_char is not None and self.current_char != '"':
            if self.current_char == '\n':
                raise DxSyntaxError("字符串不能跨行，缺少结束双引号", start_line)
            if self.current_char == '\\':
                self.advance()  # 跳过反斜杠
                if self.current_char in escape_map:
                    result += escape_map[self.current_char]
                else:
                    result += '\\' + (self.current_char or '')
                self.advance()
            else:
                result += self.current_char
                self.advance()

        if self.current_char is None:
            raise DxSyntaxError("字符串未正确关闭，缺少结束双引号", start_line)
        self.advance()  # 跳过结尾的双引号 "
        return Token(TT_STRING, result, start_line)

    def parse_identifier_or_keyword(self):
        """
        解析标识符或关键字
        编译原理：关键字识别（先读取完整标识符，再查表判断是否为关键字）
        """
        start_line = self.line
        result = ''

        while self.current_char is not None and is_id_part(self.current_char):
            result += self.current_char
            self.advance()

        # 特殊处理「不然若」「大雄启动」「大雄结束」等多字关键字
        # 已在单次读取中完成（中文字符连续读取）

        # 布尔值 真/假 直接识别为 BOOL Token
        if result == '真':
            return Token(TT_BOOL, True, start_line)
        if result == '假':
            return Token(TT_BOOL, False, start_line)
        # 空值
        if result == '空':
            return Token(TT_NULL, None, start_line)

        # 关键字集合查找
        if result in KEYWORDS:
            return Token(TT_KEYWORD, result, start_line)

        # 否则为标识符
        return Token(TT_IDENTIFIER, result, start_line)

    def parse_operator_or_symbol(self):
        """
        解析运算符和符号
        编译原理：通过预看字符识别双字符运算符（如 ==、!=、>=、<=、&&、||）
        """
        start_line = self.line
        ch = self.current_char

        # 双字符运算符
        two_char_ops = {'==', '!=', '>=', '<=', '&&', '||', '+=', '-=', '*=', '/=', '^=', '%='}
        if ch in ('+', '-', '*', '/', '!', '>', '<', '=', '&', '|', '^', '%'):
            two = ch + (self.peek() or '')
            if two in two_char_ops:
                self.advance()
                self.advance()
                return Token(TT_OPERATOR, two, start_line)
            # 单字符运算符
            self.advance()
            return Token(TT_OPERATOR, ch, start_line)

        # 单字符符号
        single_symbols = set('()[]{},:.;')
        if ch in single_symbols:
            self.advance()
            return Token(TT_SYMBOL, ch, start_line)

        # 未知字符 → 抛出语法错误
        self.advance()
        raise DxSyntaxError(f"非法字符 '{ch}'", start_line)

    # ------------------------------------------------------------------
    # 核心：分词主循环
    # ------------------------------------------------------------------

    def tokenize(self):
        """
        核心词法分析函数：遍历源码，生成完整 Token 列表
        编译原理：驱动词法分析状态机，输出 Token 序列
        """
        tokens = []

        while self.current_char is not None:
            ch = self.current_char

            # 1. 跳过空白字符
            if ch in ' \t\r\n':
                self.skip_whitespace()
                continue

            # 2. 单行注释 #
            if ch == '#':
                self.skip_single_line_comment()
                continue

            # 3. 多行注释 /*
            if ch == '/' and self.peek() == '*':
                self.skip_multi_line_comment()
                continue

            # 4. 数字（整数或浮点数）
            if ch.isdigit():
                tokens.append(self.parse_number())
                continue

            # 5. 字符串（双引号开头）
            if ch == '"':
                tokens.append(self.parse_string())
                continue

            # 6. 标识符 / 关键字 / 布尔值 / 空值（字母、中文、下划线开头）
            if is_id_start(ch):
                tokens.append(self.parse_identifier_or_keyword())
                continue

            # 7. 运算符和符号
            tokens.append(self.parse_operator_or_symbol())

        # 添加 EOF 标记，表示源码结束
        tokens.append(Token(TT_EOF, None, self.line))
        return tokens


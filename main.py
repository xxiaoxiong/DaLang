#!/usr/bin/env python3
# =============================================================================
# main.py - 大雄语运行时入口（DxRuntime）
# 支持：执行 .dx 文件 / 交互式 REPL / 直接传入代码字符串
# 用法：
#   python main.py hello.dx          # 执行文件
#   python main.py                    # 交互式 REPL
#   python main.py -c "大雄启动\n印 1+1\n大雄结束"
# =============================================================================

import sys
import os

# 将项目根目录加入 sys.path，确保 src 包可被导入
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.dx_lexer import DxLexer
from src.dx_parser import DxParser
from src.dx_vm import DxVM
from src.dx_error import DxError


BANNER = """\033[96m
╔═══════════════════════════════════════════╗
║      大雄语 DxLang v1.0.0  DxRuntime      ║
║      开发者：尼古拉斯大雄                  ║
║      输入 exit 或 quit 退出 REPL          ║
╚═══════════════════════════════════════════╝
\033[0m"""


def run_code(source: str, vm: DxVM = None, filename: str = "<stdin>") -> bool:
    """
    执行一段大雄语源码字符串
    返回 True 表示执行成功，False 表示出现错误
    """
    if vm is None:
        vm = DxVM()
    try:
        # 阶段1：词法分析 → Token 列表
        lexer = DxLexer(source)
        tokens = lexer.tokenize()

        # 阶段2：语法分析 → AST
        parser = DxParser(tokens)
        ast = parser.parse()

        # 阶段3：虚拟机执行
        vm.run(ast)
        return True

    except DxError as e:
        print(f"\033[91m{e}\033[0m", file=sys.stderr)
        return False
    except KeyboardInterrupt:
        print("\n\033[93m程序被用户中断\033[0m")
        return False
    except Exception as e:
        print(f"\033[91m【大雄异常】内部错误：{type(e).__name__}: {e}\033[0m", file=sys.stderr)
        return False


def run_file(filepath: str):
    """执行 .dx 源码文件"""
    if not os.path.exists(filepath):
        print(f"\033[91m【大雄异常】文件不存在：{filepath}\033[0m", file=sys.stderr)
        sys.exit(1)
    if not filepath.endswith('.dx'):
        print(f"\033[93m警告：文件后缀不是 .dx，尝试继续执行...\033[0m")
    with open(filepath, 'r', encoding='utf-8') as f:
        source = f.read()
    vm = DxVM()
    success = run_code(source, vm, filepath)
    sys.exit(0 if success else 1)


def repl():
    """交互式 REPL（Read-Eval-Print Loop）"""
    print(BANNER)
    vm = DxVM()  # REPL 共享同一个 VM 实例，保持状态
    print("\033[90m提示：REPL 模式下请输入完整的大雄语程序块（以大雄启动开头，大雄结束结尾）\033[0m")
    print("\033[90m      输入空行结束当前输入，开始执行\033[0m\n")

    while True:
        lines = []
        try:
            # 读取第一行
            try:
                first = input("\033[96m大雄>> \033[0m")
            except EOFError:
                print("\n再见！")
                break

            if first.strip() in ('exit', 'quit', '退出', '再见'):
                print("\033[96m再见！大雄语 DxRuntime 已关闭。\033[0m")
                break

            lines.append(first)

            # 若不是以「大雄启动」开头，自动补全包装
            auto_wrap = first.strip() != '大雄启动'

            # 继续读取直到空行
            while True:
                try:
                    line = input("\033[90m   ... \033[0m")
                except EOFError:
                    break
                if line.strip() == '' and lines:
                    break
                lines.append(line)

            source = '\n'.join(lines)
            if auto_wrap and '大雄启动' not in source:
                source = '大雄启动\n' + source + '\n大雄结束'

            run_code(source, vm)
            print()

        except KeyboardInterrupt:
            print("\n\033[93m（已取消，继续输入）\033[0m")
            continue


def main():
    args = sys.argv[1:]

    if not args:
        # 无参数：启动 REPL
        repl()
    elif args[0] == '-c' and len(args) >= 2:
        # -c 直接执行代码字符串
        source = args[1]
        run_code(source)
    elif args[0] == '--test':
        # 内置冒烟测试
        run_smoke_test()
    else:
        # 执行指定的 .dx 文件
        run_file(args[0])


def run_smoke_test():
    """快速冒烟测试：验证核心功能"""
    print("\033[93m=== 大雄语冒烟测试 ===\033[0m")
    tests = [
        ("基础打印", '大雄启动\n印 "Hello DxLang!"\n大雄结束'),
        ("算术运算", '大雄启动\n设 雄_x 为 2 ^ 10\n印 雄_x\n大雄结束'),
        ("条件判断", '大雄启动\n设 雄_n 为 42\n若 雄_n > 10 则\n印 "大于10"\n否则\n印 "不大于10"\n结束\n大雄结束'),
        ("while循环", '大雄启动\n设 雄_i 为 1\n设 雄_s 为 0\n当 雄_i <= 5 则\n雄_s += 雄_i\n雄_i += 1\n结束\n印 雄_s\n大雄结束'),
        ("for循环", '大雄启动\n循 雄_i 在 范围(5) 则\n印 雄_i\n结束\n大雄结束'),
        ("函数递归", '大雄启动\n函 斐波那契(n) {\n若 n <= 1 则\n归 n\n结束\n归 斐波那契(n - 1) + 斐波那契(n - 2)\n}\n印 斐波那契(10)\n大雄结束'),
        ("列表操作", '大雄启动\n设 雄_列 为 [3, 1, 4, 1, 5, 9]\n排序(雄_列)\n印 雄_列\n大雄结束'),
        ("字典操作", '大雄启动\n设 雄_人 为 {"姓名": "大雄", "年龄": 20}\n印 雄_人["姓名"]\n大雄结束'),
        ("错误捕获", '大雄启动\n尼古守护\n设 雄_x 为 [1,2,3]\n印 雄_x[10]\n捕获 (雄_e)\n印 "捕获到：" + 雄_e\n结束\n大雄结束'),
    ]
    passed = 0
    for name, code in tests:
        print(f"  测试 [{name}]... ", end="")
        success = run_code(code)
        if success:
            print("\033[92m通过\033[0m")
            passed += 1
        else:
            print("\033[91m失败\033[0m")
    print(f"\n\033[93m结果：{passed}/{len(tests)} 项测试通过\033[0m")


if __name__ == '__main__':
    main()


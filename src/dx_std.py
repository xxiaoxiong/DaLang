# =============================================================================
# DxStd - 大雄语标准库
# 编译原理知识点：函数封装、API设计、语言实用性扩展
# 提供数学、字符串、列表、字典、IO、彩蛋等内置函数
# =============================================================================

import math
import random
import os
from .dx_error import DxRuntimeError, DxTypeError, DxIndexError


DX_VERSION = "1.0.0"
DX_AUTHOR  = "尼古拉斯大雄"


# ------------------------------------------------------------------
# 类型检查辅助
# ------------------------------------------------------------------

def _assert_type(val, expected, func_name, arg_idx=1):
    if not isinstance(val, expected):
        raise DxTypeError(
            f"{func_name} 第{arg_idx}个参数类型错误，"
            f"期望 {expected.__name__}，实际为 {type(val).__name__}"
        )


# ------------------------------------------------------------------
# 数学函数
# ------------------------------------------------------------------

def dx_abs(args):
    """绝对值：绝对值(x)"""
    if len(args) != 1:
        raise DxRuntimeError("绝对值() 需要1个参数")
    x = args[0]
    if not isinstance(x, (int, float)):
        raise DxTypeError(f"绝对值() 参数须为数字，实际为 {type(x).__name__}")
    return abs(x)


def dx_sqrt(args):
    """平方根：平方根(x)"""
    if len(args) != 1:
        raise DxRuntimeError("平方根() 需要1个参数")
    x = args[0]
    if not isinstance(x, (int, float)) or x < 0:
        raise DxTypeError("平方根() 参数须为非负数")
    return math.sqrt(x)


def dx_floor(args):
    """向下取整：向下取整(x)"""
    if len(args) != 1:
        raise DxRuntimeError("向下取整() 需要1个参数")
    return math.floor(args[0])


def dx_ceil(args):
    """向上取整：向上取整(x)"""
    if len(args) != 1:
        raise DxRuntimeError("向上取整() 需要1个参数")
    return math.ceil(args[0])


def dx_round(args):
    """四舍五入：四舍五入(x, 位数=0)"""
    if len(args) == 1:
        return round(args[0])
    if len(args) == 2:
        return round(args[0], int(args[1]))
    raise DxRuntimeError("四舍五入() 需要1~2个参数")


def dx_max(args):
    """最大值：最大值(a, b, ...) 或 最大值(列表)"""
    if len(args) == 0:
        raise DxRuntimeError("最大值() 至少需要1个参数")
    if len(args) == 1 and isinstance(args[0], list):
        return max(args[0])
    return max(args)


def dx_min(args):
    """最小值：最小值(a, b, ...) 或 最小值(列表)"""
    if len(args) == 0:
        raise DxRuntimeError("最小值() 至少需要1个参数")
    if len(args) == 1 and isinstance(args[0], list):
        return min(args[0])
    return min(args)


def dx_pow(args):
    """幂运算：幂次(base, exp)"""
    if len(args) != 2:
        raise DxRuntimeError("幂次() 需要2个参数")
    return args[0] ** args[1]


def dx_log(args):
    """对数：对数(x, base=e)"""
    if len(args) == 1:
        return math.log(args[0])
    if len(args) == 2:
        return math.log(args[0], args[1])
    raise DxRuntimeError("对数() 需要1~2个参数")


# ------------------------------------------------------------------
# 类型转换函数
# ------------------------------------------------------------------

def dx_to_int(args):
    """转整数：转整数(x)"""
    if len(args) != 1:
        raise DxRuntimeError("转整数() 需要1个参数")
    try:
        return int(args[0])
    except (ValueError, TypeError):
        raise DxTypeError(f"无法将 {args[0]!r} 转换为整数")


def dx_to_float(args):
    """转浮点数：转浮点(x)"""
    if len(args) != 1:
        raise DxRuntimeError("转浮点() 需要1个参数")
    try:
        return float(args[0])
    except (ValueError, TypeError):
        raise DxTypeError(f"无法将 {args[0]!r} 转换为浮点数")


def dx_to_str(args):
    """转字符串：转字符串(x)"""
    if len(args) != 1:
        raise DxRuntimeError("转字符串() 需要1个参数")
    return dx_value_to_str(args[0])


def dx_to_bool(args):
    """转布尔：转布尔(x)"""
    if len(args) != 1:
        raise DxRuntimeError("转布尔() 需要1个参数")
    return bool(args[0])


def dx_type_of(args):
    """获取类型名：类型(x) → 字符串"""
    if len(args) != 1:
        raise DxRuntimeError("类型() 需要1个参数")
    v = args[0]
    if isinstance(v, bool):   return "布尔"
    if isinstance(v, int):    return "整数"
    if isinstance(v, float):  return "浮点"
    if isinstance(v, str):    return "字符串"
    if isinstance(v, list):   return "列表"
    if isinstance(v, dict):   return "字典"
    if v is None:             return "空"
    return type(v).__name__


# ------------------------------------------------------------------
# 字符串函数
# ------------------------------------------------------------------

def dx_len(args):
    """长度：长度(x) — 适用于字符串、列表、字典"""
    if len(args) != 1:
        raise DxRuntimeError("长度() 需要1个参数")
    v = args[0]
    if not isinstance(v, (str, list, dict)):
        raise DxTypeError(f"长度() 不支持 {type(v).__name__} 类型")
    return len(v)


def dx_substr(args):
    """截取子串：截取(str, start, end?)"""
    if len(args) < 2:
        raise DxRuntimeError("截取() 需要2~3个参数")
    s = args[0]
    if not isinstance(s, str):
        raise DxTypeError("截取() 第1个参数须为字符串")
    start = int(args[1])
    if len(args) == 3:
        return s[start:int(args[2])]
    return s[start:]


def dx_split(args):
    """分割字符串：分割(str, sep)"""
    if len(args) < 1:
        raise DxRuntimeError("分割() 需要1~2个参数")
    s = args[0]
    if not isinstance(s, str):
        raise DxTypeError("分割() 第1个参数须为字符串")
    sep = args[1] if len(args) > 1 else None
    return s.split(sep)


def dx_join(args):
    """连接列表为字符串：连接(列表, 分隔符)"""
    if len(args) < 1:
        raise DxRuntimeError("连接() 需要1~2个参数")
    lst = args[0]
    sep = args[1] if len(args) > 1 else ""
    if not isinstance(lst, list):
        raise DxTypeError("连接() 第1个参数须为列表")
    return sep.join(dx_value_to_str(x) for x in lst)


def dx_upper(args):
    """转大写：大写(str)"""
    if len(args) != 1 or not isinstance(args[0], str):
        raise DxTypeError("大写() 需要1个字符串参数")
    return args[0].upper()


def dx_lower(args):
    """转小写：小写(str)"""
    if len(args) != 1 or not isinstance(args[0], str):
        raise DxTypeError("小写() 需要1个字符串参数")
    return args[0].lower()


def dx_strip(args):
    """去除首尾空白：去空格(str)"""
    if len(args) != 1 or not isinstance(args[0], str):
        raise DxTypeError("去空格() 需要1个字符串参数")
    return args[0].strip()


def dx_replace(args):
    """替换字符串：替换(str, old, new)"""
    if len(args) != 3:
        raise DxRuntimeError("替换() 需要3个参数")
    s, old, new = args
    if not isinstance(s, str):
        raise DxTypeError("替换() 第1个参数须为字符串")
    return s.replace(str(old), str(new))


def dx_contains(args):
    """包含检查：包含(容器, 元素)"""
    if len(args) != 2:
        raise DxRuntimeError("包含() 需要2个参数")
    container, item = args
    if isinstance(container, (str, list, dict)):
        return item in container
    raise DxTypeError("包含() 第1个参数须为字符串、列表或字典")


def dx_startswith(args):
    """以...开头：开头是(str, prefix)"""
    if len(args) != 2 or not isinstance(args[0], str):
        raise DxTypeError("开头是() 需要2个字符串参数")
    return args[0].startswith(str(args[1]))


def dx_endswith(args):
    """以...结尾：结尾是(str, suffix)"""
    if len(args) != 2 or not isinstance(args[0], str):
        raise DxTypeError("结尾是() 需要2个字符串参数")
    return args[0].endswith(str(args[1]))


def dx_find(args):
    """查找：查找(str, sub) → 索引 or -1"""
    if len(args) != 2 or not isinstance(args[0], str):
        raise DxTypeError("查找() 需要2个字符串参数")
    return args[0].find(str(args[1]))


def dx_format(args):
    """格式化：格式化(模板, *值) — 用 {} 占位"""
    if len(args) < 1 or not isinstance(args[0], str):
        raise DxTypeError("格式化() 第1个参数须为字符串模板")
    template = args[0]
    values = [dx_value_to_str(v) for v in args[1:]]
    try:
        return template.format(*values)
    except (IndexError, KeyError) as e:
        raise DxRuntimeError(f"格式化() 占位符与参数不匹配：{e}")


# ------------------------------------------------------------------
# 列表函数
# ------------------------------------------------------------------

def dx_append(args):
    """追加元素：追加(列表, 元素)"""
    if len(args) != 2 or not isinstance(args[0], list):
        raise DxTypeError("追加() 需要(列表, 元素)")
    args[0].append(args[1])
    return args[0]


def dx_insert(args):
    """插入元素：插入(列表, 索引, 元素)"""
    if len(args) != 3 or not isinstance(args[0], list):
        raise DxTypeError("插入() 需要(列表, 索引, 元素)")
    args[0].insert(int(args[1]), args[2])
    return args[0]


def dx_remove(args):
    """删除元素：删除(列表, 元素)"""
    if len(args) != 2 or not isinstance(args[0], list):
        raise DxTypeError("删除() 需要(列表, 元素)")
    try:
        args[0].remove(args[1])
    except ValueError:
        raise DxIndexError(f"列表中不存在元素 {args[1]!r}")
    return args[0]


def dx_pop(args):
    """弹出末尾/指定位置元素：弹出(列表, 索引=-1)"""
    if len(args) < 1 or not isinstance(args[0], list):
        raise DxTypeError("弹出() 需要列表参数")
    idx = int(args[1]) if len(args) > 1 else -1
    if not args[0]:
        raise DxIndexError("弹出() 列表为空")
    try:
        return args[0].pop(idx)
    except IndexError:
        raise DxIndexError(f"弹出() 索引 {idx} 越界")


def dx_sort(args):
    """排序：排序(列表, 反转=假)"""
    if len(args) < 1 or not isinstance(args[0], list):
        raise DxTypeError("排序() 需要列表参数")
    reverse = bool(args[1]) if len(args) > 1 else False
    try:
        sorted_list = sorted(args[0], reverse=reverse)
    except TypeError:
        raise DxTypeError("排序() 列表元素类型不一致，无法排序")
    args[0][:] = sorted_list
    return args[0]


def dx_reverse(args):
    """反转：反转(列表)"""
    if len(args) != 1 or not isinstance(args[0], list):
        raise DxTypeError("反转() 需要列表参数")
    args[0].reverse()
    return args[0]


def dx_range(args):
    """范围：范围(end) 或 范围(start, end) 或 范围(start, end, step) → 列表"""
    if len(args) == 1:
        return list(range(int(args[0])))
    if len(args) == 2:
        return list(range(int(args[0]), int(args[1])))
    if len(args) == 3:
        return list(range(int(args[0]), int(args[1]), int(args[2])))
    raise DxRuntimeError("范围() 需要1~3个参数")


def dx_list_copy(args):
    """复制列表：复制列表(列表)"""
    if len(args) != 1 or not isinstance(args[0], list):
        raise DxTypeError("复制列表() 需要列表参数")
    return args[0].copy()


# ------------------------------------------------------------------
# 字典函数
# ------------------------------------------------------------------

def dx_dict_keys(args):
    """获取所有键：键列表(字典)"""
    if len(args) != 1 or not isinstance(args[0], dict):
        raise DxTypeError("键列表() 需要字典参数")
    return list(args[0].keys())


def dx_dict_values(args):
    """获取所有值：值列表(字典)"""
    if len(args) != 1 or not isinstance(args[0], dict):
        raise DxTypeError("值列表() 需要字典参数")
    return list(args[0].values())


def dx_dict_has(args):
    """检查键是否存在：有键(字典, 键)"""
    if len(args) != 2 or not isinstance(args[0], dict):
        raise DxTypeError("有键() 需要(字典, 键)")
    return args[1] in args[0]


def dx_dict_del(args):
    """删除键：删键(字典, 键)"""
    if len(args) != 2 or not isinstance(args[0], dict):
        raise DxTypeError("删键() 需要(字典, 键)")
    if args[1] not in args[0]:
        raise DxIndexError(f"字典中不存在键 {args[1]!r}")
    del args[0][args[1]]
    return args[0]


def dx_dict_get(args):
    """安全取值：取值(字典, 键, 默认=空)"""
    if len(args) < 2 or not isinstance(args[0], dict):
        raise DxTypeError("取值() 需要(字典, 键)")
    default = args[2] if len(args) > 2 else None
    return args[0].get(args[1], default)


# ------------------------------------------------------------------
# 随机函数
# ------------------------------------------------------------------

def dx_random(args):
    """随机浮点数 [0,1)：随机()"""
    return random.random()


def dx_randint(args):
    """随机整数 [a, b]：随机整数(a, b)"""
    if len(args) != 2:
        raise DxRuntimeError("随机整数() 需要2个参数")
    return random.randint(int(args[0]), int(args[1]))


def dx_shuffle(args):
    """随机打乱列表：打乱(列表)"""
    if len(args) != 1 or not isinstance(args[0], list):
        raise DxTypeError("打乱() 需要列表参数")
    random.shuffle(args[0])
    return args[0]


def dx_choice(args):
    """随机选择：随机选(列表)"""
    if len(args) != 1 or not isinstance(args[0], list) or not args[0]:
        raise DxTypeError("随机选() 需要非空列表参数")
    return random.choice(args[0])


# ------------------------------------------------------------------
# IO 函数
# ------------------------------------------------------------------

def dx_read_file(args):
    """读文件：读文件(路径) → 字符串"""
    if len(args) != 1 or not isinstance(args[0], str):
        raise DxTypeError("读文件() 需要文件路径字符串")
    try:
        with open(args[0], 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        raise DxRuntimeError(f"文件不存在：{args[0]}")
    except Exception as e:
        raise DxRuntimeError(f"读文件失败：{e}")


def dx_write_file(args):
    """写文件：写文件(路径, 内容)"""
    if len(args) != 2 or not isinstance(args[0], str):
        raise DxTypeError("写文件() 需要(路径, 内容)")
    try:
        with open(args[0], 'w', encoding='utf-8') as f:
            f.write(dx_value_to_str(args[1]))
        return True
    except Exception as e:
        raise DxRuntimeError(f"写文件失败：{e}")


def dx_append_file(args):
    """追加写文件：追加文件(路径, 内容)"""
    if len(args) != 2 or not isinstance(args[0], str):
        raise DxTypeError("追加文件() 需要(路径, 内容)")
    try:
        with open(args[0], 'a', encoding='utf-8') as f:
            f.write(dx_value_to_str(args[1]))
        return True
    except Exception as e:
        raise DxRuntimeError(f"追加文件失败：{e}")


def dx_file_exists(args):
    """检查文件是否存在：文件存在(路径)"""
    if len(args) != 1 or not isinstance(args[0], str):
        raise DxTypeError("文件存在() 需要路径字符串")
    return os.path.exists(args[0])


# ------------------------------------------------------------------
# 彩蛋函数
# ------------------------------------------------------------------

def dx_dorami(args):
    """哆啦彩蛋"""
    print("\033[96m╔══════════════════════════════════════════╗\033[0m")
    print("\033[96m║  尼古拉斯大雄的大雄语（DxLang）启动成功！  ║\033[0m")
    print("\033[96m╚══════════════════════════════════════════╝\033[0m")
    return None


def dx_info(args):
    """大雄语信息"""
    print(f"\033[93m╔══════════════════════════════════════════════╗\033[0m")
    print(f"\033[93m║  大雄语 (DxLang) v{DX_VERSION}                        ║\033[0m")
    print(f"\033[93m║  开发者：{DX_AUTHOR}                       ║\033[0m")
    print(f"\033[93m║  定位：中高阶解释型脚本语言                   ║\033[0m")
    print(f"\033[93m║  特性：变量/函数/条件/循环/递归/标准库        ║\033[0m")
    print(f"\033[93m║  文件后缀：.dx                                ║\033[0m")
    print(f"\033[93m╚══════════════════════════════════════════════╝\033[0m")
    return None


# ------------------------------------------------------------------
# 值转字符串（大雄语的显示规则）
# ------------------------------------------------------------------

def dx_value_to_str(val):
    """将大雄语的值转换为可显示的字符串"""
    if val is None:        return "空"
    if isinstance(val, bool): return "真" if val else "假"
    if isinstance(val, list):
        inner = ", ".join(dx_value_to_str(v) for v in val)
        return f"[{inner}]"
    if isinstance(val, dict):
        pairs = ", ".join(
            f"{dx_value_to_str(k)}: {dx_value_to_str(v)}"
            for k, v in val.items()
        )
        return "{" + pairs + "}"
    return str(val)


# ------------------------------------------------------------------
# 内置函数注册表（函数名 → 可调用对象）
# ------------------------------------------------------------------

def build_stdlib():
    """
    构建标准库函数注册表
    返回：dict {函数名: callable}
    """
    return {
        # 数学
        '绝对值':   dx_abs,
        '平方根':   dx_sqrt,
        '向下取整': dx_floor,
        '向上取整': dx_ceil,
        '四舍五入': dx_round,
        '最大值':   dx_max,
        '最小值':   dx_min,
        '幂次':     dx_pow,
        '对数':     dx_log,
        # 类型转换
        '转整数':   dx_to_int,
        '转浮点':   dx_to_float,
        '转字符串': dx_to_str,
        '转布尔':   dx_to_bool,
        '类型':     dx_type_of,
        # 字符串
        '长度':     dx_len,
        '截取':     dx_substr,
        '分割':     dx_split,
        '连接':     dx_join,
        '大写':     dx_upper,
        '小写':     dx_lower,
        '去空格':   dx_strip,
        '替换':     dx_replace,
        '包含':     dx_contains,
        '开头是':   dx_startswith,
        '结尾是':   dx_endswith,
        '查找':     dx_find,
        '格式化':   dx_format,
        # 列表
        '追加':     dx_append,
        '插入':     dx_insert,
        '删除':     dx_remove,
        '弹出':     dx_pop,
        '排序':     dx_sort,
        '反转':     dx_reverse,
        '范围':     dx_range,
        '复制列表': dx_list_copy,
        # 字典
        '键列表':   dx_dict_keys,
        '值列表':   dx_dict_values,
        '有键':     dx_dict_has,
        '删键':     dx_dict_del,
        '取值':     dx_dict_get,
        # 随机
        '随机':     dx_random,
        '随机整数': dx_randint,
        '打乱':     dx_shuffle,
        '随机选':   dx_choice,
        # IO
        '读文件':   dx_read_file,
        '写文件':   dx_write_file,
        '追加文件': dx_append_file,
        '文件存在': dx_file_exists,
        # 彩蛋
        '哆啦':     dx_dorami,
        '大雄_info': dx_info,
    }


import sys
sys.path.insert(0, 'ply.zip')
import ply.lex as lex
import ply.yacc as yacc

# LEXER
tokens = (
    'LET', 'FUNC', 'IF', 'ELSE', 'WHILE', 'FOR', 'RETURN', 'PRINT',
    'IDENTIFIER', 'INTEGER', 'FLOAT', 'STRING',
    'TRUE', 'FALSE',
    'PLUS', 'MINUS', 'TIMES', 'DIVIDE', 'MODULO',
    'EQUAL', 'NOTEQ', 'GREATERTHAN', 'LESSTHAN', 'LESSEQ', 'GREATEREQ',
    'LPAREN', 'RPAREN', 'LBRACE', 'RBRACE', 'COMMA', 'SEMICOLON', 'ASSIGN',
    'MEM_ANNOTATION'
)

reserved = {
    'let':    'LET',
    'func':   'FUNC',
    'if':     'IF',
    'else':   'ELSE',
    'while':  'WHILE',
    'for':    'FOR',
    'return': 'RETURN',
    'print':  'PRINT',
    'true':   'TRUE',
    'false':  'FALSE'
}

def t_COMMENT(t):
    r'//[^\n]*'
    pass

def t_MEM_ANNOTATION(t):
    r'@memory'
    return t

def t_IDENTIFIER(t):
    r'[a-zA-Z_][a-zA-Z0-9_]*'
    if t.value in reserved:
        t.type = reserved[t.value]
    return t

def t_FLOAT(t):
    r'[0-9]+\.[0-9]+'
    t.value = float(t.value)
    return t

def t_INTEGER(t):
    r'[0-9]+'
    t.value = int(t.value)
    return t

def t_STRING(t):
    r'"[^"\n]*"'
    t.value = t.value[1:-1]
    return t

# catches strings that aren't closed with ""
def t_unterminated_string(t):
    r'"[^"\n]*'
    print(f"Error: malformed string at line {t.lexer.lineno}", file=sys.stderr)
    sys.exit(0)

t_PLUS = r'\+'
t_MINUS = r'-'
t_TIMES = r'\*'
t_DIVIDE = r'/'
t_MODULO = r'%'

t_EQUAL = r'=='
t_NOTEQ = r'!='
t_GREATERTHAN = r'>'
t_LESSTHAN = r'<'
t_LESSEQ = r'<='
t_GREATEREQ = r'>='

# t_LPAREN = r'\('
# t_RPAREN = r'\)'
# t_LBRACE = r'\{'
# t_RBRACE = r'\}'
t_COMMA = r','
t_SEMICOLON = r';'
t_ASSIGN = r'='

t_ignore = ' \t\r'
BRACE_DEPTH = 0
PAREN_DEPTH = 0

def t_LBRACE(t):
    r'\{'
    global BRACE_DEPTH
    BRACE_DEPTH += 1
    return t

def t_RBRACE(t):
    r'\}'
    global BRACE_DEPTH
    BRACE_DEPTH -= 1
    return t

def t_LPAREN(t):
    r'\('
    global PAREN_DEPTH
    PAREN_DEPTH += 1
    return t

def t_RPAREN(t):
    r'\)'
    global PAREN_DEPTH
    PAREN_DEPTH -= 1
    return t

def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
    global _LAST_LINENO
    _LAST_LINENO = t.lexer.lineno

def t_error(t):
    print(f"Error: unexpected token ‘{t.value[0]}’ at line {t.lexer.lineno}", file=sys.stderr)
    sys.exit(0)

# PARSER
precedence = (
    ('nonassoc', 'EQUAL', 'NOTEQ', 'LESSTHAN', 'GREATERTHAN', 'LESSEQ', 'GREATEREQ'),
    ('left', 'PLUS', 'MINUS'),
    ('left', 'TIMES', 'DIVIDE', 'MODULO'),
    ('right', 'UMINUS'),
)

def p_program(p):
    'program : statements'
    p[0] = p[1]

def p_statements_one(p):
    'statements : statement'
    p[0] = [p[1]]

def p_statements_many(p):
    'statements : statements statement'
    p[0] = p[1] + [p[2]]

def p_statement(p):
    '''statement : declaration
                 | assignment
                 | print_statement
                 | func_decl
                 | annotated_func
                 | if_statement
                 | while_statement
                 | for_statement
                 | return_statement
                 | call_statement
                 | block'''
    p[0] = p[1]

def p_block(p):
    'block : LBRACE statements RBRACE'
    p[0] = ('block', p[2])

def p_declaracion(p):
    'declaration : LET IDENTIFIER ASSIGN expression SEMICOLON'
    p[0] = ('declaration', p[2], p[4])

def p_assignment(p):
    'assignment : IDENTIFIER ASSIGN expression SEMICOLON'
    p[0] = ('assignment', p[1], p[3])

def p_print_statement(p):
    'print_statement : PRINT LPAREN arg_list RPAREN SEMICOLON'
    p[0] = ('print', p[3])


def p_mem_annotation(p):
    '''mem_annotation : MEM_ANNOTATION LPAREN INTEGER IDENTIFIER RPAREN
                      | MEM_ANNOTATION LPAREN INTEGER RPAREN'''
    unit = p[4] if len(p) == 6 else None
    p[0] = ('mem_annotation', p[3], unit)
    
def p_mem_annotation_error(p):
    'mem_annotation : MEM_ANNOTATION LPAREN RPAREN'
    print(f"Error: malformed @memory annotation at line {p.lineno(1)}", file=sys.stderr)
    sys.exit(0)

def p_annotated_func(p):
    'annotated_func : mem_annotation func_decl'
    p[0] = ('annotated_func', p[1], p[2])

def p_func_decl(p):
    'func_decl : FUNC IDENTIFIER LPAREN param_list_opt RPAREN LBRACE statements RBRACE'
    p[0] = ('func', p[2], p[4], p[7])

def p_param_list_opt_empty(p):
    'param_list_opt : '
    p[0] = []

def p_param_list_opt_nonempty(p):
    'param_list_opt : param_list'
    p[0] = p[1]

def p_param_list_one(p):
    'param_list : IDENTIFIER'
    p[0] = [p[1]]

def p_param_list_many(p):
    'param_list : param_list COMMA IDENTIFIER'
    p[0] = p[1] + [p[3]]

def p_if_statement(p):
    '''if_statement : IF LPAREN expression RPAREN LBRACE statements RBRACE
                    | IF LPAREN expression RPAREN LBRACE statements RBRACE ELSE LBRACE statements RBRACE'''
    if len(p) == 8:
        p[0] = ('if', p[3], p[6], None)
    else:
        p[0] = ('if', p[3], p[6], p[10])

def p_while_statement(p):
    'while_statement : WHILE LPAREN expression RPAREN LBRACE statements RBRACE'
    p[0] = ('while', p[3], p[6])

def p_for_statement(p):
    '''for_statement : FOR LPAREN for_init SEMICOLON expression SEMICOLON for_update RPAREN LBRACE statements RBRACE'''
    p[0] = ('for', p[3], p[5], p[7], p[10])

def p_for_init_let(p):
    'for_init : LET IDENTIFIER ASSIGN expression'
    p[0] = ('declaration', p[2], p[4])

def p_for_init_assign(p):
    'for_init : IDENTIFIER ASSIGN expression'
    p[0] = ('assignment', p[1], p[3])

def p_for_update_assign(p):
    'for_update : IDENTIFIER ASSIGN expression'
    p[0] = ('assignment', p[1], p[3])

def p_return_statement(p):
    '''return_statement : RETURN expression SEMICOLON
                        | RETURN SEMICOLON'''
    p[0] = ('return', p[2] if len(p) == 4 else None)

def p_call_statement(p):
    'call_statement : IDENTIFIER LPAREN arg_list_opt RPAREN SEMICOLON'
    p[0] = ('call', p[1], p[3])

def p_arg_list_opt_empty(p):
    'arg_list_opt : '
    p[0] = []

def p_arg_list_opt_nonempty(p):
    'arg_list_opt : arg_list'
    p[0] = p[1]

def p_arg_list_one(p):
    'arg_list : expression'
    p[0] = [p[1]]

def p_arg_list_many(p):
    'arg_list : arg_list COMMA expression'
    p[0] = p[1] + [p[3]]

# ---- expressions ----
def p_expression_call(p):
    'expression : IDENTIFIER LPAREN arg_list_opt RPAREN'
    p[0] = ('call', p[1], p[3])

def p_expression_integer(p):
    'expression : INTEGER'
    p[0] = p[1]

def p_expression_float(p):
    'expression : FLOAT'
    p[0] = p[1]

def p_expression_string(p):
    'expression : STRING'
    p[0] = p[1]

def p_expression_true(p):
    'expression : TRUE'
    p[0] = True

def p_expression_false(p):
    'expression : FALSE'
    p[0] = False

def p_expression_identifier(p):
    'expression : IDENTIFIER'
    p[0] = ('identifier', p[1])

def p_expression_operation(p):
    '''expression : expression PLUS expression
                  | expression MINUS expression
                  | expression TIMES expression
                  | expression DIVIDE expression
                  | expression MODULO expression
                  | expression EQUAL expression
                  | expression NOTEQ expression
                  | expression LESSTHAN expression
                  | expression GREATERTHAN expression
                  | expression LESSEQ expression
                  | expression GREATEREQ expression'''
    p[0] = ('binary', p[2], p[1], p[3])

def p_expression_parentheses(p):
    'expression : LPAREN expression RPAREN'
    p[0] = p[2]

def p_expression_neg(p):
    'expression : MINUS expression %prec UMINUS'
    p[0] = ('unary', '-', p[2])

# ERROR HANDLING
_LAST_LINENO = 1
class UEdgeRuntimeError(Exception):
    """Runtime error in a UPRM-Edge program. `msg` is user-facing."""
    def __init__(self, msg):
        self.msg = msg
        super().__init__(msg)

def p_error(p):
    if p is None:
        if BRACE_DEPTH > 0:
            message = "missing closing '}'"
        elif PAREN_DEPTH > 0:
            message = f"missing closing ')' at line {_LAST_LINENO}"
        else:
            message = f"unexpected end of file at line {_LAST_LINENO}"
    elif p.type == 'LBRACE' and PAREN_DEPTH > 0:
        message = f"missing closing ')' at line {p.lineno}"
    elif p.type in ('PRINT', 'LET', 'IF', 'WHILE', 'FOR', 'RETURN', 'FUNC'):
        err_line = max(1, p.lineno - 1)
        message = f"expected ‘;’ at line {err_line}"
    else:
        message = f"unexpected token '{p.value}' at line {p.lineno}"

    print(f"Error: {message}", file=sys.stderr)
    sys.exit(0)

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__("return")

def evaluate_program(ast, call_handler=None):
    """ast is the list of statements returned by the parser.
       Runs to completion. Raises UEdgeRuntimeError on failure."""
    global CALL_HANDLER
    CALL_HANDLER = call_handler
    MEMORY_STACK.clear()
    MEMORY_STACK.append({"bytes":0, "budget": None})

    scope = {}
    for stmt in ast:
        exec_statement(stmt, scope)

CALL_HANDLER = None
FUNCTION_TABLE = {}
FUNCTION_MEMORY = {}
MEMORY_STACK = [{"bytes": 0, "budget": None}]

def register_function(func_node, mem_annotation=None):
    """func_node is ('func', name, [params], [body]).
    mem_annotation, if given, is ('mem_annotation', N, unit|None)."""
    _, name, params, body = func_node
    FUNCTION_TABLE[name] = func_node
    if mem_annotation is not None:
        FUNCTION_MEMORY[name] = (mem_annotation[1], mem_annotation[2])

def exec_statement(stmt, scope):
    if stmt is None:
        return
    kind = stmt[0]

    if kind == 'declaration':
        # ('declaration', name, expression)
        _, name, expr = stmt
        scope[name] = evaluate_expression(expr, scope)
    
    elif kind == 'assignment':
        # ('assignment', name, expr)
        _, name, expr = stmt
        if name not in scope:
            raise UEdgeRuntimeError("ERROR (undefined variable)")
        scope[name] = evaluate_expression(expr, scope)

    elif kind == 'print':
        # ('print', arg_list)
        _, args = stmt
        parts = [format_value(evaluate_expression(a, scope)) for a in args]
        print(' '.join(parts))

    elif kind == 'block':
        _, body = stmt
        for s in body:
            exec_statement(s, scope)

    elif kind == 'if':
        _, cond, then_body, else_body = stmt
        if truthy(evaluate_expression(cond, scope)):
            for s in then_body:
                exec_statement(s, scope)
        elif else_body is not None:
            for s in else_body:
                exec_statement(s, scope)

    elif kind == 'while':
        _, cond, body = stmt
        while truthy(evaluate_expression(cond, scope)):
            for s in body:
                exec_statement(s, scope)

    elif kind == 'for':
        # ('for', init, cond, update, body)
        _, init, cond, update, body = stmt
        exec_statement(init, scope)
        while truthy(evaluate_expression(cond, scope)):
            for s in body:
                exec_statement(s, scope)
            exec_statement(update, scope)

    elif kind == 'return':
        # ('return', expr_or_None)
        _, expr = stmt
        value = evaluate_expression(expr, scope) if expr is not None else None
        raise ReturnSignal(value)

    elif kind == 'call':
        # ('call', name, arg_list) used as a bare statement
        _, name, args = stmt
        evaluate_call(name, args, scope)

    elif kind == 'func':
        register_function(stmt)

    elif kind == 'annotated_func':
        _, _mem, func_decl = stmt
        register_function(func_decl, mem_annotation=_mem)

    else:
        raise UEdgeRuntimeError(f"unknown statement kind '{kind}'")

def evaluate_expression(expr, scope):
    if isinstance(expr, (int, float, bool, str)):
        return expr
    if expr is None:
        return None
    if isinstance(expr, tuple):
        tag = expr[0]

        if tag == 'identifier':
            name = expr[1]
            if name not in scope:
                raise UEdgeRuntimeError("ERROR (undefined variable)")
            return scope[name]

        if tag == 'binary':
            _, op, left, right = expr
            return evaluate_binary(op, left, right, scope)

        if tag == 'unary':
            _, op, operand = expr
            v = evaluate_expression(operand, scope)
            if op == '-':
                require_number(v, 'unary -')
                return -v
            raise UEdgeRuntimeError(f"unknown unary operator '{op}'")

        if tag == 'call':
            _, name, args = expr
            return evaluate_call(name, args, scope)

    raise UEdgeRuntimeError(f"cannot evaluate expression {expr!r}")


def evaluate_binary(op, left_expr, right_expr, scope):
    a = evaluate_expression(left_expr, scope)
    b = evaluate_expression(right_expr, scope)

    if op == '+':
        if isinstance(a, str) or isinstance(b, str):
            return f"{format_value(a)}{format_value(b)}"
        require_number(a, '+'); require_number(b, '+')
        return a + b

    if op == '-':
        require_number(a, '-'); require_number(b, '-')
        return a - b

    if op == '*':
        require_number(a, '*'); require_number(b, '*')
        return a * b

    if op == '/':
        require_number(a, '/'); require_number(b, '/')
        if b == 0:
            raise UEdgeRuntimeError("ERROR (division by zero)")
        
        if isinstance(a, int) and isinstance(b, int):
            return a // b
        return a / b

    if op == '%':
        require_number(a, '%'); require_number(b, '%')
        if b == 0:
            raise UEdgeRuntimeError("ERROR (division by zero)")
        return a % b

    if op == '==':
        return a == b
    if op == '!=':
        return a != b
    if op == '<':
        require_number(a, '<'); require_number(b, '<')
        return a < b
    if op == '>':
        require_number(a, '>'); require_number(b, '>')
        return a > b
    if op == '<=':
        require_number(a, '<='); require_number(b, '<=')
        return a <= b
    if op == '>=':
        require_number(a, '>='); require_number(b, '>=')
        return a >= b

    raise UEdgeRuntimeError(f"unknown operator '{op}'")

def evaluate_call(name, arg_exprs, scope):
    if name == 'array':
        args = []
        for i, a in enumerate(arg_exprs):
            if (i == 0 and isinstance(a, tuple) and a[0] == 'identifier' and a[1] in ('int', 'float')):
                args.append(a[1])
            else:
                args.append(evaluate_expression(a, scope))
    else:
        args = [evaluate_expression(a, scope) for a in arg_exprs]

    handler = CALL_HANDLER if CALL_HANDLER is not None else default_call_handler
    return handler(name, args, scope)

def check_memory_overflow(frame):
    if frame["budget"] is not None and frame["bytes"] > frame["budget"]:
        raise UEdgeRuntimeError("ERROR (memory budget exceeded)")

def default_call_handler(name, args, caller_scope):
    if name == 'array':
        if len(args) != 2:
            raise UEdgeRuntimeError("ERROR (wrong number of arguments)")
        elem_type, n = args
        if not isinstance(n, int) or n < 0:
            raise UEdgeRuntimeError("array size must be a non-negative integer")

        elem_bytes = 4
        alloc = elem_bytes * n
        frame = MEMORY_STACK[-1]
        frame["bytes"] += alloc
        check_memory_overflow(frame)
        
        zero = 0 if elem_type == 'int' else 0.0
        return [zero] * n
    
    if name not in FUNCTION_TABLE:
        raise UEdgeRuntimeError("ERROR (undefined function)")

    _, _fname, params, body = FUNCTION_TABLE[name]
    if len(args) != len(params):
        raise UEdgeRuntimeError("ERROR (wrong number of arguments)")

    local_scope = dict(zip(params, args))

    budget_info = FUNCTION_MEMORY.get(name)
    frame = {
        "bytes" : 0,
        "budget" : budget_info[0] * 1024 if budget_info is not None else None,
    }
    MEMORY_STACK.append(frame)

    try:
        result = run_function_body(body, local_scope)
    finally:
        MEMORY_STACK.pop()

    return result

def require_number(v, where):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise UEdgeRuntimeError(f"expected number in '{where}', got {format_value(v)}")

def truthy(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return v != ""
    return bool(v)


def format_value(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, float):
        return repr(v) if v != int(v) else f"{v:.1f}"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return v
    if v is None:
        return 'null'
    return str(v)

def run_function_body(body_statements, local_scope, call_handler=None):
    global CALL_HANDLER
    if call_handler is not None:
        CALL_HANDLER = call_handler

    try:
        for s in body_statements:
            exec_statement(s, local_scope)
    except ReturnSignal as ret:
        return ret.value
    return None

def main():
    if len(sys.argv) != 2:
        print("Usage: python lexer_parser.py <file.uedge>")
        sys.exit(0)

    filename = sys.argv[1]
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        sys.exit(0)

    lexer = lex.lex()
    parser = yacc.yacc(start='program', debug=False)
    
    try:
        global BRACE_DEPTH, PAREN_DEPTH, _LAST_LINENO
    
        BRACE_DEPTH = 0
        PAREN_DEPTH = 0
        _LAST_LINENO = 1
        lexer.lineno = 1
        result = parser.parse(source, lexer=lexer)
        evaluate_program(result)
        sys.exit(0)
    except SystemExit:
        raise
    except UEdgeRuntimeError as e:
        sys.stdout.flush()
        print(e.msg, file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        # Fallback in case of unexpected internal PLY errors
        print(f"Error: internal parse error - {e}", file=sys.stderr)
        sys.exit(0)

if __name__ == '__main__':
    main()

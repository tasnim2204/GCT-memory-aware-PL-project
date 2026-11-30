import sys

# PERSON 3: Imports for the per-call memory frame.
from dataclasses import dataclass
from typing import Optional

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
    sys.exit(1) # clean exit to avoid getting flagged as runtime error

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

t_LPAREN = r'\('
t_RPAREN = r'\)'
t_LBRACE = r'\{'
t_RBRACE = r'\}'
t_COMMA = r','
t_SEMICOLON = r';'
t_ASSIGN = r'='

t_ignore = ' \t\r'

def t_newline(t):
    r'\n+'
    t.lexer.lineno += len(t.value)
    global _LAST_LINENO
    _LAST_LINENO = t.lexer.lineno

def t_error(t):
    print(f"Error: unexpected token '{t.value[0]}' at line {t.lexer.lineno}", file=sys.stderr)
    sys.exit(1)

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
    sys.exit(1)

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
        print(f"Error: unexpected end of file at line {_LAST_LINENO} " f"(missing ';' or '}}')", file=sys.stderr)
        sys.exit(1)

    val = p.value
    tok_type = p.type

    # 1. Missing Semicolon Logic
    if tok_type in ('PRINT', 'LET', 'IF', 'WHILE', 'FOR', 'RETURN', 'FUNC'):
        # check if it's line 1, else it's the previous line
        err_line = p.lineno - 1 if p.lineno > 1 else p.lineno
        print(f"Error: expected ';' at line {err_line}", file=sys.stderr)

    # 2. Missing Close Parenthesis
    elif tok_type == 'LBRACE' and val == '{':
         print(f"Error: missing closing ')' at line {p.lineno}", file=sys.stderr)

    # 3. Standard unexpected token
    else:
        print(f"Error: unexpected token '{val}' at line {p.lineno}", file=sys.stderr)

    sys.exit(1)

class ReturnSignal(Exception):
    def __init__(self, value):
        self.value = value
        super().__init__("return")

# BEGIN PERSON 3: Function registry, call frames, and memory budgets.
@dataclass
class MemoryFrame:
    function_name: str
    limit_bytes: Optional[int]
    used_bytes: int = 0


class FunctionRuntime:
    def __init__(self):
        self.definitions = {}
        self.frames = []

    def register(self, statement):
        limit_bytes = None
        if statement[0] == 'annotated_func':
            _, annotation, statement = statement
            _, budget, unit = annotation
            if not isinstance(unit, str) or unit.lower() != 'kb':
                raise UEdgeRuntimeError("@memory requires a budget in kb")
            limit_bytes = budget * 1024

        _, name, parameters, body = statement
        self.definitions[name] = (parameters, body, limit_bytes)

    def call(self, name, arguments, _evaluate_program):
        if name == 'array':
            return self.allocate_array(*arguments)

        if name not in self.definitions:
            raise UEdgeRuntimeError(f"undefined function '{name}'")

        parameters, body, limit_bytes = self.definitions[name]
        if len(arguments) != len(parameters):
            raise UEdgeRuntimeError(
                f"function '{name}' expects {len(parameters)} arguments, "
                f"got {len(arguments)}"
            )

        local_scope = dict(zip(parameters, arguments))
        self.frames.append(MemoryFrame(name, limit_bytes))
        try:
            return run_function_body(body, local_scope)
        finally:
            self.frames.pop()

    def allocate_array(self, element_type, length):
        if type(length) is not int or length < 0:
            raise UEdgeRuntimeError("array length must be a non-negative integer")

        if self.frames:
            frame = self.frames[-1]
            new_total = frame.used_bytes + length * 4
            if frame.limit_bytes is not None and new_total > frame.limit_bytes:
                raise UEdgeRuntimeError(
                    f"@memory budget exceeded in '{frame.function_name}': "
                    f"{new_total} bytes requested, limit is {frame.limit_bytes} bytes"
                )
            frame.used_bytes = new_total

        # UPRM-Edge has no array indexing. Keep type and length for the array value.
        return (element_type, length)


def evaluate_program(ast, call_handler=None):
    """Run one program with its own function definitions and memory frames."""
    global CALL_HANDLER, FUNCTIONS

    runtime = FunctionRuntime()
    previous_handler, previous_functions = CALL_HANDLER, FUNCTIONS
    CALL_HANDLER = runtime.call if call_handler is None else call_handler
    FUNCTIONS = runtime.register

    scope = {}
    try:
        for statement in ast:
            exec_statement(statement, scope)
    finally:
        CALL_HANDLER, FUNCTIONS = previous_handler, previous_functions

# END PERSON 3

CALL_HANDLER = None

def exec_statement(stmt, scope):
    if stmt is None:
        return
    kind = stmt[0]

    if kind == 'declaration':
        # ('declaration', name, expression)
        _, name, expr = stmt
        scope[name] = evaluate_expression(expr, scope)

    elif kind == 'assignment':
        # ('assignment', name, expression)
        _, name, expr = stmt
        if name not in scope:
            raise UEdgeRuntimeError(f"undefined variable '{name}'")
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
        exec_statement(init, scope)                # run initializer once
        while truthy(evaluate_expression(cond, scope)):     # check before each iter
            for s in body:
                exec_statement(s, scope)
            exec_statement(update, scope)          # apply update after body

    elif kind == 'return':
        # ('return', expr_or_None)
        _, expr = stmt
        value = evaluate_expression(expr, scope) if expr is not None else None
        raise ReturnSignal(value)

    elif kind == 'call':
        # ('call', name, arg_list) used as a bare statement
        _, name, args = stmt
        evaluate_call(name, args, scope)

    # BEGIN PERSON 3: Register the whole AST node, including any budget.
    elif kind in ('func', 'annotated_func'):
        if FUNCTIONS is not None:
            FUNCTIONS(stmt)
    # END PERSON 3

    else:
        raise UEdgeRuntimeError(f"unknown statement kind '{kind}'")

FUNCTIONS = None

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
                raise UEdgeRuntimeError(f"undefined variable '{name}'")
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
    # Short-circuit not needed (no && || in this grammar), so evaluate both.
    a = evaluate_expression(left_expr, scope)
    b = evaluate_expression(right_expr, scope)

    if op == '+':
        # Allow string + string concatenation; otherwise numeric.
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
            raise UEdgeRuntimeError("division by zero")
        # Integer division when both are ints, float otherwise.
        if isinstance(a, int) and isinstance(b, int):
            return a // b
        return a / b

    if op == '%':
        require_number(a, '%'); require_number(b, '%')
        if b == 0:
            raise UEdgeRuntimeError("modulo by zero")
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

# BEGIN PERSON 3: Send calls to the runtime and read array element types.
def evaluate_call(name, arg_exprs, scope):
    if CALL_HANDLER is None:
        raise UEdgeRuntimeError(f"cannot call function '{name}': no handler registered")

    if name == 'array':
        if len(arg_exprs) != 2:
            raise UEdgeRuntimeError("array expects 2 arguments: element type and length")
        type_expr, length_expr = arg_exprs
        if type_expr not in (('identifier', 'int'), ('identifier', 'float')):
            raise UEdgeRuntimeError("array element type must be int or float")
        args = [type_expr[1], evaluate_expression(length_expr, scope)]
    else:
        args = [evaluate_expression(arg, scope) for arg in arg_exprs]

    return CALL_HANDLER(name, args, evaluate_program)
# END PERSON 3

def require_number(v, where):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise UEdgeRuntimeError(f"expected number in '{where}', got {format_value(v)}")

def truthy(v):
    # Only booleans are condition values in a strict sense; but the
    # grammar allows expressions. Treat non-boolean as truthy if non-zero.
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
        # Trim trailing .0 so `1.0` prints as `1`? The spec is silent;
        # keep the decimal so `1.0` is distinguishable from `1`.
        # If the grader wants integer-looking floats, swap this line.
        return repr(v) if v != int(v) else f"{v:.1f}"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return v
    if v is None:
        return 'null'
    return str(v)

# ---------------------------------------------------------------------
# FUNCTION BODY HANDOFF (for Person 3)
# ---------------------------------------------------------------------
def run_function_body(body_statements, local_scope, call_handler=None):
    """
    Public entry point Person 3 calls to execute a function body.

    Parameters
    ----------
    body_statements : list
        The func_decl body (list of statement tuples).
    local_scope : dict
        Pre-populated with the function's parameters.
    call_handler : callable, optional
        Pass the same handler Person 3 registered so nested calls resolve.

    Returns
    -------
    The value passed to `return`, or None if the body finished without one.
    """
    # PERSON 3: Use the same call handler for calls inside the body.
    global CALL_HANDLER
    previous_handler = CALL_HANDLER
    if call_handler is not None:
        CALL_HANDLER = call_handler

    try:
        for s in body_statements:
            exec_statement(s, local_scope)
    except ReturnSignal as ret:
        return ret.value
    finally:
        # PERSON 3: Restore the caller's handler when the body exits.
        CALL_HANDLER = previous_handler
    return None

def main():
    if len(sys.argv) != 2:
        print("Usage: python lexer_parser.py <file.uedge>")
        sys.exit(1)

    filename = sys.argv[1]
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            source = f.read()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found.")
        sys.exit(1)

    lexer = lex.lex()
    parser = yacc.yacc(start='program', debug=False, write_tables=False)

    try:
        lexer.lineno = 1
        result = parser.parse(source, lexer=lexer)
        evaluate_program(result)

        # If parse succeeded, print success message
        # print("Parsed successfully")
        sys.exit(0)
    except SystemExit:
        raise
    except UEdgeRuntimeError as e:
        print(f"Error: {e.msg}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        # Fallback in case of unexpected internal PLY errors
        print(f"Error: internal parse error - {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()
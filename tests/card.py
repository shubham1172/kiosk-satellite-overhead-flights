"""Evaluates the card template outside Kiosk Satellite, from the expression rules in the plugin SDK's
docs/dashboard-cards.md. Enough of the language for this card: an expression this file cannot read fails the tests."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / 'kiosk-satellite-plugin.json').read_text())
CARD = MANIFEST['dashboard']['cards'][0]
TEMPLATE = json.loads((ROOT / 'assets' / CARD['template']).read_text())
SCENARIOS = json.loads((ROOT / 'tests/scenarios.json').read_text())
DEFAULTS = {row['key']: row['default'] for row in CARD['settings'] if 'default' in row}
TOKEN = re.compile(r"\s*(?:(\d+\.?\d*)|('[^']*'|\"[^\"]*\")|([A-Za-z_]\w*)|(=>|&&|\|\||\?\?|[=!<>]=|[-+*/%<>!?:.,()\[\]]))")
BINARY = [['??'], ['||'], ['&&'], ['==', '!='], ['<', '<=', '>', '>='], ['+', '-'], ['*', '/', '%']]


def number(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        return value
    try:
        return float(value) if isinstance(value, str) else None
    except ValueError:
        return None


def truthy(value):
    return value not in (None, False, 0, '', 'off', 'false') and value != []


def text(value):
    if value is None:
        return ''
    return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)


def equal(a, b):
    x, y = number(a), number(b)
    return x == y if x is not None and y is not None else a == b


def compile_expression(source):
    tokens, at = [], 0
    while at < len(source.rstrip()):
        match = TOKEN.match(source, at)
        if not match:
            raise SyntaxError(f'{source[at:at + 20]!r} in {source}')
        tokens.append(match.groups())
        at = match.end()
    tokens.append((None, None, None, 'end'))
    place = 0

    def take(op=None):
        nonlocal place
        token = tokens[place]
        if op and token[3] != op:
            raise SyntaxError(f'Expected {op} at token {place} in {source}')
        place += 1
        return token

    def expression():
        test = binary(0)
        if tokens[place][3] != '?':
            return test
        take()
        yes = expression()
        take(':')
        no = expression()
        return lambda s: yes(s) if truthy(test(s)) else no(s)

    def binary(level):
        if level == len(BINARY):
            return unary()
        left = binary(level + 1)
        while tokens[place][3] in BINARY[level]:
            left = operation(take()[3], left, binary(level + 1))
        return left

    def unary():
        if tokens[place][3] == '!':
            take()
            value = unary()
            return lambda s: not truthy(value(s))
        return postfix(primary())

    def postfix(value):
        while tokens[place][3] in ('.', '['):
            if take()[3] == '.':
                name = take()[2]
                key = lambda s, name=name: name
            else:
                key = expression()
                take(']')
            value = (lambda of, key: lambda s: read(of(s), key(s)))(value, key)
        return value

    def items(end):
        out = []
        while tokens[place][3] != end:
            out.append(expression())
            if tokens[place][3] != end:
                take(',')
        take(end)
        return out

    def primary():
        num, string, name, op = take()
        if num:
            value = float(num) if '.' in num else int(num)
            return lambda s: value
        if string:
            return lambda s: string[1:-1]
        if op == '(':
            value = expression()
            take(')')
            return value
        if op == '[':
            values = items(']')
            return lambda s: [v(s) for v in values]
        if not name:
            raise SyntaxError(f'Unexpected {op} in {source}')
        if name in ('true', 'false', 'null'):
            return lambda s: {'true': True, 'false': False, 'null': None}[name]
        if tokens[place][3] == '=>':
            take()
            body = expression()
            return lambda s: lambda item: body({**s, name: item})
        if tokens[place][3] == '(':
            take()
            args = items(')')
            if name not in FUNCTIONS:
                raise SyntaxError(f'No function {name} in {source}')
            return lambda s: FUNCTIONS[name](s, *[a(s) for a in args])
        return lambda s: s[name]

    result = expression()
    take('end')
    return result


def read(of, key):
    if isinstance(of, dict):
        return of.get(key)
    if isinstance(of, list) and number(key) is not None:
        return of[int(key)] if 0 <= int(key) < len(of) else None
    return None


def operation(op, left, right):
    def run(s):
        a = left(s)
        if op == '??':
            return a if a is not None else right(s)
        if op == '||':
            return a if truthy(a) else right(s)
        if op == '&&':
            return right(s) if truthy(a) else a
        b = right(s)
        if op in ('==', '!='):
            return equal(a, b) == (op == '==')
        if op == '+' and (isinstance(a, str) or isinstance(b, str)):
            return text(a) + text(b)
        x, y = number(a), number(b)
        if (x is None or y is None) and op in ('<', '<=', '>', '>=') and isinstance(a, str) and isinstance(b, str):
            x, y = a, b
        if x is None or y is None or (op in '/%' and y == 0):
            return None
        return {'+': lambda: x + y, '-': lambda: x - y, '*': lambda: x * y, '/': lambda: x / y, '%': lambda: x % y,
                '<': lambda: x < y, '<=': lambda: x <= y, '>': lambda: x > y, '>=': lambda: x >= y}[op]()
    return run


def math_function(run):
    def call(_, *args):
        values = [number(a) for a in args]
        return None if None in values else run(*values)
    return call


def cut(_, of, start, end=None):
    return of[int(start):None if end is None else int(end)]


FUNCTIONS = {
    'round': math_function(lambda x: math.floor(abs(x) + .5) * (1 if x >= 0 else -1)),
    'floor': math_function(math.floor),
    'min': math_function(min), 'max': math_function(max),
    'clamp': math_function(lambda x, low, high: max(low, min(high, x))),
    'cos': math_function(lambda x: math.cos(math.radians(x))),
    'sqrt': math_function(math.sqrt),
    'fixed': math_function(lambda x, digits: f'{x:.{int(digits)}f}'),
    'num': lambda s, v: number(v), 'str': lambda s, v: text(v), 'upper': lambda s, v: text(v).upper(),
    'len': lambda s, v: len(v) if isinstance(v, (list, dict)) else len(text(v)),
    'pad': lambda s, v, width: text(v).rjust(int(width), '0'),
    'slice': cut,
    'join': lambda s, v, by=', ': by.join(map(text, v)),
    'contains': lambda s, v, x: any(equal(e, x) for e in v),
    'map': lambda s, v, f: [f(e) for e in v or []],
    'filter': lambda s, v, f: [e for e in v or [] if truthy(f(e))],
    'find': lambda s, v, f: next((e for e in v or [] if truthy(f(e))), None),
    'count': lambda s, v, f: sum(truthy(f(e)) for e in v or []),
    'all': lambda s, v, f: all(truthy(f(e)) for e in v or []),
    'attr': lambda s, entity, name: s['states'].get(entity, {}).get(name),
    'color': lambda s, v: v, 'alpha': lambda s, v, opacity: v,
    'ago': lambda s, v: '5 minutes ago',
}


class Card:
    """The card drawn at [width] by [height] logical pixels for a sample scenario, by name, or one given as a dict."""

    def __init__(self, scenario, width=500, height=260, dark=False, home=(52.0, 4.0), **settings):
        sample = SCENARIOS[scenario] if isinstance(scenario, str) else scenario
        state = sample.get('state', str(len(sample.get('flights', []))))
        entity = None if sample.get('missing') else {
            'state': state, 'unavailable': state in ('unavailable', 'unknown'), 'last_changed': 'now',
            'attributes': {'flights': sample['flights']} if 'flights' in sample else {}}
        self.scope = {
            'entity': entity, 'config': {**DEFAULTS, **settings}, 'box': {'w': width, 'h': height},
            'anim': {'sweep': 0}, 'skin': {'dark': dark, 'text': 'text', 'muted': 'muted'},
            'states': {'zone.home': {'latitude': home[0], 'longitude': home[1]}} if home else {}}
        for name, source in TEMPLATE['let'].items():
            self.scope[name] = self.value(source, self.scope)
        self.texts, self.shapes = [], []
        self.draw(TEMPLATE['ops'], self.scope, (0, 0))

    def value(self, source, scope):
        if isinstance(source, str) and source.startswith('='):
            return compile_expression(source[1:])(scope)
        if isinstance(source, dict):
            return {k: self.value(v, scope) for k, v in source.items()}
        return source

    def draw(self, ops, scope, at):
        for op in ops:
            if 'visible' in op and not truthy(self.value(op['visible'], scope)):
                continue
            if op['type'] == 'repeat':
                for index, item in enumerate(self.value(op['items'], scope) or []):
                    self.draw(op['ops'], {**scope, op['as']: item, 'index': index}, at)
                continue
            shape = {k: self.value(v, scope) for k, v in op.items() if k != 'ops'}
            if None in shape.values():
                raise AssertionError(f'{op} has a value that is null: {shape}')
            if op['type'] == 'group':
                x, y = shape.get('translate', (0, 0))
                shape['at'] = (at[0] + x, at[1] + y)
                self.shapes.append(shape)
                self.draw(op['ops'], scope, shape['at'])
            else:
                shape['at'] = at
                self.shapes.append(shape)
                if op['type'] == 'text':
                    self.texts.append(shape['text'])

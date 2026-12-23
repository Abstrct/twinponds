"""Lint the register-size bookkeeping that ca65 can't check for us.

1. Global code labels reached (by fall-through) with a state other than the
   house default (.a8 / .i16).
2. Branches / jumps whose assembler state (= the CPU's state at run time,
   if the code above is right) differs from the state at the target label.
   A mismatch means instructions after the label are assembled for the
   wrong accumulator/index width - the "lda #$03 assembled as 3 bytes"
   class of crash.
3. A bare sep / rep (also inside a macro) that doesn't tell ca65 the new width
   on the next lines. The byte left over from an lda #n assembled too wide is a
   BRK: whether that is harmless depends on where the linker puts things.
4. A call (jsr / jsl / SFX) to a routine that comes back in another width than
   the lines after the call are assembled for."""
import re
import sys
import glob

files = sys.argv[1:] or sorted(glob.glob('src/*.s') + glob.glob('src/*.inc'))
SET = {'A8': ('a', 8), 'A16': ('a', 16), 'I8': ('i', 8), 'I16': ('i', 16),
       '.a8': ('a', 8), '.a16': ('a', 16), '.i8': ('i', 8), '.i16': ('i', 16)}
BR = {'bcc', 'bcs', 'beq', 'bne', 'bmi', 'bpl', 'bvc', 'bvs', 'bra', 'brl', 'jmp',
      'jcc', 'jcs', 'jeq', 'jne', 'jmi', 'jpl', 'jvc', 'jvs'}
# macros that flip width internally but restore A8
NEUTRAL = {'TAXB', 'TAYB', 'LDPTR0', 'LDPTR1', 'PRINT', 'PRINTC', 'VLOAD', 'PLOAD', 'SFX'}
problems = 0
ROUT = {}        # (file, label) -> [(width at an rts/rtl) or name of a tail jump / fall-through]
CALLS = []       # (path, line, callee, a, i, danger)
for path in files:
    code = [(n, l.split(';')[0].strip()) for n, l in enumerate(open(path), 1)]
    code = [(n, l) for n, l in code if l]
    for k, (n, l) in enumerate(code):
        m = re.match(r'^(sep|rep)\s+#\$([0-9A-Fa-f]{2})$', l)
        if not m:
            continue
        v, after = int(m.group(2), 16), []
        for _, q in code[k + 1:]:
            if not re.match(r'^(\.a8|\.a16|\.i8|\.i16|sep|rep)\b', q):
                break
            after.append(q)
        w = '8' if m.group(1) == 'sep' else '16'
        for bit, r in ((0x20, 'a'), (0x10, 'i')):
            if v & bit and '.%s%s' % (r, w) not in after:
                print('%s:%d: %s without .%s%s after it' % (path, n, l, r, w))
                problems += 1
    a, i = 8, 16
    scope = sub = was = ''
    macro = False
    live = False
    # a local label that is called is a routine of its own, inside its parent
    local, g_ = set(), ''
    for l_ in open(path):
        m = re.match(r'^([A-Za-z_]\w*):', l_)
        g_ = m.group(1) if m else g_
        m = re.search(r'\bjsr\s+(@\w+)', l_.split(';')[0])
        if m:
            local.add((g_, m.group(1)))
        m = re.search(r'\.(?:addr|word)\b(.*)', l_.split(';')[0])     # (or reached through a table)
        if m:
            local |= {(g_, x) for x in re.findall(r'@\w+', m.group(1))}
    defs = {}
    uses = []
    for n, raw in enumerate(open(path), 1):
        line = raw.split(';')[0].rstrip()
        if not line.strip():
            continue
        m = re.match(r'^(@?[A-Za-z_][A-Za-z0-9_]*):', line)
        if m:
            name = m.group(1)
            if not name.startswith('@'):
                if live and scope:
                    ROUT.setdefault((path, sub), []).append(name)
                scope = sub = name
                live = True
                ROUT.setdefault((path, scope), [])
            elif (scope, name) in local:
                if live:
                    ROUT.setdefault((path, sub), []).append(scope + name)
                sub = scope + name
                live = True
                ROUT.setdefault((path, sub), [])
                if (a, i) != (8, 16) and path.endswith('.s') and False:
                    pass
            key = (scope, name) if name.startswith('@') else ('', name)
            defs[key] = (a, i, n)
            line = line[m.end():]
        s = line.strip()
        if not s:
            continue
        tok = s.split()[0]
        if tok == '.macro' or macro:
            macro = tok != '.endmacro'
            in_macro = True
        else:
            in_macro = False
        if tok in ('rts', 'rtl') and was != 'plp':      # (php ... plp: comes back as it went in)
            ROUT.setdefault((path, sub), []).append((a, i))
        was = tok
        if tok in ('jmp', 'jml', 'bra', 'brl') and re.match(r'^[A-Za-z_]\w*$', s.split(None, 1)[-1].strip()):
            ROUT.setdefault((path, sub), []).append(s.split(None, 1)[1].strip())
        if tok[0] != '.' and not in_macro and not re.match(r'^\w+\s*:?=', s):
            live = tok not in ('rts', 'rtl', 'rti', 'jmp', 'jml', 'bra', 'brl')
        if tok in ('jsr', 'jsl') and re.match(r'^[A-Za-z_]\w*$', s.split(None, 1)[-1].strip()):
            CALLS.append([path, n, s.split(None, 1)[1].strip(), a, i])
        elif tok == 'SFX':
            CALLS.append([path, n, 'sfx_play', a, i])
        if tok == 'AXY8':
            a, i = 8, 8
            continue
        if tok == 'AXY16':
            a, i = 16, 16
            continue
        if tok == 'A8I16':
            a, i = 8, 16
            continue
        if tok in SET:
            k, v = SET[tok]
            if k == 'a':
                a = v
            else:
                i = v
            continue
        if tok in BR:
            parts = s.split(None, 1)
            if len(parts) == 2:
                tgt = parts[1].strip()
                if re.match(r'^@?[A-Za-z_][A-Za-z0-9_]*$', tgt):
                    key = (scope, tgt) if tgt.startswith('@') else ('', tgt)
                    uses.append((key, a, i, n, tok))
    lines = open(path).read().split('\n')
    AIMM = {'lda', 'adc', 'sbc', 'cmp', 'and', 'ora', 'eor', 'bit'}
    XIMM = {'ldx', 'ldy', 'cpx', 'cpy'}

    def danger(start, bad_a, bad_i):
        """walk from the label line; return the first width-sensitive line"""
        for k in range(start - 1, min(len(lines), start + 60)):
            ln = lines[k].split(';')[0]
            ln = re.sub(r'^@?[A-Za-z_][A-Za-z0-9_]*:', '', ln).strip()
            if not ln:
                continue
            t = ln.split()[0]
            if t in ('A8', 'A16', '.a8', '.a16', 'AXY8', 'AXY16', 'A8I16', 'LDPTR0', 'LDPTR1',
                     'PRINT', 'PRINTC', 'VLOAD', 'PLOAD'):
                if bad_a and t not in ('.i8', '.i16'):
                    bad_a = False
                if t in ('AXY8', 'AXY16', 'A8I16'):
                    bad_i = False
            if t in ('I8', 'I16', '.i8', '.i16'):
                bad_i = False
            if not bad_a and not bad_i:
                return None
            if bad_a and ((t in AIMM and '#' in ln) or t == 'SFX'):
                return k + 1
            if bad_i and t in XIMM and '#' in ln:
                return k + 1
            if t in ('rts', 'rtl', 'rti', 'jmp', 'jml', 'bra', 'brl'):
                return None
        return None

    for c in CALLS:
        if len(c) == 5:
            c.append({(x, y): danger(c[1] + 1, x, y) for x in (0, 1) for y in (0, 1)})

    for key, a, i, n, tok in uses:
        if key in defs:
            da, di, dn = defs[key]
            if (da, di) != (a, i):
                hit = danger(dn, da != a, di != i)
                if hit:
                    print('%s:%d: %s %s from .a%d.i%d -> label line %d is .a%d.i%d; first sensitive line %d'
                          % (path, n, tok, key[1], a, i, dn, da, di, hit))
                    problems += 1


# which files are assembled together (a .s and what it includes): each event has
# a routine called say, and they are not the same one
base = lambda p: p.rsplit('/', 1)[-1]
inc = {base(p): set(re.findall(r'^\s*\.include\s+"([^"]+)"', open(p).read(), re.M)) for p in files}
units = []
for p in files:
    if p.endswith('.s'):
        u, todo = set(), [base(p)]
        while todo:
            x = todo.pop()
            if x not in u:
                u.add(x)
                todo += [y for y in inc.get(x, ()) if y in inc]
        units.append(u)
shared = {l for p in files for l in re.findall(r'\w+', ' '.join(re.findall(r'^\s*\.export\s+(.*)$', open(p).read(), re.M)))}


def find(path, name):
    """the files that could hold the routine `name` called in `path`"""
    if (path, name) in ROUT:
        return [path]
    near = set().union(*[u for u in units if base(path) in u] or [set()])
    got = [p for p, n in ROUT if n == name and base(p) in near]
    return got or [p for p, n in ROUT if n == name and name in shared]


def exits(path, name, seen=()):
    out = set()
    for p in find(path, name):
        if (p, name) in seen:
            continue
        for e in ROUT[(p, name)]:
            if isinstance(e, tuple):
                out.add(e)
            else:
                out |= exits(p, e, seen + ((p, name),))
    return out


for path, n, callee, a, i, dang in CALLS:
    for ea, ei in sorted(exits(path, callee)):
        hit = dang[(int(ea != a), int(ei != i))]
        if hit:
            print('%s:%d: %s comes back .a%d.i%d, line %d is assembled for .a%d.i%d' % (path, n, callee, ea, ei, hit, a, i))
            problems += 1
print('%d mismatches' % problems)
sys.exit(1 if problems else 0)

#!/usr/bin/env python3
"""
voice_parser.py — Парсер переменных-голосов из LilyPond / .ily файлов.
Поддержка: relative/absolute/fixed, немецкие ноты, расчёт диапазона.
Начало: /data/data/com.termux/files/home/inv8c/
"""
from __future__ import annotations
import re, sys, os
from dataclasses import dataclass
from typing import Optional


@dataclass
class VoiceBlock:
    name: str
    type_tag: str
    clef_line: Optional[str]
    note_count: int
    rest_ratio: float
    raw_block: str
    line_number: int
    pitch_range: dict = None
    root_pitch: str = ''


# ===== Расчёт диапазона =====

GER_REPLACES = [
    (re.compile(r'\bbes\b', re.I), 'bf'), (re.compile(r'\baes\b', re.I), 'af'),
    (re.compile(r'\bees\b', re.I), 'ef'), (re.compile(r'\bces\b', re.I), 'cf'),
    (re.compile(r'\bdes\b', re.I), 'df'), (re.compile(r'\bfes\b', re.I), 'ff'),
    (re.compile(r'\bges\b', re.I), 'gf'), (re.compile(r'\bes\b', re.I), 'ef'),
    (re.compile(r'\bcis\b', re.I), 'cs'), (re.compile(r'\bdis\b', re.I), 'ds'),
    (re.compile(r'\beis\b', re.I), 'b'),  (re.compile(r'\bfis\b', re.I), 'fs'),
    (re.compile(r'\bgis\b', re.I), 'gs'), (re.compile(r'\bais\b', re.I), 'as'),
    (re.compile(r'\bhis\b', re.I), 'h'),
]


def norm_german(txt):
    for p, r in GER_REPLACES: txt = p.sub(r, txt)
    return txt


def note_num(n):
    return ord(n.lower()) - ord('a')


def alter_val(a):
    v = 0; i = 0
    while i < len(a):
        if a[i] == '_': v -= 1
        elif a[i] == '#': v += 1
        elif a[i] == '=': v -= 2
        elif a[i] == 'x': v += 2
        i += 1
    return v


def raw_to_pitch(raw):
    """'c' -> ('c','',\"''\")  |  'aes,' -> ('e','_','')"""
    m = re.match(r"^([bcdefga])([_,#x]*)(\'*)(\,*?)$", raw, re.I)
    if m:
        return (m.group(1).lower(), m.group(2), m.group(3) + m.group(4))
    return None


def tok_to_note(token):
    """Returns (pure_octave_or_None, pitch_tuple_or_None)."""
    pm = re.match(r'^(\d+)$', token)
    if pm: return (int(pm.group(1)), None)
    info = raw_to_pitch(token)
    if info: return (None, info)
    # Длительность ПОСЛЕ штрихов: f'8, aes,4
    dm = re.match(r"^([bcdefga][_,#x]*(?:bes|aes|ees|ces|des|fes|ges|es)?)(\'*)(\,*?)(\d+)$",
                  token, re.I)
    if dm:
        n = norm_german(dm.group(1)); info = raw_to_pitch(n)
        if info: return (None, info)
    # Длительность ПЕРЕД нотой: 8f, 16aes
    dm2 = re.match(r"^(\d+)([bcdefga][_,#x]*(?:bes|aes|ees|ces|des|fes|ges|es)?)$",
                   token, re.I)
    if dm2:
        n = norm_german(dm2.group(2)); info = raw_to_pitch(n)
        if info: return (None, info)
    return (None, None)


def calc_range(body, ttag='', root=''):
    txt = re.sub(r'"[^"]*"', '', body)
    txt = re.sub(r'\\[a-zA-Z]+(?:\s+[^{}"\n]*)?', '', txt)
    txt = norm_german(txt)

    items = []
    for cm in re.finditer(r'<([^<>]+)>', txt):
        for tok in cm.group(1).split():
            _, ni = tok_to_note(tok.strip().rstrip(">,"))
            if ni: items.append((None, ni))
    txt = re.sub(r'<[^<>]*>', '', txt)
    for tok in txt.split():
        ov, ni = tok_to_note(tok); items.append((ov, ni))

    pitches = []; prev_pc = None; pitch_octaves = {}
    for ov, note in items:
        if not note: continue
        pc, alt, om = note
        delta = om.count("'") - om.count(",")
        has_mark = delta != 0
        if ttag == 'relative':
            if ov is not None: absoct = ov + delta
            elif has_mark: absoct = delta
            else:
                # Если этот pitch уже был — берём его сохранённую октаву
                if pc in pitch_octaves:
                    absoct = pitch_octaves[pc]
                elif prev_pc:
                    # Pitch впервые — ближайший к первому вхождению prev_pc от prev_pc
                    ref_o = pitch_octaves.get(prev_pc, 0)
                    sa, sb = note_num(prev_pc), note_num(pc)
                    best_d = abs(sa - sb); best_o = ref_o
                    for d in [-1, 1]:
                        x = abs((sa - sb) + d * 12)
                        if x < best_d: best_d, best_o = x, ref_o + d
                    absoct = best_o
                    # Сохраняем эту октаву для будущих повторов этого pitch
                    pitch_octaves[pc] = absoct
                else:
                    absoct = 0
                    pitch_octaves[pc] = absoct
        else:
            absoct = (ov if ov is not None else 0) + (delta if has_mark else 0)
        prev_pc = pc
        pitches.append((pc, absoct, alt))

    if not pitches: return None

    # Нормализация октав относительно корня
    shift = 0
    if ttag == 'relative' and root:
        rm = re.match(r"^([bcdefga])([\#x_,]*)(.*?)(\'*)(\,*?)$", root, re.I)
        if rm:
            r_pc = rm.group(1).lower()
            rq = len(rm.group(4)); rcm = len(rm.group(5))
            root_delta = rq - rcm
            if r_pc in pitch_octaves:
                orig_oct = pitch_octaves[r_pc]
                # Target: root попадает на MIDI-значение root_delta полутонов выше C4
                # Для простоты: target_mid = 60 + root_delta
                target_oct = (60 + root_delta - note_num(r_pc)) // 12
                shift = target_oct - orig_oct

    final = [(pc, o + shift, a) for pc, o, a in pitches]

    def midi(pc, o, a): return 12 * (o + 1) + note_num(pc) + alter_val(a)
    mn_m = mx_m = mn_i = mx_i = None
    for pc, o, a in final:
        v = midi(pc, o, a)
        if mn_m is None or v < mn_m: mn_m, mn_i = v, (pc, o, a)
        if mx_m is None or v > mx_m: mx_m, mx_i = v, (pc, o, a)
    return {'min': mn_i, 'max': mx_i, 'min_midi': mn_m, 'max_midi': mx_m, 'count': len(pitches)}


def fmt_note(note, oct, alt):
    # LilyPond-стандарт: всегда строчные буквы; октавные штрихи через ' и ,
    s = note.lower() + alt
    if oct > 0:   s += "'" * oct
    elif oct < 0: s += "," * (-oct)
    return s


# ===== Утилиты =====

def strip_comments(text):
    return '\n'.join(ln[:ln.find('%')] if '%' in ln else ln for ln in text.split('\n'))


def find_brace_end(raw, start):
    depth, i = 1, start + 1; ins, sc = False, ''
    while i < len(raw):
        ch = raw[i]
        if ins:
            if ch == '\\': i += 2; continue
            if ch == sc: ins = False
            i += 1; continue
        if ch == '"': ins, sc = True, ch; i += 1; continue
        if ch == '{': depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0: return i
        i += 1
    raise ValueError("Unclosed brace after position %d" % start)


def parse_voice_body(body, ttag='', root=''):
    rests = re.findall(r'\b(?:r|R|s)\b', body.strip())
    notes = re.findall(r'\b[bcdefga][_,#]*\'?\b', body.strip())
    nc, rc = len(notes), len(rests); tot = nc + rc
    pr = calc_range(body, ttag, root)
    cm = re.search(r'\\clef\s+(\w+)', body)
    return {'note_count': nc, 'rest_count': rc, 'total': tot,
            'rest_ratio': round(rc / tot, 3) if tot else 1.0,
            'clef_line': cm.group(1) if cm else None, 'pitch_range': pr}


# ===== Resolve includes =====

INCL_RE = re.compile(r"\\include\s*('(?:[^']+)'" r'|"(?:[^"]+)"' r'|(?!\s*)\S+\s*(?=\s*$))')


def resolve_includes(filepath, visited=None):
    fp = os.path.normpath(os.path.abspath(filepath))
    fd = os.path.dirname(fp)
    if visited is None: visited = set()
    elif fp in visited:
        print(f"  U+26A0 Cyclic include: {os.path.basename(fp)}", file=sys.stderr)
        return ''
    cache = {}

    def load(path, fl):
        ap = os.path.normpath(os.path.abspath(path))
        if ap in cache: return cache[ap]
        if ap in visited: return ''
        try: source = open(ap, encoding='utf-8').read()
        except Exception: return ''
        visited.add(ap); reps = []
        for m in INCL_RE.finditer(source):
            nm = m.group(1).strip("'\"")
            if not nm: continue
            ip = os.path.isabs(nm) and nm or os.path.join(fl, nm)
            if not os.path.isfile(ip): ip = os.path.abspath(nm)
            ef = load(ip, os.path.dirname(os.path.abspath(ip)))
            reps.append((m.start(), m.end(), ef))
        for s, e, t in reversed(reps): source = source[:s] + t + source[e:]
        cache[ap] = source; return source

    return load(fp, fd)


# ===== Основной парсер =====

# Groups: 1=name, 2=\\, 3=mode, 4=root-pitch-with-space, 5=open-brace-pos marker
VOICE_RE = re.compile(
    r'^\s*(\w+)\s*=\s*(?:(\\)(relative|absolute|fixed)\s+)?'
    r'(\S+\s+)?'
    r'(\{)', re.M)

SVC_NAMES = {
    'score', 'header', 'paper', 'layout', 'midi', 'context', 'variable', 'global',
    'fermataoverbarline', 'fermataunderbarline',
    'uppermidiinstrument', 'lowermidiinstrument'}
SVC_PFX = ('outline','mcresc','aftergracefraction','temtomark')
# Также пропускаем переменные-сборки (Music, Midi, TagLine и т.п.)
_SERVICE_COMPOUND = {'music', 'midi', 'tagline'}
NCRX = re.compile(r'^\s*\\\\?new\s+(?:Score|Staff|PianoStaff|Voice|Chord|StaffGroup|TabStaff)\b')
SCORE_RX = re.compile(r'^\s*\\\\?score\b')


def parse_lyvoices(filepath):
    src = resolve_includes(filepath)
    if not src: return []
    blocks = []
    for mt in VOICE_RE.finditer(src):
        vn = mt.group(1)
        if vn.lower() in SVC_NAMES: continue
        if any(vn.lower().startswith(p) for p in SVC_PFX): continue
        # Пропускаем составные имена (inventionEightMusic, tagline, ...)
        parts = re.split(r'[Mm]idi|[Tt]agline|[Mm]usic|[Ss]core|[Cc]ontext', vn)
        if len(parts) > 1 and any(p.lower() in _SERVICE_COMPOUND for p in parts):
            continue
        eq = mt.end() - 1
        after_eq = src[eq:].lstrip()
        # Проверяем, начинается ли блок с \\new или \\score
        # (root уже вырезан из строки при совпадении, поэтому ищем по content за "=")
        raw_after_eq = src[mt.start():].split('=', 1)[-1].lstrip()[:50]
        is_service = NCRX.match(raw_after_eq) or SCORE_RX.match(raw_after_eq)
        if is_service: continue
        tt = mt.group(3) or ''
        root = (mt.group(4) or '').strip()
        bo = mt.end(5) - 1
        try: bc = find_brace_end(src, bo)
        except ValueError: continue
        bs = strip_comments(src[bo + 1:bc])
        info = parse_voice_body(bs, tt, root)
        # Пропускаем блоки без нот (tagline, composer, текстовые вставки и т.п.)
        if info['note_count'] == 0:
            continue
        ln = src[:mt.start()].count('\n') + 1
        blocks.append(VoiceBlock(name=vn, type_tag=tt.strip(), clef_line=info['clef_line'],
                                 note_count=info['note_count'], rest_ratio=info['rest_ratio'],
                                 raw_block=bs, line_number=ln, pitch_range=info.get('pitch_range'),
                                 root_pitch=root))
    return blocks


def print_report(blocks, filepath='', show_range=False):
    sep = '=' * 60
    print(sep)
    print(f"  VOICE BLOCK REPORT --- {filepath or '(stdin)'}")
    print(sep)
    if not blocks:
        print("  >>> Нейтральный: ни один голос не найден."); print(sep); return
    print(f"  Total found: {len(blocks)}\n")
    for b in blocks:
        ts = f"\\{b.type_tag} " if b.type_tag else ""
        cs = f", clef={b.clef_line}" if b.clef_line else ""
        line = f"  {b.name:20s} [{ts.strip():15s}] notes={b.note_count:4d}, rest={b.rest_ratio:.1%}{cs}"
        if show_range and b.pitch_range:
            pr = b.pitch_range; mn, mx = pr['min'], pr['max']
            rs = f"{fmt_note(*mn)} — {fmt_note(*mx)} [{pr['min_midi']} — {pr['max_midi']}]"
            line += f"  |  range: {rs}"
        print(line)
    print(sep)


if __name__ == '__main__':
    paths = sys.argv[1:] or ['includes/invention-no8-F-maj-parts.ily']
    for p in paths:
        if not os.path.isfile(p):
            print(f"File not found: {p}", file=sys.stderr); sys.exit(1)
        bs = parse_lyvoices(p); print_report(bs, p)

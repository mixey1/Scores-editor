#!/usr/bin/env python3
"""gen.py — Универсальный генератор транспонированных партитур."""
import os, sys, re, argparse, subprocess, zipfile
from voice_parser import parse_lyvoices, resolve_includes

DEFAULT_VARIANTS = [
    ('D',  'D major',        r'\transpose f d',    'transposed down a minor third',   'D-dur'),
    ('Db', 'D-flat major',   r'\transpose f df',   'transposed down a major third',   'D-flat-dur'),
    ('E',  'E major',        r'\transpose f e',    'transposed down a semitone',      'E-dur'),
    ('Eb', 'E-flat major',   r'\transpose f ef',   'transposed down a whole tone',    'E-flat-dur'),
    ('B',  'B major',        r"\transpose f' b",   'transposed down a tritone',       'B-dur'),
    ('Bb', 'B-flat major',   r"\transpose f' bf",  'transposed down a perfect fifth', 'B-flat-dur'),
]


# === Немецкая нотация → стандартная LilyPond (a-g + префикс для flat/b) ===
# Немецкая flat: bes/aes/ees/ces/des/es/fes/ges  → bf/af/ef/cf/df/ef/ff/gf
# Немецкая диез: cis/dis/eis/fis/gis/ais/his     → cs/ds/bs/fs/gs/as/h
_NORM_REPLACEMENTS = [
    # Сначала длинные (ees → ef ДО es)
    (re.compile(r'(?<![a-zA-Z])ees(?=[^a-zA-Z]|$)'), 'ef'),
    # Потом остальные flat: aes/bes/ges/fes/des/ces/es
    (re.compile(r'(?<![a-zA-Z])aes(?=[^a-zA-Z]|$)'), 'af'),
    (re.compile(r'(?<![a-zA-Z])bes(?=[^a-zA-Z]|$)'), 'bf'),
    (re.compile(r'(?<![a-zA-Z])ges(?=[^a-zA-Z]|$)'), 'gf'),
    (re.compile(r'(?<![a-zA-Z])fes(?=[^a-zA-Z]|$)'), 'ff'),
    (re.compile(r'(?<![a-zA-Z])des(?=[^a-zA-Z]|$)'), 'df'),
    (re.compile(r'(?<![a-zA-Z])ces(?=[^a-zA-Z]|$)'), 'cf'),
    (re.compile(r'(?<![a-zA-Z])es(?=[^a-zA-Z]|$)'), 'ef'),
    # Диезы (ис): cis→cs, dis→ds, eis→b, fis→fs, gis→gs, ais→as, his→h
    (re.compile(r'(?<![a-zA-Z])eis(?=[^a-zA-Z]|$)'), 'b'),
    (re.compile(r'(?<![a-zA-Z])cis(?=[^a-zA-Z]|$)'), 'cs'),
    (re.compile(r'(?<![a-zA-Z])dis(?=[^a-zA-Z]|$)'), 'ds'),
    (re.compile(r'(?<![a-zA-Z])fis(?=[^a-zA-Z]|$)'), 'fs'),
    (re.compile(r'(?<![a-zA-Z])gis(?=[^a-zA-Z]|$)'), 'gs'),
    (re.compile(r'(?<![a-zA-Z])ais(?=[^a-zA-Z]|$)'), 'as'),
    (re.compile(r'(?<![a-zA-Z])his(?=[^a-zA-Z]|$)'), 'h'),
]


def _normalize_german_names(txt):
    """Заменяет немецкие имена нот (bes/aes/h/es/ees...) на стандартные (bf/af/b/ef)."""
    for pat, repl in _NORM_REPLACEMENTS:
        txt = pat.sub(repl, txt)
    return txt


def transcribe_voice_block(txt, v_name, transpose_cmd):
    """Транспонирует один голосовой блок и нормализует названия нот."""
    # Сначала конвертируем немецкую нотацию в стандартную
    txt = _normalize_german_names(txt)
    patterns = [
        ('%s = \\\\relative\\s+' % v_name, '\\relativ', r'relative'),
        ('%s = \\\\absolute\\s+' % v_name, '\\absolut', r'absolute'),
        ('%s = \\\\fixed\\s+' % v_name, '\\fixe', r'fixed'),
        ('%s = {\\s*' % v_name, '{', ''),
    ]
    for pat, marker, kind in patterns:
        m = re.search(pat, txt)
        if m:
            old_pat = m.group(0)
            if kind == 'relative':
                new_pat = '%s = %s \\relative ' % (v_name, transpose_cmd)
            elif kind == 'absolute':
                new_pat = '%s = %s \\absolute ' % (v_name, transpose_cmd)
            elif kind == 'fixed':
                new_pat = '%s = %s \\fixed ' % (v_name, transpose_cmd)
            else:
                new_pat = '{%s = %s {' % (v_name, transpose_cmd)
            txt = txt.replace(old_pat, new_pat, 1)
            return txt
    print("  ⚠ Warning: Could not find voice block '%s'" % v_name)
    return txt


def extract_header_info(source_text):
    """Извлекает title, composer, subtitle из \\header {...}."""
    info = {'title': None, 'composer': None, 'subtitle': None}
    header_match = re.search(r'\\header\s*{\s*(.*?)\s*}', source_text, re.DOTALL)
    if header_match:
        hc = header_match.group(1)
        tm = re.search(r'title\s*=\s*"([^"]*)"', hc)
        cm = re.search(r'composer\s*=\s*"([^"]*)"', hc)
        sm = re.search(r'subtitle\s*=\s*"([^"]*)"', hc)
        if tm:
            info['title'] = tm.group(1)
        if cm:
            info['composer'] = cm.group(1)
        if sm:
            info['subtitle'] = sm.group(1)
    return info


def clean_original_basename(src_path):
    """Возвращает чистое имя файла без суффикса -parts/-maj, убирая номер инвенции (invention-no8).

    Пример: invention-no8-F-maj-parts -> invention-no8
    """
    file_base = os.path.splitext(os.path.basename(src_path))[0]
    # Убираем суффиксы
    base = file_base.replace('-parts', '').replace('-maj', '').replace('-parts-Eb', '')
    # Убираем номер инвенции для clean_base
    inv_match = re.match(r'(invention-no\d+)', base)
    if inv_match:
        return inv_match.group(1)
    return base


def build_main_file(slug, title_template, sub, voices, src_path):
    """Генерирует содержание основного .ly файла.

    Подход: include транспонированный parts-файл, затем определить score/midi blocks.
    """
    source_text = resolve_includes(src_path) or open(src_path, encoding='utf-8').read()
    header_info = extract_header_info(source_text)

    # Формируем заголовок — используем передаваемую тональность
    if header_info.get('title'):
        title = header_info['title']
    else:
        # Красивое название тональности из аргумента
        title = title_template

    if not header_info.get('composer'):
        header_info['composer'] = "Anonymous"

    lines = []
    lines.append('\\version "2.26.0"')
    lines.append('\\language "english"')
    lines.append('')

    # Динамический путь к header-paper.ily
    src_dir = os.path.dirname(src_path) or '.'
    hdr_candidates = [
        './includes/header-paper.ily',
        os.path.join(src_dir, 'includes', 'header-paper.ily'),
        'includes/header-paper.ily',
    ]
    found_hdr = False
    for c in hdr_candidates:
        if os.path.isfile(c):
            lines.append('\\include "%s"' % c)
            found_hdr = True
            break
    if not found_hdr:
        lines.append('% WARNING: header-paper.ily not found')
    lines.append('')

    # Include транспонированный parts-файл (переменные rightHand/leftHand определены там)
    orig_clean = clean_original_basename(src_path)
    parts_rel = 'includes/%s-%s-parts.ily' % (orig_clean, slug)
    lines.append('\\include "%s"' % parts_rel)
    lines.append('')

    # Определяем opus
    opus_val = None
    opus_match = re.search(r'opus\s*=\s*"([^"]*)"', source_text)
    if opus_match:
        original_opus = opus_match.group(1)
        if slug != 'F':
            opus_val = '%s (transposed to %s)' % (original_opus, title)
        else:
            opus_val = original_opus

    lines.append('\\header {')
    lines.append('  title = "%s"' % title)
    lines.append('  composer = "%s"' % header_info['composer'])
    if header_info.get('subtitle'):
        lines.append('  subtitle = "%s"' % header_info['subtitle'])
    lines.append('}')
    lines.append('')

    music_block = generate_music_block_from_include(voices, opus_val)
    file_base = os.path.splitext(os.path.basename(src_path))[0] + '-' + slug + '-maj'
    midi_block = generate_midi_block_from_include(voices, file_base)
    lines.extend([music_block, '', midi_block])
    return '\n'.join(lines)


def generate_music_block_from_include(voices, opus=None):
    """Генерирует \\score блок с нотами. Переменные правлены из include-parts."""
    lines = []
    lines.append('\\score {')
    lines.append('  \\header {')
    if opus:
        lines.append('    opus = "%s"' % opus)
    lines.append('  }')

    has_bass = any(v.clef_line == 'bass' for v in voices)
    if has_bass and len(voices) >= 2:
        lines.append('  \\new PianoStaff \\with {')
        lines.append('    instrumentName = \\markup \\huge "Score"')
        lines.append('  } <<')
        for v in voices:
            sn = v.name.lower().replace(' ', '')
            cc = '\\clef bass ' if v.clef_line == 'bass' else ''
            lines.append('    \\new Staff = "%s" { %s\\%s }' % (sn, cc, v.name))
        lines.append('  >>')
    elif len(voices) == 1:
        lines.append('  \\new Staff \\with {')
        lines.append('    instrumentName = \\markup \\huge "Solo"')
        lines.append('  } { \\%s }' % voices[0].name)
    else:
        lines.append('  \\new StaffGroup <<')
        for v in voices:
            lines.append('    \\new Staff ' + v.name)
        lines.append('  >>')
    lines.extend(['  \\layout {}', '}'])
    return '\n'.join(lines)


def generate_midi_block_from_include(voices, output_name='output'):
    """Генерирует \\score {...} блок для MIDI-экспорта."""
    lines = []
    lines.append('\\score {')
    lines.append('  \\header {')
    lines.append('    midiOutputFile = "%s"' % output_name)
    lines.append('  }')

    instruments_by_clef = {'bass': '"acoustic bass"', 'default': '"acoustic grand"'}
    if len(voices) >= 2:
        lines.append('  <<')
        for v in voices:
            instr = instruments_by_clef.get(v.clef_line or 'default', '"acoustic grand"')
            lines.append(
                '    \\new Staff = "%s" { \\set Staff.midiInstrument = %s \\%s }'
                % (v.name.lower(), instr, v.name)
            )
        lines.append('  >>')
    else:
        v = voices[0]
        instr = instruments_by_clef.get(v.clef_line or 'default', '"acoustic grand"')
        lines.append(
            '  \\new Staff { \\set Staff.midiInstrument = %s \\%s }' % (instr, v.name)
        )
    lines.extend(['  \\midi {', '    \\tempo 4 = 120', '  }', '}'])
    return '\n'.join(lines)


def process_variant(variant_config, voices, src_path):
    """Обрабатывает одну тональность: транспонирует, сохраняет parts и main."""
    slug, title, transpose_cmd, sub, opus_note = variant_config
    processed_txt = resolve_includes(src_path) or open(src_path, encoding='utf-8').read()

    # Транспонируем каждый голос
    for v in voices:
        processed_txt = transcribe_voice_block(processed_txt, v.name, transpose_cmd)

    # Формируем clean_base из входного файла
    orig_clean = clean_original_basename(src_path)
    clean_base = '%s-%s' % (orig_clean, slug)

    # Заменяем midiOutputFile с жёсткого имени на динамическое
    midi_orig_re = r'midiOutputFile\s*=\s*"[^"]+"'
    mid_match = re.search(midi_orig_re, processed_txt)
    if mid_match:
        processed_txt = processed_txt[:mid_match.start()] + \
                        'midiOutputFile = "%s"' % clean_base + \
                        processed_txt[mid_match.end():]
    else:
        # Если не нашли в файле — добавляем в конец
        processed_txt += '\nmidiOutputFile = "%s"\n' % clean_base

    # Сохраняем партийный файл
    parts_path = 'includes/%s-parts.ily' % clean_base
    with open(parts_path, 'w', encoding='utf-8') as fh:
        fh.write(processed_txt)

    # Генерируем и сохраняем main .ly файл
    main_content = build_main_file(slug, title, sub, voices, src_path)
    main_ly = '%s-maj.ly' % clean_base
    with open(main_ly, 'w', encoding='utf-8') as fh:
        fh.write(main_content)

    print('  ✓ generated: %s (%d voices transposed)' % (slug, len(voices)))
    return True


def parse_args():
    parser = argparse.ArgumentParser(description='Генератор транспонированных партитур.')
    parser.add_argument('input_file', nargs='?', default='includes/invention-no8-F-maj-parts.ily')
    parser.add_argument('--variants', type=str, default='')
    parser.add_argument('--list-voices', action='store_true')
    parser.add_argument('--show-range', action='store_true', help='Показать диапазон (min–max) для каждого голоса')
    return parser.parse_args()


if __name__ == '__main__':
    args = parse_args()
    input_path = args.input_file
    tmp_ly = None

    try:
        if not os.path.isfile(input_path):
            print('❌ Input file not found: ' + input_path, file=sys.stderr)
            sys.exit(1)

        # === MusicXML конвертация ===
        lower_input = input_path.lower()
        if lower_input.endswith('.mxl'):
            # MXL — ZIP архив с XML внутри
            print('🎼 Extracting .mxl archive...')
            try:
                with zipfile.ZipFile(input_path, 'r') as zf:
                    xml_files = [f for f in zf.namelist() if f.lower().endswith('.xml')]
                    if not xml_files:
                        print('❌ No XML files inside .mxl archive', file=sys.stderr)
                        sys.exit(1)
                    
                    # Распаковываем первый XML
                    xml_name = xml_files[0]
                    base_name = os.path.splitext(os.path.basename(input_path))[0]
                    tmp_ly = os.path.join(os.path.dirname(input_path), base_name + '.ly')
                    
                    # Сначала распакуем XML во временную папку
                    import tempfile
                    with tempfile.TemporaryDirectory() as tmpdir:
                        zf.extract(xml_name, tmpdir)
                        xml_path = os.path.join(tmpdir, xml_name)
                        
                        print('  Converting MusicXML → LilyPond via musicxml2ly...')
                        result = subprocess.run(
                            ['musicxml2ly', '-o', tmp_ly, xml_path],
                            capture_output=True, text=True
                        )
                        if result.returncode != 0 or not os.path.isfile(tmp_ly):
                            print('❌ musicxml2ly failed: %s' % result.stderr, file=sys.stderr)
                            sys.exit(1)
                        print('   ✓ converted to temporary file: %s' % tmp_ly)
            except Exception as e:
                print('❌ Failed to process .mxl: %s' % e, file=sys.stderr)
                sys.exit(1)

        elif lower_input.endswith('.xml'):
            # Прямой XML файл — имя темп-файла по оригиналу без суффикса .xml
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            tmp_ly = os.path.join(os.path.dirname(os.path.abspath(input_path)), base_name + '.ly')
            
            print('🎼 Converting MusicXML → LilyPond via musicxml2ly...')
            result = subprocess.run(
                ['musicxml2ly', '-o', tmp_ly, input_path],
                capture_output=True, text=True
            )
            if result.returncode != 0 or not os.path.isfile(tmp_ly):
                print('❌ musicxml2ly failed: %s' % result.stderr, file=sys.stderr)
                sys.exit(1)
            print('   ✓ converted to temporary file: %s' % tmp_ly)

        # Теперь используем (возможно временный) .ly файл
        actual_input = tmp_ly or input_path
        
        voices = parse_lyvoices(actual_input)
        if not voices:
            print('⚠ No voices in %s' % actual_input, file=sys.stderr)
            sys.exit(1)

        print('🎼 Discovered %d voice(s) in %s:' % (len(voices), actual_input))
        for v in voices:
            clef_str = ", clef=%s" % v.clef_line if v.clef_line else ""
            line = '   🎵 %-20s [%-12s] notes=%4d, rest=%.1f%%%s' % (
                v.name, v.type_tag or '(plain)', v.note_count, v.rest_ratio * 100, clef_str
            )
            if args.show_range and v.pitch_range:
                pr = v.pitch_range
                mn, mx = pr['min'], pr['max']
                from voice_parser import fmt_note
                range_str = '%s — %s [%d — %d]' % (
                    fmt_note(*mn), fmt_note(*mx), pr['min_midi'], pr['max_midi']
                )
                line += '  |  range: %s' % range_str
            print(line)

        if args.list_voices:
            print("\n✅ Done.")
            sys.exit(0)

        if args.variants:
            requested_slugs = [s.strip() for s in args.variants.split(',')]
            variants_to_process = [v for v in DEFAULT_VARIANTS if v[0] in requested_slugs]
            if not variants_to_process:
                print('❌ No matching variants', file=sys.stderr)
                sys.exit(1)
        else:
            variants_to_process = DEFAULT_VARIANTS

        print('\n📝 Processing %d variants...\n' % len(variants_to_process))
        success_count = 0
        for variant in variants_to_process:
            try:
                if process_variant(variant, voices, actual_input): success_count += 1
            except Exception as e:
                print('  ✗ Error processing %s: %s' % (variant[0], e))

        print('\n✅ Done. Generated %d/%d variants.\n' % (success_count, len(variants_to_process)))

    finally:
        # Очистка временного .ly файла
        if tmp_ly and os.path.isfile(tmp_ly):
            os.remove(tmp_ly)
            print('🧹 cleaned up temporary file: %s' % os.path.basename(tmp_ly))

def process_variant(variant_config, voices, src_path):
    """Обработка одного варианта транспонирования."""
    slug, title, transpose_cmd, sub, opus_note = variant_config
    
    processed_txt = open(src_path, encoding='utf-8').read()
    
    for v in voices:
        processed_txt = transcribe_voice_block(processed_txt, v.name, transpose_cmd)
    
    file_base = os.path.splitext(os.path.basename(src_path))[0]
    
    # Специальная обработка для инвенций: invention-no8-X-maj -> invention-no8-Y-maj
    inv_match = re.match('(invention-no8)-(.+?)(-parts|-maj)?$', file_base)
    if inv_match and inv_match.group(1) == 'invention-no8':
        clean_base = '%s-%s-maj' % (inv_match.group(1), slug)
    else:
        # Общая логика для других файлов
        clean_base = file_base.replace('-parts', '').replace('-maj', '')
        if not clean_base:
            clean_base = file_base
    
    processed_txt = processed_txt.replace(
        'midiOutputFile = "invention-no8-F-maj"',
        'midiOutputFile = "' + clean_base + '-' + slug + '-maj"'
    )
    processed_txt = processed_txt.replace(
        'opus = "BWV 779"',
        'opus = "BWV 779 (transposed to ' + title + ')"'
    )
    
    parts_path = 'includes/' + clean_base + '-' + slug + '-parts.ily'
    with open(parts_path, 'w', encoding='utf-8') as fh:
        fh.write(processed_txt)
    
    main_ly = clean_base + '.ly'
    main_content = build_main_file(slug, title, sub, voices, src_path, src_path)
    with open(main_ly, 'w', encoding='utf-8') as fh:
        fh.write(main_content)
    
    print('  ✓ generated: ' + slug + ' (' + str(len(voices)) + ' voices transposed)')
    return True

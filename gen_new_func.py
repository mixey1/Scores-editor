def process_variant(variant_config, voices, src_path):
    """Обработка одного варианта транспонирования."""
    slug, title, transpose_cmd, sub, opus_note = variant_config
    
    # Транспонируем все голоса
    processed_txt = open(src_path, encoding='utf-8').read()
    
    for v in voices:
        processed_txt = transcribe_voice_block(processed_txt, v.name, transpose_cmd)
    
    # Обновляем метаданные в parts-file
    file_base = os.path.splitext(os.path.basename(src_path))[0]
    
    # Убираем "-parts" или "-maj" из суффикса для основного .ly названия
    clean_base = file_base.replace('-parts', '')
    if not clean_base or clean_base == file_base:  # если суффикса не было или пусто
        clean_base = file_base.replace('-maj', '')  # invention-no8-C-maj → invention-no8-C
    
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
    
    # Сохраняем parts-file (сохраняем структуру имени для обратной совместимости)
    parts_path = 'includes/' + clean_base + '-' + slug + '-parts.ily'
    with open(parts_path, 'w', encoding='utf-8') as fh:
        fh.write(processed_txt)
    
    # Генерируем main ly-file
    main_ly = clean_base + '-' + slug + '.ly'
    main_content = build_main_file(slug, title, sub, voices, src_path, src_path)
    with open(main_ly, 'w', encoding='utf-8') as fh:
        fh.write(main_content)
    
    print('  ✓ generated: ' + slug + ' (' + str(len(voices)) + ' voices transposed)')
    return True

import os
import re
import json
from deep_translator import GoogleTranslator

ROOT = '.'
FILE_EXTENSIONS = {'.php'}

ATTR_PATTERN = re.compile(r'\b(?:placeholder|aria-label|title|alt|value)\s*=\s*"([^"]+)"')
ATTR_PATTERN_SINGLE = re.compile(r"\b(?:placeholder|aria-label|title|alt|value)\s*=\s*'([^']+)'")
TEXT_PATTERN = re.compile(r'>([^<>]+?)<')
SCRIPT_PATTERN = re.compile(r'<script.*?>.*?</script>', re.S | re.I)
STYLE_PATTERN = re.compile(r'<style.*?>.*?</style>', re.S | re.I)

EXCLUDE_PATTERNS = [
    re.compile(r'https?://', re.I),
    re.compile(r'mailto:', re.I),
    re.compile(r'\b(?:\.php|\.svg|\.jpg|\.jpeg|\.png|\.gif|\.css|\.js)\b', re.I),
    re.compile(r'^[\d\s/\-:,\.]+$'),
    re.compile(r'^\s*[A-Z0-9_\-]+\s*$', re.I),
]


def is_translatable(text: str) -> bool:
    text = text.strip()
    if not text:
        return False
    if not re.search(r'[A-Za-z]', text):
        return False
    for pat in EXCLUDE_PATTERNS:
        if pat.search(text):
            return False
    return True


def extract_strings_from_file(path: str) -> set[str]:
    with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
        data = fh.read()
    data = SCRIPT_PATTERN.sub('', data)
    data = STYLE_PATTERN.sub('', data)
    found = set()
    for matcher in (ATTR_PATTERN, ATTR_PATTERN_SINGLE):
        for match in matcher.findall(data):
            s = match.strip()
            if is_translatable(s):
                found.add(s)
    for match in TEXT_PATTERN.findall(data):
        s = match.strip()
        if is_translatable(s):
            found.add(s)
    return found


def collect_strings() -> list[str]:
    all_strings = set()
    for dirpath, _, files in os.walk(ROOT):
        for file_name in files:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in FILE_EXTENSIONS:
                continue
            path = os.path.join(dirpath, file_name)
            all_strings.update(extract_strings_from_file(path))
    return sorted(all_strings, key=lambda s: -len(s))


def translate_strings(strings: list[str]) -> dict[str, str]:
    translator = GoogleTranslator(source='auto', target='fr')
    translations: dict[str, str] = {}
    chunk_size = 40
    for i in range(0, len(strings), chunk_size):
        chunk = strings[i:i + chunk_size]
        try:
            translated = translator.translate_batch(chunk)
        except Exception as e:
            print('Batch translation failed:', e)
            for item in chunk:
                try:
                    translated_one = translator.translate(item)
                    translated.append(translated_one)
                except Exception as ex:
                    print('Failed to translate:', item, ex)
                    translated.append(item)
        for original, trans in zip(chunk, translated):
            translations[original] = trans
        print(f'Translated {i + len(chunk):,}/{len(strings):,}')
    return translations


def apply_translations(translations: dict[str, str]):
    if not translations:
        print('No translations to apply.')
        return
    sorted_translations = sorted(translations.items(), key=lambda kv: -len(kv[0]))
    for dirpath, _, files in os.walk(ROOT):
        for file_name in files:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in FILE_EXTENSIONS:
                continue
            path = os.path.join(dirpath, file_name)
            with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                content = fh.read()
            original_content = content
            for old, new in sorted_translations:
                if old in content:
                    content = content.replace(old, new)
            if content != original_content:
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(content)
                print('Updated', path)


if __name__ == '__main__':
    print('Collecting strings...')
    strings = collect_strings()
    print(f'Found {len(strings)} unique translatable strings')
    with open('translation_strings.json', 'w', encoding='utf-8') as fh:
        json.dump(strings, fh, indent=2, ensure_ascii=False)
    translations = translate_strings(strings)
    with open('translation_map.json', 'w', encoding='utf-8') as fh:
        json.dump(translations, fh, indent=2, ensure_ascii=False)
    print('Applying translations...')
    apply_translations(translations)
    print('Done.')

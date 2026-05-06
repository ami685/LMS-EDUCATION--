import json
import os
import re
import time
from deep_translator import GoogleTranslator

ROOT = '.'
FILE_EXTENSIONS = {'.php'}
STRINGS_FILE = 'translation_strings.json'
MAP_FILE = 'translation_map.json'

ATTR_PATTERN = re.compile(r"\b(?:placeholder|aria-label|title|alt|value)\s*=\s*['\"]([^'\"]+)['\"]")
TEXT_PATTERN = re.compile(r'>([^<>]+?)<')
SCRIPT_PATTERN = re.compile(r'<script.*?>.*?</script>', re.S | re.I)
STYLE_PATTERN = re.compile(r'<style.*?>.*?</style>', re.S | re.I)

EXCLUDE_PATTERNS = [
    re.compile(r'https?://', re.I),
    re.compile(r'mailto:', re.I),
    re.compile(r'\b(?:\.php|\.svg|\.jpg|\.jpeg|\.png|\.gif|\.css|\.js)\b', re.I),
    re.compile(r'^\s*[A-Z0-9_\-]+\s*$', re.I),
    re.compile(r'^\s*[\d\W]+\s*$'),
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
    for match in ATTR_PATTERN.findall(data):
        if is_translatable(match):
            found.add(match.strip())
    for match in TEXT_PATTERN.findall(data):
        text = match.strip()
        if is_translatable(text):
            found.add(text)
    return found


def collect_strings() -> list[str]:
    if os.path.exists(STRINGS_FILE):
        with open(STRINGS_FILE, 'r', encoding='utf-8') as fh:
            saved = json.load(fh)
            print(f'Loaded {len(saved)} strings from {STRINGS_FILE}')
            return saved

    strings = set()
    for dirpath, _, files in os.walk(ROOT):
        for file_name in files:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in FILE_EXTENSIONS:
                continue
            path = os.path.join(dirpath, file_name)
            strings.update(extract_strings_from_file(path))
    ordered = sorted(strings, key=lambda s: -len(s))
    with open(STRINGS_FILE, 'w', encoding='utf-8') as fh:
        json.dump(ordered, fh, indent=2, ensure_ascii=False)
    print(f'Collected and saved {len(ordered)} strings to {STRINGS_FILE}')
    return ordered


def load_translations() -> dict[str, str]:
    if os.path.exists(MAP_FILE):
        with open(MAP_FILE, 'r', encoding='utf-8') as fh:
            data = json.load(fh)
            print(f'Loaded {len(data)} existing translations from {MAP_FILE}')
            return data
    return {}


def save_translations(translations: dict[str, str]):
    with open(MAP_FILE, 'w', encoding='utf-8') as fh:
        json.dump(translations, fh, indent=2, ensure_ascii=False)


def translate_missing(strings: list[str], existing: dict[str, str]) -> dict[str, str]:
    translator = GoogleTranslator(source='auto', target='fr')
    missing = [s for s in strings if s not in existing]
    print(f'{len(missing)} strings to translate')
    for idx in range(0, len(missing), 50):  # Increased batch size
        chunk = missing[idx: idx + 50]
        translated = []
        try:
            translated = translator.translate_batch(chunk)
        except Exception as e:
            print(f'Batch error at {idx}: {e}')
            for text in chunk:
                try:
                    translated.append(translator.translate(text))
                except Exception as e2:
                    print(f'Individual error for: {text[:60]}... {e2}')
                    translated.append(text)
        for original, translation in zip(chunk, translated):
            existing[original] = translation
        save_translations(existing)
        print(f'Saved translations for {min(idx + 50, len(missing))}/{len(missing)} missing strings')
        time.sleep(0.2)  # Reduced sleep time
    return existing


def apply_translations(translations: dict[str, str]):
    if not translations:
        print('No translations available to apply.')
        return
    sorted_items = sorted(translations.items(), key=lambda item: -len(item[0]))
    updated = 0
    for dirpath, _, files in os.walk(ROOT):
        for file_name in files:
            ext = os.path.splitext(file_name)[1].lower()
            if ext not in FILE_EXTENSIONS:
                continue
            path = os.path.join(dirpath, file_name)
            with open(path, 'r', encoding='utf-8', errors='ignore') as fh:
                content = fh.read()
            original = content
            for old, new in sorted_items:
                if old in content:
                    content = content.replace(old, new)
            if content != original:
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(content)
                updated += 1
                print(f'Updated {path}')
    print(f'Applied translations to {updated} files')


if __name__ == '__main__':
    strings = collect_strings()
    translations = load_translations()
    translations = translate_missing(strings, translations)
    if len(translations) == len(strings):
        print('All strings translated.')
    else:
        print(f'{len(strings) - len(translations)} strings remain untranslated.')
    apply_translations(translations)
    print('Completed.')

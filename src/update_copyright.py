#!/usr/bin/env python3
import os
import re

def update_copyright_in_file(file_path):
    """Update copyright text in a single file"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Pattern to match various copyright formats
        old_pattern = r'Copyrights ©2024 Eduport\. Build by <a href="[^"]*"[^>]*>StackBros</a>'
        new_text = 'Copyrights ©2026 Eduport. Build by <a href="https://www.jabbouramine.cfd" target="_blank" class="text-body">Jabbour Amine</a>'

        # Replace all occurrences
        updated_content = re.sub(old_pattern, new_text, content)

        # Also handle variations without the closing </a> tag or different classes
        old_pattern2 = r'Copyrights ©2024 Eduport\. Build by <a href="[^"]*"[^>]*>StackBros</a>\.?'
        updated_content = re.sub(old_pattern2, new_text, updated_content)

        # Write back if changed
        if updated_content != content:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(updated_content)
            return True
        return False

    except Exception as e:
        print(f"Error processing {file_path}: {e}")
        return False

def main():
    # Get all PHP files that contain the old copyright
    php_files = []
    for root, dirs, files in os.walk('.'):
        for file in files:
            if file.endswith('.php'):
                file_path = os.path.join(root, file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        if 'Copyrights ©2024 Eduport' in f.read():
                            php_files.append(file_path)
                except:
                    pass

    print(f"Found {len(php_files)} PHP files with old copyright text")

    updated_count = 0
    for file_path in php_files:
        if update_copyright_in_file(file_path):
            updated_count += 1
            print(f"Updated: {file_path}")

    print(f"Successfully updated {updated_count} files")

if __name__ == "__main__":
    main()
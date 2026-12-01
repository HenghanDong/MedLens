"""Check public source candidates without opening ignored secrets or printing matches.

This is a small deterministic guard, not an exhaustive credential/history scanner.
"""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = {
    "provider-like secret": re.compile(rb"\bsk-[A-Za-z0-9_-]{24,}\b"),
    "GitHub token": re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{50,})\b"),
    "private key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "AWS access key": re.compile(rb"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
}
BINARY_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.gif', '.pdf', '.pptx', '.mp4', '.webm', '.zip', '.woff', '.woff2'}


def main():
    errors = []
    # Do not open .env. Query only whether git excludes it.
    if subprocess.run(['git', 'check-ignore', '-q', '.env'], cwd=ROOT).returncode != 0:
        errors.append('.env must be excluded by gitignore')
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode().split('\0')
    candidates = subprocess.check_output(['git', 'ls-files', '-c', '-o', '--exclude-standard', '-z'], cwd=ROOT).decode().split('\0')
    for name in sorted(set(tracked + candidates)):
        if not name:
            continue
        path = Path(name)
        if (path.name == '.env' or path.name.startswith('.env.')) and path.name != '.env.example':
            errors.append(f'private environment file is tracked or exposed: {name}')
            continue  # Never inspect its contents.
        if any(part in {'.git', '.venv', '.runtime312', 'node_modules'} for part in path.parts):
            errors.append(f'private/generated directory is included: {name}')
            continue
        absolute = ROOT / path
        if not absolute.is_file() or path.suffix.lower() in BINARY_EXTENSIONS:
            continue
        content = absolute.read_bytes()
        for label, pattern in PATTERNS.items():
            if pattern.search(content):
                errors.append(f'{label} pattern in {name}; value redacted')
    example = ROOT / '.env.example'
    if example.exists():
        for line in example.read_text().splitlines():
            if '=' not in line or line.lstrip().startswith('#'):
                continue
            key, value = line.split('=', 1)
            if any(marker in key.upper() for marker in ('API_KEY', 'TOKEN', 'PASSWORD', 'SECRET')) and value.strip().strip('\"\''):
                errors.append(f'nonempty credential example: {key.strip()} (value redacted)')
    if errors:
        print('\n'.join(errors))
        return 1
    print('Public source check passed: ignored .env; no matching secret patterns in source candidates. Binary assets and git history require separate release review.')
    return 0


if __name__ == '__main__':
    sys.exit(main())

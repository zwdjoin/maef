from pathlib import Path; p=Path('payload.txt').read_text().strip(); expected=__import__('sys').argv[1]; print(f'expected={expected} actual={p}'); raise SystemExit(0 if p==expected else 1)

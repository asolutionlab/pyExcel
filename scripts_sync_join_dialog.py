from pathlib import Path

src = Path('join_query_dialog.py').read_text(encoding='utf-8')
Path('build/lib/join_query_dialog.py').write_text(src, encoding='utf-8')
print('synced build/lib/join_query_dialog.py')

content = open('ingestion/embedder.py').read()
content = content.replace('                    "show_progress_bar": False,\n', '')
open('ingestion/embedder.py', 'w').write(content)
print('Fixed!')

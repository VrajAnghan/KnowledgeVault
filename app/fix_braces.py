import re

path = r'c:\Users\vraja\OneDrive\Desktop\knowledge_vault\app\streamlit_app.py'
content = open(path, 'r', encoding='utf-8').read()

broken_css_start = content.find('[data-testid="stBottom"]')
if broken_css_start != -1:
    style_end = content.find('</style>', broken_css_start)
    broken_css = content[broken_css_start:style_end]
    
    # We must double the braces because this CSS is inside a python f-string
    fixed_css = broken_css.replace('{', '{{').replace('}', '}}')
    
    new_content = content[:broken_css_start] + fixed_css + content[style_end:]
    open(path, 'w', encoding='utf-8').write(new_content)
    print('Fixed CSS braces.')
else:
    print('Broken CSS not found.')

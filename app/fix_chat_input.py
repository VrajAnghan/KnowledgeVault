import re

path = r'c:\Users\vraja\OneDrive\Desktop\knowledge_vault\app\streamlit_app.py'
content = open(path, 'r', encoding='utf-8').read()

style_end = content.find('</style>')
if style_end != -1:
    css = """
.stChatInput, .stChatInput > div, .stChatInputContainer, 
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] > div > div {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}
div[data-testid="stChatInput"] > div > div > div > textarea {
    background: transparent !important;
    color: #E6EAD1 !important;
}
"""
    # Double the braces for f-string injection
    css = css.replace('{', '{{').replace('}', '}}')
    # Remove newlines to avoid markdown parser issues
    css_minified = css.replace('\n', '')
    
    new_content = content[:style_end] + css_minified + '\n' + content[style_end:]
    open(path, 'w', encoding='utf-8').write(new_content)
    print('Added chat input transparency fix.')

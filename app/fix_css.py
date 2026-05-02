import re

path = r'c:\Users\vraja\OneDrive\Desktop\knowledge_vault\app\streamlit_app.py'
content = open(path, 'r', encoding='utf-8').read()

style_end = content.find('</style>')
if style_end != -1:
    css = """
[data-testid="stBottom"],
[data-testid="stBottom"] > div,
[data-testid="stBottomBlockContainer"] {
    background: transparent !important;
    border: none !important;
}
div[data-testid="stChatInput"] {
    background: transparent !important;
    border: none !important;
    border-top: 1px solid #1F2D1F !important;
    padding: 1rem 2rem !important;
}
div[data-testid="stChatInput"] textarea {
    background: transparent !important;
    border: none !important;
    color: #E6EAD1 !important;
    font-size: .95rem !important;
    padding: 0 !important;
    outline: none !important;
    box-shadow: none !important;
}
.stChatInputContainer {
    background: transparent !important;
    border: none !important;
}
"""
    # Remove all newlines from css to prevent markdown parsing issues
    css_minified = css.replace('\n', '')
    new_content = content[:style_end] + css_minified + '\n' + content[style_end:]
    open(path, 'w', encoding='utf-8').write(new_content)
    print('Added comprehensive bottom container CSS.')
else:
    print('Could not find </style> block.')

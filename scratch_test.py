import sys
from pathlib import Path

sys.path.insert(0, r"c:\Users\vraja\OneDrive\Desktop\knowledge_vault")
from ingestion.url_ingestor import fetch_url_text

url = "https://en.wikipedia.org/wiki/Main_Page"
text = fetch_url_text(url)

print("--- EXTRACTED TEXT ---")
print(text)
print("----------------------")

import requests
from bs4 import BeautifulSoup

url = "https://en.wikipedia.org/wiki/Main_Page"
headers = {"User-Agent": "Mozilla/5.0"}
resp = requests.get(url, headers=headers)
soup = BeautifulSoup(resp.text, "html.parser")

for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
    tag.decompose()

elements = soup.find_all(["h1", "h2", "h3", "p", "li"])
text = "\n\n".join(e.get_text(separator=" ", strip=True) for e in elements)

print("--- NEW FALLBACK TEXT ---")
print(text[:1000])
print("...")
if "A train crash near Jakarta" in text:
    print("SUCCESS: Found news items!")
else:
    print("FAILED: Did not find news items.")

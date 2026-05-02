import trafilatura

url = "https://en.wikipedia.org/wiki/Main_Page"
downloaded = trafilatura.fetch_url(url)
text = trafilatura.extract(
    downloaded,
    include_comments=False,
    include_tables=True,
    no_fallback=False,
    favor_recall=True,
)
print("--- TRAFILATURA TEXT ---")
print(text[:1000])
print("...")
if text and "A train crash near Jakarta" in text:
    print("SUCCESS: Found news items!")
else:
    print("FAILED: Did not find news items.")

import streamlit as st
import requests
from bs4 import BeautifulSoup
import pandas as pd
import json


# ----------------------------
# Helper Function
# ----------------------------
def fetch_content(url, elements_to_extract):
    try:
        response = requests.get(
            url, timeout=10, headers={"User-Agent": "Mozilla/5.0"}
        )
        response.raise_for_status()
    except Exception as e:
        return {"URL": url, "Error": str(e)}

    soup = BeautifulSoup(response.text, "html.parser")
    data = {"URL": url}

    # Meta Title
    if "title" in elements_to_extract:
        data["Title"] = soup.title.string.strip() if soup.title else ""

    # Meta Description
    if "description" in elements_to_extract:
        meta_desc = soup.find("meta", attrs={"name": "description"})
        data["Meta Description"] = meta_desc["content"].strip() if meta_desc else ""

    # Headings
    if "headings" in elements_to_extract:
        headings = {}
        for i in range(1, 7):
            tag = f"h{i}"
            tags = [h.get_text(strip=True) for h in soup.find_all(tag)]
            headings[tag.upper()] = tags
        data["Headings"] = json.dumps(headings, ensure_ascii=False)

    # Paragraphs
    if "paragraphs" in elements_to_extract:
        paragraphs = [p.get_text(strip=True) for p in soup.find_all("p")]
        data["Paragraphs"] = " ".join(paragraphs[:10])  # limit to first 10 for readability

    # Schema Markup (Type + Raw JSON)
    if "schema" in elements_to_extract:
        schemas = []
        schema_types = []
        for script in soup.find_all("script", {"type": "application/ld+json"}):
            try:
                schema_json = json.loads(script.string)
                schemas.append(json.dumps(schema_json, ensure_ascii=False, indent=2))

                # Handle both dict and list schema
                if isinstance(schema_json, list):
                    for s in schema_json:
                        schema_types.append(s.get("@type", "Unknown"))
                else:
                    schema_types.append(schema_json.get("@type", "Unknown"))
            except Exception:
                continue

        data["Schema Types"] = ", ".join(set(schema_types))
        data["Schema JSON"] = "\n\n".join(schemas)

    return data


# ----------------------------
# Streamlit UI
# ----------------------------
st.set_page_config(page_title="SEO Content Crawler", page_icon="🔍", layout="wide")
st.title("🔍 SEO Content Crawler")

st.markdown("Enter one or multiple URLs (comma or newline separated) and select what content to fetch:")

# Input URLs
urls_input = st.text_area("Enter URLs:", placeholder="https://example.com\nhttps://example2.com")
urls = [u.strip() for u in urls_input.replace(",", "\n").split("\n") if u.strip()]

# Selection of content to extract
options = ["title", "description", "headings", "paragraphs", "schema"]
elements_to_extract = st.multiselect(
    "Select elements to fetch:", options, default=["title", "description"]
)

# Run crawler
if st.button("Fetch Content") and urls:
    results = []
    progress = st.progress(0)

    for i, url in enumerate(urls):
        results.append(fetch_content(url, elements_to_extract))
        progress.progress((i + 1) / len(urls))

    df = pd.DataFrame(results)
    st.success("✅ Crawling complete!")
    st.dataframe(df, use_container_width=True)

    # Download option
    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Download CSV", csv, "seo_content.csv", "text/csv")


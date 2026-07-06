
# ```python
# ================= IMPORTS =================
import pandas as pd
import numpy as np
import faiss
import os
import re
import json
import random
import markdown

from flask import Flask, render_template, request, jsonify
from sentence_transformers import SentenceTransformer

# 🔥 GEMINI
from google import genai

# NLP
import nltk
from nltk.tokenize import word_tokenize
from nltk.stem import WordNetLemmatizer
from nltk.corpus import stopwords

# ================= NLTK =================
nltk.download('punkt')
nltk.download('wordnet')
nltk.download('stopwords')

# ================= NLP SETUP =================
lemmatizer = WordNetLemmatizer()
stop_words = set(stopwords.words('english'))

# ================= FLASK =================
app = Flask(__name__)

# ================= HUGGINGFACE =================
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

# ================= EMBEDDING MODEL =================
model = SentenceTransformer("all-MiniLM-L6-v2")

# ================= GEMINI =================
# ================= GEMINI =================
# Pull securely from Hugging Face environment variables
api_key_secure = os.environ.get("GEMINI_API_KEY")

client = genai.Client(
    api_key=api_key_secure
)

# ================= NORMALIZE =================
def normalize(text):
    text = str(text).lower().strip()
    text = text.replace("’", "'")
    text = text.replace("'", "")
    text = re.sub(r"[^a-z0-9\s]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text

# ================= PREPROCESS =================
def preprocess(text):

    text = normalize(text)

    tokens = word_tokenize(text)

    tokens = [
        lemmatizer.lemmatize(w)
        for w in tokens
        if w not in stop_words
    ]

    return " ".join(tokens)

# ================= LOAD DATA =================
df = pd.read_excel("rag_dataset.xlsx")

# Clean columns
_df_cols = [c.lower().strip() for c in df.columns]
df.columns = _df_cols

# Normalize category
df['category'] = df['category'].astype(str).str.lower().str.strip()

# Text preprocessing
df["norm_text"] = df["text"].apply(normalize)
df["clean_text"] = df["text"].apply(preprocess)

# ================= LOAD LITERARY DATA =================
with open("riddles.json", "r", encoding="utf-8") as f:
    literary_data = json.load(f)["literary_arts"]

# ================= IMAGE FUNCTION =================
def get_images(folder):

    path = os.path.join("static/images", folder)

    if not os.path.exists(path):
        return []

    return [
        f"/static/images/{folder}/{img}"
        for img in os.listdir(path)
        if img.lower().endswith((".jpg", ".jpeg", ".png"))
    ]

# ================= IMAGE MAP =================
image_map = {
    "tribe": "manobo_tribe",
    "death": "rituals/death",
    "healing": "rituals/healing",
    "wedding": "rituals/wedding",
    "accessories": "visual_arts/accessories",
    "clothing": "visual_arts/clothing",
    "dance": "visual_arts/dance"
}

# ================= CATEGORY MAP =================
category_map = {
    "Dictionary": "dictionary",
    "Culture & Arts": "arts",
    "Traditions & Rituals": "traditions",
    "Social Organization": "social_org_&_customs",
    "Political & Economic": "political_&_economy",
    "History": "all_about_manobo"
}

# ================= HOME =================
@app.route("/")
def home():
    return render_template("index.html")

# ================= CHAT =================
@app.route("/chat", methods=["POST"])
def chat():

    data = request.json

    user_input = data.get("message", "").strip()
    ui_category = data.get("category", "Dictionary")

    target_label = category_map.get(ui_category, "dictionary")

    query_norm = normalize(user_input)
    query_clean = preprocess(user_input)

    # ================= IMAGES =================
    image_urls = []

    if "ritual" in query_norm:

        folders = [
            "rituals/death",
            "rituals/healing",
            "rituals/wedding"
        ]

        for folder in folders:
            image_urls.extend(get_images(folder))

    else:

        for k, folder in image_map.items():

            if k in query_norm:
                image_urls = get_images(folder)
                break

    # ================= LITERARY =================
    literary_text = ""

    if target_label == "arts":

        is_riddle = (
            "riddle" in query_norm or
            "bugtong" in query_norm
        )

        is_proverb = "proverb" in query_norm

        is_song = any(
            w in query_norm
            for w in ["song", "chant", "music"]
        )

        if is_riddle:

            r = random.choice(literary_data["riddles"])

            literary_text += (
                f"<strong>📜 Riddle:</strong><br>"
                f"{r['original']}<br>"
                f"<i>{r['translation']}</i><br><br>"
            )

        if is_proverb:

            p = random.choice(literary_data["proverbs"])

            literary_text += (
                f"<strong>📖 Proverb:</strong><br>"
                f"{p['original']}<br>"
                f"<i>{p['translation']}</i><br><br>"
            )

        if is_song:

            s = random.choice(literary_data["songs"])

            literary_text += (
                f"<strong>🎵 {s['title']}</strong><br>"
                f"{s['lyrics']['original']}<br><br>"
                f"<i>{s['lyrics']['translation']}</i><br><br>"
            )

    # ================= FILTER DATA =================
    filtered_df = df[
        df["category"] == target_label
    ].reset_index(drop=True)

    if filtered_df.empty:

        return jsonify({
            "response": "⚠️ No data available.",
            "images": image_urls
        })

    # ================= KEYWORD SEARCH =================
    keyword_scores = []

    for txt in filtered_df["norm_text"]:

        score = sum(
            1 for w in query_norm.split()
            if w in txt
        )

        keyword_scores.append(score)

    # ================= SEMANTIC SEARCH =================
    texts = filtered_df["clean_text"].tolist()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True
    )

    embeddings = np.array(embeddings).astype("float32")

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    q_vec = model.encode(
        [query_clean],
        normalize_embeddings=True
    )

    q_vec = np.array(q_vec).astype("float32")

    scores, indices = index.search(q_vec, k=5)

    # ================= HYBRID RETRIEVAL =================
    combined = []

    for rank, idx in enumerate(indices[0]):

        if idx < len(filtered_df):

            semantic = float(scores[0][rank])
            keyword = keyword_scores[idx]

            combined_score = (
                (0.6 * semantic) +
                (0.4 * keyword)
            )

            combined.append((combined_score, idx))

    combined.sort(reverse=True)

    top_texts = [
        filtered_df.iloc[idx]["text"]
        for _, idx in combined
    ]

    # ================= CONTEXT =================
    context = "\n".join(top_texts)

    # ================= PROMPT =================
    if target_label == "dictionary":

        prompt = f"""
Provide dictionary-style definitions.

Format:
• term – meaning

Rules:
- Keep entries concise
- Preserve original terms exactly
- Do NOT group entries
- Do NOT add new information

Context:
{context}
"""

    elif target_label == "arts":

        prompt = f"""
Explain the following Manobo cultural items.

Instructions:
- Organize into meaningful groups
- Use bullet points under each group
- Keep bullets concise but informative
- Preserve indigenous terms
- Do NOT add new information

Context:
{context}
"""

    elif target_label == "traditions":

        prompt = f"""
Describe the traditions clearly.

Instructions:
- Use grouped bullet points or short paragraphs
- Keep explanations concise
- Preserve cultural meaning
- Do NOT add new information

Context:
{context}
"""

    else:

        prompt = f"""
Explain the information clearly.

Instructions:
- Use simple structured paragraphs
- Keep it concise and informative
- Do NOT add new information

Context:
{context}
"""

# ================= GEMINI LLM =================
    try:

        # Update model name string to gemini-2.5-flash
        llm_response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        print("RAW RESPONSE:", llm_response)

        generated_text = llm_response.text

        if not generated_text:
            generated_text = "No response generated."

    except Exception as e:

        print("========== GEMINI ERROR ==========")
        print(str(e))
        print("==================================")

        generated_text = "<br>".join(
            [f"• {t}" for t in top_texts]
        )

    # ================= MARKDOWN TO HTML =================
    html_output = markdown.markdown(generated_text)

    # ================= FINAL RESPONSE =================
    final_response = ""

    if literary_text:
        final_response += literary_text + "<hr>"

    final_response += html_output

    return jsonify({
        "response": final_response,
        "images": image_urls
    })

# ================= RUN APP =================
if __name__ == "__main__":
    app.run(debug=True)
# ```


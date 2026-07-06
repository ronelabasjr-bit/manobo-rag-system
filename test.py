from google import genai

client = genai.Client(
    api_key="AIzaSyBnzOlw6Ym8snTzpyxxFm3hedhQBIbPtao"
)

response = client.models.generate_content(
    model="gemini-2.0-flash",
    contents="hello"
)

print(response.text)
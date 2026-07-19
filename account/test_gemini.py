from google import genai

client = genai.Client(api_key="YOUR_API_KEY_HERE")

response = client.models.generate_content(
    model="gemini-1.5-flash",
    contents="Python কী?"
)

print("TEXT:", response.text)

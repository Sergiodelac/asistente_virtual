import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('DEEPSEEK_API_KEY')
print(f"🔑 API Key cargada: {api_key}")
print(f"📏 Longitud: {len(api_key) if api_key else 0}")

if api_key and api_key.startswith('sk-') and len(api_key) > 10:
    print("✅ Formato de API Key parece correcto")
else:
    print("❌ Problema con la API Key")
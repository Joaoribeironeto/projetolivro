import os
import google.generativeai as genai
from dotenv import load_dotenv

# Carrega a chave de API do arquivo .env
load_dotenv()

try:
    # Configura a API
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("API Key não encontrada no arquivo .env")
    
    genai.configure(api_key=api_key)

    print("Buscando modelos disponíveis para sua chave de API...")
    print("-" * 50)

    # Lista todos os modelos disponíveis
    for model in genai.list_models():
        # A mensagem de erro menciona 'generateContent', então vamos verificar quais modelos suportam isso
        if 'generateContent' in model.supported_generation_methods:
            print(f"Nome do Modelo: {model.name}")

    print("-" * 50)
    print("Copie um dos nomes de modelo acima e cole no seu arquivo main.py")

except Exception as e:
    print(f"\nOcorreu um erro ao tentar listar os modelos: {e}")
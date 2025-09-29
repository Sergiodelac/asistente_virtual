import requests
import json
import os
from dotenv import load_dotenv

load_dotenv()

class DeepSeekIntegration:
    def __init__(self):
        self.api_key = os.getenv('DEEPSEEK_API_KEY', '').strip()
        self.base_url = "https://api.deepseek.com/v1/chat/completions"
        self.available = self._validate_api_key()
    
    def _validate_api_key(self):
        """Valida que la API key tenga formato correcto"""
        if not self.api_key:
            print("❌ No se encontró DEEPSEEK_API_KEY en .env")
            return False
        
        if not self.api_key.startswith('sk-'):
            print(f"❌ Formato de API Key incorrecto: {self.api_key[:10]}...")
            return False
        
        if len(self.api_key) < 20:
            print("❌ API Key demasiado corta")
            return False
        
        print(f"✅ API Key configurada correctamente: {self.api_key[:10]}...")
        return True
    
    def ask_question(self, question, context=None):
        """Hace una pregunta a DeepSeek API con mejor manejo de errores"""
        if not self.available:
            return self._get_fallback_response(question, "DeepSeek no configurado correctamente")
        
        print(f"🤖 Enviando pregunta a DeepSeek: {question[:50]}...")
        
        try:
            messages = []
            
            if context:
                messages.append({
                    "role": "system",
                    "content": f"Contexto del usuario: {context}\n\nResponde basándote en este contexto cuando sea relevante. Sé conciso y útil."
                })
            
            messages.append({
                "role": "user", 
                "content": question
            })
            
            headers = {
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}"
            }
            
            data = {
                "model": "deepseek-chat",
                "messages": messages,
                "stream": False,
                "max_tokens": 800,
                "temperature": 0.7
            }
            
            print("🌐 Conectando con DeepSeek API...")
            response = requests.post(self.base_url, headers=headers, json=data, timeout=45)
            
            # Manejar diferentes códigos de estado
            if response.status_code == 200:
                result = response.json()
                answer = result['choices'][0]['message']['content']
                print("✅ Respuesta recibida de DeepSeek")
                return answer
                
            elif response.status_code == 401:
                error_msg = "❌ Error de autenticación: API Key inválida o expirada"
                print(error_msg)
                return self._get_fallback_response(question, error_msg)
                
            elif response.status_code == 402:
                error_msg = "❌ DeepSeek requiere configuración de pago. Usando modo local..."
                print(error_msg)
                return self._get_fallback_response(question, error_msg)
                
            elif response.status_code == 429:
                error_msg = "❌ Límite de tasa excedido. Demasiadas solicitudes."
                print(error_msg)
                return self._get_fallback_response(question, error_msg)
                
            else:
                error_msg = f"❌ Error HTTP {response.status_code}: {response.text}"
                print(error_msg)
                return self._get_fallback_response(question, error_msg)
            
        except requests.exceptions.Timeout:
            error_msg = "⏰ Timeout: DeepSeek no respondió a tiempo"
            print(error_msg)
            return self._get_fallback_response(question, error_msg)
            
        except requests.exceptions.ConnectionError:
            error_msg = "🌐 Error de conexión: No se pudo conectar con DeepSeek"
            print(error_msg)
            return self._get_fallback_response(question, error_msg)
            
        except Exception as e:
            error_msg = f"❌ Error inesperado: {str(e)}"
            print(error_msg)
            return self._get_fallback_response(question, error_msg)
    
    def _get_fallback_response(self, question, error_info=""):
        """Respuesta de fallback cuando DeepSeek no está disponible"""
        question_lower = question.lower()
        
        # Respuestas predefinidas para preguntas comunes
        if any(word in question_lower for word in ['ciberseguridad', 'cybersecurity', 'seguridad']):
            return self._get_cybersecurity_info(error_info)
        
        elif any(word in question_lower for word in ['archivo', 'buscar', 'encontrar', 'documento']):
            return f"""{error_info if error_info else '🤖 Modo local activado'}

📁 **Para buscar archivos:**
1. Usa la **búsqueda principal** para encontrar por nombre
2. Usa **Buscar en Contenido** para buscar texto dentro de archivos
3. Usa los **filtros** para refinar tu búsqueda

💡 **Tip:** Puedes buscar por tipo (archivos/carpetas) y por extensión."""
        
        elif any(word in question_lower for word in ['comando', 'terminal', 'bash', 'linux']):
            return f"""{error_info if error_info else '🤖 Asistente local'}

💻 **Comandos útiles en Linux:**
• `find ~ -name "*.pdf"` - Buscar archivos PDF
• `grep -r "texto" ~/Documents` - Buscar texto en archivos
• `df -h` - Ver espacio en disco
• `ls -la` - Listar archivos detalladamente"""
        
        else:
            return f"""{error_info if error_info else '🤖 Asistente local'}

Has preguntado: **"{question}"**

🔍 **Puedo ayudarte con:**
• Búsqueda de archivos y carpetas
• Información del sistema
• Preguntas sobre Linux
• Conceptos de ciberseguridad

💡 **Sugerencia:** Usa las funciones específicas de búsqueda para encontrar archivos rápidamente."""
    
    def _get_cybersecurity_info(self, error_info=""):
        return f"""{error_info if error_info else '🔐 **Ciberseguridad**'}

**¿Qué es la Ciberseguridad?**
Es la práctica de proteger sistemas, redes y datos de ataques digitales.

**Principales áreas:**
1. **Seguridad de redes** - Protección de infraestructura
2. **Seguridad de aplicaciones** - Software seguro
3. **Seguridad de información** - Protección de datos
4. **Recuperación ante desastres** - Planes de contingencia

**Para tu sistema Zorin Linux:**
• Mantén el sistema actualizado: `sudo apt update && sudo apt upgrade`
• Usa contraseñas seguras
• Haz backups regulares
• Sé cauteloso con archivos descargados

**Amenazas comunes:** Malware, Phishing, Ataques DDoS"""

    def get_system_info_context(self):
        """Proporciona contexto del sistema para DeepSeek"""
        import platform
        import subprocess
        
        try:
            system_info = {
                "sistema_operativo": platform.system(),
                "version_os": platform.release(),
                "python_version": platform.python_version(),
                "usuario": os.getenv('USER', 'Desconocido'),
                "directorio_home": os.path.expanduser("~")
            }
            
            return f"Usuario buscando archivos en sistema: {system_info}"
            
        except Exception as e:
            return f"Sistema Linux: {str(e)}"

# Instancia global
deepseek_client = DeepSeekIntegration()
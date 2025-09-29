import os
import PyPDF2
import docx
from whoosh import index
from whoosh.fields import Schema, TEXT, ID
from whoosh.qparser import QueryParser
import chardet

class ContentSearch:
    def __init__(self, index_dir="content_index"):
        self.index_dir = index_dir
        self.schema = Schema(
            path=ID(stored=True, unique=True),
            name=TEXT(stored=True),
            content=TEXT(stored=True),
            type=TEXT(stored=True)
        )
        self.setup_index()
    
    def setup_index(self):
        if not os.path.exists(self.index_dir):
            os.mkdir(self.index_dir)
            self.ix = index.create_in(self.index_dir, self.schema)
        else:
            try:
                self.ix = index.open_dir(self.index_dir)
            except:
                os.makedirs(self.index_dir, exist_ok=True)
                self.ix = index.create_in(self.index_dir, self.schema)
    
    def extract_text_content(self, file_path):
        """Extrae texto de diferentes tipos de archivos"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        try:
            if file_ext == '.pdf':
                return self.extract_pdf_text(file_path)
            elif file_ext in ['.docx', '.doc']:
                return self.extract_docx_text(file_path)
            elif file_ext in ['.txt', '.py', '.js', '.html', '.css', '.json', '.xml', '.md']:
                return self.extract_plain_text(file_path)
            else:
                return ""  # No extraer contenido de otros tipos por ahora
        except Exception as e:
            print(f"Error extrayendo contenido de {file_path}: {e}")
            return ""
    
    def extract_pdf_text(self, file_path):
        """Extrae texto de archivos PDF"""
        try:
            with open(file_path, 'rb') as file:
                reader = PyPDF2.PdfReader(file)
                text = ""
                for page in reader.pages:
                    text += page.extract_text() + "\n"
                return text.strip()
        except Exception as e:
            print(f"Error leyendo PDF {file_path}: {e}")
            return ""
    
    def extract_docx_text(self, file_path):
        """Extrae texto de archivos Word"""
        try:
            doc = docx.Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\n"
            return text.strip()
        except Exception as e:
            print(f"Error leyendo DOCX {file_path}: {e}")
            return ""
    
    def extract_plain_text(self, file_path):
        """Extrae texto de archivos de texto plano"""
        try:
            # Detectar encoding
            with open(file_path, 'rb') as file:
                raw_data = file.read()
                encoding = chardet.detect(raw_data)['encoding'] or 'utf-8'
            
            # Leer con encoding detectado
            with open(file_path, 'r', encoding=encoding, errors='ignore') as file:
                return file.read().strip()
        except Exception as e:
            print(f"Error leyendo texto {file_path}: {e}")
            return ""
    
    def index_content_files(self, start_path="~"):
        """Indexa el contenido de archivos de texto"""
        start_path = os.path.expanduser(start_path)
        writer = self.ix.writer()
        
        indexed_count = 0
        print(f"Indexando contenido de archivos en: {start_path}")
        
        # Extensiones de archivos que podemos indexar
        text_extensions = {'.txt', '.pdf', '.docx', '.doc', '.py', '.js', '.html', 
                          '.css', '.json', '.xml', '.md', '.csv', '.log'}
        
        try:
            for root, dirs, files in os.walk(start_path):
                # Excluir directorios del sistema
                dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ['tmp', 'proc', 'sys', 'dev']]
                
                for file in files:
                    file_path = os.path.join(root, file)
                    file_ext = os.path.splitext(file_path)[1].lower()
                    
                    if file_ext in text_extensions:
                        try:
                            content = self.extract_text_content(file_path)
                            if content and len(content) > 10:  # Solo indexar si tiene contenido significativo
                                writer.add_document(
                                    path=file_path,
                                    name=file,
                                    content=content,
                                    type=file_ext[1:]  # Remover el punto
                                )
                                indexed_count += 1
                                
                                if indexed_count % 50 == 0:
                                    print(f"Indexado contenido de {indexed_count} archivos...")
                                    
                        except Exception as e:
                            continue
            
            writer.commit()
            print(f"✅ Indexación de contenido completada. Total: {indexed_count} archivos")
            
        except Exception as e:
            print(f"❌ Error durante la indexación de contenido: {e}")
    
    def search_content(self, query_text, max_results=10):
        """Busca en el contenido de los archivos"""
        results = []
        try:
            with self.ix.searcher() as searcher:
                query = QueryParser("content", self.ix.schema).parse(query_text)
                hits = searcher.search(query, limit=max_results)
                
                for hit in hits:
                    # Obtener fragmento de texto alrededor del match
                    content_preview = hit['content'][:200] + "..." if len(hit['content']) > 200 else hit['content']
                    
                    results.append({
                        'path': hit['path'],
                        'name': hit['name'],
                        'type': hit['type'],
                        'content_preview': content_preview,
                        'score': f"{hit.score:.2f}"
                    })
        except Exception as e:
            print(f"Error en búsqueda de contenido: {e}")
        
        return results
    
    def search_in_file(self, file_path, search_term):
        """Busca un término específico en un archivo"""
        try:
            content = self.extract_text_content(file_path)
            if search_term.lower() in content.lower():
                # Encontrar la posición del término
                index_pos = content.lower().find(search_term.lower())
                start = max(0, index_pos - 50)
                end = min(len(content), index_pos + len(search_term) + 50)
                preview = content[start:end]
                
                return {
                    'found': True,
                    'preview': f"...{preview}...",
                    'position': index_pos
                }
            return {'found': False}
        except Exception as e:
            return {'found': False, 'error': str(e)}

# Instancia global
content_search = ContentSearch()
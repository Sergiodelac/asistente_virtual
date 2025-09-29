import os
import fnmatch
from whoosh import index
from whoosh.fields import Schema, TEXT, ID
from whoosh.qparser import QueryParser
import json
from pathlib import Path
from content_search import content_search

class FileSearchEngine:
    
    def __init__(self, index_dir="indexdir"):
        self.index_dir = index_dir
        # Agregar campo type para diferenciar archivos de carpetas
        self.schema = Schema(
            path=ID(stored=True, unique=True),
            name=TEXT(stored=True),
            content=TEXT(stored=True),
            folder=TEXT(stored=True),
            type=TEXT(stored=True),  # 'file' o 'folder'
            size=TEXT(stored=True)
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
    
    def should_index(self, path):
        """Determina si un archivo/carpeta debería ser indexado"""
        exclude_dirs = {'.', '__pycache__', 'node_modules', 'tmp', 'temp', 'cache', 'Trash', '.trash'}
        exclude_extensions = {'.tmp', '.log', '.cache', '.swp', '.swo'}
        
        path_obj = Path(path)
        if path_obj.name.startswith('.'):
            return False
        if path_obj.suffix.lower() in exclude_extensions:
            return False
        if any(part in exclude_dirs for part in path_obj.parts):
            return False
            
        return True
    
    
    def index_files(self, start_path="~"):
        """Indexa archivos Y carpetas comenzando desde start_path"""
        start_path = os.path.expanduser(start_path)
        writer = self.ix.writer()
        
        indexed_count = 0
        folder_count = 0
        print(f"Comenzando indexación en: {start_path}")
        
        try:
            for root, dirs, files in os.walk(start_path):
                # Primero indexar la carpeta actual (si no es el root)
                if root != start_path and self.should_index(root):
                    try:
                        parent_folder = os.path.basename(os.path.dirname(root))
                        writer.add_document(
                            path=root,
                            name=os.path.basename(root),
                            content="",
                            folder=parent_folder,
                            type="folder",
                            size=self.format_size(0)  # Las carpetas tamaño 0 por ahora
                        )
                        folder_count += 1
                        if folder_count % 50 == 0:
                            print(f"Indexadas {folder_count} carpetas...")
                    except Exception as e:
                        pass
                
                # Indexar archivos en la carpeta actual
                for file in files:
                    file_path = os.path.join(root, file)
                    
                    if self.should_index(file_path):
                        try:
                            folder_name = os.path.basename(root)
                            file_size = os.path.getsize(file_path)
                            writer.add_document(
                                path=file_path,
                                name=file,
                                content="",
                                folder=folder_name,
                                type="file",
                                size=self.format_size(file_size)
                            )
                            indexed_count += 1
                            if indexed_count % 100 == 0:
                                print(f"Indexados {indexed_count} archivos...")
                        except Exception as e:
                            continue
            
            writer.commit()
            print(f"✅ Indexación completada. Total: {indexed_count} archivos, {folder_count} carpetas")
            
        except Exception as e:
            print(f"❌ Error durante la indexación: {e}")
    
    def search_files_and_folders(self, query_text, max_results=25):
        """Busca archivos Y carpetas por nombre"""
        results = []
        try:
            with self.ix.searcher() as searcher:
                # Buscar en nombre para ambos tipos
                query = QueryParser("name", self.ix.schema).parse(query_text)
                hits = searcher.search(query, limit=max_results)
                
                for hit in hits:
                    results.append({
                        'path': hit['path'],
                        'name': hit['name'],
                        'folder': hit['folder'],
                        'type': hit['type'],
                        'size': hit['size'],
                        'score': f"{hit.score:.2f}"
                    })
        except Exception as e:
            print(f"Error en búsqueda con Whoosh: {e}")
        
        return results
    
    def find_exact(self, name, search_type="both", max_results=15):
        """Búsqueda exacta por nombre"""
        matches = []
        search_dirs = [
            os.path.expanduser("~"),
            os.path.expanduser("~/Documents"),
            os.path.expanduser("~/Downloads"),
            os.path.expanduser("~/Desktop"),
            os.path.expanduser("~/Pictures"),
            os.path.expanduser("~/Music"),
            os.path.expanduser("~/Videos")
        ]
        
        for search_dir in search_dirs:
            if not os.path.exists(search_dir):
                continue
                
            try:
                for root, dirs, files in os.walk(search_dir):
                    # Limitar profundidad para mejor performance
                    if root.count(os.sep) - search_dir.count(os.sep) > 3:
                        dirs[:] = []
                        continue
                    
                    # Buscar carpetas
                    if search_type in ["both", "folder"]:
                        for dir_name in dirs:
                            if name.lower() in dir_name.lower():
                                full_path = os.path.join(root, dir_name)
                                matches.append({
                                    'path': full_path,
                                    'name': dir_name,
                                    'folder': os.path.basename(root),
                                    'type': 'folder',
                                    'size': self.get_folder_size(full_path),
                                    'score': '1.00'
                                })
                    
                    # Buscar archivos
                    if search_type in ["both", "file"]:
                        for file in files:
                            if name.lower() in file.lower():
                                full_path = os.path.join(root, file)
                                matches.append({
                                    'path': full_path,
                                    'name': file,
                                    'folder': os.path.basename(root),
                                    'type': 'file',
                                    'size': self.get_file_info(full_path)['size'],
                                    'score': '1.00'
                                })
                    
                    if len(matches) >= max_results:
                        break
                        
            except Exception as e:
                continue
                
        return matches[:max_results]
    
    def get_folder_size(self, folder_path):
        """Calcula el tamaño de una carpeta"""
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(folder_path):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    try:
                        total_size += os.path.getsize(fp)
                    except:
                        continue
            return self.format_size(total_size)
        except:
            return "Calculando..."
    
    def get_file_info(self, file_path):
        """Obtiene información detallada del archivo"""
        try:
            stat = os.stat(file_path)
            return {
                'size': self.format_size(stat.st_size),
                'modified': stat.st_mtime,
                'type': self.get_file_type(file_path)
            }
        except:
            return {'size': 'Desconocido', 'modified': 0, 'type': 'Desconocido'}
    
    def format_size(self, size_bytes):
        """Formatea el tamaño del archivo/carpeta"""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names)-1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def get_file_type(self, file_path):
        """Determina el tipo de archivo"""
        if os.path.isdir(file_path):
            return "Carpeta"
        
        ext = os.path.splitext(file_path)[1].lower()
        type_map = {
            '.pdf': 'Documento PDF',
            '.doc': 'Documento Word',
            '.docx': 'Documento Word',
            '.txt': 'Archivo de texto',
            '.jpg': 'Imagen JPEG',
            '.jpeg': 'Imagen JPEG',
            '.png': 'Imagen PNG',
            '.gif': 'Imagen GIF',
            '.mp3': 'Audio MP3',
            '.mp4': 'Video MP4',
            '.zip': 'Archivo comprimido',
            '.rar': 'Archivo comprimido',
            '.tar': 'Archivo comprimido',
            '.gz': 'Archivo comprimido',
            '.py': 'Script Python',
            '.html': 'Página Web',
            '.css': 'Hoja de estilos',
            '.js': 'JavaScript',
            '.json': 'Archivo JSON'
        }
        return type_map.get(ext, 'Archivo')
    def search_in_content(self, query_text, max_results=10):
     """Busca en el contenido de los archivos"""
     return content_search.search_content(query_text, max_results)
    

# Instancia global
search_engine = FileSearchEngine()
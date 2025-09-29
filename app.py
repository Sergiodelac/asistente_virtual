from flask import Flask, render_template, request, jsonify
from search_engine import search_engine
import os
import subprocess
import platform
from deepseek_integration import deepseek_client
from content_search import content_search

app = Flask(__name__)

# Inicializar el índice al iniciar la aplicación
print("🚀 Iniciando Asistente Virtual...")
print("📁 Indexando archivos y carpetas (esto puede tomar unos minutos)...")
search_engine.index_files("~")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search_files():
    data = request.get_json()
    query = data.get('query', '').strip()
    search_type = data.get('type', 'both')  # 'both', 'file', 'folder'
    
    if not query:
        return jsonify({'error': 'Por favor ingresa un término de búsqueda'})
    
    print(f"🔍 Buscando: {query} (tipo: {search_type})")
    
    # Primero intentar búsqueda con Whoosh
    results = search_engine.search_files_and_folders(query)
    
    # Filtrar por tipo si es necesario
    if search_type != 'both':
        results = [r for r in results if r['type'] == search_type]
    
    # Si no hay resultados, usar búsqueda simple
    if not results:
        results = search_engine.find_exact(query, search_type)
    
    # Agregar información adicional a los resultados
    for result in results:
        if result['type'] == 'file':
            file_info = search_engine.get_file_info(result['path'])
            result.update(file_info)
        else:
            result['type'] = 'Carpeta'
    
    return jsonify({
        'results': results,
        'count': len(results),
        'query': query,
        'search_type': search_type
    })

@app.route('/search/advanced', methods=['POST'])
def search_advanced():
    """Búsqueda avanzada con filtros"""
    data = request.get_json()
    query = data.get('query', '').strip()
    search_type = data.get('type', 'both')
    file_ext = data.get('extension', '')
    
    if not query and not file_ext:
        return jsonify({'error': 'Por favor ingresa un término de búsqueda o extensión'})
    
    # Buscar con Whoosh primero
    if query:
        results = search_engine.search_files_and_folders(query)
    else:
        results = []
    
    # Filtrar por tipo
    if search_type != 'both':
        results = [r for r in results if r['type'] == search_type]
    
    # Filtrar por extensión si se especifica
    if file_ext:
        if not file_ext.startswith('.'):
            file_ext = '.' + file_ext
        results = [r for r in results if r['path'].lower().endswith(file_ext.lower())]
    
    # Si no hay resultados, usar búsqueda simple
    if not results and query:
        results = search_engine.find_exact(query, search_type)
    
    return jsonify({
        'results': results,
        'count': len(results),
        'query': query,
        'search_type': search_type
    })

@app.route('/open/file', methods=['POST'])
def open_file():
    data = request.get_json()
    file_path = data.get('path', '')
    
    if not file_path or not os.path.exists(file_path):
        return jsonify({'status': 'error', 'message': 'Archivo no encontrado'})
    
    try:
        # Abrir archivo con aplicación por defecto
        if platform.system() == 'Linux':
            subprocess.Popen(['xdg-open', file_path])
        elif platform.system() == 'Darwin':  # macOS
            subprocess.Popen(['open', file_path])
        elif platform.system() == 'Windows':
            os.startfile(file_path)
        
        file_type = "Archivo" if os.path.isfile(file_path) else "Carpeta"
        return jsonify({
            'status': 'success', 
            'message': f'{file_type} abierto: {os.path.basename(file_path)}'
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Error al abrir: {str(e)}'})

@app.route('/open/folder', methods=['POST'])
def open_folder():
    data = request.get_json()
    folder_path = data.get('path', '')
    
    if not folder_path:
        return jsonify({'status': 'error', 'message': 'Ruta no especificada'})
    
    # Si es un archivo, obtener su directorio padre
    if os.path.isfile(folder_path):
        folder_path = os.path.dirname(folder_path)
    
    if not os.path.exists(folder_path):
        return jsonify({'status': 'error', 'message': 'Directorio no encontrado'})
    
    try:
        if platform.system() == 'Linux':
            subprocess.Popen(['xdg-open', folder_path])
        elif platform.system() == 'Darwin':
            subprocess.Popen(['open', folder_path])
        elif platform.system() == 'Windows':
            subprocess.Popen(['explorer', folder_path])
        
        return jsonify({
            'status': 'success', 
            'message': f'Directorio abierto: {folder_path}'
        })
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Error al abrir directorio: {str(e)}'})

@app.route('/folder/contents', methods=['POST'])
def folder_contents():
    """Obtiene el contenido de una carpeta"""
    data = request.get_json()
    folder_path = data.get('path', '')
    
    if not folder_path or not os.path.isdir(folder_path):
        return jsonify({'error': 'Carpeta no válida'})
    
    try:
        contents = []
        for item in os.listdir(folder_path):
            item_path = os.path.join(folder_path, item)
            item_type = 'folder' if os.path.isdir(item_path) else 'file'
            size = search_engine.get_folder_size(item_path) if item_type == 'folder' else search_engine.get_file_info(item_path)['size']
            
            contents.append({
                'name': item,
                'path': item_path,
                'type': item_type,
                'size': size
            })
        
        return jsonify({
            'contents': contents,
            'folder': os.path.basename(folder_path),
            'path': folder_path,
            'count': len(contents)
        })
    except Exception as e:
        return jsonify({'error': f'Error leyendo carpeta: {str(e)}'})

@app.route('/system/info', methods=['GET'])
def system_info():
    """Proporciona información del sistema"""
    try:
        home = os.path.expanduser("~")
        user = os.getenv('USER') or os.getenv('USERNAME')
        
        # Información de disco
        disk_info = ""
        try:
            result = subprocess.check_output(['df', '-h', home], stderr=subprocess.STDOUT)
            disk_info = result.decode('utf-8').split('\n')[1] if result else "No disponible"
        except:
            disk_info = "No disponible"
        
        # Número de archivos indexados (aproximado)
        indexed_files = "Calculando..."
        indexed_folders = "Calculando..."
        try:
            with search_engine.ix.searcher() as searcher:
                total = searcher.doc_count()
                # Estimación - en una implementación real llevarías contadores separados
                indexed_files = str(total)  # Esto es total de ambos
                indexed_folders = "Incluidos"  # Para simplificar
        except:
            indexed_files = "No disponible"
            indexed_folders = "No disponible"
        
        return jsonify({
            'home_directory': home,
            'user': user,
            'disk_usage': disk_info,
            'indexed_files': indexed_files,
            'indexed_folders': indexed_folders,
            'platform': platform.system(),
            'python_version': platform.python_version()
        })
    except Exception as e:
        return jsonify({'error': f'Error obteniendo información: {str(e)}'})

@app.route('/reindex', methods=['POST'])
def reindex_files():
    """Reindexa todos los archivos y carpetas"""
    try:
        search_engine.index_files("~")
        return jsonify({'status': 'success', 'message': 'Reindexación completada'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Error en reindexación: {str(e)}'})
    
@app.route('/chat/deepseek', methods=['POST'])
def chat_deepseek():
    """Chat con DeepSeek"""
    data = request.get_json()
    question = data.get('question', '').strip()
    
    if not question:
        return jsonify({'error': 'Pregunta vacía'})
    
    print(f"🤖 Pregunta para DeepSeek: {question}")
    
    # Obtener contexto del sistema
    system_context = deepseek_client.get_system_info_context()
    
    try:
        answer = deepseek_client.ask_question(question, system_context)
        return jsonify({
            'answer': answer,
            'question': question,
            'model': 'DeepSeek'
        })
    except Exception as e:
        return jsonify({'error': f'Error con DeepSeek: {str(e)}'})

@app.route('/search/content', methods=['POST'])
def search_content():
    """Busca en el contenido de los archivos"""
    data = request.get_json()
    query = data.get('query', '').strip()
    
    if not query:
        return jsonify({'error': 'Query vacía'})
    
    print(f"🔍 Buscando en contenido: {query}")
    
    try:
        results = content_search.search_content(query)
        
        # Agregar información adicional
        for result in results:
            file_info = search_engine.get_file_info(result['path'])
            result.update(file_info)
        
        return jsonify({
            'results': results,
            'count': len(results),
            'query': query,
            'search_type': 'content'
        })
    except Exception as e:
        return jsonify({'error': f'Error en búsqueda de contenido: {str(e)}'})

@app.route('/file/preview', methods=['POST'])
def file_preview():
    """Obtiene una vista previa del contenido del archivo"""
    data = request.get_json()
    file_path = data.get('path', '')
    
    if not file_path or not os.path.exists(file_path):
        return jsonify({'error': 'Archivo no encontrado'})
    
    try:
        content = content_search.extract_text_content(file_path)
        preview = content[:500] + "..." if len(content) > 500 else content
        
        return jsonify({
            'preview': preview,
            'full_content': content if len(content) <= 1000 else None,
            'file_size': len(content),
            'has_more': len(content) > 1000
        })
    except Exception as e:
        return jsonify({'error': f'Error leyendo archivo: {str(e)}'})

@app.route('/index/content', methods=['POST'])
def index_content():
    """Reindexa el contenido de los archivos"""
    try:
        content_search.index_content_files("~")
        return jsonify({'status': 'success', 'message': 'Indexación de contenido completada'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': f'Error en indexación de contenido: {str(e)}'})

if __name__ == '__main__':
    print("✅ Asistente listo!")
    print("🌐 Abre http://localhost:5000 en tu navegador")
    app.run(debug=True, host='0.0.0.0', port=5000)
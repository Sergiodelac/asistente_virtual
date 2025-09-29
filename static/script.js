// Variables globales
let currentSearch = '';
let currentFolder = null;
let isInitialized = false;

// Inicialización cuando el DOM está listo
document.addEventListener('DOMContentLoaded', function() {
    if (!isInitialized) {
        initializeApp();
        isInitialized = true;
    }
});

function initializeApp() {
    console.log('🚀 Inicializando aplicación...');
    setupEventListeners();
    loadSystemInfo();
}

function setupEventListeners() {
    console.log('🔧 Configurando event listeners...');
    
    // Búsqueda principal
    const searchBtn = document.getElementById('searchBtn');
    const reindexBtn = document.getElementById('reindexBtn');
    const advancedSearchBtn = document.getElementById('advancedSearchBtn');
    
    if (searchBtn) searchBtn.addEventListener('click', searchFiles);
    if (reindexBtn) reindexBtn.addEventListener('click', reindexFiles);
    if (advancedSearchBtn) advancedSearchBtn.addEventListener('click', advancedSearch);
    
    // Búsqueda con Enter
    const queryInput = document.getElementById('queryInput');
    if (queryInput) {
        queryInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                searchFiles();
            }
        });
    }

    // DeepSeek Chat
    const sendChatBtn = document.getElementById('sendChatBtn');
    const chatInput = document.getElementById('chatInput');
    
    if (sendChatBtn) sendChatBtn.addEventListener('click', sendToDeepSeek);
    if (chatInput) {
        chatInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                sendToDeepSeek();
            }
        });
    }

    // Búsqueda en contenido
    const contentSearchBtn = document.getElementById('contentSearchBtn');
    const indexContentBtn = document.getElementById('indexContentBtn');
    const contentSearchInput = document.getElementById('contentSearchInput');
    
    if (contentSearchBtn) contentSearchBtn.addEventListener('click', searchInContent);
    if (indexContentBtn) indexContentBtn.addEventListener('click', indexContent);
    if (contentSearchInput) {
        contentSearchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                searchInContent();
            }
        });
    }

    // Tabs - CORREGIDO
    const tabButtons = document.querySelectorAll('.tab-button');
    tabButtons.forEach(button => {
        button.addEventListener('click', function() {
            const tabName = this.getAttribute('data-tab');
            console.log('Click en tab:', tabName);
            openTab(tabName);
        });
    });

    console.log('✅ Event listeners configurados correctamente');
}

// Funciones para las pestañas - CORREGIDO
function openTab(tabName) {
    console.log('🔍 Abriendo pestaña:', tabName);
    
    // Ocultar todas las pestañas
    const tabContents = document.querySelectorAll('.tab-content');
    const tabButtons = document.querySelectorAll('.tab-button');
    
    tabContents.forEach(tab => {
        tab.classList.remove('active');
    });
    
    tabButtons.forEach(button => {
        button.classList.remove('active');
    });
    
    // Mostrar pestaña seleccionada
    const selectedTab = document.getElementById(`${tabName}-tab`);
    const selectedButton = document.querySelector(`[data-tab="${tabName}"]`);
    
    if (selectedTab && selectedButton) {
        selectedTab.classList.add('active');
        selectedButton.classList.add('active');
        console.log('✅ Pestaña activada:', tabName);
    } else {
        console.error('❌ No se encontró la pestaña:', tabName);
    }
}

// DeepSeek Chat
async function sendToDeepSeek() {
    console.log('🤖 Enviando mensaje a DeepSeek...');
    const chatInput = document.getElementById('chatInput');
    const question = chatInput ? chatInput.value.trim() : '';
    const chatMessages = document.getElementById('chatMessages');
    
    if (!question) {
        showMessage('Por favor escribe una pregunta', 'error');
        return;
    }
    
    if (!chatMessages) {
        console.error('❌ No se encontró el contenedor de mensajes');
        return;
    }
    
    // Agregar mensaje del usuario
    const userMessage = document.createElement('div');
    userMessage.className = 'message user-message';
    userMessage.innerHTML = `
        <div class="message-content">${escapeHtml(question)}</div>
    `;
    chatMessages.appendChild(userMessage);
    
    // Limpiar input
    chatInput.value = '';
    
    // Agregar mensaje de "pensando"
    const thinkingMessage = document.createElement('div');
    thinkingMessage.className = 'message bot-message';
    thinkingMessage.innerHTML = `
        <div class="message-content">
            Pensando <span class="thinking"></span>
        </div>
    `;
    chatMessages.appendChild(thinkingMessage);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    try {
        const response = await fetch('/chat/deepseek', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question })
        });
        
        const data = await response.json();
        
        // Remover mensaje de "pensando"
        thinkingMessage.remove();
        
        if (data.error) {
            addBotMessage(`❌ Error: ${data.error}`);
        } else {
            addBotMessage(data.answer);
        }
        
    } catch (error) {
        console.error('Error con DeepSeek:', error);
        thinkingMessage.remove();
        addBotMessage('❌ Error de conexión con DeepSeek. Verifica tu API key y conexión a internet.');
    }
}

function addBotMessage(message) {
    const chatMessages = document.getElementById('chatMessages');
    if (!chatMessages) {
        console.error('❌ No se puede agregar mensaje: chatMessages no encontrado');
        return;
    }
    
    const botMessage = document.createElement('div');
    botMessage.className = 'message bot-message';
    botMessage.innerHTML = `
        <div class="message-content">${escapeHtml(message)}</div>
    `;
    chatMessages.appendChild(botMessage);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Búsqueda en contenido
async function searchInContent() {
    console.log('🔍 Iniciando búsqueda en contenido...');
    const contentSearchInput = document.getElementById('contentSearchInput');
    const query = contentSearchInput ? contentSearchInput.value.trim() : '';
    const resultsContainer = document.getElementById('contentResults');
    
    if (!query) {
        showMessage('Por favor ingresa un término para buscar en el contenido', 'error');
        return;
    }
    
    if (!resultsContainer) {
        console.error('❌ No se encontró el contenedor de resultados de contenido');
        return;
    }
    
    resultsContainer.innerHTML = '<div class="loading">🔍 Buscando en contenido de archivos...</div>';
    
    try {
        const response = await fetch('/search/content', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query: query })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showMessage(data.error, 'error');
            resultsContainer.innerHTML = `<div class="error">${data.error}</div>`;
        } else {
            displayContentResults(data.results, data.count, query);
        }
        
    } catch (error) {
        console.error('Error en búsqueda de contenido:', error);
        showMessage('Error en búsqueda de contenido', 'error');
        resultsContainer.innerHTML = '<div class="error">Error de conexión</div>';
    }
}

function displayContentResults(results, count, query) {
    const resultsContainer = document.getElementById('contentResults');
    if (!resultsContainer) {
        console.error('❌ No se puede mostrar resultados: contentResults no encontrado');
        return;
    }
    
    if (!results || results.length === 0) {
        resultsContainer.innerHTML = `
            <div class="loading">
                😞 No se encontró "${query}" en el contenido de los archivos
            </div>
        `;
        return;
    }
    
    resultsContainer.innerHTML = results.map(result => `
        <div class="content-result">
            <div class="file-name">
                ${result.type === 'folder' ? '📁' : '📄'} ${escapeHtml(result.name)}
                <span class="type-badge ${result.type === 'folder' ? 'type-folder' : 'type-file'}">
                    ${result.type.toUpperCase()}
                </span>
            </div>
            <div class="file-details">
                <strong>Ubicación:</strong> ${escapeHtml(result.path)} | 
                <strong>Coincidencia:</strong> ${result.score}
            </div>
            <div class="content-preview">
                ${highlightText(result.content_preview, query)}
            </div>
            <div class="preview-actions">
                <button class="btn-open" onclick="openFile('${escapeSingleQuotes(result.path)}')">
                    📂 Abrir
                </button>
                <button class="btn-folder" onclick="openFolder('${escapeSingleQuotes(result.path)}')">
                    📁 Ubicación
                </button>
                <button class="btn-preview" onclick="showFilePreview('${escapeSingleQuotes(result.path)}')">
                    👁️ Vista Previa
                </button>
            </div>
        </div>
    `).join('');
}

// Funciones de utilidad
function escapeHtml(unsafe) {
    if (!unsafe) return '';
    return unsafe
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function escapeSingleQuotes(str) {
    if (!str) return '';
    return str.replace(/'/g, "\\'");
}

function highlightText(text, query) {
    if (!query || !text) return escapeHtml(text || '');
    const regex = new RegExp(`(${escapeRegex(query)})`, 'gi');
    return escapeHtml(text).replace(regex, '<span class="highlight">$1</span>');
}

function escapeRegex(string) {
    return string.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

// Funciones existentes de búsqueda (mantener igual)
async function searchFiles() {
    console.log('🔍 Iniciando búsqueda principal...');
    const queryInput = document.getElementById('queryInput');
    const query = queryInput ? queryInput.value.trim() : '';
    const searchType = document.getElementById('typeFilter') ? document.getElementById('typeFilter').value : 'both';
    const resultsContainer = document.getElementById('results');
    const searchBtn = document.getElementById('searchBtn');
    
    if (!query) {
        showMessage('Por favor ingresa un término de búsqueda', 'error');
        return;
    }
    
    if (!resultsContainer) {
        console.error('❌ No se encontró el contenedor de resultados');
        return;
    }
    
    currentSearch = query;
    if (searchBtn) {
        searchBtn.disabled = true;
        searchBtn.innerHTML = '⏳ Buscando...';
    }
    
    resultsContainer.innerHTML = `
        <div class="loading">
            <div>🔍 Buscando "${query}"...</div>
            <div style="margin-top: 10px; font-size: 0.9em; color: #6c757d;">
                Buscando archivos y carpetas...
            </div>
        </div>
    `;
    
    try {
        const response = await fetch('/search', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                query: query,
                type: searchType
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showMessage(data.error, 'error');
        } else {
            displayResults(data.results, data.count, query, searchType);
        }
        
    } catch (error) {
        console.error('Error:', error);
        showMessage('Error de conexión con el servidor', 'error');
    } finally {
        if (searchBtn) {
            searchBtn.disabled = false;
            searchBtn.innerHTML = '🔍 Buscar';
        }
    }
}

async function advancedSearch() {
    console.log('🎯 Iniciando búsqueda avanzada...');
    const queryInput = document.getElementById('queryInput');
    const query = queryInput ? queryInput.value.trim() : '';
    const searchType = document.getElementById('typeFilter') ? document.getElementById('typeFilter').value : 'both';
    const extensionFilter = document.getElementById('extensionFilter');
    const extension = extensionFilter ? extensionFilter.value.trim() : '';
    const resultsContainer = document.getElementById('results');
    
    if (!query && !extension) {
        showMessage('Ingresa un término de búsqueda o extensión', 'error');
        return;
    }
    
    if (!resultsContainer) {
        console.error('❌ No se encontró el contenedor de resultados');
        return;
    }
    
    resultsContainer.innerHTML = '<div class="loading">🎯 Búsqueda avanzada...</div>';
    
    try {
        const response = await fetch('/search/advanced', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                query: query,
                type: searchType,
                extension: extension
            })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showMessage(data.error, 'error');
        } else {
            let searchDesc = query;
            if (extension) {
                searchDesc += ` con extensión .${extension}`;
            }
            displayResults(data.results, data.count, searchDesc, searchType);
        }
        
    } catch (error) {
        console.error('Error en búsqueda avanzada:', error);
        showMessage('Error en búsqueda avanzada', 'error');
    }
}

function displayResults(results, count, query, searchType) {
    const resultsContainer = document.getElementById('results');
    const resultsCount = document.getElementById('resultsCount');
    const resultsTitle = document.getElementById('resultsTitle');
    
    if (!resultsContainer || !resultsCount || !resultsTitle) {
        console.error('❌ Elementos de resultados no encontrados');
        return;
    }
    
    let typeText = '';
    if (searchType === 'file') typeText = ' - Archivos';
    else if (searchType === 'folder') typeText = ' - Carpetas';
    
    resultsTitle.textContent = `Resultados para "${query}"${typeText}`;
    
    if (count > 0) {
        resultsCount.textContent = `${count} elementos`;
        resultsCount.style.display = 'inline-block';
    } else {
        resultsCount.textContent = '0 elementos';
        resultsCount.style.display = 'inline-block';
    }
    
    if (!results || results.length === 0) {
        resultsContainer.innerHTML = `
            <div class="loading">
                <div>😞 No se encontraron resultados para "${query}"</div>
                <div style="margin-top: 15px;">
                    <small>💡 Sugerencias:</small>
                    <ul style="text-align: left; margin-top: 10px; color: #6c757d;">
                        <li>Verifica la ortografía</li>
                        <li>Intenta con términos más generales</li>
                        <li>Prueba con otros filtros</li>
                        <li>Usa "Reindexar" si acabas de crear el archivo/carpeta</li>
                    </ul>
                </div>
            </div>
        `;
        return;
    }
    
    resultsContainer.innerHTML = results.map(result => `
        <div class="file-result">
            <div class="file-info">
                <div class="file-name">
                    ${result.type === 'folder' ? '📁' : '📄'} ${escapeHtml(result.name)}
                    <span class="type-badge ${result.type === 'folder' ? 'type-folder' : 'type-file'}">
                        ${result.type === 'folder' ? 'CARPETA' : 'ARCHIVO'}
                    </span>
                </div>
                <div class="file-details">
                    <strong>Ubicación:</strong> ${escapeHtml(result.folder)} | 
                    <strong>Tamaño:</strong> ${result.size} |
                    <strong>Tipo:</strong> ${result.type}
                    <div class="file-path">📍 ${escapeHtml(result.path)}</div>
                </div>
                <div class="quick-actions">
                    <button class="btn-open" onclick="openItem('${escapeSingleQuotes(result.path)}')" 
                            title="${result.type === 'folder' ? 'Abrir carpeta' : 'Abrir archivo'}">
                        ${result.type === 'folder' ? '📂 Abrir Carpeta' : '📂 Abrir Archivo'}
                    </button>
                    ${result.type === 'folder' ? `
                    <button class="btn-explore" onclick="exploreFolder('${escapeSingleQuotes(result.path)}')" 
                            title="Ver contenido de la carpeta">
                        👀 Explorar
                    </button>
                    ` : ''}
                    <button class="btn-folder" onclick="openFolder('${escapeSingleQuotes(result.path)}')" 
                            title="Abrir ubicación en el explorador">
                        📁 Ubicación
                    </button>
                </div>
            </div>
        </div>
    `).join('');
}

async function openItem(path) {
    try {
        const response = await fetch('/open/file', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: path })
        });
        
        const data = await response.json();
        showMessage(data.message, data.status);
        
    } catch (error) {
        console.error('Error al abrir elemento:', error);
        showMessage('Error al abrir el elemento', 'error');
    }
}

async function openFile(path) {
    try {
        const response = await fetch('/open/file', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: path })
        });
        
        const data = await response.json();
        showMessage(data.message, data.status);
        
    } catch (error) {
        console.error('Error al abrir archivo:', error);
        showMessage('Error al abrir el archivo', 'error');
    }
}

async function openFolder(folderPath) {
    try {
        const response = await fetch('/open/folder', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: folderPath })
        });
        
        const data = await response.json();
        showMessage(data.message, data.status);
        
    } catch (error) {
        console.error('Error al abrir carpeta:', error);
        showMessage('Error al abrir la carpeta', 'error');
    }
}

async function exploreFolder(folderPath) {
    try {
        const response = await fetch('/folder/contents', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: folderPath })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showMessage(data.error, 'error');
            return;
        }
        
        displayFolderContents(data);
        
    } catch (error) {
        console.error('Error al explorar carpeta:', error);
        showMessage('Error al explorar la carpeta', 'error');
    }
}

function displayFolderContents(data) {
    const folderElement = document.querySelector(`.file-result:has([onclick*="${data.path}"])`);
    
    if (!folderElement) return;
    
    // Verificar si ya existe un contenido mostrado
    let existingContent = folderElement.querySelector('.folder-contents');
    if (existingContent) {
        existingContent.remove();
        return;
    }
    
    const contentsHTML = `
        <div class="folder-contents">
            <h5>📂 Contenido de "${escapeHtml(data.folder)}" (${data.count} elementos):</h5>
            <div class="contents-list">
                ${data.contents.map(item => `
                    <div class="content-item">
                        <span class="content-name">
                            ${item.type === 'folder' ? '📁' : '📄'} ${escapeHtml(item.name)}
                        </span>
                        <span class="content-size">${item.size}</span>
                    </div>
                `).join('')}
            </div>
        </div>
    `;
    
    folderElement.querySelector('.file-info').insertAdjacentHTML('beforeend', contentsHTML);
}

async function showFilePreview(filePath) {
    try {
        const response = await fetch('/file/preview', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ path: filePath })
        });
        
        const data = await response.json();
        
        if (data.error) {
            showMessage(data.error, 'error');
            return;
        }
        
        // Encontrar el elemento del resultado
        const resultElement = document.querySelector(`.content-result:has([onclick*="${filePath}"])`);
        if (resultElement) {
            const existingPreview = resultElement.querySelector('.file-preview');
            if (existingPreview) {
                existingPreview.remove();
                return;
            }
            
            const previewHTML = `
                <div class="file-preview">
                    <strong>Vista previa:</strong><br>
                    ${escapeHtml(data.preview)}
                    ${data.has_more ? '<br><em>... (contenido truncado)</em>' : ''}
                </div>
            `;
            
            resultElement.querySelector('.preview-actions').insertAdjacentHTML('afterend', previewHTML);
        }
        
    } catch (error) {
        console.error('Error obteniendo vista previa:', error);
        showMessage('Error al obtener vista previa', 'error');
    }
}

async function indexContent() {
    console.log('📄 Iniciando indexación de contenido...');
    if (!confirm('¿Reindexar el contenido de todos los archivos? Esto puede tomar varios minutos.')) {
        return;
    }
    
    const resultsContainer = document.getElementById('contentResults');
    if (!resultsContainer) {
        console.error('❌ No se encontró el contenedor de resultados de contenido');
        return;
    }
    
    resultsContainer.innerHTML = '<div class="loading">📄 Indexando contenido de archivos... Esto puede tomar varios minutos.</div>';
    
    try {
        const response = await fetch('/index/content', {
            method: 'POST'
        });
        
        const data = await response.json();
        showMessage(data.message, data.status);
        
        setTimeout(() => {
            resultsContainer.innerHTML = `
                <div class="success">
                    ✅ Indexación de contenido completada
                </div>
            `;
        }, 2000);
        
    } catch (error) {
        console.error('Error en indexación de contenido:', error);
        showMessage('Error en indexación de contenido', 'error');
    }
}

async function reindexFiles() {
    console.log('🔄 Iniciando reindexación...');
    if (!confirm('¿Reindexar todos los archivos y carpetas? Esto puede tomar unos minutos.')) {
        return;
    }
    
    const resultsContainer = document.getElementById('results');
    if (!resultsContainer) {
        console.error('❌ No se encontró el contenedor de resultados');
        return;
    }
    
    resultsContainer.innerHTML = '<div class="loading">🔄 Reindexando archivos y carpetas... Esto puede tomar unos minutos.</div>';
    
    try {
        const response = await fetch('/reindex', {
            method: 'POST'
        });
        
        const data = await response.json();
        showMessage(data.message, data.status);
        
        // Restaurar vista inicial después de un tiempo
        setTimeout(() => {
            resultsContainer.innerHTML = `
                <div class="welcome-message">
                    <h4>✅ Reindexación completada</h4>
                    <p>La búsqueda ahora incluirá los archivos y carpetas más recientes.</p>
                </div>
            `;
        }, 2000);
        
    } catch (error) {
        console.error('Error en reindexación:', error);
        showMessage('Error en reindexación', 'error');
    }
}

async function loadSystemInfo() {
    console.log('📊 Cargando información del sistema...');
    try {
        const response = await fetch('/system/info');
        const data = await response.json();
        
        const infoContainer = document.getElementById('systemInfo');
        if (!infoContainer) {
            console.error('❌ No se encontró el contenedor de información del sistema');
            return;
        }
        
        if (data.error) {
            infoContainer.innerHTML = `<div class="error">${data.error}</div>`;
            return;
        }
        
        infoContainer.innerHTML = `
            <div class="info-item">
                <strong>👤 Usuario:</strong> ${escapeHtml(data.user)}
            </div>
            <div class="info-item">
                <strong>📁 Directorio home:</strong> ${escapeHtml(data.home_directory)}
            </div>
            <div class="info-item">
                <strong>💾 Uso de disco:</strong> ${escapeHtml(data.disk_usage)}
            </div>
            <div class="info-item">
                <strong>📊 Archivos indexados:</strong> ${escapeHtml(data.indexed_files)}
            </div>
            <div class="info-item">
                <strong>🖥️ Sistema:</strong> ${escapeHtml(data.platform)}
            </div>
            <div class="info-item">
                <strong>🐍 Python:</strong> ${escapeHtml(data.python_version)}
            </div>
        `;
        
    } catch (error) {
        console.error('Error cargando información del sistema:', error);
        const infoContainer = document.getElementById('systemInfo');
        if (infoContainer) {
            infoContainer.innerHTML = '<div class="error">Error cargando información del sistema</div>';
        }
    }
}

function showMessage(message, type = 'info') {
    console.log('💬 Mostrando mensaje:', message);
    // Crear elemento de mensaje temporal
    const messageEl = document.createElement('div');
    messageEl.className = type === 'error' ? 'error' : 'success';
    messageEl.textContent = message;
    messageEl.style.margin = '10px 0';
    
    // Insertar después de la barra de búsqueda
    const searchSection = document.querySelector('.search-section');
    if (searchSection) {
        searchSection.appendChild(messageEl);
        
        // Remover después de 5 segundos
        setTimeout(() => {
            if (messageEl.parentNode) {
                messageEl.parentNode.removeChild(messageEl);
            }
        }, 5000);
    }
}

// Asegurar que las funciones estén disponibles globalmente
window.sendToDeepSeek = sendToDeepSeek;
window.searchInContent = searchInContent;
window.indexContent = indexContent;
window.searchFiles = searchFiles;
window.advancedSearch = advancedSearch;
window.reindexFiles = reindexFiles;
window.openTab = openTab;
window.openItem = openItem;
window.openFile = openFile;
window.openFolder = openFolder;
window.exploreFolder = exploreFolder;
window.showFilePreview = showFilePreview;
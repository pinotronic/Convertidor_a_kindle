"""Help tab with documentation and FAQ"""

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QTextBrowser,
    QTabWidget,
    QPushButton,
    QHBoxLayout,
    QLabel,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from ..infra.config import ConfigManager
from ..infra.logging_utils import LogManager


class HelpTab(QWidget):
    """Tab for help and documentation"""

    def __init__(self, config_manager: ConfigManager, log_manager: LogManager):
        super().__init__()
        self.config_manager = config_manager
        self.log_manager = log_manager
        self.logger = log_manager.get_logger()

        self.init_ui()

    def init_ui(self):
        """Initialize UI"""
        layout = QVBoxLayout(self)

        # Create tab widget for different help sections
        help_tabs = QTabWidget()

        # Quick Start tab
        quick_start_widget = QTextBrowser()
        quick_start_widget.setHtml(self._get_quick_start_html())
        quick_start_widget.setOpenExternalLinks(True)
        help_tabs.addTab(quick_start_widget, "Inicio Rápido")

        # FAQ tab
        faq_widget = QTextBrowser()
        faq_widget.setHtml(self._get_faq_html())
        faq_widget.setOpenExternalLinks(True)
        help_tabs.addTab(faq_widget, "Preguntas Frecuentes")

        # Formats tab
        formats_widget = QTextBrowser()
        formats_widget.setHtml(self._get_formats_html())
        formats_widget.setOpenExternalLinks(True)
        help_tabs.addTab(formats_widget, "Formatos Soportados")

        # Troubleshooting tab
        troubleshooting_widget = QTextBrowser()
        troubleshooting_widget.setHtml(self._get_troubleshooting_html())
        troubleshooting_widget.setOpenExternalLinks(True)
        help_tabs.addTab(troubleshooting_widget, "Solución de Problemas")

        # About tab
        about_widget = QTextBrowser()
        about_widget.setHtml(self._get_about_html())
        about_widget.setOpenExternalLinks(True)
        help_tabs.addTab(about_widget, "Acerca de")

        layout.addWidget(help_tabs)

    def _get_quick_start_html(self) -> str:
        """Get quick start guide HTML"""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #2c3e50; }
                h2 { color: #3498db; margin-top: 20px; }
                .step { margin: 15px 0; padding: 10px; background-color: #ecf0f1; border-radius: 5px; }
                .step-number { font-weight: bold; color: #e74c3c; }
                ul { margin-left: 20px; }
            </style>
        </head>
        <body>
            <h1>📘 Guía de Inicio Rápido</h1>

            <h2>🔄 Conversión de Archivos</h2>
            <div class="step">
                <span class="step-number">Paso 1:</span> Abre la pestaña "Convertir"
            </div>
            <div class="step">
                <span class="step-number">Paso 2:</span> Haz clic en "Añadir archivos" o arrastra archivos a la lista
                <br><small>Formatos soportados: TXT, DOCX, FB2, EPUB</small>
            </div>
            <div class="step">
                <span class="step-number">Paso 3:</span> Selecciona el formato de salida:
                <ul>
                    <li><b>EPUB optimizado para Kindle:</b> Compatible con todos los lectores EPUB</li>
                    <li><b>AZW3:</b> Formato nativo de Kindle (requiere Calibre instalado)</li>
                </ul>
            </div>
            <div class="step">
                <span class="step-number">Paso 4:</span> Haz clic en "Convertir"
            </div>
            <div class="step">
                <span class="step-number">Paso 5:</span> Encuentra tus archivos convertidos en la carpeta <code>output/</code>
            </div>

            <h2>🔧 Reparación de EPUB</h2>
            <div class="step">
                <span class="step-number">Paso 1:</span> Abre la pestaña "Reparar"
            </div>
            <div class="step">
                <span class="step-number">Paso 2:</span> Selecciona un archivo EPUB
            </div>
            <div class="step">
                <span class="step-number">Paso 3:</span> Haz clic en "Analizar" para ver problemas detectados
            </div>
            <div class="step">
                <span class="step-number">Paso 4:</span> (Opcional) Edita los metadatos: título, autor, idioma
            </div>
            <div class="step">
                <span class="step-number">Paso 5:</span> Selecciona las opciones de reparación que desees
            </div>
            <div class="step">
                <span class="step-number">Paso 6:</span> Haz clic en "Reparar EPUB"
            </div>

            <h2>⚙️ Configuración Inicial</h2>
            <div class="step">
                Si quieres convertir a AZW3, asegúrate de:
                <ul>
                    <li>Instalar <a href="https://calibre-ebook.com/download">Calibre</a></li>
                    <li>Ir a la pestaña "Configuración"</li>
                    <li>Hacer clic en "Detectar" junto a la ruta de Calibre</li>
                </ul>
            </div>
        </body>
        </html>
        """

    def _get_faq_html(self) -> str:
        """Get FAQ HTML"""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #2c3e50; }
                .question { font-weight: bold; color: #3498db; margin-top: 20px; }
                .answer { margin: 10px 0 10px 20px; }
                code { background-color: #ecf0f1; padding: 2px 5px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h1>❓ Preguntas Frecuentes (FAQ)</h1>

            <div class="question">¿Qué formatos puedo convertir?</div>
            <div class="answer">
                La aplicación soporta 4 formatos de entrada:
                <ul>
                    <li><b>TXT:</b> Archivos de texto plano</li>
                    <li><b>DOCX:</b> Documentos de Microsoft Word</li>
                    <li><b>FB2:</b> FictionBook 2.0 (formato popular para libros rusos)</li>
                    <li><b>EPUB:</b> eBooks existentes para optimizar/reparar</li>
                </ul>
            </div>

            <div class="question">¿Necesito instalar Calibre?</div>
            <div class="answer">
                No es obligatorio, pero es necesario si quieres convertir a formato AZW3 (formato nativo de Kindle).
                Si solo conviertes a EPUB, no necesitas Calibre.
            </div>

            <div class="question">¿Dónde se guardan los archivos convertidos?</div>
            <div class="answer">
                Por defecto, los archivos se guardan en la carpeta <code>output/</code> en el mismo directorio
                de la aplicación. Puedes cambiar esta ubicación en la pestaña "Configuración".
            </div>

            <div class="question">¿Cómo detecto capítulos en archivos TXT?</div>
            <div class="answer">
                La aplicación detecta automáticamente capítulos buscando patrones como:
                <ul>
                    <li>"Capítulo 1", "Chapter 1"</li>
                    <li>"Parte I", "Part I"</li>
                    <li>Líneas en negrita o con formato especial</li>
                </ul>
                Si no detecta capítulos, creará un único capítulo con todo el contenido.
            </div>

            <div class="question">¿Qué hace la opción "Optimizar para Kindle"?</div>
            <div class="answer">
                Esta opción aplica estilos CSS específicos que funcionan mejor en dispositivos Kindle:
                <ul>
                    <li>Elimina fuentes personalizadas problemáticas</li>
                    <li>Ajusta tamaños de fuente a valores relativos</li>
                    <li>Normaliza márgenes y espaciado</li>
                    <li>Elimina estilos que causan problemas de renderizado</li>
                </ul>
            </div>

            <div class="question">¿Puedo editar los metadatos de un EPUB?</div>
            <div class="answer">
                Sí, en la pestaña "Reparar" puedes editar:
                <ul>
                    <li>Título del libro</li>
                    <li>Autor(es)</li>
                    <li>Idioma</li>
                </ul>
                Estos cambios se aplicarán al EPUB reparado.
            </div>

            <div class="question">¿Se conservan las imágenes durante la conversión?</div>
            <div class="answer">
                Sí, las imágenes se extraen y se incluyen en el EPUB/AZW3 resultante.
                Esto funciona para formatos DOCX, FB2 y EPUB.
            </div>

            <div class="question">¿Qué es EPUBCheck y lo necesito?</div>
            <div class="answer">
                EPUBCheck es una herramienta de validación que verifica que tu EPUB cumple con
                los estándares. Es completamente opcional. La aplicación funciona perfectamente sin ella.
            </div>

            <div class="question">¿Puedo procesar múltiples archivos a la vez?</div>
            <div class="answer">
                Actualmente, la aplicación procesa archivos de uno en uno. Puedes añadir múltiples
                archivos a la lista, pero se convertirán secuencialmente.
            </div>

            <div class="question">¿Dónde puedo ver el historial de conversiones?</div>
            <div class="answer">
                En la pestaña "Historial" puedes ver todas tus conversiones y reparaciones previas,
                filtrar por fecha, tipo o estado, y acceder rápidamente a los archivos.
            </div>
        </body>
        </html>
        """

    def _get_formats_html(self) -> str:
        """Get formats documentation HTML"""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #2c3e50; }
                h2 { color: #3498db; margin-top: 20px; }
                .format { margin: 15px 0; padding: 15px; background-color: #ecf0f1; border-radius: 5px; }
                .format-name { font-weight: bold; font-size: 1.2em; color: #e74c3c; }
                table { width: 100%; border-collapse: collapse; margin: 10px 0; }
                th, td { padding: 8px; text-align: left; border-bottom: 1px solid #ddd; }
                th { background-color: #3498db; color: white; }
            </style>
        </head>
        <body>
            <h1>📚 Formatos Soportados</h1>

            <h2>📥 Formatos de Entrada</h2>

            <div class="format">
                <div class="format-name">📄 TXT (Texto Plano)</div>
                <p><b>Descripción:</b> Archivos de texto sin formato</p>
                <p><b>Características soportadas:</b></p>
                <ul>
                    <li>Detección automática de capítulos por patrones</li>
                    <li>Conversión de saltos de línea a párrafos HTML</li>
                    <li>Múltiples codificaciones (UTF-8, Latin-1, CP1252)</li>
                </ul>
                <p><b>Limitaciones:</b> Sin imágenes, sin formato de texto</p>
            </div>

            <div class="format">
                <div class="format-name">📝 DOCX (Microsoft Word)</div>
                <p><b>Descripción:</b> Documentos de Microsoft Word modernos (.docx)</p>
                <p><b>Características soportadas:</b></p>
                <ul>
                    <li>Extracción de encabezados (Heading 1, 2, 3)</li>
                    <li>Detección automática de capítulos</li>
                    <li>Extracción de imágenes incrustadas</li>
                    <li>Preservación de formato básico (negrita, cursiva, subrayado)</li>
                    <li>Extracción de metadatos del documento</li>
                </ul>
                <p><b>Limitaciones:</b> Tablas complejas pueden no convertirse perfectamente</p>
            </div>

            <div class="format">
                <div class="format-name">📖 FB2 (FictionBook 2.0)</div>
                <p><b>Descripción:</b> Formato XML para libros electrónicos</p>
                <p><b>Características soportadas:</b></p>
                <ul>
                    <li>Extracción completa de metadatos (título, autor, géneros, ISBN)</li>
                    <li>Secciones y subsecciones jerárquicas</li>
                    <li>Imágenes codificadas en base64</li>
                    <li>Elementos especiales (poemas, citas, subtítulos)</li>
                    <li>Formato inline (negrita, cursiva, enlaces)</li>
                </ul>
                <p><b>Ventajas:</b> Formato muy completo y estructurado</p>
            </div>

            <div class="format">
                <div class="format-name">📕 EPUB</div>
                <p><b>Descripción:</b> Formato estándar de eBooks</p>
                <p><b>Características soportadas:</b></p>
                <ul>
                    <li>Lectura completa de estructura (OPF, manifest, spine)</li>
                    <li>Extracción de metadatos completos</li>
                    <li>Preservación de capítulos en orden correcto</li>
                    <li>Extracción de todos los recursos (imágenes, CSS, fuentes)</li>
                </ul>
                <p><b>Uso principal:</b> Reparación y optimización de EPUBs existentes</p>
            </div>

            <h2>📤 Formatos de Salida</h2>

            <table>
                <tr>
                    <th>Formato</th>
                    <th>Extensión</th>
                    <th>Descripción</th>
                    <th>Requisitos</th>
                </tr>
                <tr>
                    <td><b>EPUB</b></td>
                    <td>.epub</td>
                    <td>Formato estándar, compatible con la mayoría de lectores</td>
                    <td>Ninguno</td>
                </tr>
                <tr>
                    <td><b>EPUB Kindle</b></td>
                    <td>.epub</td>
                    <td>EPUB optimizado con estilos específicos para Kindle</td>
                    <td>Ninguno</td>
                </tr>
                <tr>
                    <td><b>AZW3</b></td>
                    <td>.azw3</td>
                    <td>Formato nativo de Amazon Kindle</td>
                    <td>Calibre instalado</td>
                </tr>
            </table>

            <h2>🔄 Rutas de Conversión</h2>
            <p>Cualquier formato de entrada puede convertirse a cualquier formato de salida:</p>
            <ul>
                <li>TXT → EPUB / AZW3</li>
                <li>DOCX → EPUB / AZW3</li>
                <li>FB2 → EPUB / AZW3</li>
                <li>EPUB → EPUB optimizado / AZW3</li>
            </ul>
        </body>
        </html>
        """

    def _get_troubleshooting_html(self) -> str:
        """Get troubleshooting guide HTML"""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                h1 { color: #2c3e50; }
                .problem { margin: 20px 0; padding: 15px; background-color: #fff3cd; border-left: 4px solid #ffc107; }
                .problem-title { font-weight: bold; color: #856404; margin-bottom: 10px; }
                .solution { margin-left: 20px; }
                code { background-color: #ecf0f1; padding: 2px 5px; border-radius: 3px; }
            </style>
        </head>
        <body>
            <h1>🔧 Solución de Problemas</h1>

            <div class="problem">
                <div class="problem-title">❌ Error: "Formato no soportado"</div>
                <div class="solution">
                    <b>Causa:</b> El archivo tiene una extensión no reconocida.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>Verifica que el archivo sea TXT, DOCX, FB2 o EPUB</li>
                        <li>Comprueba que la extensión del archivo sea correcta</li>
                        <li>Si es un archivo comprimido (.zip, .rar), descomprímelo primero</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">❌ Error: "Calibre not found"</div>
                <div class="solution">
                    <b>Causa:</b> Intentas convertir a AZW3 sin tener Calibre instalado.<br>
                    <b>Solución:</b>
                    <ol>
                        <li>Descarga Calibre desde <a href="https://calibre-ebook.com/download">https://calibre-ebook.com/download</a></li>
                        <li>Instálalo en tu sistema</li>
                        <li>Ve a Configuración → Detectar junto a "Calibre"</li>
                        <li>Alternativamente, convierte solo a EPUB (no requiere Calibre)</li>
                    </ol>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">❌ Los capítulos no se detectan correctamente</div>
                <div class="solution">
                    <b>Causa:</b> El archivo TXT no usa patrones estándar para capítulos.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>Asegúrate de que los títulos de capítulos sigan patrones como:
                            <code>Capítulo 1</code>, <code>Chapter 1</code>, <code>Parte I</code>
                        </li>
                        <li>En DOCX, usa estilos de encabezado (Heading 1, Heading 2)</li>
                        <li>Si no se detectan, se creará un único capítulo con todo el contenido</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">❌ El EPUB no se ve bien en mi Kindle</div>
                <div class="solution">
                    <b>Causa:</b> El EPUB contiene estilos incompatibles con Kindle.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>Usa la pestaña "Reparar" con el archivo EPUB</li>
                        <li>Activa "Optimizar para Kindle"</li>
                        <li>Activa "Limpiar CSS" y "Eliminar estilos inline"</li>
                        <li>Alternativamente, convierte directamente a AZW3</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">❌ Las imágenes no aparecen</div>
                <div class="solution">
                    <b>Causa:</b> Problemas con la extracción o rutas de imágenes.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>Verifica que las imágenes estén incrustadas en el documento original</li>
                        <li>En DOCX, asegúrate de que las imágenes estén insertadas (no vinculadas)</li>
                        <li>En FB2, las imágenes deben estar codificadas en base64 dentro del XML</li>
                        <li>Prueba reparando el EPUB resultante</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">⚠️ La conversión es muy lenta</div>
                <div class="solution">
                    <b>Causa:</b> Archivo muy grande o muchas imágenes.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>La conversión puede tardar varios minutos para archivos grandes</li>
                        <li>Espera pacientemente mientras se procesa</li>
                        <li>No cierres la aplicación durante la conversión</li>
                        <li>Considera dividir archivos muy grandes en partes más pequeñas</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">❌ Error: "File not found"</div>
                <div class="solution">
                    <b>Causa:</b> El archivo se movió o eliminó después de agregarlo.<br>
                    <b>Solución:</b>
                    <ul>
                        <li>Verifica que el archivo todavía exista en su ubicación original</li>
                        <li>No muevas archivos mientras la aplicación los está procesando</li>
                        <li>Vuelve a añadir el archivo a la lista</li>
                    </ul>
                </div>
            </div>

            <div class="problem">
                <div class="problem-title">ℹ️ ¿Cómo reporto un bug?</div>
                <div class="solution">
                    Si encuentras un error no listado aquí:
                    <ol>
                        <li>Revisa el log en la pestaña correspondiente</li>
                        <li>Anota el mensaje de error exacto</li>
                        <li>Guarda el archivo de log si está disponible</li>
                        <li>Describe los pasos para reproducir el error</li>
                    </ol>
                </div>
            </div>
        </body>
        </html>
        """

    def _get_about_html(self) -> str:
        """Get about page HTML"""
        return """
        <html>
        <head>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; text-align: center; }
                h1 { color: #2c3e50; margin-top: 40px; }
                .version { color: #7f8c8d; font-size: 1.2em; margin: 10px 0; }
                .description { margin: 30px 50px; text-align: left; }
                .features { margin: 20px 50px; text-align: left; }
                .footer { margin-top: 50px; padding: 20px; background-color: #ecf0f1; border-radius: 5px; }
                a { color: #3498db; text-decoration: none; }
                a:hover { text-decoration: underline; }
            </style>
        </head>
        <body>
            <h1>📖 Convertidor de eBooks para Kindle</h1>
            <div class="version">Versión 0.3.0</div>

            <div class="description">
                <h2>Descripción</h2>
                <p>
                    Aplicación de escritorio en Python para convertir documentos a formatos compatibles
                    con dispositivos Kindle y reparar/optimizar eBooks existentes.
                </p>
                <p>
                    Diseñada para usuarios que desean preparar sus libros para lectura en Kindle,
                    con una interfaz intuitiva y funcionalidades avanzadas de reparación.
                </p>
            </div>

            <div class="features">
                <h2>✨ Características Principales</h2>
                <ul>
                    <li>✅ Conversión de 4 formatos de entrada (TXT, DOCX, FB2, EPUB)</li>
                    <li>✅ Salida a EPUB optimizado o AZW3</li>
                    <li>✅ Reparación completa de EPUBs con problemas</li>
                    <li>✅ Limpieza de CSS y optimización para Kindle</li>
                    <li>✅ Edición de metadatos</li>
                    <li>✅ Historial de conversiones con filtros</li>
                    <li>✅ Interfaz gráfica moderna con PyQt6</li>
                    <li>✅ Procesamiento en segundo plano</li>
                    <li>✅ Configuración personalizable</li>
                </ul>
            </div>

            <div class="features">
                <h2>🛠️ Tecnologías</h2>
                <ul>
                    <li><b>Python 3.10+</b> - Lenguaje de programación</li>
                    <li><b>PyQt6</b> - Interfaz gráfica</li>
                    <li><b>python-docx</b> - Procesamiento de archivos Word</li>
                    <li><b>lxml</b> - Análisis de XML/HTML</li>
                    <li><b>Calibre</b> (opcional) - Conversión a AZW3</li>
                </ul>
            </div>

            <div class="footer">
                <h2>📄 Licencia y Créditos</h2>
                <p>
                    Esta aplicación ha sido desarrollada como herramienta de código abierto<br>
                    para facilitar la conversión y reparación de eBooks.
                </p>
                <p style="margin-top: 20px; color: #7f8c8d; font-size: 0.9em;">
                    © 2024 Convertidor de eBooks para Kindle<br>
                    Desarrollado con ❤️ usando Python y PyQt6
                </p>
            </div>
        </body>
        </html>
        """

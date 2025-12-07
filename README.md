# Convertidor y Reparador de eBooks para Kindle

Aplicación de escritorio en Python para convertir documentos a formatos compatibles con Kindle y reparar/optimizar eBooks existentes.

## Características

- **Conversión de múltiples formatos**: TXT, DOCX, FB2, EPUB → EPUB/AZW3
- **Optimización para Kindle**: EPUB optimizado con estilos y formatos específicos para dispositivos Kindle
- **Reparación de EPUB**: Normalización de metadatos, reconstrucción de tabla de contenidos, limpieza de CSS
- **Interfaz gráfica intuitiva**: Fácil de usar para usuarios no técnicos
- **Opciones avanzadas**: Configuración detallada para usuarios avanzados

## Requisitos

- Python 3.10 o superior
- PyQt6 para la interfaz gráfica
- Calibre (opcional, para conversión a AZW3)
- epubcheck (opcional, para validación de EPUB)

## Instalación

1. Clonar o descargar el proyecto:
```bash
cd "i:\Users\Pinotronic\Desktop\Nueva carpeta (5)"
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

3. (Opcional) Instalar Calibre para conversión a AZW3:
   - Descargar desde: https://calibre-ebook.com/download

## Uso

### Ejecutar la aplicación

```bash
python scripts/run_app.py
```

### Conversión de archivos

1. Abrir la pestaña "Convertir"
2. Añadir archivos (TXT, DOCX, FB2, EPUB)
3. Seleccionar formato de salida (EPUB o AZW3)
4. Hacer clic en "Convertir"
5. Los archivos convertidos se guardarán en la carpeta `output/`

### Reparación de EPUB

1. Abrir la pestaña "Reparar"
2. Seleccionar un archivo EPUB
3. Hacer clic en "Analizar" para ver problemas detectados
4. (Opcional) Editar metadatos: título, autor, idioma
5. Seleccionar opciones de reparación:
   - **Normalizar metadatos**: Corrige metadatos faltantes o mal formateados
   - **Limpiar CSS**: Elimina estilos CSS problemáticos para Kindle
   - **Eliminar estilos inline**: Quita atributos `style=` de elementos HTML
   - **Optimizar para Kindle**: Aplica estilos específicos para dispositivos Kindle
   - **Reconstruir TOC**: Recrea la tabla de contenidos (experimental)
6. Hacer clic en "Reparar EPUB"
7. El EPUB reparado se guardará con el sufijo `_repaired` en la carpeta `output/`

### Configuración

La pestaña "Configuración" permite personalizar la aplicación:

**Rutas y Directorios:**
- Carpeta de salida predeterminada
- Ruta a Calibre (con detección automática)
- Ruta a EPUBCheck (opcional, con detección automática)

**Valores Predeterminados:**
- Idioma por defecto para conversiones
- Tamaño de fuente base
- Márgenes predeterminados

**Preferencias de Interfaz:**
- Tamaño de ventana (ancho y alto)
- Tema (light/dark)

**Opciones Avanzadas:**
- Validación automática de EPUB
- Conservar archivos temporales
- Abrir carpeta de salida automáticamente

**Herramientas:**
- Verificar estado de herramientas externas
- Restaurar valores predeterminados

## Estructura del Proyecto

```
project_root/
├── app/
│   ├── core/              # Lógica de negocio
│   │   ├── models/        # Modelos de datos
│   │   ├── input_adapters/# Adaptadores de entrada
│   │   ├── epub_builder/  # Construcción de EPUB
│   │   ├── repair/        # Reparación de EPUB
│   │   └── kindle_output/ # Salida Kindle
│   ├── infra/             # Infraestructura
│   └── gui/               # Interfaz gráfica
├── tests/                 # Pruebas
├── examples/              # Archivos de ejemplo
├── scripts/               # Scripts de ejecución
└── requirements.txt       # Dependencias
```

## Formatos Soportados

### Entrada
- TXT (texto plano)
- DOCX (Microsoft Word)
- FB2 (FictionBook 2.0)
- EPUB

### Salida
- EPUB optimizado para Kindle
- AZW3 (requiere Calibre)

## Estado del Proyecto

Versión actual (v1.0.0) - ¡Aplicación COMPLETA! 🎉

### ✅ Completamente Implementado:
- **Modelos de datos:** Book, Metadata, Chapter, Resource con validaciones
- **Adaptadores de entrada (4 formatos):**
  - ✅ TXT con detección automática de capítulos
  - ✅ DOCX con extracción de metadatos, imágenes y detección de encabezados
  - ✅ FB2 con soporte completo de XML, recursos y formato inline
  - ✅ EPUB para reparación y optimización
- **Builder de EPUB:** Optimizado para Kindle con CSS adaptado y estructura correcta
- **Módulos de reparación de EPUB:**
  - ✅ Análisis completo de estructura (OPF, manifest, spine)
  - ✅ Detección automática de problemas
  - ✅ Normalización de metadatos (título, autor, idioma, identificadores)
  - ✅ Limpieza de CSS y estilos inline
  - ✅ Optimización específica para Kindle
- **Infraestructura completa:**
  - ✅ Sistema de archivos con rutas seguras
  - ✅ Configuración persistente en JSON
  - ✅ Logging con archivo y consola
  - ✅ Integración con herramientas externas (Calibre, EPUBCheck)
- **Interfaz gráfica completa (5 pestañas funcionales):**
  - ✅ Pestaña de conversión con drag & drop y procesamiento en segundo plano
  - ✅ Pestaña de reparación con análisis detallado y opciones avanzadas
  - ✅ Pestaña de historial con filtros, búsqueda y estadísticas
  - ✅ Pestaña de configuración completa con detección automática de herramientas
  - ✅ Pestaña de ayuda con documentación, FAQ y solución de problemas
  - ✅ Sistema de workers para no bloquear la UI
  - ✅ Barras de progreso y logs en tiempo real
- **Conversión completa:** 4 formatos de entrada → EPUB/AZW3
- **Sistema de historial:** Registro automático de todas las operaciones con estadísticas

### 📋 Posibles Mejoras Futuras (opcionales):
- Reconstrucción completa de TOC (tabla de contenidos) - actualmente básica
- CLI (interfaz de línea de comandos) para automatización por lotes
- Tests automatizados con pytest
- Empaquetado como ejecutable standalone (.exe para Windows)
- Soporte de temas oscuros (implementación visual completa)
- Perfiles de conversión personalizados guardados
- Procesamiento por lotes de múltiples archivos simultáneos
- Vista previa de EPUB antes de exportar

## Desarrollo

### Ejecutar tests
```bash
pytest tests/
```

### Análisis de código
```bash
flake8 app/
black app/
mypy app/
```

## Licencia

Este proyecto está en desarrollo y es de uso libre.

## Contribuciones

Este proyecto sigue un plan de implementación por iteraciones. Consulta el archivo de instrucciones para detalles sobre la arquitectura y el plan de desarrollo.

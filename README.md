# 🏪 Sistema de Gestión de Inventario para Ferretería

Sistema web completo desarrollado en Django para la gestión integral de una ferretería, incluyendo inventario, ventas, compras, proveedores, reembolsos, boletas configurables y reportes estadísticos avanzados.

**Desarrollado por:** Ignacio Ortega

---

## 📋 Tabla de Contenidos

- [Características Principales](#-características-principales)
- [Tecnologías Utilizadas](#️-tecnologías-utilizadas)
- [Requisitos Previos](#-requisitos-previos)
- [Instalación](#-instalación)
- [Configuración](#-configuración)
- [Estructura del Proyecto](#-estructura-del-proyecto)
- [Módulos del Sistema](#-módulos-del-sistema)
- [Funcionalidades Detalladas](#-funcionalidades-detalladas)
- [Comandos Útiles](#-comandos-útiles)
- [Flujo de Trabajo](#-flujo-de-trabajo)
- [Solución de Problemas](#-solución-de-problemas)
- [Documentación Adicional](#-documentación-adicional)

---

## ✨ Características Principales

### 🛍️ Gestión de Productos
- Control de inventario en tiempo real
- Gestión de stock mínimo con alertas
- Categorización múltiple de productos
- Búsqueda y filtrado avanzado
- Soft delete (eliminación lógica) con posibilidad de restaurar
- Historial de movimientos de productos

### 💰 Sistema de Ventas
- Registro de ventas con carrito de compras
- Numeración automática de ventas
- Estados de venta: Completada, Parcialmente Reembolsada, Reembolsada
- Sistema de reembolsos completo (total y parcial)
- Boletas configurables con datos de empresa personalizables
- Historial completo de ventas con filtros avanzados
- Búsqueda por número de venta
- Información del usuario que realizó el reembolso

### 🛒 Sistema de Compras
- Gestión de compras a proveedores
- Control de estados de compra
- Soft delete con restauración
- Historial completo de compras
- Filtros y búsqueda avanzada

### 👥 Gestión de Proveedores
- Catálogo completo de proveedores
- Información de contacto detallada
- Asociación de productos con proveedores
- Historial de compras por proveedor

### 📊 Estadísticas y Reportes
- Gráficos interactivos con Chart.js
- Resumen de ventas y compras
- Top productos más vendidos y comprados
- Análisis por categorías
- Gráficos de tendencias temporales
- Exportación de datos

### 🔐 Sistema de Usuarios
- Autenticación segura
- Roles de usuario (Administrador, Usuario regular)
- Perfiles de usuario configurables
- Control de acceso por permisos

### 🎨 Interfaz de Usuario
- Diseño moderno y responsive con Bootstrap 5.3
- Modo oscuro/claro con persistencia
- Iconos Bootstrap Icons actualizados
- Interfaz intuitiva y fácil de usar
- Optimizado para dispositivos móviles
- Tablas con DataTables para mejor experiencia

---

## 🛠️ Tecnologías Utilizadas

### Backend
- **Django 4.2.7** - Framework web de Python
- **Python 3.8+** - Lenguaje de programación
- **MySQL** - Base de datos relacional
- **python-decouple** - Gestión de variables de entorno
- **dj-database-url** - Configuración de base de datos

### Frontend
- **HTML5** - Estructura
- **CSS3** - Estilos personalizados
- **JavaScript (ES6+)** - Interactividad
- **Bootstrap 5.3.2** - Framework CSS responsive
- **Bootstrap Icons 1.10.5** - Iconografía
- **jQuery 3.6.0** - Manipulación del DOM
- **DataTables 1.13.6** - Tablas interactivas
- **Chart.js** - Gráficos y visualizaciones
- **SweetAlert2** - Alertas y notificaciones

### Herramientas de Desarrollo
- **Git & GitHub** - Control de versiones
- **Gunicorn** - Servidor WSGI para producción
- **WhiteNoise** - Servir archivos estáticos
- **ReportLab** - Generación de PDFs
- **XlsxWriter** - Exportación a Excel

---

## 📋 Requisitos Previos

Antes de comenzar, asegúrate de tener instalado:

- **Python 3.8 o superior**
- **MySQL Server 5.7+ o MariaDB 10.3+**
- **Git** (para clonar el repositorio)
- **Editor de código** (VSCode, PyCharm, etc.)
- **pip** (gestor de paquetes de Python)

### Verificar instalaciones

```bash
# Verificar Python
python --version

# Verificar pip
pip --version

# Verificar MySQL
mysql --version

# Verificar Git
git --version
```

---

## 🚀 Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Reta-001/management-system.git
cd management-system/proyecto_principal
```

### 2. Crear entorno virtual

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

**Nota:** Si tienes problemas instalando `mysqlclient` en Windows, considera usar:
```bash
pip install mysqlclient --only-binary :all:
```

O alternativamente, instala las dependencias del sistema primero:
- **Windows:** Descarga el instalador desde [mysqlclient](https://www.lfd.uci.edu/~gohlke/pythonlibs/#mysqlclient)
- **Linux:** `sudo apt-get install python3-dev default-libmysqlclient-dev build-essential`
- **Mac:** `brew install mysql pkg-config`

### 4. Configurar base de datos

1. Crear una base de datos MySQL:
```sql
CREATE DATABASE ferreteria_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

2. Copiar el archivo de ejemplo de variables de entorno:
```bash
# Si existe env_example.txt
copy env_example.txt .env  # Windows
cp env_example.txt .env    # Linux/Mac
```

3. Editar el archivo `.env` con tus credenciales (ver sección de Configuración)

### 5. Ejecutar migraciones

```bash
python manage.py migrate
```

### 6. Crear superusuario (opcional pero recomendado)

```bash
python manage.py createsuperuser
```

Sigue las instrucciones para crear el primer usuario administrador.

### 7. Recopilar archivos estáticos

```bash
python manage.py collectstatic --noinput
```

### 8. Ejecutar el servidor de desarrollo

```bash
python manage.py runserver
```

El proyecto estará disponible en: **http://127.0.0.1:8000/**

---

## 🔧 Configuración

### Variables de Entorno

Crea un archivo `.env` en la raíz de `proyecto_principal/` con las siguientes variables:

```env
# Configuración de Django
DEBUG=True
SECRET_KEY=tu_clave_secreta_muy_segura_aqui_cambiar_en_produccion

# Configuración de Base de Datos MySQL
DATABASE_NAME=ferreteria_db
DATABASE_USER=tu_usuario_mysql
DATABASE_PASSWORD=tu_password_mysql
DATABASE_HOST=localhost
DATABASE_PORT=3306

# Configuración de Base de Datos (alternativa con URL)
# DATABASE_URL=mysql://usuario:password@localhost:3306/ferreteria_db
```

### Configuración de Producción

Para producción, asegúrate de:

1. Cambiar `DEBUG=False` en `.env`
2. Configurar `ALLOWED_HOSTS` en `settings.py`
3. Usar una `SECRET_KEY` segura y única
4. Configurar un servidor web (Nginx + Gunicorn)
5. Configurar SSL/HTTPS
6. Configurar backups automáticos de la base de datos

---

## 📁 Estructura del Proyecto

```
proyecto_principal/
├── categoria/              # Módulo de categorías de productos
│   ├── models.py          # Modelos de categorías
│   ├── views.py           # Vistas y lógica de negocio
│   ├── forms.py           # Formularios
│   ├── urls.py            # Rutas del módulo
│   ├── admin.py           # Configuración del admin
│   ├── static/            # Archivos estáticos (CSS, JS)
│   └── templates/         # Plantillas HTML
│
├── compra/                 # Módulo de compras a proveedores
│   ├── models.py          # Modelos de compras
│   ├── views.py           # Vistas de compras
│   ├── forms.py           # Formularios de compras
│   ├── static/            # JavaScript de compras
│   └── templates/         # Plantillas de compras
│
├── estadistica/           # Módulo de reportes y estadísticas
│   ├── views.py           # Vistas de estadísticas
│   └── templates/         # Plantillas con gráficos
│
├── home/                  # Módulo principal y modelos base
│   ├── models.py          # Modelos principales (Producto, Venta, Compra, etc.)
│   ├── views.py           # Vistas principales
│   ├── management/        # Comandos de gestión personalizados
│   ├── static/            # CSS y JS globales
│   ├── templates/         # Plantillas base
│   └── templatetags/      # Filtros y tags personalizados
│
├── producto/              # Módulo de gestión de productos
│   ├── models.py          # Modelos de productos
│   ├── views.py           # Vistas de productos
│   ├── forms.py           # Formularios de productos
│   ├── static/            # JavaScript de productos
│   └── templates/         # Plantillas de productos
│
├── proveedor/             # Módulo de proveedores
│   ├── models.py          # Modelos de proveedores
│   ├── views.py           # Vistas de proveedores
│   ├── forms.py           # Formularios de proveedores
│   ├── static/            # JavaScript de proveedores
│   └── templates/         # Plantillas de proveedores
│
├── usuario/               # Módulo de usuarios y autenticación
│   ├── models.py          # Modelo de Usuario personalizado
│   ├── views.py           # Vistas de autenticación y perfiles
│   ├── forms.py           # Formularios de usuario
│   ├── management/        # Comandos de gestión de usuarios
│   ├── static/            # CSS de usuarios
│   └── templates/         # Plantillas de login y perfiles
│
├── venta/                 # Módulo de ventas y reembolsos
│   ├── models.py          # Modelos de reembolsos
│   ├── views.py           # Vistas de ventas y reembolsos
│   ├── forms.py           # Formularios de ventas
│   ├── static/            # JavaScript de ventas
│   └── templates/         # Plantillas de ventas y reembolsos
│
├── proyecto_principal/    # Configuración principal de Django
│   ├── settings.py        # Configuración del proyecto
│   ├── urls.py            # URLs principales
│   ├── wsgi.py            # Configuración WSGI
│   └── asgi.py            # Configuración ASGI
│
├── documentacion/         # Documentación del proyecto
│   ├── Manual_Usuario_Sistema_Ferreteria.md
│   ├── Manual_Colaboradores_Proyecto_Ferreteria.md
│   └── Mejoras_Acordeones_Moviles.md
│
├── manage.py              # Script de gestión de Django
├── requirements.txt       # Dependencias del proyecto
├── env_example.txt        # Ejemplo de variables de entorno
└── README.md              # Este archivo
```

---

## 🎯 Módulos del Sistema

### 🏠 Home (Página Principal)
- Dashboard con resumen de movimientos recientes
- Accesos rápidos a funciones principales
- Vista de movimientos de inventario (compras y ventas)
- Navegación principal del sistema

### 📦 Productos
- Lista completa de productos con filtros
- Agregar, editar y eliminar productos (soft delete)
- Gestión de stock y precios
- Asignación de categorías múltiples
- Alertas de stock mínimo

### 🏷️ Categorías
- Gestión de categorías de productos
- Asignación múltiple de categorías a productos
- Soft delete con restauración

### 💰 Ventas
- Carrito de compras interactivo
- Registro de ventas con numeración automática
- Estados: Completada, Parcialmente Reembolsada, Reembolsada
- Sistema de reembolsos (total y parcial)
- Boletas configurables con datos de empresa
- Historial con filtros avanzados y búsqueda
- Información del usuario que realizó reembolsos

### 🛒 Compras
- Registro de compras a proveedores
- Control de estados de compra
- Historial completo con filtros
- Soft delete con restauración

### 👥 Proveedores
- Catálogo de proveedores
- Información de contacto completa
- Asociación con productos
- Historial de compras por proveedor

### 📊 Estadísticas
- Gráficos de ventas y compras
- Top productos más vendidos y comprados
- Análisis por categorías
- Tendencias temporales
- Resúmenes financieros

### 🔐 Usuarios y Perfiles
- Sistema de autenticación
- Gestión de perfiles de usuario
- Roles y permisos
- Configuración de perfil personal

---

## 🔍 Funcionalidades Detalladas

### Sistema de Reembolsos

El sistema permite realizar reembolsos tanto totales como parciales de ventas:

- **Reembolso Total**: Devuelve todo el stock y marca la venta como reembolsada
- **Reembolso Parcial**: Devuelve parte del stock, marcando la venta como parcialmente reembolsada
- **Eliminación de Reembolsos**: Al eliminar un reembolso, se restaura automáticamente:
  - El stock de los productos
  - Las cantidades en los detalles de la venta
  - Los valores y totales
  - El estado de la venta

### Estados de Ventas

- **COMPLETADA**: Venta finalizada sin reembolsos
- **PARCIALMENTE_REEMBOLSADA**: Venta con al menos un reembolso parcial
- **REEMBOLSADA**: Todos los productos de la venta han sido reembolsados

### Boletas Configurables

- Configuración de datos de empresa (nombre, RUT, dirección, etc.)
- Generación de boletas en formato PDF
- Personalización de formato de boleta

### Soft Delete

La mayoría de entidades del sistema implementan eliminación lógica:

- Productos, Categorías, Ventas, Compras pueden ser "eliminados" sin borrarse físicamente
- Posibilidad de restaurar elementos eliminados
- Los elementos eliminados no aparecen en las vistas normales pero se mantienen en la base de datos

### Búsqueda y Filtros

- Búsqueda en tiempo real con AJAX
- Filtros múltiples con etiquetas visuales
- Paginación eficiente
- Actualización dinámica sin recargar la página completa

### Modo Oscuro/Claro

- Toggle para cambiar entre modo oscuro y claro
- Preferencia guardada en localStorage
- Detección automática de preferencia del sistema
- Transiciones suaves

---

## 📝 Comandos Útiles

### Desarrollo

```bash
# Ejecutar servidor de desarrollo
python manage.py runserver

# Ejecutar en puerto específico
python manage.py runserver 8001

# Crear migraciones después de cambios en modelos
python manage.py makemigrations

# Crear migraciones para una app específica
python manage.py makemigrations nombre_app

# Aplicar migraciones
python manage.py migrate

# Ver estado de migraciones
python manage.py showmigrations

# Crear superusuario
python manage.py createsuperuser

# Ejecutar tests
python manage.py test

# Recopilar archivos estáticos
python manage.py collectstatic

# Abrir shell de Django
python manage.py shell

# Verificar configuración
python manage.py check
```

### Base de Datos

```bash
# Hacer backup de la base de datos (MySQL)
mysqldump -u usuario -p ferreteria_db > backup.sql

# Restaurar backup
mysql -u usuario -p ferreteria_db < backup.sql

# Acceder a MySQL
mysql -u usuario -p ferreteria_db
```

### Git

```bash
# Ver estado del repositorio
git status

# Ver ramas
git branch

# Cambiar de rama
git checkout nombre-rama

# Crear nueva rama
git checkout -b nueva-rama

# Agregar cambios
git add .
git add archivo_especifico.py

# Hacer commit
git commit -m "Descripción clara del cambio"

# Subir cambios
git push origin nombre-rama

# Actualizar desde remoto
git pull origin main

# Ver historial
git log --oneline

# Ver diferencias
git diff
```

---

## 🤝 Flujo de Trabajo

### Para Colaboradores Nuevos

1. **Clonar el repositorio**
   ```bash
   git clone https://github.com/Reta-001/management-system.git
   cd management-system/proyecto_principal
   ```

2. **Crear rama para tu funcionalidad**
   ```bash
   git checkout -b feature/nombre-funcionalidad
   # o
   git checkout -b fix/descripcion-bug
   ```

3. **Configurar entorno local**
   - Crear entorno virtual
   - Instalar dependencias
   - Configurar base de datos
   - Ejecutar migraciones

4. **Desarrollar funcionalidad**
   - Hacer cambios en el código
   - Probar localmente
   - Hacer commits frecuentes con mensajes claros

5. **Subir cambios**
   ```bash
   git add .
   git commit -m "Descripción del cambio"
   git push origin feature/nombre-funcionalidad
   ```

6. **Crear Pull Request**
   - Ir a GitHub
   - Crear Pull Request desde tu rama hacia `main`
   - Esperar revisión y aprobación
   - Resolver comentarios si los hay
   - Fusionar cambios después de aprobación

### Para Cambios Diarios

1. **Actualizar tu rama**
   ```bash
   git checkout main
   git pull origin main
   git checkout tu-rama
   git merge main
   ```

2. **Trabajar en tu funcionalidad**
   - Hacer cambios
   - Probar localmente
   - Hacer commits frecuentes

3. **Subir cambios regularmente**
   ```bash
   git push origin tu-rama
   ```

### Convenciones de Commits

Usa mensajes de commit claros y descriptivos:

```bash
# Buen ejemplo
git commit -m "feat: Agregar sistema de reembolsos parciales"
git commit -m "fix: Corregir cálculo de totales en ventas"
git commit -m "docs: Actualizar README con nuevas funcionalidades"
git commit -m "style: Mejorar diseño de botones en móvil"

# Prefijos comunes:
# feat: Nueva funcionalidad
# fix: Corrección de bug
# docs: Cambios en documentación
# style: Cambios de formato (no afectan código)
# refactor: Refactorización de código
# test: Agregar o modificar tests
# chore: Tareas de mantenimiento
```

---

## 🐛 Solución de Problemas

### Error de Base de Datos

**Problema:** `django.db.utils.OperationalError: (2002, "Can't connect to MySQL server")`

**Solución:**
- Verificar que MySQL esté corriendo
- Revisar credenciales en `.env`
- Verificar que la base de datos exista
- Comprobar que el puerto sea correcto (3306 por defecto)

```bash
# Verificar conexión MySQL
mysql -u usuario -p -h localhost
```

### Error de Dependencias

**Problema:** `ModuleNotFoundError` o errores al instalar paquetes

**Solución:**
- Asegurarse de tener el entorno virtual activado
- Actualizar pip: `pip install --upgrade pip`
- Reinstalar dependencias: `pip install -r requirements.txt --force-reinstall`

### Error de Migraciones

**Problema:** `django.db.migrations.exceptions.InconsistentMigrationHistory`

**Solución:**
```bash
# Ver estado de migraciones
python manage.py showmigrations

# Si hay conflictos, puedes:
# 1. Marcar migraciones como aplicadas (con cuidado)
python manage.py migrate --fake nombre_app migracion

# 2. O resetear migraciones (solo en desarrollo)
# Eliminar archivos de migración (excepto __init__.py)
# python manage.py makemigrations
# python manage.py migrate --fake-initial
```

### Error de Archivos Estáticos

**Problema:** CSS/JS no se cargan

**Solución:**
```bash
# Recopilar archivos estáticos
python manage.py collectstatic

# Verificar configuración en settings.py
# DEBUG=True en desarrollo
# STATIC_URL y STATIC_ROOT configurados
```

### Error de Permisos

**Problema:** No se pueden crear archivos o escribir en directorios

**Solución:**
- Verificar permisos de escritura en el directorio del proyecto
- En Linux/Mac: `chmod -R 755 proyecto_principal`
- En Windows: Ejecutar como administrador si es necesario

### Error de Puerto en Uso

**Problema:** `Error: That port is already in use`

**Solución:**
```bash
# Usar otro puerto
python manage.py runserver 8001

# O encontrar y cerrar el proceso
# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Linux/Mac:
lsof -ti:8000 | xargs kill -9
```

### Error de Git

**Problema:** Conflictos al hacer merge o pull

**Solución:**
```bash
# Ver estado
git status

# Ver conflictos
git diff

# Resolver conflictos manualmente en los archivos
# Luego:
git add archivos_resueltos
git commit -m "Resolve merge conflicts"

# Si quieres descartar cambios locales:
git checkout -- archivo
# O resetear completamente (¡cuidado!):
git reset --hard origin/main
```

---

## 📚 Documentación Adicional

El proyecto incluye documentación detallada en la carpeta `documentacion/`:

- **Manual_Usuario_Sistema_Ferreteria.md**: Guía completa para usuarios finales
- **Manual_Colaboradores_Proyecto_Ferreteria.md**: Guía para desarrolladores y colaboradores
- **Mejoras_Acordeones_Moviles.md**: Documentación técnica de mejoras específicas

### Recursos Externos

- [Documentación de Django](https://docs.djangoproject.com/)
- [Documentación de Bootstrap](https://getbootstrap.com/docs/5.3/)
- [Documentación de Chart.js](https://www.chartjs.org/docs/)
- [Bootstrap Icons](https://icons.getbootstrap.com/)

---

## 🎨 Características de la Interfaz

### Iconos del Sistema

- **Compras**: `bi-bag-check` (bolsa con check)
- **Ventas**: `bi-cash-coin` (moneda/dinero)
- **Productos**: `bi-box-seam` (caja)
- **Proveedores**: `bi-truck` (camión)
- **Categorías**: `bi-tags` (etiquetas)
- **Estadísticas**: `bi-graph-up` (gráfico)
- **Usuarios**: `bi-people` (personas)
- **Configuración**: `bi-gear` (engranaje)

### Temas y Colores

- **Modo Claro**: Fondo blanco, texto oscuro
- **Modo Oscuro**: Fondo oscuro, texto claro
- **Colores de Estado**:
  - Verde: Completada, En stock
  - Amarillo: Parcialmente reembolsada, Poco stock
  - Rojo: Reembolsada, Sin stock
  - Gris: Eliminado, Inactivo

---

## 🔒 Seguridad

### Buenas Prácticas Implementadas

- Variables de entorno para información sensible
- Protección CSRF en formularios
- Autenticación de usuarios
- Control de acceso por roles
- Validación de datos en formularios
- Sanitización de inputs
- Soft delete para mantener integridad referencial

### Recomendaciones para Producción

- Cambiar `SECRET_KEY` por una clave segura y única
- Configurar `DEBUG=False`
- Usar HTTPS
- Configurar `ALLOWED_HOSTS` correctamente
- Implementar rate limiting
- Configurar backups automáticos
- Usar un servidor web robusto (Nginx + Gunicorn)
- Implementar logging y monitoreo

---

## 📞 Contacto y Soporte

- **Repositorio**: https://github.com/Reta-001/management-system
- **Issues**: Usa la sección Issues de GitHub para reportar bugs o solicitar funcionalidades
- **Pull Requests**: Bienvenidos para mejoras y nuevas funcionalidades

---

## 🙏 Agradecimientos

Agradecemos especialmente a nuestro socio por confiar en nuestro equipo para el desarrollo de este sistema de gestión. Su visión y requerimientos fueron fundamentales para crear una solución que se adapta perfectamente a las necesidades de su negocio.

---

## 📄 Licencia

Este proyecto está bajo la Licencia MIT. Ver el archivo [LICENSE](LICENSE) para más detalles.

---

## 🚀 Próximas Mejoras

Algunas funcionalidades que podrían agregarse en el futuro:

- [ ] Exportación de reportes a Excel/PDF
- [ ] Notificaciones en tiempo real
- [ ] API REST para integraciones
- [ ] Aplicación móvil
- [ ] Sistema de puntos de fidelidad
- [ ] Integración con sistemas de pago
- [ ] Dashboard más avanzado con KPIs
- [ ] Sistema de alertas por email
- [ ] Multi-sucursal avanzado
- [ ] Auditoría completa de cambios

---

**¡Gracias por usar y contribuir al proyecto! 🎉**

*Última actualización: Diciembre 2025*

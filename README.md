# 🛒 Bodega Dival — Sistema de Gestión Digital
**Curso:** Diseño de Productos y Servicios | UTP Chimbote 2026  
**Tecnologías:** Python (Flask) + MySQL

---

## 📁 Estructura del proyecto
```
bodega/
├── app.py                  ← Aplicación Flask principal
├── database.sql            ← Esquema + datos iniciales MySQL
├── requirements.txt        ← Dependencias Python
├── templates/
│   ├── base.html           ← Layout base (sidebar + nav)
│   ├── login.html          ← Pantalla de acceso
│   ├── dashboard.html      ← Panel principal con KPIs
│   ├── ventas.html         ← Caja / registro de ventas (POS)
│   ├── inventario.html     ← Stock con semáforo
│   ├── fiados.html         ← Deudores
│   ├── reportes.html       ← Gráficos y estadísticas
│   └── usuarios.html       ← Gestión de usuarios
└── static/
    ├── css/style.css       ← Estilos (emerald + navy + gold)
    └── js/main.js          ← Scripts generales
```

---

## 🚀 INSTALACIÓN LOCAL (paso a paso)

### 1. Requisitos previos
- Python 3.10+
- MySQL 8.0+
- pip

### 2. Clonar / descomprimir el proyecto
```bash
cd bodega
```

### 3. Crear entorno virtual e instalar dependencias
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 4. Crear la base de datos MySQL
```bash
mysql -u root -p
```
Dentro de MySQL:
```sql
source database.sql;
```
O desde terminal:
```bash
mysql -u root -p < database.sql
```

### 5. Configurar credenciales MySQL en app.py
```python
app.config['MYSQL_HOST']     = 'localhost'
app.config['MYSQL_USER']     = 'root'       # tu usuario
app.config['MYSQL_PASSWORD'] = ''           # tu contraseña
app.config['MYSQL_DB']       = 'bodega_dival'
```

### 6. Ejecutar la aplicación
```bash
python app.py
```
Abrir navegador en: **http://localhost:5000**

---

## 🔑 Credenciales de prueba
| Email | Contraseña | Rol |
|-------|-----------|-----|
| admin@bodegadival.com | admin123 | Administrador |

---

## ☁️ DEPLOY GRATUITO EN RAILWAY (servidor real)

1. Crear cuenta en **https://railway.app**
2. Crear proyecto → "Deploy from GitHub"
3. Subir este proyecto a GitHub
4. Añadir plugin MySQL en Railway
5. Configurar variables de entorno:
   - `MYSQL_HOST` → desde Railway
   - `MYSQL_USER` → desde Railway
   - `MYSQL_PASSWORD` → desde Railway
   - `MYSQL_DB` → bodega_dival
6. Railway detecta automáticamente Flask y despliega

También funciona en **Render.com** (igual de gratuito).

---

## 📋 Módulos del sistema
| Módulo | Descripción |
|--------|-------------|
| 📊 Dashboard | KPIs del día, gráfico de ventas, alertas de stock |
| 🛒 Ventas | Caja POS con búsqueda rápida de productos |
| 📦 Inventario | Stock con semáforo Verde/Amarillo/Rojo |
| 📋 Fiados | Registro de deudores y pagos parciales |
| 📈 Reportes | Gráficos: ventas diarias, top productos, métodos de pago |
| 👥 Usuarios | Gestión de accesos (solo admin) |

---

*UTP Chimbote — Ingeniería de Software / Sistemas — 2026*

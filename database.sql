-- ============================================================
--  BODEGA DIVAL — Base de Datos MySQL
--  Sistema Digital de Monitoreo de Ventas y Stock
--  Curso: Diseño de Productos y Servicios — UTP Chimbote
-- ============================================================

CREATE DATABASE IF NOT EXISTS bodega_dival CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE bodega_dival;

-- ── USUARIOS ──────────────────────────────────────────────
CREATE TABLE usuarios (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(100) NOT NULL,
    email       VARCHAR(120) UNIQUE NOT NULL,
    password    VARCHAR(256) NOT NULL,
    rol         ENUM('admin','vendedor') DEFAULT 'vendedor',
    activo      TINYINT(1) DEFAULT 1,
    creado_en   DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ── CATEGORÍAS ────────────────────────────────────────────
CREATE TABLE categorias (
    id      INT AUTO_INCREMENT PRIMARY KEY,
    nombre  VARCHAR(80) NOT NULL UNIQUE
);

-- ── PRODUCTOS ─────────────────────────────────────────────
CREATE TABLE productos (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    nombre          VARCHAR(150) NOT NULL,
    categoria_id    INT,
    precio_venta    DECIMAL(10,2) NOT NULL DEFAULT 0,
    precio_costo    DECIMAL(10,2) NOT NULL DEFAULT 0,
    stock_actual    INT NOT NULL DEFAULT 0,
    stock_minimo    INT NOT NULL DEFAULT 5,
    unidad          VARCHAR(30) DEFAULT 'unid.',
    activo          TINYINT(1) DEFAULT 1,
    creado_en       DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (categoria_id) REFERENCES categorias(id) ON DELETE SET NULL
);

-- ── VENTAS (cabecera) ─────────────────────────────────────
CREATE TABLE ventas (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id      INT,
    cliente_nombre  VARCHAR(100) DEFAULT 'Cliente General',
    total           DECIMAL(10,2) NOT NULL DEFAULT 0,
    metodo_pago     ENUM('efectivo','yape','plin','transferencia','fiado') DEFAULT 'efectivo',
    estado          ENUM('completada','anulada') DEFAULT 'completada',
    fecha           DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE SET NULL
);

-- ── DETALLE DE VENTAS ─────────────────────────────────────
CREATE TABLE detalle_ventas (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    venta_id        INT NOT NULL,
    producto_id     INT NOT NULL,
    cantidad        INT NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    subtotal        DECIMAL(10,2) NOT NULL,
    FOREIGN KEY (venta_id)    REFERENCES ventas(id)    ON DELETE CASCADE,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE RESTRICT
);

-- ── FIADOS (deudores) ─────────────────────────────────────
CREATE TABLE fiados (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    cliente     VARCHAR(100) NOT NULL,
    telefono    VARCHAR(20),
    monto       DECIMAL(10,2) NOT NULL DEFAULT 0,
    descripcion TEXT,
    estado      ENUM('pendiente','pagado','parcial') DEFAULT 'pendiente',
    fecha       DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_pago  DATETIME
);

-- ── PAGOS DE FIADOS ───────────────────────────────────────
CREATE TABLE pagos_fiados (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    fiado_id    INT NOT NULL,
    monto       DECIMAL(10,2) NOT NULL,
    fecha       DATETIME DEFAULT CURRENT_TIMESTAMP,
    nota        VARCHAR(255),
    FOREIGN KEY (fiado_id) REFERENCES fiados(id) ON DELETE CASCADE
);

-- ── MOVIMIENTOS DE STOCK ──────────────────────────────────
CREATE TABLE movimientos_stock (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    producto_id     INT NOT NULL,
    tipo            ENUM('entrada','salida','ajuste') NOT NULL,
    cantidad        INT NOT NULL,
    motivo          VARCHAR(200),
    usuario_id      INT,
    fecha           DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (producto_id) REFERENCES productos(id) ON DELETE CASCADE,
    FOREIGN KEY (usuario_id)  REFERENCES usuarios(id)  ON DELETE SET NULL
);

-- ============================================================
--  DATOS INICIALES
-- ============================================================

-- Admin por defecto  (password: admin123)
INSERT INTO usuarios (nombre, email, password, rol) VALUES
('Administrador', 'admin@bodegadival.com',
 'pbkdf2:sha256:260000$bodegadival$a8f5f167f44f4964e20010b9d3b5c4d7a9c3f4e1b2d6e8f0a1c3e5d7f9b2d4e6',
 'admin');

-- Categorías
INSERT INTO categorias (nombre) VALUES
('Abarrotes'),('Bebidas'),('Lácteos'),('Snacks'),
('Limpieza'),('Gas'),('Panadería'),('Huevos');

-- Productos iniciales
INSERT INTO productos (nombre, categoria_id, precio_venta, precio_costo, stock_actual, stock_minimo, unidad) VALUES
('Arroz Supremo 1kg',     1, 3.50, 2.80, 40, 10, 'kg'),
('Azúcar 1kg',            1, 2.80, 2.20, 35, 10, 'kg'),
('Aceite Capullo 1L',     1, 8.50, 7.00,  8,  6, 'bot.'),
('Coca Cola 600ml',       2, 3.00, 2.20, 25, 10, 'unid.'),
('Agua San Luis 625ml',   2, 1.00, 0.70, 30, 10, 'unid.'),
('Leche Gloria 400ml',    3, 3.20, 2.60, 15, 8,  'lata'),
('Sabritas 40g',          4, 1.00, 0.70, 20, 8,  'unid.'),
('Lejía Clorox 500ml',    5, 4.50, 3.50,  5, 4,  'bot.'),
('Balón Gas 10kg',        6, 38.0,32.00, 12, 5,  'unid.'),
('Balón Gas 45kg',        6,145.0,130.0,  4, 2,  'unid.'),
('Pan Francés',           7, 0.20, 0.12, 100,30, 'unid.'),
('Huevo Blanco x30',      8,12.00,10.00, 20, 6,  'caja'),
('Fideo Lavaggi 500g',    1, 2.50, 1.90, 22, 8,  'paq.'),
('Jabón Bolivar 240g',    5, 2.00, 1.50, 10, 4,  'unid.'),
('Yogurt Gloria 180ml',   3, 1.50, 1.10,  4, 5,  'unid.');

-- Fiado de ejemplo
INSERT INTO fiados (cliente, telefono, monto, descripcion) VALUES
('María López', '987654321', 15.50, 'Leche + pan + arroz del 05/06'),
('Carlos Ruiz',  NULL,        8.00, 'Balón de gas pequeño');

"""
BODEGA DIVAL — Sistema Digital de Monitoreo de Ventas y Stock
Flask + MySQL | Curso: Diseño de Productos y Servicios — UTP Chimbote
"""

from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime, date, timedelta
import json

app = Flask(__name__)
app.secret_key = 'bodega_dival_utp_2026_secret'

# ── MySQL CONFIG ──────────────────────────────────────────────────────────────
app.config['MYSQL_HOST']     = 'localhost'
app.config['MYSQL_USER']     = 'root'         # Cambia según tu MySQL
app.config['MYSQL_PASSWORD'] = 'josie'             # Cambia según tu MySQL
app.config['MYSQL_DB']       = 'bodega_dival'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

mysql = MySQL(app)

# ── DECORADORES ───────────────────────────────────────────────────────────────
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('rol') != 'admin':
            flash('Acceso restringido a administradores.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated

# ── HELPERS ───────────────────────────────────────────────────────────────────
def get_cursor():
    return mysql.connection.cursor()

def semaforo(stock_actual, stock_minimo):
    if stock_actual <= 0:
        return 'rojo'
    if stock_actual <= stock_minimo:
        return 'amarillo'
    return 'verde'

# ═════════════════════════════════════════════════════════════════════════════
#  AUTH
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form['email']
        password = request.form['password']
        cur = get_cursor()
        cur.execute("SELECT * FROM usuarios WHERE email=%s AND activo=1", (email,))
        user = cur.fetchone()
        cur.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['nombre']  = user['nombre']
            session['rol']     = user['rol']
            return redirect(url_for('dashboard'))
        flash('Credenciales incorrectas.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ═════════════════════════════════════════════════════════════════════════════
#  DASHBOARD
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/')
@login_required
def dashboard():
    cur = get_cursor()
    hoy = date.today()

    # Ventas del día
    cur.execute("""
        SELECT COUNT(*) AS total_ventas, COALESCE(SUM(total),0) AS ingresos
        FROM ventas WHERE DATE(fecha)=%s AND estado='completada'
    """, (hoy,))
    ventas_hoy = cur.fetchone()

    # Productos totales activos
    cur.execute("SELECT COUNT(*) AS total FROM productos WHERE activo=1")
    total_productos = cur.fetchone()['total']

    # Valor del inventario
    cur.execute("SELECT COALESCE(SUM(stock_actual * precio_costo),0) AS valor FROM productos WHERE activo=1")
    valor_inventario = cur.fetchone()['valor']

    # Productos con stock bajo
    cur.execute("""
        SELECT p.*, c.nombre AS categoria
        FROM productos p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.activo=1 AND p.stock_actual <= p.stock_minimo
        ORDER BY p.stock_actual ASC LIMIT 8
    """)
    stock_bajo = cur.fetchall()
    for p in stock_bajo:
        p['semaforo'] = semaforo(p['stock_actual'], p['stock_minimo'])

    # Productos más vendidos (últimos 30 días)
    cur.execute("""
        SELECT p.nombre, SUM(dv.cantidad) AS total_vendido
        FROM detalle_ventas dv
        JOIN productos p ON dv.producto_id = p.id
        JOIN ventas v ON dv.venta_id = v.id
        WHERE v.fecha >= %s AND v.estado='completada'
        GROUP BY p.id ORDER BY total_vendido DESC LIMIT 6
    """, (hoy - timedelta(days=30),))
    mas_vendidos = cur.fetchall()

    # Ventas últimos 7 días (para gráfico)
    cur.execute("""
        SELECT DATE(fecha) AS dia, COALESCE(SUM(total),0) AS total
        FROM ventas WHERE fecha >= %s AND estado='completada'
        GROUP BY DATE(fecha) ORDER BY dia
    """, (hoy - timedelta(days=6),))
    ventas_semana = cur.fetchall()

    # Fiados pendientes
    cur.execute("""
        SELECT COUNT(*) AS n, COALESCE(SUM(monto),0) AS total
        FROM fiados WHERE estado IN ('pendiente','parcial')
    """)
    fiados_pend = cur.fetchone()

    cur.close()

    # Preparar datos gráfico
    labels = [(hoy - timedelta(days=6-i)).strftime('%a %d') for i in range(7)]
    datos_grafico = {d['dia'].strftime('%a %d'): float(d['total']) for d in ventas_semana}
    valores_grafico = [datos_grafico.get(l, 0) for l in labels]

    return render_template('dashboard.html',
        ventas_hoy=ventas_hoy, total_productos=total_productos,
        valor_inventario=valor_inventario, stock_bajo=stock_bajo,
        mas_vendidos=mas_vendidos, fiados_pend=fiados_pend,
        labels=json.dumps(labels), valores=json.dumps(valores_grafico)
    )

# ═════════════════════════════════════════════════════════════════════════════
#  INVENTARIO / PRODUCTOS
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/inventario')
@login_required
def inventario():
    cur = get_cursor()
    cur.execute("""
        SELECT p.*, c.nombre AS categoria
        FROM productos p
        LEFT JOIN categorias c ON p.categoria_id = c.id
        WHERE p.activo=1 ORDER BY c.nombre, p.nombre
    """)
    productos = cur.fetchall()
    for p in productos:
        p['semaforo'] = semaforo(p['stock_actual'], p['stock_minimo'])

    cur.execute("SELECT * FROM categorias ORDER BY nombre")
    categorias = cur.fetchall()
    cur.close()
    return render_template('inventario.html', productos=productos, categorias=categorias)

@app.route('/inventario/agregar', methods=['POST'])
@login_required
def agregar_producto():
    d = request.form
    cur = get_cursor()
    cur.execute("""
        INSERT INTO productos (nombre, categoria_id, precio_venta, precio_costo,
                               stock_actual, stock_minimo, unidad)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
    """, (d['nombre'], d['categoria_id'], d['precio_venta'], d['precio_costo'],
          d['stock_actual'], d['stock_minimo'], d['unidad']))
    pid = cur.lastrowid
    # movimiento entrada inicial
    cur.execute("""
        INSERT INTO movimientos_stock (producto_id, tipo, cantidad, motivo, usuario_id)
        VALUES (%s,'entrada',%s,'Stock inicial',%s)
    """, (pid, d['stock_actual'], session['user_id']))
    mysql.connection.commit()
    cur.close()
    flash('Producto agregado correctamente.', 'success')
    return redirect(url_for('inventario'))

@app.route('/inventario/editar/<int:pid>', methods=['POST'])
@login_required
def editar_producto(pid):
    d = request.form
    cur = get_cursor()
    cur.execute("""
        UPDATE productos SET nombre=%s, categoria_id=%s, precio_venta=%s,
        precio_costo=%s, stock_minimo=%s, unidad=%s WHERE id=%s
    """, (d['nombre'], d['categoria_id'], d['precio_venta'],
          d['precio_costo'], d['stock_minimo'], d['unidad'], pid))
    mysql.connection.commit()
    cur.close()
    flash('Producto actualizado.', 'success')
    return redirect(url_for('inventario'))

@app.route('/inventario/ajustar_stock/<int:pid>', methods=['POST'])
@login_required
def ajustar_stock(pid):
    cantidad = int(request.form['cantidad'])
    tipo     = request.form['tipo']   # entrada | salida | ajuste
    motivo   = request.form.get('motivo', 'Ajuste manual')
    cur = get_cursor()
    if tipo == 'entrada':
        cur.execute("UPDATE productos SET stock_actual = stock_actual + %s WHERE id=%s", (cantidad, pid))
    elif tipo == 'salida':
        cur.execute("UPDATE productos SET stock_actual = GREATEST(0, stock_actual - %s) WHERE id=%s", (cantidad, pid))
    else:
        cur.execute("UPDATE productos SET stock_actual = %s WHERE id=%s", (cantidad, pid))
    cur.execute("""
        INSERT INTO movimientos_stock (producto_id, tipo, cantidad, motivo, usuario_id)
        VALUES (%s,%s,%s,%s,%s)
    """, (pid, tipo, cantidad, motivo, session['user_id']))
    mysql.connection.commit()
    cur.close()
    flash('Stock actualizado.', 'success')
    return redirect(url_for('inventario'))

@app.route('/inventario/eliminar/<int:pid>', methods=['POST'])
@admin_required
def eliminar_producto(pid):
    cur = get_cursor()
    cur.execute("UPDATE productos SET activo=0 WHERE id=%s", (pid,))
    mysql.connection.commit()
    cur.close()
    flash('Producto eliminado.', 'warning')
    return redirect(url_for('inventario'))

# ═════════════════════════════════════════════════════════════════════════════
#  VENTAS
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/ventas')
@login_required
def ventas():
    cur = get_cursor()
    cur.execute("""
        SELECT v.*, u.nombre AS vendedor
        FROM ventas v LEFT JOIN usuarios u ON v.usuario_id = u.id
        ORDER BY v.fecha DESC LIMIT 100
    """)
    ventas_list = cur.fetchall()

    cur.execute("""
        SELECT p.id, p.nombre, p.precio_venta, p.stock_actual, c.nombre AS categoria
        FROM productos p LEFT JOIN categorias c ON p.categoria_id=c.id
        WHERE p.activo=1 AND p.stock_actual > 0
        ORDER BY p.nombre
    """)
    productos = cur.fetchall()
    cur.close()
    return render_template('ventas.html', ventas=ventas_list, productos=productos)

@app.route('/ventas/registrar', methods=['POST'])
@login_required
def registrar_venta():
    data = request.get_json()
    cliente  = data.get('cliente', 'Cliente General')
    metodo   = data.get('metodo_pago', 'efectivo')
    items    = data.get('items', [])

    if not items:
        return jsonify({'ok': False, 'msg': 'Sin productos'}), 400

    cur = get_cursor()
    total = sum(i['cantidad'] * i['precio'] for i in items)

    cur.execute("""
        INSERT INTO ventas (usuario_id, cliente_nombre, total, metodo_pago)
        VALUES (%s,%s,%s,%s)
    """, (session['user_id'], cliente, total, metodo))
    venta_id = cur.lastrowid

    for item in items:
        subtotal = item['cantidad'] * item['precio']
        cur.execute("""
            INSERT INTO detalle_ventas (venta_id, producto_id, cantidad, precio_unitario, subtotal)
            VALUES (%s,%s,%s,%s,%s)
        """, (venta_id, item['id'], item['cantidad'], item['precio'], subtotal))
        cur.execute("""
            UPDATE productos SET stock_actual = GREATEST(0, stock_actual - %s) WHERE id=%s
        """, (item['cantidad'], item['id']))
        cur.execute("""
            INSERT INTO movimientos_stock (producto_id, tipo, cantidad, motivo, usuario_id)
            VALUES (%s,'salida',%s,%s,%s)
        """, (item['id'], item['cantidad'], f'Venta #{venta_id}', session['user_id']))

    # Si es fiado, crear registro automático
    if metodo == 'fiado':
        cur.execute("""
            INSERT INTO fiados (cliente, monto, descripcion)
            VALUES (%s, %s, %s)
        """, (cliente, total, f'Venta #{venta_id} del {datetime.now().strftime("%d/%m/%Y")}'))

    mysql.connection.commit()
    cur.close()
    return jsonify({'ok': True, 'venta_id': venta_id, 'total': total})

@app.route('/ventas/detalle/<int:vid>')
@login_required
def detalle_venta(vid):
    cur = get_cursor()
    cur.execute("SELECT v.*, u.nombre AS vendedor FROM ventas v LEFT JOIN usuarios u ON v.usuario_id=u.id WHERE v.id=%s", (vid,))
    venta = cur.fetchone()
    cur.execute("""
        SELECT dv.*, p.nombre FROM detalle_ventas dv
        JOIN productos p ON dv.producto_id=p.id WHERE dv.venta_id=%s
    """, (vid,))
    detalle = cur.fetchall()
    cur.close()
    return jsonify({'venta': venta, 'detalle': detalle})

@app.route('/ventas/anular/<int:vid>', methods=['POST'])
@admin_required
def anular_venta(vid):
    cur = get_cursor()
    cur.execute("SELECT estado FROM ventas WHERE id=%s", (vid,))
    v = cur.fetchone()
    if v and v['estado'] == 'completada':
        cur.execute("UPDATE ventas SET estado='anulada' WHERE id=%s", (vid,))
        # Devolver stock
        cur.execute("SELECT * FROM detalle_ventas WHERE venta_id=%s", (vid,))
        for item in cur.fetchall():
            cur.execute("UPDATE productos SET stock_actual=stock_actual+%s WHERE id=%s",
                        (item['cantidad'], item['producto_id']))
        mysql.connection.commit()
        flash('Venta anulada y stock restaurado.', 'warning')
    cur.close()
    return redirect(url_for('ventas'))

# ═════════════════════════════════════════════════════════════════════════════
#  FIADOS
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/fiados')
@login_required
def fiados():
    cur = get_cursor()
    cur.execute("SELECT * FROM fiados ORDER BY estado, fecha DESC")
    fiados_list = cur.fetchall()
    # Total pendiente
    cur.execute("SELECT COALESCE(SUM(monto),0) AS total FROM fiados WHERE estado IN ('pendiente','parcial')")
    total_pendiente = cur.fetchone()['total']
    cur.close()
    return render_template('fiados.html', fiados=fiados_list, total_pendiente=total_pendiente)

@app.route('/fiados/agregar', methods=['POST'])
@login_required
def agregar_fiado():
    d = request.form
    cur = get_cursor()
    cur.execute("""
        INSERT INTO fiados (cliente, telefono, monto, descripcion)
        VALUES (%s,%s,%s,%s)
    """, (d['cliente'], d.get('telefono',''), d['monto'], d.get('descripcion','')))
    mysql.connection.commit()
    cur.close()
    flash('Fiado registrado.', 'success')
    return redirect(url_for('fiados'))

@app.route('/fiados/pagar/<int:fid>', methods=['POST'])
@login_required
def pagar_fiado(fid):
    monto_pago = float(request.form['monto_pago'])
    nota       = request.form.get('nota', '')
    cur = get_cursor()
    cur.execute("SELECT monto FROM fiados WHERE id=%s", (fid,))
    fiado = cur.fetchone()
    cur.execute("INSERT INTO pagos_fiados (fiado_id, monto, nota) VALUES (%s,%s,%s)",
                (fid, monto_pago, nota))
    # Calcular total pagado
    cur.execute("SELECT COALESCE(SUM(monto),0) AS pagado FROM pagos_fiados WHERE fiado_id=%s", (fid,))
    pagado = cur.fetchone()['pagado']
    if pagado >= fiado['monto']:
        cur.execute("UPDATE fiados SET estado='pagado', fecha_pago=%s WHERE id=%s",
                    (datetime.now(), fid))
    else:
        cur.execute("UPDATE fiados SET estado='parcial' WHERE id=%s", (fid,))
    mysql.connection.commit()
    cur.close()
    flash('Pago registrado correctamente.', 'success')
    return redirect(url_for('fiados'))

# ═════════════════════════════════════════════════════════════════════════════
#  REPORTES
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/reportes')
@login_required
def reportes():
    cur = get_cursor()
    hoy = date.today()

    # Ventas por día (últimos 30 días)
    cur.execute("""
        SELECT DATE(fecha) AS dia, COUNT(*) AS n_ventas,
               COALESCE(SUM(total),0) AS total
        FROM ventas WHERE fecha >= %s AND estado='completada'
        GROUP BY DATE(fecha) ORDER BY dia
    """, (hoy - timedelta(days=29),))
    ventas_30 = cur.fetchall()

    # Top 10 productos más vendidos
    cur.execute("""
        SELECT p.nombre, SUM(dv.cantidad) AS qty, SUM(dv.subtotal) AS ingreso
        FROM detalle_ventas dv
        JOIN productos p ON dv.producto_id=p.id
        JOIN ventas v ON dv.venta_id=v.id
        WHERE v.estado='completada'
        GROUP BY p.id ORDER BY qty DESC LIMIT 10
    """)
    top_productos = cur.fetchall()

    # Ventas por método de pago
    cur.execute("""
        SELECT metodo_pago, COUNT(*) AS n, SUM(total) AS total
        FROM ventas WHERE estado='completada'
        GROUP BY metodo_pago
    """)
    por_metodo = cur.fetchall()

    # Resumen general
    cur.execute("""
        SELECT COUNT(*) AS total_ventas, COALESCE(SUM(total),0) AS total_ingresos
        FROM ventas WHERE estado='completada'
    """)
    resumen = cur.fetchone()

    cur.close()

    labels_30  = [str(r['dia']) for r in ventas_30]
    valores_30 = [float(r['total']) for r in ventas_30]

    return render_template('reportes.html',
        ventas_30=ventas_30, top_productos=top_productos,
        por_metodo=por_metodo, resumen=resumen,
        labels_30=json.dumps(labels_30),
        valores_30=json.dumps(valores_30),
        labels_prod=json.dumps([p['nombre'] for p in top_productos]),
        valores_prod=json.dumps([int(p['qty']) for p in top_productos]),
        labels_metodo=json.dumps([m['metodo_pago'] for m in por_metodo]),
        valores_metodo=json.dumps([float(m['total']) for m in por_metodo])
    )

# ═════════════════════════════════════════════════════════════════════════════
#  USUARIOS (solo admin)
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/usuarios')
@admin_required
def usuarios():
    cur = get_cursor()
    cur.execute("SELECT id, nombre, email, rol, activo, creado_en FROM usuarios ORDER BY nombre")
    users = cur.fetchall()
    cur.close()
    return render_template('usuarios.html', usuarios=users)

@app.route('/usuarios/agregar', methods=['POST'])
@admin_required
def agregar_usuario():
    d = request.form
    hashed = generate_password_hash(d['password'])
    cur = get_cursor()
    try:
        cur.execute("""
            INSERT INTO usuarios (nombre, email, password, rol)
            VALUES (%s,%s,%s,%s)
        """, (d['nombre'], d['email'], hashed, d['rol']))
        mysql.connection.commit()
        flash('Usuario creado.', 'success')
    except Exception:
        flash('El email ya está en uso.', 'danger')
    cur.close()
    return redirect(url_for('usuarios'))

@app.route('/usuarios/toggle/<int:uid>', methods=['POST'])
@admin_required
def toggle_usuario(uid):
    cur = get_cursor()
    cur.execute("UPDATE usuarios SET activo = NOT activo WHERE id=%s AND id != %s",
                (uid, session['user_id']))
    mysql.connection.commit()
    cur.close()
    return redirect(url_for('usuarios'))

# ═════════════════════════════════════════════════════════════════════════════
#  API — búsqueda de productos (para autocomplete en caja)
# ═════════════════════════════════════════════════════════════════════════════
@app.route('/api/productos')
@login_required
def api_productos():
    q = request.args.get('q', '')
    cur = get_cursor()
    cur.execute("""
        SELECT id, nombre, precio_venta, stock_actual, unidad
        FROM productos WHERE activo=1 AND nombre LIKE %s AND stock_actual > 0
        LIMIT 10
    """, (f'%{q}%',))
    productos = cur.fetchall()
    cur.close()
    return jsonify(productos)

# ─────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

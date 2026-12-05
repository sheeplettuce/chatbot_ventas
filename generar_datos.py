"""
generar_datos.py
Crea la base de datos SQLite "tienda.db" de la tienda ficticia TecnoAgs:
  - productos: catálogo con precios, existencias, etiquetas y promociones
  - pedidos y pedido_items: historial de compras ficticio (para las recomendaciones)
Uso:  python generar_datos.py
"""
import random
import sqlite3

random.seed(42)

# (sku, nombre, categoria, descripcion, precio, existencias, etiquetas, promocion)
PRODUCTOS = [
    # Laptops
    ("LAP-001", "Laptop Lenovo IdeaPad Slim 3", "Laptops", "Laptop de 15.6 pulgadas, Ryzen 5, 8 GB RAM, SSD 512 GB. Ideal para escuela y oficina.", 11999, 8, "estudiante,oficina,ligera", ""),
    ("LAP-002", "Laptop HP 15 Core i3", "Laptops", "Laptop de 15.6 pulgadas, Intel Core i3, 8 GB RAM, SSD 256 GB. Económica para tareas básicas.", 8999, 12, "economica,estudiante,basica", "10% de descuento pagando en efectivo"),
    ("LAP-003", "Laptop ASUS TUF Gaming F15", "Laptops", "Laptop gamer con Core i5, 16 GB RAM, tarjeta gráfica RTX 4050 y pantalla de 144 Hz.", 21999, 4, "gamer,potente,diseno", ""),
    ("LAP-004", "Laptop Acer Aspire 5 Core i7", "Laptops", "Laptop de 15.6 pulgadas con Core i7, 16 GB RAM y SSD 1 TB. Buena para programación y edición.", 16499, 5, "programacion,potente,oficina", ""),
    ("LAP-005", "MacBook Air M2 13 pulgadas", "Laptops", "Laptop ultraligera de Apple con chip M2, 8 GB RAM, SSD 256 GB y batería de todo el día.", 19999, 3, "ligera,bateria,diseno", ""),
    ("LAP-006", "Chromebook Samsung 4", "Laptops", "Chromebook de 11.6 pulgadas, 4 GB RAM, ideal para navegar y clases en línea.", 4999, 10, "economica,estudiante,basica", ""),
    # Mouse
    ("MOU-001", "Mouse inalámbrico Logitech M170", "Mouse", "Mouse inalámbrico compacto con receptor USB y batería de hasta 12 meses.", 229, 40, "inalambrico,economico,oficina", ""),
    ("MOU-002", "Mouse Logitech MX Master 3S", "Mouse", "Mouse ergonómico avanzado, silencioso, con scroll electromagnético y conexión Bluetooth.", 2199, 7, "ergonomico,profesional,bluetooth", ""),
    ("MOU-003", "Mouse gamer Redragon Cobra", "Mouse", "Mouse gamer con luces RGB, 7 botones programables y sensor de 12400 DPI.", 399, 25, "gamer,rgb,economico", "2x1 en mouse gamer este fin de semana"),
    ("MOU-004", "Mouse vertical ergonómico Perfect Choice", "Mouse", "Mouse vertical inalámbrico que reduce la tensión en la muñeca.", 449, 15, "ergonomico,inalambrico,oficina", ""),
    # Teclados
    ("TEC-001", "Teclado mecánico Redragon Kumara", "Teclados", "Teclado mecánico compacto con switches rojos e iluminación LED.", 699, 18, "gamer,mecanico,rgb", ""),
    ("TEC-002", "Teclado inalámbrico Logitech K380", "Teclados", "Teclado Bluetooth multidispositivo, compacto y silencioso, para computadora, tableta y celular.", 649, 20, "bluetooth,portatil,oficina", ""),
    ("TEC-003", "Combo teclado y mouse Logitech MK270", "Teclados", "Combo inalámbrico de teclado y mouse con un solo receptor USB.", 499, 30, "inalambrico,oficina,economico", ""),
    ("TEC-004", "Teclado mecánico Logitech G Pro X", "Teclados", "Teclado mecánico profesional para esports con switches intercambiables.", 2499, 5, "gamer,mecanico,profesional", ""),
    # Audífonos
    ("AUD-001", "Audífonos Sony WH-CH520", "Audífonos", "Audífonos inalámbricos de diadema con Bluetooth y hasta 50 horas de batería.", 999, 14, "bluetooth,bateria,musica", ""),
    ("AUD-002", "Audífonos gamer HyperX Cloud Stinger 2", "Audífonos", "Audífonos gamer con micrófono abatible y sonido envolvente.", 899, 11, "gamer,microfono,comodos", ""),
    ("AUD-003", "Audífonos Sony WH-1000XM5", "Audífonos", "Audífonos premium con cancelación de ruido líder y 30 horas de batería.", 6999, 4, "cancelacion de ruido,premium,viaje", ""),
    ("AUD-004", "Audífonos in-ear JBL Tune Flex", "Audífonos", "Audífonos inalámbricos tipo botón con cancelación de ruido y estuche de carga.", 1499, 16, "bluetooth,deporte,portatil", "Envío gratis"),
    ("AUD-005", "Audífonos con cable Xiaomi Mi Basic", "Audífonos", "Audífonos in-ear con cable y micrófono, conector de 3.5 mm.", 149, 50, "economico,microfono,cable", ""),
    # Monitores
    ("MON-001", "Monitor Samsung 24 pulgadas Full HD", "Monitores", "Monitor de 24 pulgadas, resolución Full HD, panel IPS y entrada HDMI.", 2499, 9, "oficina,hdmi,full hd", ""),
    ("MON-002", "Monitor gamer LG UltraGear 27 pulgadas", "Monitores", "Monitor gamer de 27 pulgadas, 165 Hz, QHD y 1 ms de respuesta.", 5999, 6, "gamer,qhd,165hz", ""),
    ("MON-003", "Monitor Dell 27 pulgadas 4K", "Monitores", "Monitor 4K de 27 pulgadas con colores precisos para diseño y edición de foto.", 7999, 3, "diseno,4k,profesional", ""),
    ("MON-004", "Monitor portátil Asus ZenScreen 15.6", "Monitores", "Monitor portátil USB-C de 15.6 pulgadas, ligero, ideal como segunda pantalla.", 4299, 5, "portatil,usb-c,segunda pantalla", ""),
    # Almacenamiento
    ("ALM-001", "Memoria USB Kingston 64 GB", "Almacenamiento", "Memoria USB 3.2 de 64 GB, compacta y resistente.", 119, 80, "usb,economico,portatil", ""),
    ("ALM-002", "Memoria USB SanDisk 128 GB", "Almacenamiento", "Memoria USB 3.0 de 128 GB con alta velocidad de transferencia.", 219, 60, "usb,portatil", ""),
    ("ALM-003", "Disco SSD Kingston 480 GB", "Almacenamiento", "Unidad de estado sólido SATA de 480 GB para acelerar tu computadora.", 599, 25, "ssd,velocidad,actualizacion", ""),
    ("ALM-004", "Disco SSD NVMe Samsung 980 1 TB", "Almacenamiento", "SSD NVMe M.2 de 1 TB con velocidades de hasta 3500 MB/s.", 1499, 12, "ssd,nvme,velocidad", ""),
    ("ALM-005", "Disco duro externo Seagate 2 TB", "Almacenamiento", "Disco duro portátil USB 3.0 de 2 TB para respaldos.", 1299, 15, "respaldo,portatil,externo", "Envío gratis"),
    ("ALM-006", "Memoria microSD Samsung 128 GB", "Almacenamiento", "Tarjeta microSD con adaptador, ideal para celular, cámara o consola.", 249, 40, "celular,camara,microsd", ""),
    # Mochilas y accesorios
    ("MOC-001", "Mochila para laptop Targus 15.6", "Mochilas", "Mochila acolchada para laptop de hasta 15.6 pulgadas, resistente al agua.", 699, 20, "laptop,escuela,resistente", ""),
    ("MOC-002", "Mochila antirrobo Xiaomi", "Mochilas", "Mochila con cierre oculto, puerto USB y compartimento para laptop de 15.6 pulgadas.", 899, 12, "antirrobo,laptop,viaje", ""),
    ("MOC-003", "Funda para laptop 14 pulgadas", "Mochilas", "Funda delgada de neopreno para laptop de 13 a 14 pulgadas.", 249, 30, "funda,ligera,laptop", ""),
    ("ACC-001", "Base enfriadora para laptop Havit", "Accesorios", "Base con 5 ventiladores y altura ajustable para laptops de hasta 17 pulgadas.", 449, 14, "laptop,gamer,ventilacion", ""),
    ("ACC-002", "Hub USB-C 7 en 1 Ugreen", "Accesorios", "Adaptador USB-C con HDMI 4K, 3 puertos USB, lector SD y carga de 100 W.", 899, 18, "usb-c,hdmi,adaptador", ""),
    ("ACC-003", "Cable HDMI 2.1 de 2 metros", "Accesorios", "Cable HDMI de alta velocidad compatible con 4K a 120 Hz y 8K.", 199, 50, "hdmi,cable,monitor", ""),
    ("ACC-004", "Mouse pad gamer XL", "Accesorios", "Tapete extragrande de 90 x 40 cm con base antideslizante.", 249, 35, "gamer,mouse,escritorio", ""),
    ("ACC-005", "Soporte para laptop de aluminio", "Accesorios", "Soporte ajustable que eleva la laptop a la altura de los ojos.", 399, 20, "ergonomico,laptop,oficina", ""),
    ("ACC-006", "Cargador USB-C 65 W Anker", "Accesorios", "Cargador rápido USB-C de 65 W para laptop, tableta y celular.", 899, 15, "cargador,usb-c,laptop", ""),
    # Webcams y micrófonos
    ("WEB-001", "Webcam Logitech C270 HD", "Webcams", "Cámara web HD 720p con micrófono, ideal para clases y videollamadas.", 499, 22, "videollamadas,clases,economica", ""),
    ("WEB-002", "Webcam Logitech C920 Full HD", "Webcams", "Cámara web Full HD 1080p con dos micrófonos estéreo.", 1299, 10, "full hd,streaming,videollamadas", ""),
    ("MIC-001", "Micrófono USB Fifine K669", "Micrófonos", "Micrófono de condensador USB para podcast, clases y streaming.", 699, 13, "podcast,streaming,usb", ""),
    ("MIC-002", "Micrófono de solapa Boya BY-M1", "Micrófonos", "Micrófono de solapa con cable de 6 metros para celular y cámara.", 249, 25, "videos,celular,economico", ""),
    # Impresoras y consumibles
    ("IMP-001", "Impresora multifuncional Epson EcoTank L3250", "Impresoras", "Impresora de tanque de tinta con Wi-Fi, imprime, copia y escanea.", 3999, 7, "tinta continua,wifi,escuela", ""),
    ("IMP-002", "Impresora láser HP LaserJet M111w", "Impresoras", "Impresora láser monocromática compacta con Wi-Fi.", 2799, 6, "laser,oficina,wifi", ""),
    ("IMP-003", "Botellas de tinta Epson 544 (4 colores)", "Consumibles", "Kit de 4 botellas de tinta original para impresoras EcoTank.", 699, 30, "tinta,epson,ecotank", ""),
    ("IMP-004", "Tóner HP 150A original", "Consumibles", "Cartucho de tóner negro para impresoras HP LaserJet M111.", 1099, 12, "toner,hp,laser", ""),
    ("IMP-005", "Paquete de 500 hojas tamaño carta", "Consumibles", "Papel bond blanco de 75 g, paquete de 500 hojas.", 129, 100, "papel,oficina,escuela", ""),
    # Tabletas y celulares
    ("TAB-001", "Tableta Samsung Galaxy Tab A9", "Tabletas", "Tableta de 8.7 pulgadas, 64 GB, ideal para lectura y videos.", 2999, 9, "lectura,videos,economica", ""),
    ("TAB-002", "iPad 10.9 pulgadas 64 GB", "Tabletas", "iPad de 10.9 pulgadas con chip A14 y compatibilidad con Apple Pencil.", 8999, 4, "dibujo,estudiante,apple", ""),
    ("TAB-003", "Funda con teclado para tableta 10 pulgadas", "Accesorios", "Funda con teclado Bluetooth desmontable para tabletas de 10 a 11 pulgadas.", 549, 12, "tableta,teclado,funda", ""),
    ("TAB-004", "Lápiz óptico universal", "Accesorios", "Stylus activo compatible con tabletas y celulares, ideal para tomar notas y dibujar.", 349, 20, "dibujo,tableta,notas", ""),
    # Redes
    ("RED-001", "Router TP-Link Archer C6", "Redes", "Router Wi-Fi de doble banda AC1200 con 4 antenas.", 799, 10, "wifi,internet,casa", ""),
    ("RED-002", "Repetidor Wi-Fi TP-Link RE200", "Redes", "Extensor de señal Wi-Fi para eliminar zonas sin cobertura.", 449, 15, "wifi,repetidor,casa", ""),
    ("RED-003", "Cable de red Cat 6 de 5 metros", "Redes", "Cable Ethernet Cat 6 para conexiones de hasta 1 Gbps.", 99, 40, "ethernet,cable,internet", ""),
    # Energía
    ("ENE-001", "No-break CyberPower 600 VA", "Energía", "Respaldo de energía con regulador para computadora y módem.", 1199, 8, "respaldo,regulador,oficina", ""),
    ("ENE-002", "Batería portátil Xiaomi 20000 mAh", "Energía", "Power bank de 20000 mAh con carga rápida y dos puertos USB.", 549, 25, "celular,viaje,carga rapida", ""),
    ("ENE-003", "Multicontacto con protección y USB", "Energía", "Barra de 6 contactos con protección contra picos y 2 puertos USB.", 299, 30, "proteccion,oficina,usb", ""),
]

# Combinaciones que los clientes suelen comprar juntas (para el historial ficticio de pedidos)
AFINIDAD = {
    "Laptops": ["MOU-001", "MOC-001", "ACC-005", "ALM-005", "MOC-002", "ENE-003"],
    "Monitores": ["ACC-003", "ACC-002", "TEC-003"],
    "IMP-001": ["IMP-003", "IMP-005"],
    "IMP-002": ["IMP-004", "IMP-005"],
    "LAP-003": ["MOU-003", "ACC-001", "AUD-002", "ACC-004"],
    "MON-002": ["MOU-003", "TEC-001", "ACC-004"],
    "WEB-001": ["MIC-002", "AUD-005"],
    "WEB-002": ["MIC-001"],
    "TAB-001": ["TAB-003", "ALM-006"],
    "TAB-002": ["TAB-004", "TAB-003"],
    "RED-001": ["RED-002", "RED-003"],
    "LAP-005": ["ACC-002", "ACC-006"],
}


def crear_base(ruta="tienda.db", n_pedidos=1500):
    con = sqlite3.connect(ruta)
    cur = con.cursor()
    cur.executescript("""
        DROP TABLE IF EXISTS pedido_items;
        DROP TABLE IF EXISTS pedidos;
        DROP TABLE IF EXISTS productos;
        CREATE TABLE productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            precio REAL NOT NULL CHECK (precio > 0),
            existencias INTEGER NOT NULL CHECK (existencias >= 0),
            etiquetas TEXT DEFAULT '',
            promocion TEXT DEFAULT ''
        );
        CREATE TABLE pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telefono TEXT,
            fecha TEXT DEFAULT CURRENT_TIMESTAMP,
            estado TEXT DEFAULT 'entregado'
        );
        CREATE TABLE pedido_items (
            pedido_id INTEGER REFERENCES pedidos(id),
            producto_id INTEGER REFERENCES productos(id),
            cantidad INTEGER NOT NULL,
            precio_unitario REAL NOT NULL
        );
    """)
    cur.executemany("""INSERT INTO productos (sku, nombre, categoria, descripcion, precio, existencias, etiquetas, promocion)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", PRODUCTOS)

    # Historial ficticio: cada pedido tiene un producto "principal" y, a veces, sus complementos habituales
    filas = cur.execute("SELECT id, sku, categoria, precio FROM productos").fetchall()
    por_sku = {sku: (pid, precio) for pid, sku, _, precio in filas}
    for _ in range(n_pedidos):
        pid, sku, categoria, precio = random.choice(filas)
        canasta = {sku}
        for clave in (sku, categoria):
            for extra in AFINIDAD.get(clave, []):
                if random.random() < 0.45:
                    canasta.add(extra)
        if random.random() < 0.25:                     # ruido: compras sin relación
            canasta.add(random.choice(filas)[1])
        cur.execute("INSERT INTO pedidos (telefono, fecha) VALUES ('ficticio', date('2026-01-01', ?))",
                    (f"+{random.randint(0, 300)} days",))
        pedido_id = cur.lastrowid
        for s in canasta:
            cur.execute("INSERT INTO pedido_items VALUES (?, ?, 1, ?)", (pedido_id, *por_sku[s]))
    con.commit()
    total = cur.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
    pedidos = cur.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]
    con.close()
    print(f"✅ Base creada en {ruta}: {total} productos y {pedidos} pedidos ficticios")


if __name__ == "__main__":
    crear_base()

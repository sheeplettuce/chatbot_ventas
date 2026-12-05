import sqlite3

con = sqlite3.connect("tienda.db")
consulta = """
    SELECT p.id, p.telefono, p.fecha, pr.nombre, i.cantidad, i.precio_unitario
    FROM pedidos p
    JOIN pedido_items i ON i.pedido_id = p.id
    JOIN productos pr ON pr.id = i.producto_id
    WHERE p.estado = 'pendiente'
    ORDER BY p.id DESC
"""
for fila in con.execute(consulta):
    print(fila)

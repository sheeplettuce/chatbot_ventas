from catalogo import Catalogo, formato_precio

cat = Catalogo()
print("Categorías:", cat.categorias())

print("\nLaptops de menos de $12,000:")
for p in cat.filtrar(categoria="Laptops", precio_max=12000):
    print(" -", p["nombre"], formato_precio(p["precio"]))

print("\nBúsqueda 'audifonos bluetooth':")
for p in cat.buscar_texto("audifonos bluetooth"):
    print(" -", p["nombre"])

print("\nFicha para WhatsApp:\n" + cat.ficha(cat.obtener(1)))

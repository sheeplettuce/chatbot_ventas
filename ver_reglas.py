from catalogo import Catalogo
from recomendador import Recomendador

cat = Catalogo()
rec = Recomendador(cat)
print(f"Productos con reglas: {len(rec.reglas)}\n")
for producto_id, reglas in list(rec.reglas.items())[:8]:
    base = cat.obtener(producto_id)["nombre"]
    for otro_id, confianza, lift in reglas[:2]:
        otro = cat.obtener(otro_id)["nombre"]
        print(f"{base[:35]:35s} → {otro[:35]:35s} confianza={confianza:.0%} lift={lift:.1f}")

# Pasos de resta por columnas, formato v3 (2026-12-09).
#
# POR QUÉ V3:
#   El LoRA conjunto v1 pasó suma 50/50, signos 45/50 y
#   multiplicar 50/50, pero resta quedó en 30/50; la v2 (más
#   datos, r=16, 4 épocas) subió a 42/50, todavía abajo de 45.
#   Todos los fallos son errores de UN dígito en la cadena de
#   prestadas: el modelo escribe los pasos bien pero pierde el
#   estado de la prestada de una columna a la siguiente
#   (ej. 9551-277 → dijo 8274, esperado 9274: bajó el millar
#   como si las centenas hubieran pedido prestada, cuando no
#   la pidieron).
#   En el formato viejo la prestada que entra iba implícita
#   en la resta ("8-1-7=0"): el modelo tenía que acordarse
#   del "-1" de memoria. En v3 el estado de cada columna
#   queda EXPLÍCITO en palabras al empezar cada paso:
#   "las decenas quedaron en 7 por la prestada" o
#   "las centenas son 5", y cada paso cierra diciendo si
#   pide prestada o no, para que la cadena no se pierda
#   entre columnas.
#
#   Ejemplo (9551-277 = 9274), centenas:
#     viejo: "Resto las centenas: 5-1-2=2, escribo 2."
#     nuevo: "Resto las centenas: las centenas quedaron en 4
#             por la prestada, 4-2=2, escribo 2. No pido
#             prestada."
#
# USO:
#   python3 pasos_resta_v3.py --auto-prueba
#   (comprueba los pasos y las respuestas contra la
#   aritmética de Python, sin tocar nada del bebé)

import re
import sys

NOMBRES_COLUMNA = ["unidades", "decenas", "centenas", "millares",
                   "decenas de millar", "centenas de millar"]


def pasos_resta_v3(a: int, b: int) -> list:
    """Los pasos reales de a-b por columnas, con la prestada
    EXPLÍCITA en cada paso.

    Cada paso dice primero cuánto vale la columna AHORA (tras
    la prestada que entra: "son 5" o "quedaron en 4 por la
    prestada"), luego la resta que se hace, el dígito que se
    escribe, y si pide prestada o no. Todo calculado por
    Python, nada inventado. Solo vale para a>=b.
    """
    if a < b:
        raise ValueError(f"Resta negativa no cubierta: {a}-{b}.")
    digitos_a = [int(d) for d in str(a)][::-1]
    digitos_b = [int(d) for d in str(b)][::-1]
    n_columnas = max(len(digitos_a), len(digitos_b))
    pasos = []
    prestada = 0
    for columna in range(n_columnas):
        da = digitos_a[columna] if columna < len(digitos_a) else 0
        db = digitos_b[columna] if columna < len(digitos_b) else 0
        nombre = NOMBRES_COLUMNA[columna]
        efectivo = da - prestada
        if efectivo < db:
            # No alcanza: se pide 1 prestada a la izquierda.
            resto = efectivo + 10 - db
            if prestada == 0:
                pasos.append(
                    f"Resto las {nombre}: las {nombre} son {da}, "
                    f"no alcanza para {db}, pido prestada: "
                    f"{da + 10}-{db}={resto}, escribo {resto}.")
            elif da > 0:
                pasos.append(
                    f"Resto las {nombre}: las {nombre} quedaron "
                    f"en {efectivo} por la prestada, no alcanza "
                    f"para {db}, pido prestada: "
                    f"{efectivo + 10}-{db}={resto}, "
                    f"escribo {resto}.")
            else:
                # da == 0 y ya prestó 1: el dígito efectivo es -1;
                # al pedir prestada quedan 9.
                pasos.append(
                    f"Resto las {nombre}: las {nombre} son 0 y "
                    f"ya prestaron 1, pido prestada: "
                    f"9-{db}={resto}, escribo {resto}.")
            prestada = 1
        else:
            resto = efectivo - db
            if prestada == 0:
                pasos.append(
                    f"Resto las {nombre}: las {nombre} son {da}, "
                    f"{da}-{db}={resto}, escribo {resto}. "
                    f"No pido prestada.")
            else:
                pasos.append(
                    f"Resto las {nombre}: las {nombre} quedaron "
                    f"en {efectivo} por la prestada, "
                    f"{efectivo}-{db}={resto}, escribo {resto}. "
                    f"No pido prestada.")
            prestada = 0
    return pasos


def _auto_prueba() -> int:
    casos = [(43, 27, 16), (1000, 1, 999), (2804, 332, 2472),
             (1197, 405, 792), (8855, 75, 8780), (500, 7, 493),
             (100, 99, 1), (2000, 1999, 1), (5, 3, 2),
             (100, 100, 0), (9551, 277, 9274), (6016, 611, 5405),
             (1487, 827, 660), (9954, 945, 9009), (7718, 876, 6842),
             (6381, 776, 5605), (3481, 73, 3408)]
    for a, b, esperado in casos:
        pasos = pasos_resta_v3(a, b)
        reconstruido = 0
        for i, paso in enumerate(pasos):
            m = re.search(r"escribo (\d+)", paso)
            assert m, paso
            reconstruido += int(m.group(1)) * (10 ** i)
        assert reconstruido == esperado, (a, b, pasos, reconstruido)
        for paso in pasos:
            assert (" son " in paso or "quedaron en" in paso
                    or "ya prestaron" in paso), paso
    print(f"Auto-prueba: {len(casos)}/{len(casos)} casos, pasos "
          "reales y respuestas correctas. OK.")
    print("Ejemplo 9551-277:")
    print(" ", " ".join(pasos_resta_v3(9551, 277)))
    print("Ejemplo 1000-1:")
    print(" ", " ".join(pasos_resta_v3(1000, 1)))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-prueba":
        sys.exit(_auto_prueba())
    print("Uso: python3 pasos_resta_v3.py --auto-prueba")

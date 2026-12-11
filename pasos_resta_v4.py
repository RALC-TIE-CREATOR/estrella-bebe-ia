# Pasos de resta por columnas, formato v4 (2026-12-10).
#
# POR QUÉ V4:
#   v3 (prestada explícita) subió resta 42→44/50, pero el error
#   cambió de patrón: ya NO se pierde el estado de la prestada;
#   ahora el modelo se equivoca en la CUENTA CORTA dentro de la
#   cadena (13-4=8, 12-9=2, siempre un dígito menos). La cuenta
#   (10+e)-d es una resta de dos cifras menos una: el modelo la
#   hace de memoria y falla. En v4 esa cuenta se DESCOMPONE en
#   micro-pasos por el 10: 13-4 → 13-3=10, 10-1=9. Cada
#   micro-paso es una resta de un dígito o un paso por el 10,
#   que el modelo ya domina. Solo se descompone donde hace
#   falta: columnas CON prestada y con e>0 (o sea, la cuenta es
#   11..19 menos un dígito). Las columnas sin prestada siguen
#   directas (un dígito menos un dígito) y el caso 10-d queda
#   directo (ya es lo más simple). El resto del formato es
#   idéntico a v3: prestada explícita al empezar cada paso y
#   cierre diciendo si pide prestada o no.
#
#   Ejemplo (5733-840 = 4893), decenas:
#     v3:   "Resto las decenas: las decenas quedaron en 2 por
#            la prestada, no alcanza para 4, pido prestada:
#            12-4=8, escribo 8."
#     v4:   "Resto las decenas: las decenas quedaron en 2 por
#            la prestada, no alcanza para 4, pido prestada:
#            12-4: 12-2=10, 10-2=8, escribo 8."
#
# USO:
#   python3 pasos_resta_v4.py --auto-prueba
#   (comprueba los pasos, los micro-pasos y las respuestas
#   contra la aritmética de Python, sin tocar nada del bebé)

import re
import sys

NOMBRES_COLUMNA = ["unidades", "decenas", "centenas", "millares",
                   "decenas de millar", "centenas de millar"]


def _micro_paso(e: int, d: int):
    """Descompone (10+e)-d en micro-pasos por el 10.

    Solo vale si 1 <= e <= 9 y e < d (hay que pedir prestada).
    Devuelve (texto_cuenta, resto). La cuenta es:
    (10+e) - e = 10, luego 10 - (d-e) = resto.
    """
    assert 1 <= e <= 9 and e < d <= 9, (e, d)
    X = 10 + e
    resto = X - d
    return (f"{X}-{d}: {X}-{e}=10, 10-{d - e}={resto}"), resto


def pasos_resta_v4(a: int, b: int) -> list:
    """Los pasos reales de a-b por columnas, con la prestada
    EXPLÍCITA en cada paso (v3) y la resta con prestada
    descompuesta en micro-pasos por el 10 (v4).

    Solo vale para a>=b.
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
            if prestada == 0:
                estado = f"las {nombre} son {da}"
            elif da > 0:
                estado = (f"las {nombre} quedaron en {efectivo} "
                          f"por la prestada")
            else:
                # da == 0 y ya prestó 1: el dígito efectivo es -1;
                # al pedir prestada quedan 9 (un dígito menos un
                # dígito, sin micro-paso).
                pasos.append(
                    f"Resto las {nombre}: las {nombre} son 0 y "
                    f"ya prestaron 1, pido prestada: "
                    f"9-{db}={9 - db}, escribo {9 - db}.")
                prestada = 1
                continue
            if efectivo > 0:
                # Cuenta de dos cifras menos una: micro-pasos.
                cuenta, resto = _micro_paso(efectivo, db)
                pasos.append(
                    f"Resto las {nombre}: {estado}, no alcanza "
                    f"para {db}, pido prestada: {cuenta}, "
                    f"escribo {resto}.")
            else:
                # efectivo == 0: la cuenta es 10-db, ya mínima.
                resto = 10 - db
                pasos.append(
                    f"Resto las {nombre}: {estado}, no alcanza "
                    f"para {db}, pido prestada: 10-{db}={resto}, "
                    f"escribo {resto}.")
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


def _verifica_micro(paso: str) -> None:
    """Si el paso trae micro-pasos, comprueba su aritmética."""
    m = re.search(r"(\d+)-(\d+): (\d+)-(\d+)=10, 10-(\d+)=(\d+)",
                  paso)
    if not m:
        return
    X, d, X2, e, resto_parcial, resto = (int(x) for x in m.groups())
    assert X == X2, paso
    assert X - e == 10, paso
    assert 10 - resto_parcial == resto, paso
    assert X - d == resto, paso
    assert 1 <= e <= 9 and e < d, paso


def _auto_prueba() -> int:
    casos = [(43, 27, 16), (1000, 1, 999), (2804, 332, 2472),
             (1197, 405, 792), (8855, 75, 8780), (500, 7, 493),
             (100, 99, 1), (2000, 1999, 1), (5, 3, 2),
             (100, 100, 0), (9551, 277, 9274), (6016, 611, 5405),
             (1487, 827, 660), (9954, 945, 9009), (7718, 876, 6842),
             (6381, 776, 5605), (3481, 73, 3408),
             # Fallos de la evaluación v3 (resta 44/50).
             (5733, 840, 4893), (3319, 405, 2914),
             (3721, 790, 2931), (1925, 294, 1631),
             (9075, 895, 8180), (7755, 984, 6771)]
    n_micro = 0
    for a, b, esperado in casos:
        pasos = pasos_resta_v4(a, b)
        reconstruido = 0
        for i, paso in enumerate(pasos):
            m = re.search(r"escribo (\d+)", paso)
            assert m, paso
            reconstruido += int(m.group(1)) * (10 ** i)
            _verifica_micro(paso)
            if ": " in paso and "=10," in paso:
                n_micro += 1
            assert (" son " in paso or "quedaron en" in paso
                    or "ya prestaron" in paso), paso
        assert reconstruido == esperado, (a, b, pasos, reconstruido)
    print(f"Auto-prueba: {len(casos)}/{len(casos)} casos, pasos "
          f"reales, micro-pasos verificados ({n_micro} columnas "
          "descompuestas) y respuestas correctas. OK.")
    print("Ejemplo 5733-840 (fallo v3: 13-4=8):")
    print(" ", " ".join(pasos_resta_v4(5733, 840)))
    print("Ejemplo 3721-790 (fallo v3: 12-9=2):")
    print(" ", " ".join(pasos_resta_v4(3721, 790)))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--auto-prueba":
        sys.exit(_auto_prueba())
    print("Uso: python3 pasos_resta_v4.py --auto-prueba")

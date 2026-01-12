"""
Validador de CIF/NIF español
Basado en: https://gist.github.com/afgomez/5691823
"""
import re


def validate_cif(cif: str) -> bool:
    """
    Valida un CIF español.
    Returns True si es válido, False si no.
    """
    if not cif or not isinstance(cif, str):
        return False

    cif = cif.upper().strip()

    # Patrón CIF: Letra + 7 dígitos + dígito/letra control
    pattern = r'^[ABCDEFGHJKLMNPQRSUVW]\d{7}[0-9A-J]$'
    if not re.match(pattern, cif):
        return False

    letra = cif[0]
    numeros = cif[1:8]
    control = cif[8]

    # Calcular dígito de control
    suma_a = 0  # Suma posiciones pares
    suma_b = 0  # Suma posiciones impares (multiplicadas por 2)

    for i, digito in enumerate(numeros):
        n = int(digito)
        if i % 2 == 0:  # Posiciones impares (0, 2, 4, 6)
            n = n * 2
            if n > 9:
                n = n // 10 + n % 10
            suma_b += n
        else:  # Posiciones pares (1, 3, 5)
            suma_a += n

    suma_total = suma_a + suma_b
    digito_control = (10 - (suma_total % 10)) % 10

    # Letras de control para ciertos tipos de CIF
    letras_control = 'JABCDEFGHI'
    letra_control = letras_control[digito_control]

    # Tipos que usan letra como control: K, P, Q, S, N, W
    if letra in 'KPQSNW':
        return control == letra_control
    # Tipos que usan número como control: A, B, C, D, E, F, G, H, L, M
    elif letra in 'ABCDEFGHLM':
        return control == str(digito_control) or control == letra_control
    # Otros tipos: pueden usar número o letra
    else:
        return control == str(digito_control) or control == letra_control


def validate_nif(nif: str) -> bool:
    """
    Valida un NIF español (DNI).
    """
    if not nif or not isinstance(nif, str):
        return False

    nif = nif.upper().strip()

    # Patrón NIF: 8 dígitos + letra
    pattern = r'^\d{8}[A-Z]$'
    if not re.match(pattern, nif):
        return False

    letras = 'TRWAGMYFPDXBNJZSQVHLCKE'
    numero = int(nif[:8])
    letra = nif[8]

    return letras[numero % 23] == letra


def validate_nie(nie: str) -> bool:
    """
    Valida un NIE español (extranjeros).
    """
    if not nie or not isinstance(nie, str):
        return False

    nie = nie.upper().strip()

    # Patrón NIE: X/Y/Z + 7 dígitos + letra
    pattern = r'^[XYZ]\d{7}[A-Z]$'
    if not re.match(pattern, nie):
        return False

    # Convertir letra inicial a número
    nie_numerico = nie.replace('X', '0').replace('Y', '1').replace('Z', '2')

    return validate_nif(nie_numerico)


def validate_id(identificador: str) -> tuple:
    """
    Valida cualquier identificador español (CIF, NIF, NIE).
    Returns: (es_valido, tipo)
    """
    if not identificador:
        return False, None

    identificador = identificador.upper().strip()

    # Detectar tipo
    if re.match(r'^[ABCDEFGHJKLMNPQRSUVW]\d{7}[0-9A-J]$', identificador):
        return validate_cif(identificador), 'CIF'
    elif re.match(r'^\d{8}[A-Z]$', identificador):
        return validate_nif(identificador), 'NIF'
    elif re.match(r'^[XYZ]\d{7}[A-Z]$', identificador):
        return validate_nie(identificador), 'NIE'
    else:
        return False, None


if __name__ == '__main__':
    # Tests
    tests = [
        ('B63674766', True),   # CIF válido
        ('A28017895', True),   # CIF válido (Telefónica)
        ('B12345678', False),  # CIF inválido
        ('12345678Z', True),   # NIF válido
        ('X1234567L', True),   # NIE válido
    ]

    for cif, expected in tests:
        result, tipo = validate_id(cif)
        status = '✓' if result == expected else '✗'
        print(f'{status} {cif}: {result} ({tipo})')

"""
Lead Scoring para empresas de construcción
Basado en criterios B2B estándar adaptados al sector
"""
import re
import pandas as pd


def parse_capital(capital_str) -> float:
    """
    Parsea el capital social a número.
    """
    if pd.isna(capital_str) or not capital_str:
        return 0

    capital_str = str(capital_str)
    # Quitar caracteres no numéricos excepto punto y coma
    capital_str = re.sub(r'[^\d.,]', '', capital_str)
    # Normalizar separadores
    capital_str = capital_str.replace('.', '').replace(',', '.')

    try:
        return float(capital_str)
    except:
        return 0


def calculate_score(row: dict, target_cnaes: list = None) -> int:
    """
    Calcula el score de un lead basado en múltiples factores.

    Factores positivos:
    - Tiene teléfono: +20 pts
    - Tiene web: +15 pts
    - Tiene email: +15 pts
    - Antigüedad > 10 años: +10 pts
    - Empleados >= 10: +10 pts
    - Capital > 50.000€: +10 pts
    - CNAE target: +5 pts

    Factores negativos:
    - Estado != ACTIVA: -50 pts
    - CIF inválido: -20 pts
    """
    if target_cnaes is None:
        target_cnaes = ['4333', '4322', '4334']  # Revestimientos, fontanería, pintura

    score = 0

    # Tiene teléfono
    telefono = row.get('telefono')
    if telefono and not pd.isna(telefono) and str(telefono).strip():
        score += 20

    # Tiene web
    web = row.get('web')
    if web and not pd.isna(web) and str(web).strip():
        score += 15

    # Tiene email
    email = row.get('email')
    if email and not pd.isna(email) and str(email).strip():
        score += 15

    # Antigüedad > 10 años
    antiguedad = row.get('antiguedad_anos')
    if antiguedad and not pd.isna(antiguedad):
        try:
            if int(antiguedad) >= 10:
                score += 10
        except:
            pass

    # Empleados >= 10
    empleados = row.get('empleados')
    if empleados and not pd.isna(empleados):
        try:
            if int(empleados) >= 10:
                score += 10
        except:
            pass

    # Capital > 50.000€
    capital = parse_capital(row.get('capital_social'))
    if capital >= 50000:
        score += 10

    # CNAE target
    cnae = str(row.get('cnae', ''))
    if cnae in target_cnaes:
        score += 5

    # Penalizaciones

    # Estado no activa
    estado = str(row.get('estado', '')).upper()
    if estado and 'ACTIVA' not in estado:
        if 'EXTINGUIDA' in estado or 'INACTIVA' in estado or 'BAJA' in estado:
            score -= 50

    # CIF inválido
    cif_valido = row.get('cif_valido')
    if cif_valido is False:
        score -= 20

    return max(0, score)  # No puede ser negativo


def get_priority(score: int) -> str:
    """
    Clasifica el lead según su score.
    """
    if score >= 60:
        return 'HOT'
    elif score >= 40:
        return 'WARM'
    elif score >= 20:
        return 'COLD'
    else:
        return 'SKIP'


def score_dataframe(df: pd.DataFrame, target_cnaes: list = None) -> pd.DataFrame:
    """
    Calcula scores para todo un DataFrame.
    """
    df = df.copy()

    # Calcular score para cada fila
    df['score'] = df.apply(lambda row: calculate_score(row.to_dict(), target_cnaes), axis=1)

    # Clasificar prioridad
    df['prioridad'] = df['score'].apply(get_priority)

    return df


if __name__ == '__main__':
    # Test
    test_lead = {
        'telefono': '934567890',
        'web': 'www.ejemplo.com',
        'email': 'info@ejemplo.com',
        'antiguedad_anos': 15,
        'empleados': 25,
        'capital_social': '60.000',
        'cnae': '4333',
        'estado': 'ACTIVA',
        'cif_valido': True,
    }

    score = calculate_score(test_lead)
    priority = get_priority(score)
    print(f'Score: {score} -> {priority}')

    # Lead malo
    bad_lead = {
        'telefono': None,
        'web': None,
        'email': None,
        'estado': 'EXTINGUIDA',
        'cif_valido': False,
    }

    score = calculate_score(bad_lead)
    priority = get_priority(score)
    print(f'Score malo: {score} -> {priority}')

"""
Mapeo de Códigos Postales a Comarcas de Barcelona
"""

# Mapeo CP -> Comarca de la provincia de Barcelona
CP_COMARCA = {
    # Alt Penedès
    '08720': 'Alt Penedès', '08729': 'Alt Penedès', '08730': 'Alt Penedès',
    '08731': 'Alt Penedès', '08732': 'Alt Penedès', '08733': 'Alt Penedès',
    '08734': 'Alt Penedès', '08735': 'Alt Penedès', '08736': 'Alt Penedès',
    '08737': 'Alt Penedès', '08738': 'Alt Penedès', '08739': 'Alt Penedès',
    '08770': 'Alt Penedès', '08775': 'Alt Penedès', '08792': 'Alt Penedès',
    '08793': 'Alt Penedès', '08794': 'Alt Penedès', '08795': 'Alt Penedès',
    '08796': 'Alt Penedès', '08797': 'Alt Penedès',

    # Anoia
    '08600': 'Anoia', '08607': 'Anoia', '08610': 'Anoia', '08614': 'Anoia',
    '08619': 'Anoia', '08620': 'Anoia', '08630': 'Anoia', '08635': 'Anoia',
    '08640': 'Anoia', '08650': 'Anoia', '08660': 'Anoia', '08670': 'Anoia',
    '08680': 'Anoia', '08691': 'Anoia', '08692': 'Anoia', '08693': 'Anoia',
    '08694': 'Anoia', '08695': 'Anoia', '08696': 'Anoia', '08697': 'Anoia',

    # Bages
    '08240': 'Bages', '08241': 'Bages', '08242': 'Bages', '08243': 'Bages',
    '08250': 'Bages', '08251': 'Bages', '08252': 'Bages', '08253': 'Bages',
    '08254': 'Bages', '08255': 'Bages', '08256': 'Bages', '08257': 'Bages',
    '08258': 'Bages', '08259': 'Bages', '08260': 'Bages', '08261': 'Bages',
    '08262': 'Bages', '08263': 'Bages', '08264': 'Bages', '08265': 'Bages',
    '08266': 'Bages', '08268': 'Bages', '08269': 'Bages', '08270': 'Bages',
    '08271': 'Bages', '08272': 'Bages', '08273': 'Bages', '08274': 'Bages',
    '08275': 'Bages',

    # Baix Llobregat
    '08820': 'Baix Llobregat', '08830': 'Baix Llobregat', '08840': 'Baix Llobregat',
    '08850': 'Baix Llobregat', '08860': 'Baix Llobregat', '08870': 'Baix Llobregat',
    '08880': 'Baix Llobregat', '08890': 'Baix Llobregat', '08901': 'Baix Llobregat',
    '08902': 'Baix Llobregat', '08903': 'Baix Llobregat', '08904': 'Baix Llobregat',
    '08905': 'Baix Llobregat', '08906': 'Baix Llobregat', '08907': 'Baix Llobregat',
    '08908': 'Baix Llobregat', '08940': 'Baix Llobregat', '08950': 'Baix Llobregat',
    '08960': 'Baix Llobregat', '08970': 'Baix Llobregat', '08980': 'Baix Llobregat',

    # Barcelonès
    '08001': 'Barcelonès', '08002': 'Barcelonès', '08003': 'Barcelonès',
    '08004': 'Barcelonès', '08005': 'Barcelonès', '08006': 'Barcelonès',
    '08007': 'Barcelonès', '08008': 'Barcelonès', '08009': 'Barcelonès',
    '08010': 'Barcelonès', '08011': 'Barcelonès', '08012': 'Barcelonès',
    '08013': 'Barcelonès', '08014': 'Barcelonès', '08015': 'Barcelonès',
    '08016': 'Barcelonès', '08017': 'Barcelonès', '08018': 'Barcelonès',
    '08019': 'Barcelonès', '08020': 'Barcelonès', '08021': 'Barcelonès',
    '08022': 'Barcelonès', '08023': 'Barcelonès', '08024': 'Barcelonès',
    '08025': 'Barcelonès', '08026': 'Barcelonès', '08027': 'Barcelonès',
    '08028': 'Barcelonès', '08029': 'Barcelonès', '08030': 'Barcelonès',
    '08031': 'Barcelonès', '08032': 'Barcelonès', '08033': 'Barcelonès',
    '08034': 'Barcelonès', '08035': 'Barcelonès', '08036': 'Barcelonès',
    '08037': 'Barcelonès', '08038': 'Barcelonès', '08039': 'Barcelonès',
    '08040': 'Barcelonès', '08041': 'Barcelonès', '08042': 'Barcelonès',
    '08901': 'Barcelonès', '08911': 'Barcelonès', '08912': 'Barcelonès',
    '08913': 'Barcelonès', '08914': 'Barcelonès', '08915': 'Barcelonès',
    '08916': 'Barcelonès', '08917': 'Barcelonès', '08918': 'Barcelonès',
    '08919': 'Barcelonès', '08920': 'Barcelonès', '08921': 'Barcelonès',
    '08922': 'Barcelonès', '08923': 'Barcelonès', '08924': 'Barcelonès',
    '08930': 'Barcelonès', '08921': 'Barcelonès',

    # Garraf
    '08800': 'Garraf', '08810': 'Garraf', '08811': 'Garraf', '08812': 'Garraf',
    '08860': 'Garraf', '08870': 'Garraf', '08871': 'Garraf', '08872': 'Garraf',

    # Maresme
    '08301': 'Maresme', '08302': 'Maresme', '08303': 'Maresme', '08304': 'Maresme',
    '08310': 'Maresme', '08311': 'Maresme', '08318': 'Maresme', '08319': 'Maresme',
    '08320': 'Maresme', '08328': 'Maresme', '08329': 'Maresme', '08330': 'Maresme',
    '08338': 'Maresme', '08339': 'Maresme', '08340': 'Maresme', '08348': 'Maresme',
    '08349': 'Maresme', '08350': 'Maresme', '08358': 'Maresme', '08359': 'Maresme',
    '08360': 'Maresme', '08370': 'Maresme', '08380': 'Maresme', '08390': 'Maresme',
    '08391': 'Maresme', '08392': 'Maresme', '08393': 'Maresme', '08394': 'Maresme',
    '08395': 'Maresme', '08396': 'Maresme', '08397': 'Maresme', '08398': 'Maresme',

    # Vallès Occidental
    '08173': 'Vallès Occidental', '08174': 'Vallès Occidental',
    '08180': 'Vallès Occidental', '08181': 'Vallès Occidental',
    '08182': 'Vallès Occidental', '08183': 'Vallès Occidental',
    '08184': 'Vallès Occidental', '08185': 'Vallès Occidental',
    '08186': 'Vallès Occidental', '08187': 'Vallès Occidental',
    '08190': 'Vallès Occidental', '08191': 'Vallès Occidental',
    '08192': 'Vallès Occidental', '08193': 'Vallès Occidental',
    '08194': 'Vallès Occidental', '08195': 'Vallès Occidental',
    '08196': 'Vallès Occidental', '08197': 'Vallès Occidental',
    '08198': 'Vallès Occidental', '08199': 'Vallès Occidental',
    '08200': 'Vallès Occidental', '08201': 'Vallès Occidental',
    '08202': 'Vallès Occidental', '08203': 'Vallès Occidental',
    '08204': 'Vallès Occidental', '08205': 'Vallès Occidental',
    '08206': 'Vallès Occidental', '08207': 'Vallès Occidental',
    '08208': 'Vallès Occidental', '08210': 'Vallès Occidental',
    '08211': 'Vallès Occidental', '08212': 'Vallès Occidental',
    '08213': 'Vallès Occidental', '08214': 'Vallès Occidental',
    '08215': 'Vallès Occidental', '08216': 'Vallès Occidental',
    '08217': 'Vallès Occidental', '08218': 'Vallès Occidental',
    '08219': 'Vallès Occidental', '08220': 'Vallès Occidental',
    '08221': 'Vallès Occidental', '08222': 'Vallès Occidental',
    '08223': 'Vallès Occidental', '08224': 'Vallès Occidental',
    '08225': 'Vallès Occidental', '08226': 'Vallès Occidental',
    '08227': 'Vallès Occidental', '08228': 'Vallès Occidental',
    '08229': 'Vallès Occidental', '08230': 'Vallès Occidental',
    '08231': 'Vallès Occidental', '08232': 'Vallès Occidental',
    '08233': 'Vallès Occidental', '08234': 'Vallès Occidental',
    '08235': 'Vallès Occidental', '08236': 'Vallès Occidental',
    '08237': 'Vallès Occidental', '08238': 'Vallès Occidental',

    # Vallès Oriental
    '08100': 'Vallès Oriental', '08101': 'Vallès Oriental',
    '08105': 'Vallès Oriental', '08106': 'Vallès Oriental',
    '08107': 'Vallès Oriental', '08108': 'Vallès Oriental',
    '08109': 'Vallès Oriental', '08110': 'Vallès Oriental',
    '08111': 'Vallès Oriental', '08112': 'Vallès Oriental',
    '08113': 'Vallès Oriental', '08114': 'Vallès Oriental',
    '08115': 'Vallès Oriental', '08120': 'Vallès Oriental',
    '08121': 'Vallès Oriental', '08122': 'Vallès Oriental',
    '08123': 'Vallès Oriental', '08124': 'Vallès Oriental',
    '08125': 'Vallès Oriental', '08126': 'Vallès Oriental',
    '08127': 'Vallès Oriental', '08130': 'Vallès Oriental',
    '08140': 'Vallès Oriental', '08143': 'Vallès Oriental',
    '08144': 'Vallès Oriental', '08150': 'Vallès Oriental',
    '08151': 'Vallès Oriental', '08152': 'Vallès Oriental',
    '08153': 'Vallès Oriental', '08154': 'Vallès Oriental',
    '08155': 'Vallès Oriental', '08156': 'Vallès Oriental',
    '08157': 'Vallès Oriental', '08158': 'Vallès Oriental',
    '08159': 'Vallès Oriental', '08160': 'Vallès Oriental',
    '08161': 'Vallès Oriental', '08162': 'Vallès Oriental',
    '08163': 'Vallès Oriental', '08164': 'Vallès Oriental',
    '08165': 'Vallès Oriental', '08166': 'Vallès Oriental',
    '08167': 'Vallès Oriental', '08168': 'Vallès Oriental',
    '08169': 'Vallès Oriental', '08170': 'Vallès Oriental',
    '08171': 'Vallès Oriental', '08172': 'Vallès Oriental',

    # Osona
    '08500': 'Osona', '08503': 'Osona', '08504': 'Osona', '08505': 'Osona',
    '08506': 'Osona', '08507': 'Osona', '08508': 'Osona', '08509': 'Osona',
    '08510': 'Osona', '08511': 'Osona', '08512': 'Osona', '08513': 'Osona',
    '08514': 'Osona', '08515': 'Osona', '08516': 'Osona', '08517': 'Osona',
    '08518': 'Osona', '08519': 'Osona', '08520': 'Osona', '08521': 'Osona',
    '08522': 'Osona', '08523': 'Osona', '08524': 'Osona', '08525': 'Osona',
    '08530': 'Osona', '08540': 'Osona', '08550': 'Osona', '08551': 'Osona',
    '08552': 'Osona', '08553': 'Osona', '08554': 'Osona', '08555': 'Osona',
    '08560': 'Osona', '08570': 'Osona', '08580': 'Osona',

    # Berguedà
    '08600': 'Berguedà', '08610': 'Berguedà', '08611': 'Berguedà',
    '08612': 'Berguedà', '08613': 'Berguedà', '08614': 'Berguedà',
    '08615': 'Berguedà', '08616': 'Berguedà', '08617': 'Berguedà',
    '08618': 'Berguedà', '08619': 'Berguedà', '08620': 'Berguedà',
}


def get_comarca(codigo_postal: str) -> str:
    """
    Obtiene la comarca a partir del código postal.
    """
    if not codigo_postal:
        return None

    cp = str(codigo_postal).strip()[:5]

    # Buscar exacto
    if cp in CP_COMARCA:
        return CP_COMARCA[cp]

    # Buscar por prefijo (para CPs que no están explícitamente)
    prefix = cp[:3]

    # Rangos aproximados por prefijo
    prefix_comarca = {
        '080': 'Barcelonès',
        '081': 'Vallès Oriental',
        '082': 'Bages',
        '083': 'Maresme',
        '084': 'Osona',
        '085': 'Osona',
        '086': 'Anoia',
        '087': 'Alt Penedès',
        '088': 'Baix Llobregat',
        '089': 'Baix Llobregat',
    }

    return prefix_comarca.get(prefix, 'Barcelona (provincia)')


if __name__ == '__main__':
    # Tests
    tests = ['08001', '08201', '08720', '08301', '08500']
    for cp in tests:
        print(f'{cp} -> {get_comarca(cp)}')

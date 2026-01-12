# Empresas CNAE Scraper 🇪🇸

Scraper gratuito de empresas españolas por código CNAE y provincia. Genera listados de prospección comercial con validación, scoring y enriquecimiento de datos.

## Características

- ✅ **100% Gratis** - No usa APIs de pago
- ✅ **Paginación completa** - Obtiene todas las empresas, no solo las primeras 30
- ✅ **Validación CIF** - Algoritmo oficial español
- ✅ **Lead Scoring** - Prioriza leads automáticamente (HOT/WARM/COLD)
- ✅ **Email Scraping** - Extrae emails de webs de empresas
- ✅ **Excel profesional** - Dashboard, filtros, colores, links clicables
- ✅ **Export CRM** - CSV listo para HubSpot/Pipedrive

## Fuentes de datos

| Fuente | Datos |
|--------|-------|
| [Empresia.es](https://empresia.es) | Listado empresas por CNAE/provincia |
| [DatosCIF.es](https://datoscif.es) | CIF, teléfono, dirección |
| Web empresas | Emails (scraping) |

## CNAEs disponibles

### Metalurgia
- `2511` - Estructuras metálicas
- `2512` - Carpintería metálica
- `2561` - Tratamiento de metales
- `2562` - Ingeniería mecánica

### Construcción
- `4121` - Construcción residencial
- `4122` - Construcción no residencial
- `4321` - Instalaciones eléctricas
- `4322` - Fontanería, calefacción, A/C
- `4329` - Otras instalaciones
- `4331` - Revocamiento
- `4332` - Carpintería
- `4333` - Revestimiento suelos/paredes
- `4334` - Pintura y acristalamiento

## Instalación

```bash
git clone https://github.com/tu-usuario/empresas-cnae-scraper.git
cd empresas-cnae-scraper
pip install pandas openpyxl requests beautifulsoup4 lxml
```

## Uso

### 1. Scraping de empresas

```bash
# Scrapear un CNAE en una provincia
python run_cnae.py 4333 barcelona

# Output: output/cnae_4333_barcelona_YYYYMMDD_HHMM.csv
```

### 2. Enriquecimiento básico

```bash
# Valida CIFs, calcula scores, scrape emails
python enrich_excel.py

# Output: output/CONSTRUCCION_BCN_PROSPECTING.xlsx
```

### 3. Versión ULTIMATE

```bash
# Dashboard, links clicables, rutas, export CRM
python enrich_ultimate.py

# Output:
#   - CONSTRUCCION_BCN_ULTIMATE.xlsx
#   - CRM_IMPORT_HUBSPOT.csv
```

## Estructura

```
empresas-cnae-scraper/
├── run_cnae.py              # Script principal de scraping
├── enrich_excel.py          # Enriquecimiento básico
├── enrich_ultimate.py       # Enriquecimiento completo
├── scrapers/
│   ├── empresia_scraper.py  # Scraper de Empresia.es
│   ├── datoscif_scraper.py  # Scraper de DatosCIF.es
│   └── ...
├── utils/
│   ├── cif_validator.py     # Validación CIF español
│   ├── lead_scorer.py       # Scoring de leads
│   ├── email_scraper.py     # Extracción de emails
│   └── cp_comarca.py        # Mapeo CP -> Comarca
└── output/                  # CSVs y Excel generados
```

## Lead Scoring

| Factor | Puntos |
|--------|--------|
| Tiene teléfono | +20 |
| Tiene web | +15 |
| Tiene email | +15 |
| Antigüedad > 10 años | +10 |
| Empleados >= 10 | +10 |
| Capital > 50.000€ | +10 |
| Estado != ACTIVA | -50 |

| Score | Prioridad |
|-------|-----------|
| 60+ | HOT 🟢 |
| 40-59 | WARM 🟡 |
| 20-39 | COLD 🟠 |
| <20 | SKIP 🔴 |

## Añadir nuevos CNAEs

Editar `scrapers/empresia_scraper.py`:

```python
CNAE_URLS = {
    "XXXX": "/cnae/categoria/subcategoria/",
}
```

URL de [empresia.es/empresas/cnae/](https://empresia.es/empresas/cnae/).

## Legal

Datos públicos. Usar responsablemente.

## Licencia

MIT

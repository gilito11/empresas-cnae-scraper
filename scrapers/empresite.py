"""
Scraper para Empresite (empresite.eleconomista.es)
Fuente: El Economista - Directorio de empresas
Datos: nombre, CIF, dirección, CNAE, empleados, ventas
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
from typing import List, Dict, Optional
import re


class EmpresiteScraper:
    BASE_URL = "https://empresite.eleconomista.es"

    # Mapeo CNAE a nombre de actividad en URL
    CNAE_ACTIVIDADES = {
        "2562": "INGENIERIA-MECANICA-POR-CUENTA-DE-TERCEROS",
        "4120": "CONSTRUCCION-DE-EDIFICIOS-RESIDENCIALES",
        "4321": "INSTALACIONES-ELECTRICAS",
        "4322": "FONTANERIA-INSTALACIONES-DE-SISTEMAS-DE-CALEFACCION-Y-AIRE-ACONDICIONADO",
        "6201": "ACTIVIDADES-DE-PROGRAMACION-INFORMATICA",
        "6202": "ACTIVIDADES-DE-CONSULTORIA-INFORMATICA",
        "7112": "SERVICIOS-TECNICOS-DE-INGENIERIA-Y-OTRAS-ACTIVIDADES-RELACIONADAS-CON-EL-ASESORAMIENTO-TECNICO",
    }

    # Provincias
    PROVINCIAS = {
        "lleida": "LLEIDA",
        "lerida": "LLEIDA",
        "barcelona": "BARCELONA",
        "tarragona": "TARRAGONA",
        "girona": "GIRONA",
        "madrid": "MADRID",
        "valencia": "VALENCIA",
        "alicante": "ALICANTE",
        "sevilla": "SEVILLA",
        "malaga": "MALAGA",
        "zaragoza": "ZARAGOZA",
        "murcia": "MURCIA",
        "baleares": "ILLES-BALEARS",
        "vizcaya": "BIZKAIA",
        "asturias": "ASTURIAS",
        "huesca": "HUESCA",
    }

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
            "Referer": "https://empresite.eleconomista.es/",
        }

    def _delay(self):
        time.sleep(random.uniform(2, 4))

    def search_by_cnae_provincia(self, cnae: str, provincia: str, max_pages: int = 5) -> List[Dict]:
        """Busca empresas por CNAE y provincia"""
        provincia_url = self.PROVINCIAS.get(provincia.lower(), provincia.upper())
        actividad_url = self.CNAE_ACTIVIDADES.get(cnae)

        empresas = []

        # Si no tenemos el mapeo, intentar buscar por CNAE directamente
        if not actividad_url:
            print(f"  CNAE {cnae} no mapeado, buscando por codigo...")
            return self._search_by_cnae_code(cnae, provincia_url, max_pages)

        for page in range(1, max_pages + 1):
            print(f"  Pagina {page}/{max_pages}...")

            if page == 1:
                url = f"{self.BASE_URL}/Actividad/{actividad_url}/Provincia/{provincia_url}/"
            else:
                url = f"{self.BASE_URL}/Actividad/{actividad_url}/Provincia/{provincia_url}/pagina/{page}/"

            try:
                response = self.session.get(url, headers=self._get_headers(), timeout=30)

                if response.status_code == 404:
                    print(f"  No hay mas paginas")
                    break

                if response.status_code != 200:
                    print(f"  Error HTTP {response.status_code}")
                    break

                soup = BeautifulSoup(response.text, "lxml")
                page_empresas = self._parse_listing_page(soup, provincia, cnae)

                if not page_empresas:
                    print(f"  Sin resultados en pagina {page}")
                    break

                empresas.extend(page_empresas)
                print(f"  Encontradas {len(page_empresas)} empresas")

                # Verificar si hay siguiente pagina
                next_link = soup.select_one("a.next, a[rel='next'], li.next a")
                if not next_link:
                    break

            except Exception as e:
                print(f"  Error: {e}")
                break

            self._delay()

        return empresas

    def _search_by_cnae_code(self, cnae: str, provincia_url: str, max_pages: int) -> List[Dict]:
        """Busqueda alternativa por codigo CNAE"""
        empresas = []

        for page in range(1, max_pages + 1):
            print(f"  Pagina {page}/{max_pages}...")

            url = f"{self.BASE_URL}/buscar/{cnae}/Provincia/{provincia_url}/"
            if page > 1:
                url = f"{self.BASE_URL}/buscar/{cnae}/Provincia/{provincia_url}/pagina/{page}/"

            try:
                response = self.session.get(url, headers=self._get_headers(), timeout=30)

                if response.status_code != 200:
                    break

                soup = BeautifulSoup(response.text, "lxml")
                page_empresas = self._parse_listing_page(soup, provincia_url.lower(), cnae)

                if not page_empresas:
                    break

                empresas.extend(page_empresas)

            except Exception as e:
                print(f"  Error: {e}")
                break

            self._delay()

        return empresas

    def _parse_listing_page(self, soup: BeautifulSoup, provincia: str, cnae: str) -> List[Dict]:
        """Parsea pagina de listado de empresas"""
        empresas = []

        # Buscar items de empresa
        items = soup.select("div.empresa, article.empresa, div.result-item, li.empresa-item")

        if not items:
            # Estructura alternativa - tabla
            items = soup.select("table.empresas tr, div.listado-empresas > div")

        if not items:
            # Buscar enlaces a empresas
            links = soup.select("a[href*='/empresa/'], a[href*='/EMPRESA/']")
            for link in links[:50]:  # Limitar
                empresa = self._extract_from_link(link, provincia, cnae)
                if empresa:
                    empresas.append(empresa)
            return empresas

        for item in items:
            empresa = self._extract_empresa(item, provincia, cnae)
            if empresa:
                empresas.append(empresa)

        return empresas

    def _extract_from_link(self, link, provincia: str, cnae: str) -> Optional[Dict]:
        """Extrae datos de un enlace a empresa"""
        try:
            nombre = link.get_text(strip=True)
            url = link.get("href", "")

            if not nombre or len(nombre) < 3:
                return None

            if not url.startswith("http"):
                url = self.BASE_URL + url

            return {
                "nombre": nombre,
                "url": url,
                "provincia": provincia,
                "cnae": cnae,
            }

        except Exception:
            return None

    def _extract_empresa(self, item, provincia: str, cnae: str) -> Optional[Dict]:
        """Extrae datos de un item de empresa"""
        try:
            # Nombre
            nombre_elem = item.select_one("h2 a, h3 a, a.nombre-empresa, .company-name a, a[href*='/empresa/']")
            if not nombre_elem:
                return None

            nombre = nombre_elem.get_text(strip=True)
            url = nombre_elem.get("href", "")

            if not nombre or len(nombre) < 3:
                return None

            if not url.startswith("http"):
                url = self.BASE_URL + url

            data = {
                "nombre": nombre,
                "url": url,
                "provincia": provincia,
                "cnae": cnae,
            }

            # Extraer datos adicionales del item
            text = item.get_text(" ", strip=True)

            # CIF
            cif_match = re.search(r"\b([A-Z]\d{7}[A-Z0-9])\b", text)
            if cif_match:
                data["cif"] = cif_match.group(1)

            # Direccion
            addr_elem = item.select_one(".direccion, .address, p.dir")
            if addr_elem:
                data["direccion"] = addr_elem.get_text(strip=True)[:200]

            # Localidad
            loc_elem = item.select_one(".localidad, .city, .poblacion")
            if loc_elem:
                data["localidad"] = loc_elem.get_text(strip=True)

            return data

        except Exception:
            return None

    def get_empresa_details(self, url: str) -> Optional[Dict]:
        """Obtiene detalles completos de una empresa"""
        try:
            self._delay()
            response = self.session.get(url, headers=self._get_headers(), timeout=30)

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "lxml")
            data = {"url": url}

            # Nombre
            h1 = soup.select_one("h1")
            if h1:
                data["nombre"] = h1.get_text(strip=True)

            # Buscar en ficha de empresa
            for row in soup.select("tr, div.dato, dl dt, p"):
                text = row.get_text(" ", strip=True)
                text_lower = text.lower()

                if "cif" in text_lower or "nif" in text_lower:
                    cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", text.upper())
                    if cif_match:
                        data["cif"] = cif_match.group()

                elif "direcci" in text_lower or "domicilio" in text_lower:
                    addr = re.sub(r"(direcci[oó]n|domicilio)[:\s]*", "", text, flags=re.I)
                    if len(addr) > 5:
                        data["direccion"] = addr[:200]

                elif "poblaci" in text_lower or "localidad" in text_lower or "municipio" in text_lower:
                    loc = re.sub(r"(poblaci[oó]n|localidad|municipio)[:\s]*", "", text, flags=re.I)
                    if len(loc) > 2:
                        data["localidad"] = loc.strip()[:100]

                elif "empleado" in text_lower or "plantilla" in text_lower:
                    emp_match = re.search(r"(\d+)", text)
                    if emp_match:
                        data["empleados"] = int(emp_match.group(1))

                elif "facturaci" in text_lower or "ventas" in text_lower or "ingresos" in text_lower:
                    # Buscar cifra en euros
                    ventas_match = re.search(r"([\d.,]+)\s*(millones|miles|M|K|€|EUR)", text, re.I)
                    if ventas_match:
                        data["facturacion_raw"] = ventas_match.group(0)

                elif "capital" in text_lower:
                    cap_match = re.search(r"([\d.,]+)\s*(€|EUR)?", text, re.I)
                    if cap_match:
                        data["capital_social_raw"] = cap_match.group(1)

                elif "constituci" in text_lower:
                    year_match = re.search(r"(19|20)\d{2}", text)
                    if year_match:
                        data["ano_constitucion"] = year_match.group()

                elif "cnae" in text_lower:
                    cnae_match = re.search(r"(\d{4})", text)
                    if cnae_match:
                        data["cnae"] = cnae_match.group(1)

                elif "actividad" in text_lower and "cnae" not in text_lower:
                    act = re.sub(r"actividad[:\s]*", "", text, flags=re.I)
                    if len(act) > 5:
                        data["actividad"] = act[:300]

            # Telefono
            tel_match = re.search(r"(\+34\s?)?[69]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}", response.text)
            if tel_match:
                data["telefono"] = re.sub(r"[\s.-]", "", tel_match.group())

            # Email
            email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", response.text)
            if email_match:
                email = email_match.group()
                if not any(x in email.lower() for x in ["example", "test", "empresite", "eleconomista"]):
                    data["email"] = email

            # Web
            web_match = re.search(r'https?://(?:www\.)?([a-zA-Z0-9-]+\.[a-zA-Z]{2,})', response.text)
            if web_match:
                domain = web_match.group(1)
                if domain not in ["eleconomista.es", "empresite.es"]:
                    data["web"] = web_match.group(0)

            return data

        except Exception as e:
            return {"url": url, "error": str(e)}

    def enrich_empresas(self, empresas: List[Dict]) -> List[Dict]:
        """Enriquece lista de empresas obteniendo detalles de cada una"""
        enriched = []
        total = len(empresas)

        for i, empresa in enumerate(empresas):
            url = empresa.get("url", "")
            if not url:
                enriched.append(empresa)
                continue

            print(f"    [{i+1}/{total}] {empresa.get('nombre', '')[:40]}...")

            details = self.get_empresa_details(url)
            if details:
                # Merge
                for key, value in details.items():
                    if value and (key not in empresa or not empresa[key]):
                        empresa[key] = value

            enriched.append(empresa)

        return enriched


if __name__ == "__main__":
    scraper = EmpresiteScraper()
    empresas = scraper.search_by_cnae_provincia("2562", "lleida", max_pages=2)
    print(f"\nEncontradas {len(empresas)} empresas")
    for emp in empresas[:5]:
        print(emp)

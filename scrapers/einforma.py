"""
Scraper para eInforma (einforma.com)
Usa el buscador de empresas por CNAE y provincia
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
from typing import List, Dict, Optional
import re
import json


class EInformaScraper:
    BASE_URL = "https://www.einforma.com"

    # Provincias
    PROVINCIAS = {
        "lleida": "25",
        "lerida": "25",
        "barcelona": "08",
        "tarragona": "43",
        "girona": "17",
        "madrid": "28",
        "valencia": "46",
        "alicante": "03",
        "sevilla": "41",
        "malaga": "29",
        "zaragoza": "50",
        "murcia": "30",
        "baleares": "07",
        "vizcaya": "48",
        "asturias": "33",
        "huesca": "22",
    }

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
            "Referer": "https://www.einforma.com/",
        }

    def _delay(self):
        time.sleep(random.uniform(2, 4))

    def search_by_cnae_provincia(self, cnae: str, provincia: str, max_pages: int = 5) -> List[Dict]:
        """Busca empresas por CNAE y provincia"""
        cod_prov = self.PROVINCIAS.get(provincia.lower(), provincia)
        empresas = []

        # Intentar busqueda via servlet
        for page in range(1, max_pages + 1):
            print(f"  Pagina {page}/{max_pages}...")

            try:
                # URL de busqueda de eInforma
                url = f"{self.BASE_URL}/servlet/app/portal/ENTP/prod/LISTA_EMPRESAS"
                params = {
                    "cnae": cnae,
                    "tipo": "T",
                    "provincia": provincia.lower(),
                    "pagina": page,
                }

                response = self.session.get(url, params=params, headers=self._get_headers(), timeout=30)

                if response.status_code != 200:
                    print(f"  HTTP {response.status_code}")
                    break

                soup = BeautifulSoup(response.text, "lxml")

                # Buscar empresas en la pagina
                page_empresas = self._parse_page(soup, provincia, cnae)

                if not page_empresas:
                    # Intentar estructura alternativa
                    page_empresas = self._parse_page_alt(soup, provincia, cnae)

                if not page_empresas:
                    print(f"  Sin resultados")
                    break

                empresas.extend(page_empresas)
                print(f"  Encontradas {len(page_empresas)} empresas")

            except Exception as e:
                print(f"  Error: {e}")
                break

            self._delay()

        return empresas

    def _parse_page(self, soup: BeautifulSoup, provincia: str, cnae: str) -> List[Dict]:
        """Parsea pagina de resultados"""
        empresas = []

        # Buscar items de empresa
        for item in soup.select("div.empresa, article.empresa, li.empresa, tr.empresa"):
            empresa = self._extract_empresa(item, provincia, cnae)
            if empresa:
                empresas.append(empresa)

        # Si no hay items, buscar enlaces a empresas
        if not empresas:
            for link in soup.select("a[href*='/informacion-empresa/']"):
                empresa = self._extract_from_link(link, provincia, cnae)
                if empresa:
                    empresas.append(empresa)

        return empresas

    def _parse_page_alt(self, soup: BeautifulSoup, provincia: str, cnae: str) -> List[Dict]:
        """Parsea pagina con estructura alternativa"""
        empresas = []

        # Buscar en tabla
        for row in soup.select("table tr"):
            cells = row.select("td")
            if len(cells) >= 2:
                link = row.select_one("a")
                if link:
                    empresa = self._extract_from_link(link, provincia, cnae)
                    if empresa:
                        # Intentar extraer mas datos de las celdas
                        for cell in cells:
                            text = cell.get_text(strip=True)
                            cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", text)
                            if cif_match and "cif" not in empresa:
                                empresa["cif"] = cif_match.group()

                        empresas.append(empresa)

        return empresas

    def _extract_empresa(self, item, provincia: str, cnae: str) -> Optional[Dict]:
        """Extrae datos de un item"""
        try:
            link = item.select_one("a")
            if not link:
                return None

            nombre = link.get_text(strip=True)
            url = link.get("href", "")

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

            # Buscar CIF en el item
            text = item.get_text(" ", strip=True)
            cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", text)
            if cif_match:
                data["cif"] = cif_match.group()

            return data

        except Exception:
            return None

    def _extract_from_link(self, link, provincia: str, cnae: str) -> Optional[Dict]:
        """Extrae datos de un enlace"""
        try:
            nombre = link.get_text(strip=True)
            url = link.get("href", "")

            if not nombre or len(nombre) < 3:
                return None

            # Filtrar enlaces que no son empresas
            if any(x in url.lower() for x in ["politica", "cookies", "legal", "ayuda", "contacto"]):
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

    def get_empresa_details(self, url: str) -> Optional[Dict]:
        """Obtiene detalles de una empresa"""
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

            # Buscar datos en la ficha
            for elem in soup.select("div.dato, tr, dt, dd, p, span"):
                text = elem.get_text(" ", strip=True)
                text_lower = text.lower()

                if "cif" in text_lower or "nif" in text_lower:
                    cif = re.search(r"[A-Z]\d{7}[A-Z0-9]", text.upper())
                    if cif:
                        data["cif"] = cif.group()

                elif "domicilio" in text_lower or "direcci" in text_lower:
                    addr = re.sub(r"(domicilio|direcci[oó]n)[:\s]*", "", text, flags=re.I)
                    if len(addr) > 5:
                        data["direccion"] = addr[:200]

                elif "localidad" in text_lower or "poblaci" in text_lower:
                    loc = re.sub(r"(localidad|poblaci[oó]n)[:\s]*", "", text, flags=re.I)
                    if len(loc) > 2:
                        data["localidad"] = loc[:100]

                elif "empleado" in text_lower:
                    emp = re.search(r"(\d+)", text)
                    if emp:
                        data["empleados"] = int(emp.group(1))

                elif "capital" in text_lower:
                    cap = re.search(r"([\d.,]+)", text)
                    if cap:
                        data["capital_social_raw"] = cap.group(1)

                elif "constituci" in text_lower:
                    year = re.search(r"(19|20)\d{2}", text)
                    if year:
                        data["ano_constitucion"] = year.group()

                elif "cnae" in text_lower:
                    cnae_code = re.search(r"(\d{4})", text)
                    if cnae_code:
                        data["cnae"] = cnae_code.group(1)

            # Telefono
            tel = re.search(r"(\+34\s?)?[69]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}", response.text)
            if tel:
                data["telefono"] = re.sub(r"[\s.-]", "", tel.group())

            # Email
            email = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", response.text)
            if email:
                e = email.group()
                if not any(x in e.lower() for x in ["example", "test", "einforma"]):
                    data["email"] = e

            return data

        except Exception as e:
            return {"url": url, "error": str(e)}

    def enrich_empresas(self, empresas: List[Dict]) -> List[Dict]:
        """Enriquece empresas con detalles"""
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
                for key, value in details.items():
                    if value and (key not in empresa or not empresa[key]):
                        empresa[key] = value

            enriched.append(empresa)

        return enriched


if __name__ == "__main__":
    scraper = EInformaScraper()
    empresas = scraper.search_by_cnae_provincia("2562", "lleida", max_pages=2)
    print(f"\nEncontradas {len(empresas)} empresas")
    for emp in empresas[:5]:
        print(emp)

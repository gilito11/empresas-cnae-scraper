"""
Scraper para LibreBOR (librebor.me)
Obtiene datos del Registro Mercantil: CIF, administradores, capital, fecha constitución
Fuente: BORME (Boletín Oficial del Registro Mercantil)
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
from typing import List, Dict, Optional
import re


class LibreBORScraper:
    BASE_URL = "https://librebor.me"

    # Mapeo provincias
    PROVINCIAS = {
        "lleida": "lleida",
        "lerida": "lleida",
        "barcelona": "barcelona",
        "tarragona": "tarragona",
        "girona": "girona",
        "madrid": "madrid",
        "valencia": "valencia",
        "alicante": "alicante",
        "sevilla": "sevilla",
        "malaga": "malaga",
        "zaragoza": "zaragoza",
        "murcia": "murcia",
        "baleares": "illes-balears",
        "vizcaya": "bizkaia",
        "asturias": "asturias",
    }

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
            "Referer": "https://librebor.me/",
        }

    def _delay(self):
        time.sleep(random.uniform(3, 5))

    def search_empresa_by_name(self, nombre: str) -> Optional[Dict]:
        """
        Busca una empresa por nombre en LibreBOR
        """
        try:
            # Búsqueda
            search_url = f"{self.BASE_URL}/buscar/"
            params = {"q": nombre}

            response = self.session.get(
                search_url, params=params, headers=self._get_headers(), timeout=30
            )

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "lxml")

            # Buscar primer resultado
            result = soup.select_one("a.empresa-link, div.resultado a, ul.resultados li a")

            if not result:
                # Buscar cualquier enlace a empresa
                for link in soup.select("a[href*='/empresa/']"):
                    href = link.get("href", "")
                    if "/empresa/" in href:
                        result = link
                        break

            if not result:
                return None

            empresa_url = result.get("href", "")
            if not empresa_url.startswith("http"):
                empresa_url = self.BASE_URL + empresa_url

            # Obtener detalles
            return self._get_empresa_details(empresa_url)

        except Exception as e:
            return {"error": str(e), "nombre_buscado": nombre}

    def _get_empresa_details(self, url: str) -> Optional[Dict]:
        """Obtiene detalles de una empresa desde LibreBOR"""
        try:
            self._delay()
            response = self.session.get(url, headers=self._get_headers(), timeout=30)

            if response.status_code != 200:
                return None

            soup = BeautifulSoup(response.text, "lxml")
            data = {"url_librebor": url}

            # Nombre
            nombre_elem = soup.select_one("h1, h2.nombre-empresa")
            if nombre_elem:
                data["nombre"] = nombre_elem.get_text(strip=True)

            # Buscar datos en tabla o divs
            for elem in soup.select("div.dato, tr, p, dd, span.value"):
                text = elem.get_text(" ", strip=True)
                text_lower = text.lower()

                # CIF/NIF
                if "cif" in text_lower or "nif" in text_lower:
                    cif_match = re.search(r"[A-Z]\d{7}[A-Z0-9]", text.upper())
                    if cif_match:
                        data["cif"] = cif_match.group()

                # Domicilio
                elif "domicilio" in text_lower or "direcci" in text_lower:
                    addr = re.sub(r"(domicilio|direcci[oó]n)[:\s]*", "", text, flags=re.I)
                    if len(addr) > 5:
                        data["domicilio"] = addr[:200]

                # Provincia
                elif "provincia" in text_lower:
                    prov = re.sub(r"provincia[:\s]*", "", text, flags=re.I)
                    if len(prov) > 2:
                        data["provincia"] = prov.strip()

                # CNAE
                elif "cnae" in text_lower:
                    cnae_match = re.search(r"(\d{4})", text)
                    if cnae_match:
                        data["cnae"] = cnae_match.group(1)

                # Capital social
                elif "capital" in text_lower:
                    cap_match = re.search(r"([\d.,]+)\s*(€|eur|euros)?", text, re.I)
                    if cap_match:
                        capital = cap_match.group(1).replace(".", "").replace(",", ".")
                        try:
                            data["capital_social"] = float(capital)
                        except:
                            data["capital_social_raw"] = cap_match.group(1)

                # Fecha constitución
                elif "constituci" in text_lower or "fundaci" in text_lower:
                    date_match = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", text)
                    if date_match:
                        data["fecha_constitucion"] = f"{date_match.group(3)}-{date_match.group(2).zfill(2)}-{date_match.group(1).zfill(2)}"
                    else:
                        year_match = re.search(r"(19|20)\d{2}", text)
                        if year_match:
                            data["año_constitucion"] = year_match.group()

                # Estado (activa, extinguida, etc)
                elif "estado" in text_lower or "situaci" in text_lower:
                    estado = re.sub(r"(estado|situaci[oó]n)[:\s]*", "", text, flags=re.I)
                    if len(estado) > 2:
                        data["estado"] = estado.strip()[:50]

                # Objeto social
                elif "objeto" in text_lower:
                    obj = re.sub(r"objeto\s*(social)?[:\s]*", "", text, flags=re.I)
                    if len(obj) > 10:
                        data["objeto_social"] = obj[:500]

                # Forma jurídica
                elif "forma" in text_lower and "jur" in text_lower:
                    forma = re.sub(r"forma\s*jur[ií]dica[:\s]*", "", text, flags=re.I)
                    if len(forma) > 2:
                        data["forma_juridica"] = forma.strip()[:50]

            # Buscar administradores
            admins = []
            admin_section = soup.find(string=re.compile(r"administrador|apoderado|consejero", re.I))
            if admin_section:
                parent = admin_section.find_parent("div") or admin_section.find_parent("section")
                if parent:
                    for link in parent.select("a"):
                        admin_name = link.get_text(strip=True)
                        if len(admin_name) > 3 and not admin_name.startswith("http"):
                            admins.append(admin_name)

            if admins:
                data["administradores"] = admins[:5]  # Max 5

            return data

        except Exception as e:
            return {"url_librebor": url, "error": str(e)}

    def enrich_empresa(self, empresa: Dict) -> Dict:
        """
        Enriquece datos de una empresa buscándola en LibreBOR
        """
        nombre = empresa.get("nombre", "")
        if not nombre:
            return empresa

        print(f"    Buscando en LibreBOR: {nombre[:40]}...")
        librebor_data = self.search_empresa_by_name(nombre)

        if librebor_data and "error" not in librebor_data:
            # Merge datos (LibreBOR tiene prioridad para ciertos campos)
            for key in ["cif", "capital_social", "fecha_constitucion", "año_constitucion",
                        "objeto_social", "estado", "forma_juridica", "administradores"]:
                if key in librebor_data and librebor_data[key]:
                    empresa[key] = librebor_data[key]

            if "url_librebor" in librebor_data:
                empresa["url_librebor"] = librebor_data["url_librebor"]

        return empresa


if __name__ == "__main__":
    scraper = LibreBORScraper()
    result = scraper.search_empresa_by_name("TELEFONICA SA")
    print(result)

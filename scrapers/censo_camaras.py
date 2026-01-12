"""
Scraper para Censo Cámaras de Comercio (censo.camara.es)
Obtiene: nombre, dirección, CP, municipio, actividad
Fuente oficial: Cámaras de Comercio de España
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from fake_useragent import UserAgent
from typing import List, Dict, Optional
import re


class CensoCamarasScraper:
    BASE_URL = "https://censo.camara.es"

    # Códigos provincia para el censo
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
        "teruel": "44",
    }

    def __init__(self):
        self.ua = UserAgent()
        self.session = requests.Session()

    def _get_headers(self) -> dict:
        return {
            "User-Agent": self.ua.random,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "es-ES,es;q=0.9",
        }

    def _delay(self):
        time.sleep(random.uniform(2, 4))

    def search_by_cnae_provincia(self, cnae: str, provincia: str, max_results: int = 50) -> List[Dict]:
        """
        Busca empresas por CNAE y provincia en el Censo de Cámaras
        Nota: El censo limita a 50 resultados por consulta
        """
        cod_provincia = self.PROVINCIAS.get(provincia.lower(), "")
        if not cod_provincia:
            print(f"  Provincia '{provincia}' no encontrada en el mapeo")
            return []

        empresas = []

        try:
            # Intentar búsqueda en el censo
            # La estructura exacta del formulario puede variar
            search_url = f"{self.BASE_URL}/busqueda"

            # Datos del formulario de búsqueda
            form_data = {
                "cnae": cnae,
                "provincia": cod_provincia,
                "tipo": "cnae",
            }

            response = self.session.post(
                search_url,
                data=form_data,
                headers=self._get_headers(),
                timeout=30
            )

            if response.status_code != 200:
                # Intentar GET con parámetros
                response = self.session.get(
                    search_url,
                    params=form_data,
                    headers=self._get_headers(),
                    timeout=30
                )

            if response.status_code != 200:
                print(f"  Error HTTP {response.status_code}")
                return []

            soup = BeautifulSoup(response.text, "lxml")

            # Buscar resultados
            rows = soup.select("table tr, div.resultado, li.empresa")

            for row in rows:
                empresa = self._extract_empresa(row)
                if empresa:
                    empresa["cnae"] = cnae
                    empresa["provincia"] = provincia
                    empresas.append(empresa)

                    if len(empresas) >= max_results:
                        break

        except Exception as e:
            print(f"  Error en Censo Cámaras: {e}")

        return empresas

    def _extract_empresa(self, row) -> Optional[Dict]:
        """Extrae datos de una fila de resultados"""
        try:
            text = row.get_text(" ", strip=True)

            if len(text) < 10:
                return None

            # Buscar nombre (suele ser el primer elemento destacado)
            nombre_elem = row.select_one("strong, b, td:first-child, .nombre")
            nombre = nombre_elem.get_text(strip=True) if nombre_elem else ""

            if not nombre or len(nombre) < 3:
                # Intentar extraer del texto
                parts = text.split("\n")
                if parts:
                    nombre = parts[0].strip()

            if not nombre or len(nombre) < 3:
                return None

            data = {"nombre": nombre}

            # Buscar dirección
            for pattern in [r"(C/|Calle|Avda|Avenida|Plaza|Pg|Paseo)[^,\n]+", r"(\d{5})\s+\w+"]:
                match = re.search(pattern, text, re.I)
                if match:
                    data["direccion"] = match.group().strip()[:150]
                    break

            # Buscar CP
            cp_match = re.search(r"\b(\d{5})\b", text)
            if cp_match:
                data["codigo_postal"] = cp_match.group(1)

            # Buscar municipio (después del CP normalmente)
            if cp_match:
                after_cp = text[cp_match.end():]
                mun_match = re.search(r"^\s*([A-ZÁÉÍÓÚÑ][a-záéíóúñ]+(?:\s+[A-ZÁÉÍÓÚÑ]?[a-záéíóúñ]+)*)", after_cp)
                if mun_match:
                    data["municipio"] = mun_match.group(1).strip()

            # Buscar teléfono
            tel_match = re.search(r"(\+34\s?)?[69]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}", text)
            if tel_match:
                data["telefono"] = tel_match.group().replace(" ", "").replace(".", "").replace("-", "")

            return data

        except Exception:
            return None

    def enrich_from_censo(self, empresas: List[Dict], cnae: str, provincia: str) -> List[Dict]:
        """
        Intenta enriquecer una lista de empresas con datos del Censo
        """
        censo_empresas = self.search_by_cnae_provincia(cnae, provincia)

        if not censo_empresas:
            return empresas

        # Crear índice por nombre normalizado
        censo_index = {}
        for emp in censo_empresas:
            nombre_norm = emp.get("nombre", "").lower().replace(" ", "").replace(".", "").replace(",", "")
            censo_index[nombre_norm] = emp

        # Enriquecer
        for empresa in empresas:
            nombre_norm = empresa.get("nombre", "").lower().replace(" ", "").replace(".", "").replace(",", "")

            if nombre_norm in censo_index:
                censo_data = censo_index[nombre_norm]
                for key in ["direccion", "codigo_postal", "municipio", "telefono"]:
                    if key in censo_data and key not in empresa:
                        empresa[key] = censo_data[key]

        return empresas


if __name__ == "__main__":
    scraper = CensoCamarasScraper()
    empresas = scraper.search_by_cnae_provincia("2562", "lleida")
    print(f"Encontradas {len(empresas)} empresas")
    for emp in empresas[:5]:
        print(emp)

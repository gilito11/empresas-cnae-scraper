"""
Scraper para BORME (Boletin Oficial del Registro Mercantil)
Fuente: BOE (boe.es)
Datos: empresas constituidas, cambios, ceses, etc.
"""
import requests
from bs4 import BeautifulSoup
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import re
import xml.etree.ElementTree as ET


class BORMEScraper:
    BASE_URL = "https://www.boe.es"
    BORME_URL = "https://www.boe.es/diario_borme"

    # Codigos provincia BORME
    PROVINCIAS = {
        "lleida": "LL",
        "lerida": "LL",
        "barcelona": "B",
        "tarragona": "T",
        "girona": "GI",
        "madrid": "M",
        "valencia": "V",
        "alicante": "A",
        "sevilla": "SE",
        "malaga": "MA",
        "zaragoza": "Z",
        "murcia": "MU",
        "baleares": "PM",
        "vizcaya": "BI",
        "asturias": "O",
        "huesca": "HU",
    }

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        })

    def _delay(self):
        time.sleep(random.uniform(1, 2))

    def get_borme_dates(self, days_back: int = 30) -> List[str]:
        """Obtiene fechas de BORMEs disponibles"""
        dates = []
        today = datetime.now()

        for i in range(days_back):
            date = today - timedelta(days=i)
            # BORME no se publica sabados ni domingos
            if date.weekday() < 5:
                dates.append(date.strftime("%Y%m%d"))

        return dates

    def get_borme_summary(self, date: str) -> Optional[Dict]:
        """Obtiene el sumario de un BORME por fecha (YYYYMMDD)"""
        try:
            # URL del sumario XML
            url = f"{self.BORME_URL}/xml.php?id=BORME-S-{date}"

            response = self.session.get(url, timeout=30)
            if response.status_code != 200:
                return None

            # Parsear XML
            root = ET.fromstring(response.content)

            summary = {
                "fecha": date,
                "secciones": []
            }

            for seccion in root.findall(".//seccion"):
                sec_data = {
                    "nombre": seccion.get("nombre", ""),
                    "items": []
                }

                for item in seccion.findall(".//item"):
                    item_data = {
                        "id": item.get("id", ""),
                        "titulo": item.find("titulo").text if item.find("titulo") is not None else "",
                        "url": item.find("urlPdf").text if item.find("urlPdf") is not None else "",
                    }
                    sec_data["items"].append(item_data)

                summary["secciones"].append(sec_data)

            return summary

        except Exception as e:
            print(f"  Error obteniendo BORME {date}: {e}")
            return None

    def search_provincia_borme(self, provincia: str, days_back: int = 7) -> List[Dict]:
        """Busca empresas en BORME por provincia"""
        cod_prov = self.PROVINCIAS.get(provincia.lower(), provincia.upper())
        empresas = []
        dates = self.get_borme_dates(days_back)

        print(f"  Buscando en {len(dates)} dias de BORME...")

        for date in dates:
            # URL de la seccion de actos de la provincia
            url = f"{self.BORME_URL}/txt.php?id=BORME-B-{date}-{cod_prov}"

            try:
                response = self.session.get(url, timeout=30)
                if response.status_code != 200:
                    continue

                soup = BeautifulSoup(response.text, "lxml")

                # Extraer empresas de los actos
                for acto in soup.select("div.documento, article, div.texto"):
                    empresa = self._extract_empresa_borme(acto, provincia)
                    if empresa:
                        empresa["fecha_borme"] = date
                        empresas.append(empresa)

                self._delay()

            except Exception as e:
                continue

        return empresas

    def search_new_companies(self, provincia: str, days_back: int = 30) -> List[Dict]:
        """Busca empresas NUEVAS constituidas en los ultimos dias"""
        cod_prov = self.PROVINCIAS.get(provincia.lower(), provincia.upper())
        empresas = []
        dates = self.get_borme_dates(days_back)

        print(f"  Buscando constituciones en {len(dates)} dias...")

        for i, date in enumerate(dates):
            if i % 5 == 0:
                print(f"  Procesando {date}...")

            try:
                # Buscar en seccion A (actos inscritos)
                url = f"{self.BORME_URL}/txt.php?id=BORME-A-{date}-{cod_prov}"

                response = self.session.get(url, timeout=30)
                if response.status_code != 200:
                    continue

                soup = BeautifulSoup(response.text, "lxml")
                text = soup.get_text()

                # Buscar "Constitucion" en el texto
                if "Constituci" in text or "CONSTITUCI" in text:
                    page_empresas = self._extract_constituciones(soup, provincia, date)
                    empresas.extend(page_empresas)

                self._delay()

            except Exception:
                continue

        return empresas

    def _extract_empresa_borme(self, elem, provincia: str) -> Optional[Dict]:
        """Extrae datos de empresa de un acto BORME"""
        try:
            text = elem.get_text(" ", strip=True)

            if len(text) < 20:
                return None

            data = {"provincia": provincia, "fuente": "BORME"}

            # Buscar nombre de empresa (suele estar en mayusculas al principio)
            nombre_match = re.search(r"^([A-Z][A-Z\s,.-]+(?:SL|SA|SLU|SAU|SLNE|SLL|SC|COOP))", text)
            if nombre_match:
                data["nombre"] = nombre_match.group(1).strip()
            else:
                # Intentar otro patron
                lines = text.split("\n")
                if lines and len(lines[0]) > 5:
                    data["nombre"] = lines[0][:100]

            if "nombre" not in data:
                return None

            # CIF
            cif = re.search(r"\b([A-Z]\d{7}[A-Z0-9])\b", text)
            if cif:
                data["cif"] = cif.group(1)

            # Tipo de acto
            for acto in ["Constituci", "Cambio", "Cese", "Nombramiento", "Ampliaci", "Reducci", "Disoluci"]:
                if acto in text:
                    data["tipo_acto"] = acto.lower()
                    break

            # Capital
            cap = re.search(r"Capital:\s*([\d.,]+)", text, re.I)
            if cap:
                data["capital_social_raw"] = cap.group(1)

            # Objeto social
            obj = re.search(r"Objeto[^:]*:\s*([^.]+\.)", text, re.I)
            if obj:
                data["objeto_social"] = obj.group(1)[:300]

            # Domicilio
            dom = re.search(r"Domicilio:\s*([^.]+)", text, re.I)
            if dom:
                data["direccion"] = dom.group(1)[:200]

            return data

        except Exception:
            return None

    def _extract_constituciones(self, soup: BeautifulSoup, provincia: str, fecha: str) -> List[Dict]:
        """Extrae empresas constituidas"""
        empresas = []
        text = soup.get_text()

        # Patron para encontrar bloques de constitucion
        # Formato tipico: "1234 - NOMBRE EMPRESA SL. Constitucion..."
        pattern = r"(\d+)\s*[-–]\s*([A-Z][^.]+(?:SL|SA|SLU|SAU|SLNE|SLL))[.\s]*(Constituci[oó]n[^.]*\.)"

        for match in re.finditer(pattern, text, re.I):
            numero = match.group(1)
            nombre = match.group(2).strip()
            detalle = match.group(3)

            empresa = {
                "nombre": nombre,
                "provincia": provincia,
                "fecha_constitucion": fecha,
                "tipo_acto": "constitucion",
                "fuente": "BORME",
                "numero_borme": numero,
            }

            # Extraer mas datos del detalle
            cap = re.search(r"Capital:\s*([\d.,]+)", detalle, re.I)
            if cap:
                empresa["capital_social_raw"] = cap.group(1)

            obj = re.search(r"Objeto:\s*([^.]+)", detalle, re.I)
            if obj:
                empresa["objeto_social"] = obj.group(1)[:300]

            cif = re.search(r"\b([A-Z]\d{7}[A-Z0-9])\b", detalle)
            if cif:
                empresa["cif"] = cif.group(1)

            empresas.append(empresa)

        return empresas


if __name__ == "__main__":
    scraper = BORMEScraper()
    empresas = scraper.search_new_companies("lleida", days_back=7)
    print(f"\nEncontradas {len(empresas)} empresas")
    for emp in empresas[:5]:
        print(emp)

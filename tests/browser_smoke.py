"""Prueba de navegador real. Ejecutar con Playwright + Chromium instalados."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "browser-check"
URL = "http://127.0.0.1:8511"


def main():
    OUT.mkdir(exist_ok=True)
    with (OUT / "streamlit.log").open("w") as log:
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "academic_app.py",
             "--server.headless=true", "--server.address=127.0.0.1",
             "--server.port=8511", "--browser.gatherUsageStats=false"],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(60):
                if process.poll() is not None:
                    raise RuntimeError("Streamlit se cerró durante el arranque.")
                try:
                    with urlopen(URL + "/_stcore/health", timeout=1) as response:
                        if response.status == 200:
                            break
                except OSError:
                    time.sleep(0.5)
            else:
                raise RuntimeError("Streamlit no responde.")
            with sync_playwright() as p:
                browser = p.chromium.launch()
                for width in (320, 390, 1440):
                    page = browser.new_page(viewport={"width": width, "height": 900})
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.goto(URL, wait_until="domcontentloaded")
                    page.get_by_role("button", name="Optimizar", exact=True).click(timeout=30_000)
                    page.get_by_role("heading", name="Jugadores seleccionados").wait_for(timeout=30_000)
                    page.get_by_text("Óptimo certificado:", exact=False).wait_for(timeout=30_000)
                    assert page.get_by_test_id("stException").count() == 0
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
                    page.screenshot(path=str(OUT / f"lineup-{width}.png"), full_page=True)
                    page.get_by_role("tab", name="Comparar algoritmos").click()
                    page.get_by_role("button", name="Comparar métodos").click()
                    page.get_by_text("Óptimo demostrado:", exact=False).wait_for(timeout=30_000)
                    assert page.get_by_test_id("stException").count() == 0
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
                    page.screenshot(path=str(OUT / f"comparison-{width}.png"), full_page=True)
                    if width == 1440:
                        page.get_by_text("Analizar el efecto del presupuesto", exact=True).click()
                        page.get_by_role("button", name="Analizar presupuestos", exact=True).click()
                        page.get_by_role("heading", name="Puntuación obtenida por presupuesto").wait_for(timeout=30_000)
                        assert page.get_by_test_id("stException").count() == 0
                        page.screenshot(path=str(OUT / "budgets.png"), full_page=True)
                        page.get_by_role("tab", name="Explorar formaciones").click()
                        page.get_by_role("button", name="Comparar formaciones").click()
                        page.get_by_text("Mejor formación certificada:", exact=False).wait_for(timeout=30_000)
                        assert page.get_by_test_id("stException").count() == 0
                        page.screenshot(path=str(OUT / "formations.png"), full_page=True)
                    assert not errors, errors
                    page.close()
                    print(f"Viewport {width}px: alineación y comparación verificadas.")
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    main()

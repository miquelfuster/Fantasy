"""Prueba de interfaz nueva con datos sintéticos, sin peticiones externas."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/"browser-check"
URL="http://127.0.0.1:8512"


def main():
    live = "--local-catalog" in sys.argv
    out = OUT / "real" if live else OUT
    out.mkdir(parents=True, exist_ok=True)
    with (out/"v2.log").open("w") as log:
        proc=subprocess.Popen([sys.executable,"-m","streamlit","run","app.py" if live else "tests/browser_fixture_app.py","--server.headless=true",
            "--server.address=127.0.0.1","--server.port=8512","--browser.gatherUsageStats=false"],
            cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        try:
            for _ in range(60):
                try:
                    with urlopen(URL+"/_stcore/health",timeout=1) as r:
                        if r.status==200:
                            break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Streamlit no responde")
            with sync_playwright() as p:
                browser=p.chromium.launch()
                for w in (390,1440):
                    page=browser.new_page(viewport={"width":w,"height":900})
                    page.goto(URL,wait_until="domcontentloaded")
                    page.get_by_text("LaLiga Fantasy · lectura pública" if live else "Datos de prueba (no reales)",exact=False).wait_for(timeout=30000)
                    assert page.get_by_text("Demostración sintética",exact=True).count()==0
                    page.get_by_role("button",name="Calcular mejor once").click(timeout=30000)
                    page.get_by_role("heading",name="Tu mejor once").wait_for(timeout=30000)
                    assert page.get_by_test_id("stException").count()==0
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
                    page.locator(".pitch-panel").first.screenshot(path=str(out/f"v2-{w}.png"))
                    page.get_by_role("button",name="Mi equipo",exact=True).click(timeout=30000)
                    page.get_by_role("button",name="Generar equipo aleatorio",exact=True).click(timeout=30000)
                    page.get_by_text("Simulación activa",exact=False).wait_for(timeout=30000)
                    page.get_by_role("button",name="Optimizar mi equipo",exact=True).click(timeout=30000)
                    page.get_by_role("heading",name="Plan de fichajes",exact=True).wait_for(timeout=30000)
                    assert page.get_by_test_id("stException").count()==0
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
                    page.get_by_role("heading",name="Plan de fichajes").scroll_into_view_if_needed()
                    page.screenshot(path=str(out/f"transfers-{w}.png"),full_page=True)
                    page.get_by_role("button",name="Mercado",exact=True).click(timeout=30000)
                    page.get_by_text("jugadores encontrados",exact=False).wait_for(timeout=30000)
                    page.get_by_text("jugadores encontrados",exact=False).scroll_into_view_if_needed()
                    page.screenshot(path=str(out/f"scouting-{w}.png"),full_page=True)
                    page.get_by_role("button",name="Análisis algorítmico",exact=True).click(timeout=30000)
                    page.get_by_role("button",name="Comparar cinco algoritmos",exact=True).click(timeout=30000)
                    page.get_by_role("heading",name="Marcador de resultados",exact=True).wait_for(timeout=30000)
                    assert page.get_by_test_id("stException").count()==0
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")
                    page.locator(".race-row").first.scroll_into_view_if_needed()
                    page.screenshot(path=str(out/f"lab-{w}.png"),full_page=True)
                    page.close()
                    print(f"V2 navegador {w}px verificado")
                browser.close()
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()


if __name__=="__main__":
    main()

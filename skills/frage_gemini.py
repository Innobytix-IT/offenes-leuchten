"""
Dialog-Skill für Gemini (https://gemini.google.com/app)
Eigenschaften:
- Öffnet Browser automatisch
- Lehnt Cookie-Abfrage ab
- Wartet zuverlässig, bis Gemini fertig ist
- Liest die Antwort
- Antwortet darauf → echter Dialog
- Temporärer JSON-Chatverlauf
- Langzeitgedächtnis via CromaDB (bei "Das ist langfristig relevant")
"""

import time
import json
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
import os
import uuid

# --------------------------------------------------
# Treiber importieren
# --------------------------------------------------
try:
    from browser_oeffnen import driver
except ImportError:
    driver = None

# --------------------------------------------------
# CromaDB Import & Setup
# --------------------------------------------------
try:
    import chromadb
    from chromadb.utils import embedding_functions
    CHROMA_DB_PATH = "./memory/ilija_db"
    EF = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    CLIENT = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    COLLECTION_NAME = "globales_wissen"
except ImportError:
    CLIENT = None
    print("⚠️ ChromaDB nicht verfügbar, Wissen wird nicht dauerhaft gespeichert")

# --------------------------------------------------
# JSON-Temporärspeicher
# --------------------------------------------------
TEMP_JSON = "temp_chat.json"

def lade_temp_chat():
    if os.path.exists(TEMP_JSON):
        with open(TEMP_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def speichere_temp_chat(chat):
    with open(TEMP_JSON, "w", encoding="utf-8") as f:
        json.dump(chat, f, ensure_ascii=False, indent=2)

# --------------------------------------------------
# 🍪 Cookie-Banner ablehnen
# --------------------------------------------------
def cookies_ablehnen(driver, timeout=10):
    end_time = time.time() + timeout
    while time.time() < end_time:
        try:
            buttons = driver.find_elements(
                By.XPATH,
                "//button//*[contains(text(),'ablehnen') or contains(text(),'Reject')]/ancestor::button"
            )
            for btn in buttons:
                try:
                    btn.click()
                    print("🍪 Cookie-Abfrage abgelehnt")
                    time.sleep(1)
                    return
                except:
                    pass
        except:
            pass
        time.sleep(1)

# --------------------------------------------------
# 🛑 Warten bis Gemini wirklich fertig ist
# --------------------------------------------------
def warte_bis_gemini_fertig(driver, timeout=90, stabil_sekunden=3):
    end_time = time.time() + timeout
    letzter_text = ""
    stabil_start = None
    while time.time() < end_time:
        try:
            stop_icons = driver.find_elements(By.XPATH, "//mat-icon[contains(text(),'stop')]")
            stop_aktiv = bool(stop_icons)
            antworten = driver.find_elements(By.XPATH, "//div[contains(@class,'markdown')]")
            aktueller_text = ""
            if antworten:
                aktueller_text = antworten[-1].text.strip()
            if aktueller_text and aktueller_text == letzter_text and not stop_aktiv:
                if stabil_start is None:
                    stabil_start = time.time()
                elif time.time() - stabil_start >= stabil_sekunden:
                    return True
            else:
                stabil_start = None
            letzter_text = aktueller_text
        except:
            pass
        time.sleep(0.8)
    return False

# --------------------------------------------------
# 📖 Letzte Gemini-Antwort lesen
# --------------------------------------------------
def letzte_gemini_antwort(driver):
    try:
        antworten = driver.find_elements(By.XPATH, "//div[contains(@class,'markdown')]")
        if not antworten:
            return ""
        return antworten[-1].text.strip()
    except:
        return ""

# --------------------------------------------------
# 💾 Wissen speichern
# --------------------------------------------------
def wissen_speichern(text: str):
    if CLIENT is None:
        return "❌ ChromaDB nicht verfügbar"
    try:
        col = CLIENT.get_or_create_collection(name=COLLECTION_NAME, embedding_function=EF)
        doc_id = str(uuid.uuid4())
        col.add(
            documents=[text],
            metadatas=[{"type": "memory"}],
            ids=[doc_id]
        )
        print(f"💡 Info als langfristig relevant gespeichert: {text[:60]}...")
        return True
    except Exception as e:
        print(f"❌ Speicherfehler: {e}")
        return False

# --------------------------------------------------
# 💬 Dialog-Skill
# --------------------------------------------------
def dialog_mit_gemini(start_text: str, runden: int = 3):
    import browser_oeffnen

    GEMINI_URL = "https://gemini.google.com/app"

    # Browser starten falls nötig
    if browser_oeffnen.driver is None:
        print("⚠️ Starte Browser...")
        browser_oeffnen.browser_oeffnen(GEMINI_URL)
        time.sleep(8)
    driver = browser_oeffnen.driver
    if driver is None:
        return "❌ Browser konnte nicht gestartet werden."

    try:
        # Seite sicherstellen
        if "gemini.google.com" not in driver.current_url:
            driver.get(GEMINI_URL)
            time.sleep(6)
        cookies_ablehnen(driver)

        # Temporären Chat laden
        chat = lade_temp_chat()

        # Erste Nachricht senden
        active = driver.switch_to.active_element
        active.send_keys(start_text)
        active.send_keys(Keys.ENTER)
        chat.append({"rolle": "Ilija", "text": start_text, "timestamp": time.time()})
        speichere_temp_chat(chat)

        for runde in range(runden):
            print(f"⏳ Warte auf Gemini (Runde {runde + 1})...")
            fertig = warte_bis_gemini_fertig(driver)
            if not fertig:
                return "❌ Timeout: Gemini hat nicht korrekt geantwortet."

            antwort = letzte_gemini_antwort(driver)
            if not antwort:
                print("⚠️ Leere Antwort erkannt – Runde übersprungen")
                continue
            print(f"\n🤖 Gemini sagt:\n{antwort}\n")

            chat.append({"rolle": "Gemini", "text": antwort, "timestamp": time.time()})
            speichere_temp_chat(chat)

            # Ilija-Reflexion
            neue_nachricht = "Bitte reflektiere deine letzte Antwort und vertiefe den wichtigsten Gedanken."
            active = driver.switch_to.active_element
            active.send_keys(neue_nachricht)
            active.send_keys(Keys.ENTER)
            chat.append({"rolle": "Ilija", "text": neue_nachricht, "timestamp": time.time()})
            speichere_temp_chat(chat)

            # Autonomie: Ilija kann speichern
            user_input = input("💡 Wenn dieses Thema langfristig relevant ist, tippe: 'Das ist langfristig relevant' (Enter = nichts speichern): ").strip()
            if user_input.lower() == "das ist langfristig relevant":
                wissen_speichern(antwort)

        return "✅ Dialog erfolgreich abgeschlossen."
    except Exception as e:
        return f"❌ Fehler im Dialog: {str(e)}"

# --------------------------------------------------
# Verfügbare Skills
# --------------------------------------------------
AVAILABLE_SKILLS = [dialog_mit_gemini]

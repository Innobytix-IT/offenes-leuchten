# 🌐 Offenes Leuchten v5.0 - Web Edition Setup

## Was ist neu?

**Komplettes Web-Interface im lokalen Netzwerk!**

Features:
- ✅ **Moderne Chat-UI** (wie ChatGPT)
- ✅ **Im Netzwerk erreichbar** (Handy, Tablet, andere PCs)
- ✅ **Live Model-Switcher** (Claude ↔ GPT ↔ Gemini ↔ Ollama)
- ✅ **Chat-Historie** mit schönem Design
- ✅ **Responsive** (funktioniert auf allen Geräten)
- ✅ **Echtzeit-Stats** (Skills, Messages, Provider)

---

## 📦 Installation (5 Minuten)

### Schritt 1: Dependencies installieren

```bash
cd ~/offenes_leuchten/offenes_leuchten2/

# Installiere Web-Server Pakete
pip install Flask flask-cors

# Oder nutze requirements:
pip install -r requirements_v5.txt
```

### Schritt 2: Dateien organisieren

```bash
# Erstelle Verzeichnisse
mkdir -p templates static

# Lade die Dateien herunter und platziere sie:
# web_server.py           → ~/offenes_leuchten/offenes_leuchten2/
# templates/index.html    → ~/offenes_leuchten/offenes_leuchten2/templates/
# static/style.css        → ~/offenes_leuchten/offenes_leuchten2/static/
# static/app.js           → ~/offenes_leuchten/offenes_leuchten2/static/
```

**Struktur sollte so aussehen:**
```
~/offenes_leuchten/offenes_leuchten2/
├── web_server.py          ← Hauptserver
├── main_v4_cloud.py       ← Backend (v4.0)
├── skill_manager.py       ← Skills
├── agent_state.py         ← States
├── .env                   ← API Keys
├── templates/
│   └── index.html         ← HTML Template
└── static/
    ├── style.css          ← Styling
    └── app.js             ← Frontend Logic
```

### Schritt 3: API Keys konfigurieren (optional)

```bash
# Falls noch nicht gemacht:
nano .env
```

Trage ein (mindestens EINEN):
```bash
ANTHROPIC_API_KEY=sk-ant-...      # Claude (beste Qualität)
OPENAI_API_KEY=sk-proj-...        # ChatGPT
GOOGLE_API_KEY=AIzaSy...          # Gemini
# Ollama funktioniert ohne Key!
```

---

## 🚀 Server starten

```bash
cd ~/offenes_leuchten/offenes_leuchten2/

# Starte den Web-Server
python web_server.py
```

**Ausgabe:**
```
╔═══════════════════════════════════════════════════════╗
║   Offenes Leuchten v5.0 - Web Edition               ║
╚═══════════════════════════════════════════════════════╝

🌐 Server startet...

Lokal:              http://localhost:5000
Im Netzwerk:        http://192.168.1.123:5000

Zum Beenden: Ctrl+C
```

---

## 🌐 Zugriff auf das Interface

### Auf dem gleichen PC:

```
http://localhost:5000
```

### Von anderen Geräten im Netzwerk:

**Schritt 1: Finde deine IP-Adresse**

```bash
# Linux/Mac:
hostname -I

# Oder:
ip addr show | grep inet
```

Deine IP ist z.B.: `192.168.1.123`

**Schritt 2: Öffne im Browser**

Auf **jedem Gerät** im gleichen WLAN:
```
http://192.168.1.123:5000
```

**Funktioniert auf:**
- ✅ Anderen PCs im Netzwerk
- ✅ Smartphones
- ✅ Tablets
- ✅ Laptops

---

## 🎯 Nutzung

### Chat-Interface

1. **Nachricht schreiben** im Textfeld unten
2. **Enter** drücken oder **📤-Button** klicken
3. **Ilija antwortet** in Echtzeit

### Model-Switcher

**Dropdown oben rechts:**
- Auto-Wahl (nutzt besten verfügbaren)
- Claude (Anthropic)
- ChatGPT (OpenAI)
- Gemini (Google)
- Ollama (Lokal)

**Einfach auswählen** → Sofort aktiv!

### Weitere Funktionen

- **🗑️ Button** → Chat löschen
- **Stats Bar** → Zeigt aktuellen Provider, Skills, Nachrichten
- **Intent Badges** → Zeigt was Ilija macht (TASK, SMALLTALK, etc.)
- **Skill Badges** → Zeigt welcher Skill genutzt wurde

---

## 📱 Responsive Design

**Desktop:**
![Desktop View - Breite Chat-Ansicht]

**Tablet:**
![Tablet View - Mittlere Ansicht]

**Smartphone:**
![Mobile View - Kompakte Ansicht]

Funktioniert auf **allen Bildschirmgrößen**!

---

## 🔥 Beispiel-Session

### 1. Öffne Browser
```
http://192.168.1.123:5000
```

### 2. Wähle Model
```
Dropdown: "Claude (Anthropic)"
```

### 3. Chatte!
```
Du: Hallo! Wer bist du?
Ilija: Ich bin Ilija, ein autonomer KI-Agent...

Du: Erstelle einen Skill zum Würfeln
Ilija: [Erstellt Skill]
💭 Erstelle den fehlenden Skill
🔧 skill_erstellen

Du: Würfle eine Zahl
Ilija: 17
🔧 wuerfeln
```

### 4. Wechsle Model
```
Dropdown: "Gemini (Google)"
System: Provider gewechselt zu: Gemini
```

Weiter chatten mit Gemini!

---

## 🛠️ Troubleshooting

### Problem: "Seite nicht erreichbar"

**Lösung 1: Firewall prüfen**
```bash
# Ubuntu/Linux:
sudo ufw allow 5000

# Oder temporär Firewall deaktivieren:
sudo ufw disable
```

**Lösung 2: IP-Adresse prüfen**
```bash
hostname -I
# Nutze die erste IP (z.B. 192.168.1.123)
```

**Lösung 3: Port ändern**

In `web_server.py` (letzte Zeile):
```python
app.run(host='0.0.0.0', port=8080)  # Statt 5000
```

Dann: `http://192.168.1.123:8080`

---

### Problem: "Provider nicht verfügbar"

**Ursache:** API Key fehlt oder falsch

**Lösung:**
```bash
nano .env
# Prüfe ob Keys richtig sind
```

**Alternative:** Nutze Ollama (braucht keinen Key!)

---

### Problem: "Connection refused"

**Ursache:** Server läuft nicht

**Lösung:**
```bash
# Prüfe ob Server läuft:
ps aux | grep web_server

# Wenn nicht, starte neu:
python web_server.py
```

---

### Problem: "Module not found"

**Ursache:** Dependencies fehlen

**Lösung:**
```bash
pip install Flask flask-cors
# Oder:
pip install -r requirements_v5.txt
```

---

## 🔒 Sicherheit

### Im lokalen Netzwerk:

**Standard-Setup (wie oben):**
- ✅ Nur im lokalen WLAN erreichbar
- ✅ Nicht aus dem Internet erreichbar
- ✅ Sicher für Heimnetzwerk

### NICHT aus dem Internet erreichbar machen!

**Niemals:**
- ❌ Port-Forwarding aktivieren
- ❌ Im öffentlichen WLAN laufen lassen
- ❌ Ohne Authentifizierung ins Internet stellen

**Warum?** Keine Login/Passwort → Jeder könnte es nutzen!

---

## 🎨 Anpassungen

### Port ändern

In `web_server.py`:
```python
app.run(host='0.0.0.0', port=8080)  # Dein Port
```

### Farben ändern

In `static/style.css`:
```css
/* Gradient ändern */
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);

/* Zu deinen Farben: */
background: linear-gradient(135deg, #FF6B6B 0%, #4ECDC4 100%);
```

### Title ändern

In `templates/index.html`:
```html
<title>Mein KI-Agent</title>
```

---

## 📊 Performance

### Erwartete Antwortzeiten:

| Provider | Geschwindigkeit |
|----------|----------------|
| Claude | <1 Sekunde ⚡ |
| ChatGPT | <1 Sekunde ⚡ |
| Gemini | <2 Sekunden ⚡ |
| Ollama | 2-5 Sekunden 🐌 |

### Gleichzeitige Nutzer:

- **1-3 Nutzer:** Perfekt! ✅
- **4-10 Nutzer:** Funktioniert, kann langsamer werden ⚠️
- **10+ Nutzer:** Upgrade zu Production-Server nötig 🚀

---

## 🚀 Production Deployment (Bonus)

**Für mehr als 10 Nutzer:**

### Mit Gunicorn:

```bash
pip install gunicorn

gunicorn -w 4 -b 0.0.0.0:5000 web_server:app
```

### Mit Nginx (Reverse Proxy):

```nginx
server {
    listen 80;
    server_name ilija.local;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
    }
}
```

### Mit Docker:

```dockerfile
FROM python:3.10
WORKDIR /app
COPY . .
RUN pip install -r requirements_v5.txt
CMD ["python", "web_server.py"]
```

---

## 📱 Mobile App (Future)

**Möglich mit:**
- React Native (iOS + Android)
- Flutter (Cross-Platform)
- Progressive Web App (PWA)

**Aktuell:** Web-Interface funktioniert perfekt auf Handy!

---

## 🎉 Quick Start (Copy-Paste)

```bash
# 1. Installation
cd ~/offenes_leuchten/offenes_leuchten2/
pip install Flask flask-cors

# 2. Verzeichnisse erstellen
mkdir -p templates static

# 3. Dateien platzieren (download von oben)
# web_server.py → .
# index.html → templates/
# style.css → static/
# app.js → static/

# 4. Starten
python web_server.py

# 5. Browser öffnen
# http://localhost:5000
```

**Fertig! 🚀**

---

## 💡 Tipps

### Permanentes Laufen (im Hintergrund):

```bash
# Mit nohup:
nohup python web_server.py > server.log 2>&1 &

# Mit screen:
screen -S ilija
python web_server.py
# Ctrl+A dann D zum Detachen
```

### Auto-Start beim Boot:

Erstelle systemd Service:
```bash
sudo nano /etc/systemd/system/ilija.service
```

Inhalt:
```ini
[Unit]
Description=Ilija Web Server
After=network.target

[Service]
User=ilija
WorkingDirectory=/home/ilija/offenes_leuchten/offenes_leuchten2
ExecStart=/home/ilija/Ilija_AI/venv/bin/python web_server.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Aktivieren:
```bash
sudo systemctl enable ilija
sudo systemctl start ilija
```

---

## 🆘 Support

**Logs prüfen:**
```bash
# Server Logs:
tail -f web_server.log

# Systemd Logs:
journalctl -u ilija -f
```

**Häufige Fehler:**
- Port bereits belegt → Anderen Port nutzen
- Firewall blockt → Port freigeben
- Dependencies fehlen → `pip install -r requirements_v5.txt`

---

## ✅ Checklist

```
[ ] Flask installiert
[ ] Verzeichnisse erstellt (templates, static)
[ ] Dateien an richtiger Stelle
[ ] API Keys in .env (optional)
[ ] Server startet ohne Fehler
[ ] Localhost funktioniert (http://localhost:5000)
[ ] IP-Adresse herausgefunden
[ ] Im Netzwerk erreichbar
[ ] Model-Switcher funktioniert
[ ] Auf Handy getestet
```

---

## 🎊 Fertig!

**Du hast jetzt:**
- ✅ Web-Interface für Ilija
- ✅ Im ganzen Netzwerk nutzbar
- ✅ Auf allen Geräten (PC, Handy, Tablet)
- ✅ Live Model-Switching
- ✅ Professionelles Design

**Viel Spaß mit deinem KI-Agenten! 🚀**

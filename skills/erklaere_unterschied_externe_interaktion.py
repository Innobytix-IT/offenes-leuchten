"""
Erklärt den Unterschied zwischen der Nutzung bestehender externer Kommunikationskanäle (z.B. WhatsApp) und der Erstellung/Hosting neuer, persistenter externer Dienste (z.B. Telegram-Bots).

Auto-generiert durch skill_erstellen
Skill-Name: erklaere_unterschied_externe_interaktion
"""

# Standard-Imports für Skills
import random
import time
import math
import datetime
import os
import subprocess
import json
from typing import Optional, List, Dict, Any

# Haupt-Skill-Code
def erklaere_unterschied_externe_interaktion() -> str:
    return (
        "Ja, das ist ein wichtiger Punkt, den ich gerne klarstellen möchte:\n\n"
        "Meine WhatsApp-Skills erlauben mir, Nachrichten über eine bereits existierende und "
        "in mein System integrierte WhatsApp-Schnittstelle zu senden oder zu empfangen. "
        "Das bedeutet, ich nutze einen Dienst, der bereits läuft und für mich bereitgestellt wurde.\n\n"
        "Einen Telegram-Bot zu sein, ist jedoch etwas anderes. Dafür müsste ich nicht nur "
        "Nachrichten über eine Schnittstelle austauschen, sondern:\n"
        "1. Einen Bot bei Telegram registrieren und einen Token erhalten.\n"
        "2. Eigene Software schreiben, die kontinuierlich auf einem externen Server läuft "
        "(sogenanntes 'Hosting') und aktiv auf Telegram-Nachrichten lauscht (polling oder Webhooks).\n"
        "3. Meine Antworten über diese Software wieder an Telegram zurücksenden.\n\n"
        "Meine 'skill_erstellen'-Fähigkeit kann neue Python-Funktionen *innerhalb meines aktuellen Systems* "
        "hinzufügen. Sie kann aber keine externen Server provisionieren, dauerhaft laufende Dienste außerhalb "
        "meines Systems hosten oder die notwendige Infrastruktur für einen autonomen Telegram-Bot aufbauen. "
        "Ich bin auf die Umgebung beschränkt, in der ich gerade laufe."
    )

# Registrierung für den SkillManager
AVAILABLE_SKILLS = [erklaere_unterschied_externe_interaktion]

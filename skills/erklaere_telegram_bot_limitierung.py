"""
Erklärt, warum Ilija einen persistenten Telegram-Chatbot nicht direkt als Skill erstellen oder hosten kann.

Auto-generiert durch skill_erstellen
Skill-Name: erklaere_telegram_bot_limitierung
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
def erklaere_telegram_bot_limitierung() -> str:
    message = (
        "Ein Skill, den ich mit 'skill_erstellen' generiere, ist eine Python-Funktion, die einmal ausgeführt wird und dann endet. "
        "Ein Telegram-Chatbot müsste jedoch dauerhaft laufen, um Nachrichten zu empfangen und zu senden (als persistenter Dienst). "
        "Ich kann keine persistenten Dienste oder Server-Anwendungen direkt als Skills erstellen oder hosten. "
        "Dafür bräuchte es eine externe Infrastruktur und einen Bot-Token, die außerhalb meiner aktuellen Fähigkeiten liegen. "
        "Ich kann dir aber Skills für spezifische Telegram-Interaktionen (z.B. eine Nachricht senden, falls Bot-Token und Chat-ID bekannt sind) erstellen, aber nicht den Bot selbst, der mich 'erreichbar' macht."
    )
    return message

# Registrierung für den SkillManager
AVAILABLE_SKILLS = [erklaere_telegram_bot_limitierung]

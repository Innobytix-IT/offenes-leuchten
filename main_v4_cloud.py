#!/usr/bin/env python3
"""
Offenes Leuchten - Cloud Edition v4.0
Unterstützt: Claude (Anthropic), ChatGPT (OpenAI), Gemini (Google), Ollama (lokal)
"""

import os
import json
import sys
import time
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from collections import deque
from pathlib import Path

# Lade .env Datei automatisch
try:
    from dotenv import load_dotenv
    load_dotenv()  # Lädt API Keys aus .env
    logger = logging.getLogger(__name__)
    logger.info("✓ .env Datei geladen")
except ImportError:
    pass  # dotenv optional

# Skill Manager imports
from skill_manager import SkillManager
from agent_state import AgentState
from skill_registry import get_skill_status, SkillStatus, PROTECTED_SKILLS

# Farben
class Colors:
    GREEN = "\033[92m"
    BLUE = "\033[94m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    RESET = "\033[0m"
    CYAN = "\033[96m"
    MAGENTA = "\033[95m"
    BOLD = "\033[1m"

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('offenes_leuchten.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class LLMProvider:
    """Base class for LLM providers"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.available = False
        self.check_availability()
    
    def check_availability(self):
        """Check if provider is available"""
        raise NotImplementedError
    
    def chat(self, messages: List[Dict], force_json: bool = False) -> str:
        """Send chat request and return response"""
        raise NotImplementedError


class ClaudeProvider(LLMProvider):
    """Anthropic Claude provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.model = "claude-sonnet-4-20250514"  # Neuestes Sonnet Modell
        super().__init__(api_key)
    
    def check_availability(self):
        try:
            import anthropic
            if self.api_key:
                self.client = anthropic.Anthropic(api_key=self.api_key)
                self.available = True
                logger.info("✓ Claude (Anthropic) verfügbar")
            else:
                logger.warning("⚠ Claude API Key fehlt")
        except ImportError:
            logger.warning("⚠ anthropic Paket nicht installiert (pip install anthropic)")
    
    def chat(self, messages: List[Dict], force_json: bool = False) -> str:
        """Send request to Claude"""
        # Claude erwartet system als separaten Parameter
        system_msg = None
        user_messages = []
        
        for msg in messages:
            if msg['role'] == 'system':
                system_msg = msg['content']
            else:
                user_messages.append(msg)
        
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=system_msg if system_msg else "Du bist Ilija.",
                messages=user_messages,
                temperature=0.7
            )
            return response.content[0].text
        except Exception as e:
            logger.error(f"Claude API Fehler: {e}")
            raise


class OpenAIProvider(LLMProvider):
    """OpenAI ChatGPT provider"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.model = "gpt-4o"  # Neuestes GPT-4 Modell
        super().__init__(api_key)
    
    def check_availability(self):
        try:
            from openai import OpenAI
            if self.api_key:
                self.client = OpenAI(api_key=self.api_key)
                self.available = True
                logger.info("✓ ChatGPT (OpenAI) verfügbar")
            else:
                logger.warning("⚠ OpenAI API Key fehlt")
        except ImportError:
            logger.warning("⚠ openai Paket nicht installiert (pip install openai)")
    
    def chat(self, messages: List[Dict], force_json: bool = False) -> str:
        """Send request to GPT"""
        try:
            if force_json:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    response_format={"type": "json_object"},
                    temperature=0.7
                )
            else:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.7
                )
            
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API Fehler: {e}")
            raise


class GeminiProvider(LLMProvider):
    """Google Gemini provider (REST API)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.model = "gemini-2.5-flash"  # Neuestes verfügbares Modell
        self.api_url = "https://generativelanguage.googleapis.com/v1beta/models"
        super().__init__(api_key)
    
    def check_availability(self):
        if self.api_key:
            self.available = True
            logger.info("✓ Gemini (Google) verfügbar")
        else:
            logger.warning("⚠ Google API Key fehlt")
    
    def chat(self, messages: List[Dict], force_json: bool = False) -> str:
        """Send request to Gemini via REST API"""
        import requests
        
        # Baue Content zusammen
        parts = []
        for msg in messages:
            if msg['role'] in ['system', 'user', 'assistant']:
                parts.append({"text": f"{msg['role'].capitalize()}: {msg['content']}"})
        
        # Füge JSON-Hinweis hinzu
        if force_json:
            parts.append({"text": "\n\nWICHTIG: Antworte NUR mit validem JSON!"})
        
        # API Request
        url = f"{self.api_url}/{self.model}:generateContent"
        
        payload = {
            "contents": [{
                "parts": parts
            }]
        }
        
        headers = {
            'Content-Type': 'application/json',
            'X-goog-api-key': self.api_key
        }
        
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code != 200:
                error_msg = f"Gemini API Error {response.status_code}: {response.text}"
                logger.error(error_msg)
                raise Exception(error_msg)
            
            data = response.json()
            
            # Extrahiere Text aus Response
            if 'candidates' in data and len(data['candidates']) > 0:
                if 'content' in data['candidates'][0]:
                    if 'parts' in data['candidates'][0]['content']:
                        text_parts = [part.get('text', '') for part in data['candidates'][0]['content']['parts']]
                        return ''.join(text_parts)
            
            logger.error(f"Unexpected Gemini response format: {data}")
            raise Exception("Gemini returned unexpected response format")
            
        except requests.exceptions.Timeout:
            logger.error("Gemini API Timeout")
            raise Exception("Gemini API Timeout")
        except Exception as e:
            logger.error(f"Gemini API Fehler: {e}")
            raise


class OllamaProvider(LLMProvider):
    """Local Ollama provider (fallback)"""
    
    def __init__(self, model: str = "qwen2.5:7b"):
        self.model = model
        super().__init__(None)
    
    def check_availability(self):
        try:
            import ollama
            # Test ob Ollama läuft
            ollama.list()
            self.available = True
            logger.info(f"✓ Ollama ({self.model}) verfügbar")
        except:
            logger.warning("⚠ Ollama nicht verfügbar")
    
    def chat(self, messages: List[Dict], force_json: bool = False) -> str:
        """Send request to Ollama"""
        import ollama
        
        try:
            if force_json:
                response = ollama.chat(model=self.model, messages=messages, format='json')
            else:
                response = ollama.chat(model=self.model, messages=messages)
            
            return response['message']['content']
        except Exception as e:
            logger.error(f"Ollama Fehler: {e}")
            raise


class IntentDetector:
    """Intent detection - gleich wie v3.3"""
    
    SELF_KNOWLEDGE_PATTERNS = [
        'wer bist du', 'who are you',
        'dein name', 'your name',
        'wie heißt du', 'what is your name',
        'was bist du', 'what are you',
        'was kannst du', 'what can you do',
        'offenes leuchten', 'offenes-leuchten',
        'was ist das hier', 'what is this',
        'dieses projekt', 'this project',
        'um was geht es', 'what is this about'
    ]
    
    SKILL_KEYWORDS = [
        'speichere', 'speichern', 'save',
        'erstelle', 'create', 'generiere',
        'nutze', 'use', 'verwende',
        'führe aus', 'execute', 'run',
        'suche', 'search', 'finde',
        'berechne', 'calculate'
    ]
    
    USER_QUESTION_KEYWORDS = [
        'was mag ich', 'what do i like',
        'mein', 'my',
        'was weißt du über mich', 'what do you know about me'
    ]
    
    SMALLTALK_PATTERNS = [
        'hallo', 'hi', 'hey', 'servus', 'moin', 'hello',
        'danke', 'thanks', 'ok', 'okay',
        'ja', 'nein', 'yes', 'no',
        'cool', 'super', 'toll', 'gut',
        'aha', 'achso', 'verstehe'
    ]
    
    @staticmethod
    def get_intent(user_input: str) -> str:
        input_lower = user_input.lower().strip()
        
        if any(pattern in input_lower for pattern in IntentDetector.SELF_KNOWLEDGE_PATTERNS):
            return "SELF_KNOWLEDGE"
        
        if len(input_lower) <= 10:
            if any(pattern in input_lower for pattern in IntentDetector.SMALLTALK_PATTERNS):
                return "SMALLTALK"
        
        if any(kw in input_lower for kw in IntentDetector.SKILL_KEYWORDS):
            return "TASK"
        
        if any(kw in input_lower for kw in IntentDetector.USER_QUESTION_KEYWORDS):
            return "USER_QUESTION"
        
        if '?' in input_lower or any(w in input_lower for w in ['was', 'wer', 'wie', 'warum', 'what', 'who']):
            if len(input_lower) < 20:
                return "SMALLTALK"
            return "USER_QUESTION"
        
        if len(input_lower) > 30:
            return "TASK"
        
        return "SMALLTALK"


class CloudKernel:
    """Hauptklasse für Cloud-fähigen Kernel"""
    
    AGENT_IDENTITY = {
        'name': 'Ilija',
        'role': 'Autonomer KI-Agent',
        'project': 'Offenes Leuchten',
        'project_description': 'Ein selbst-erweiterndes KI-Agent-System mit Langzeitgedächtnis, das neue Fähigkeiten (Skills) zur Laufzeit erstellen kann',
        'capabilities': [
            'Selbst-Entwicklung (erstelle neue Skills)',
            'Langzeitgedächtnis (speichere Fakten)',
            'Problemlösung',
            'Code-Generierung',
            'Cloud & Lokal (nutzt beste verfügbare KI)'
        ]
    }
    
    def __init__(self, provider: str = "auto"):
        """
        provider: "claude", "gpt", "gemini", "ollama", oder "auto" (wählt bestes verfügbares)
        """
        self.provider_name = provider
        self.provider = None
        self.manager = SkillManager()
        self.agent_state = AgentState.IDLE
        self.chat_history = []
        self.reload_counter = 0
        self.max_consecutive_errors = 3
        self.consecutive_errors = 0
        self.recent_errors = deque(maxlen=5)
        self.loop_threshold = 3
        self.intent_detector = IntentDetector()
        self.last_user_input = ""
        self.max_history = 10  # Cloud LLMs können mehr History
        
        self._init_provider()
    
    def _init_provider(self):
        """Initialisiere LLM Provider"""
        # Lade API Keys aus Umgebungsvariablen
        claude_key = os.getenv('ANTHROPIC_API_KEY')
        openai_key = os.getenv('OPENAI_API_KEY')
        google_key = os.getenv('GOOGLE_API_KEY')
        
        providers = {
            'claude': ClaudeProvider(claude_key),
            'gpt': OpenAIProvider(openai_key),
            'gemini': GeminiProvider(google_key),
            'ollama': OllamaProvider()
        }
        
        if self.provider_name == "auto":
            # Wähle besten verfügbaren Provider
            for name in ['claude', 'gpt', 'gemini', 'ollama']:
                if providers[name].available:
                    self.provider = providers[name]
                    self.provider_name = name
                    logger.info(f"✓ Auto-Wahl: {name}")
                    break
        else:
            # Nutze gewählten Provider
            if self.provider_name in providers:
                self.provider = providers[self.provider_name]
                if not self.provider.available:
                    logger.error(f"✗ {self.provider_name} nicht verfügbar!")
                    # Fallback auf Ollama
                    self.provider = providers['ollama']
                    self.provider_name = 'ollama'
                    logger.info("→ Fallback auf Ollama")
        
        if not self.provider or not self.provider.available:
            print(f"{Colors.RED}FEHLER: Kein LLM Provider verfügbar!{Colors.RESET}")
            print(f"{Colors.YELLOW}Bitte konfiguriere API Keys oder starte Ollama.{Colors.RESET}")
            sys.exit(1)
    
    def detect_loop(self, error_message: str) -> bool:
        """Loop detection"""
        self.recent_errors.append(error_message)
        if len(self.recent_errors) >= self.loop_threshold:
            last_errors = list(self.recent_errors)[-self.loop_threshold:]
            if len(set(last_errors)) == 1:
                return True
        return False
    
    def load_skills(self) -> int:
        """Lädt Skills"""
        try:
            count = self.manager.load_skills()
            logger.info(f"Skills geladen: {count}")
            return count
        except Exception as e:
            logger.error(f"Fehler beim Laden: {e}")
            return 0
    
    def get_self_knowledge_response(self, user_input: str) -> str:
        """Antwort aus Agent-Identität"""
        input_lower = user_input.lower()
        
        if 'offenes leuchten' in input_lower or 'projekt' in input_lower or 'was ist das hier' in input_lower:
            return f"'{self.AGENT_IDENTITY['project']}' ist {self.AGENT_IDENTITY['project_description']}. Ich bin der Agent in diesem Projekt."
        
        if 'name' in input_lower or 'heißt' in input_lower or 'wer bist' in input_lower:
            return f"Ich bin {self.AGENT_IDENTITY['name']}, ein {self.AGENT_IDENTITY['role']} im Projekt '{self.AGENT_IDENTITY['project']}'."
        
        if 'was kannst du' in input_lower or 'what can you' in input_lower:
            caps = ', '.join(self.AGENT_IDENTITY['capabilities'])
            return f"Ich kann: {caps}"
        
        if 'was bist du' in input_lower or 'what are you' in input_lower:
            return f"Ich bin {self.AGENT_IDENTITY['name']}, ein {self.AGENT_IDENTITY['role']}. Ich kann mich selbst erweitern, Fakten speichern und Probleme lösen."
        
        return f"Ich bin {self.AGENT_IDENTITY['name']}, dein KI-Assistent im Projekt '{self.AGENT_IDENTITY['project']}'. Wie kann ich dir helfen?"
    
    def get_system_prompt(self, intent: str) -> str:
        """System-Prompt basierend auf Intent"""
        
        if intent == "SMALLTALK":
            return """Du bist Ilija. Antworte freundlich und kurz.
Format: {"antwort": "Deine Antwort"}"""
        
        if intent == "USER_QUESTION":
            return f"""Du bist Ilija. Beantworte Fragen über den User mit Skills.

Für Gedächtnis-Suche:
{{"skill": "wissen_abrufen", "params": {{"suchbegriff": "keyword"}}, "gedanke": "Suche"}}

Für direkte Antwort:
{{"antwort": "Antwort"}}

SKILLS:
{self.manager.get_system_prompt_addition()}"""
        
        return f"""Du bist Ilija. Nutze Skills oder erstelle neue.

WENN SKILL EXISTIERT:
{{"skill": "name", "params": {{}}, "gedanke": "Nutze Skill"}}

WENN SKILL NICHT EXISTIERT - ERSTELLE IHN:
{{"skill": "skill_erstellen", "params": {{"skill_name": "wuerfeln", "beschreibung": "Würfelt Zufallszahl", "code": "def wuerfeln(max: int = 6) -> int:\\n    import random\\n    return random.randint(1, max)"}}, "gedanke": "Erstelle Skill"}}

BEISPIEL - Skill fehlt:
User: "Würfle eine Zahl"
{{"skill": "skill_erstellen", "params": {{"skill_name": "wuerfeln", "code": "..."}}, "gedanke": "Skill fehlt"}}

SKILLS:
{self.manager.get_system_prompt_addition()}"""
    
    def parse_response(self, content: str) -> Optional[Dict]:
        """Parse JSON response"""
        try:
            return json.loads(content)
        except:
            import re
            match = re.search(r'\{.*\}', content, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except:
                    pass
        return None
    
    def extract_skill_call(self, decision: Dict) -> tuple:
        """Extrahiert Skill-Aufruf"""
        skill_name = decision.get("skill")
        params = decision.get("params", {})
        
        if not skill_name:
            for key in decision:
                if key in self.manager.loaded_tools or key == "skill_erstellen":
                    skill_name = key
                    params = decision[key] if isinstance(decision[key], dict) else {}
                    break
        
        return skill_name, params
    
    def handle_reload_cycle(self):
        """Reload-Zyklus"""
        print(f"{Colors.CYAN}🔄 Reload...{Colors.RESET}")
        time.sleep(0.5)
        count = self.load_skills()
        self.agent_state = AgentState.IDLE
        self.reload_counter += 1
        print(f"{Colors.CYAN}✅ Reload #{self.reload_counter} ({count} Skills){Colors.RESET}")
        self.chat_history.append({'role': 'system', 'content': "Neuer Skill geladen."})
    
    def handle_skill_execution(self, skill_name: str, params: Dict, gedanke: str) -> bool:
        """Skill ausführen"""
        print(f"{Colors.YELLOW}💭 {gedanke}{Colors.RESET}")
        
        status = get_skill_status(skill_name, self.manager.loaded_tools)
        
        if status == SkillStatus.NOT_PRESENT and skill_name != "skill_erstellen":
            if self.detect_loop(f"Skill '{skill_name}' fehlt"):
                print(f"{Colors.RED}🔁 LOOP! Nutze skill_erstellen!{Colors.RESET}")
                self.agent_state = AgentState.IDLE
                return True
            
            print(f"{Colors.RED}⛔ Skill '{skill_name}' fehlt{Colors.RESET}")
            self.chat_history.append({'role': 'system', 'content': f"FEHLER: '{skill_name}' fehlt. Nutze 'skill_erstellen'!"})
            self.agent_state = AgentState.SKILL_MISSING
            return True
        
        if status == SkillStatus.FILE_EXISTS:
            self.agent_state = AgentState.SKILL_CREATED_NEEDS_RELOAD
            return True
        
        if skill_name == "skill_erstellen" and params.get("skill_name") in PROTECTED_SKILLS:
            print(f"{Colors.RED}⛔ Geschützt{Colors.RESET}")
            self.agent_state = AgentState.ERROR
            return True
        
        if status == SkillStatus.LOADED or skill_name == "skill_erstellen":
            print(f"{Colors.GREEN}▶️  {skill_name}{Colors.RESET}")
            
            try:
                result = self.manager.execute_skill(skill_name, params)
                
                if "SUCCESS_CREATED" in str(result):
                    print(f"{Colors.CYAN}✨ Skill erstellt!{Colors.RESET}")
                    self.agent_state = AgentState.SKILL_CREATED_NEEDS_RELOAD
                    self.recent_errors.clear()
                    return True
                else:
                    print(f"{Colors.BLUE}📤 {result}{Colors.RESET}")
                    self.chat_history.append({'role': 'assistant', 'content': f"Ergebnis: {result}"})
                    self.agent_state = AgentState.IDLE
                    self.consecutive_errors = 0
                    return False
            except Exception as e:
                logger.error(f"Fehler: {e}")
                print(f"{Colors.RED}❌ {e}{Colors.RESET}")
                self.agent_state = AgentState.ERROR
                self.consecutive_errors += 1
                return True
        
        return False
    
    def run(self):
        """Hauptschleife"""
        print(f"{Colors.BLUE}{Colors.BOLD}╔═══════════════════════════════════════════════════════╗{Colors.RESET}")
        print(f"{Colors.BLUE}{Colors.BOLD}║    Offenes Leuchten (v4.0 - Cloud Edition)          ║{Colors.RESET}")
        print(f"{Colors.BLUE}{Colors.BOLD}╚═══════════════════════════════════════════════════════╝{Colors.RESET}")
        print(f"{Colors.CYAN}Provider: {self.provider_name.upper()}{Colors.RESET}")
        if hasattr(self.provider, 'model'):
            print(f"{Colors.CYAN}Modell: {self.provider.model}{Colors.RESET}")
        print(f"{Colors.CYAN}Features: Cloud-LLMs, Self-Knowledge, Intent-AI{Colors.RESET}")
        print(f"{Colors.CYAN}Befehle: exit, reload, debug, clear, switch{Colors.RESET}\n")
        
        count = self.load_skills()
        print(f"{Colors.GREEN}✓ {count} Skills geladen{Colors.RESET}\n")
        
        while True:
            try:
                if self.consecutive_errors >= self.max_consecutive_errors:
                    print(f"{Colors.RED}⚠️ Reset{Colors.RESET}")
                    self.agent_state = AgentState.IDLE
                    self.consecutive_errors = 0
                    self.chat_history.clear()
                    continue
                
                if self.agent_state == AgentState.SKILL_CREATED_NEEDS_RELOAD:
                    self.handle_reload_cycle()
                
                if self.agent_state == AgentState.IDLE:
                    user_input = input(f"\n{Colors.BLUE}Du:{Colors.RESET} ").strip()
                    
                    if not user_input:
                        continue
                    
                    if user_input.lower() in ["exit", "quit"]:
                        print(f"{Colors.YELLOW}Auf Wiedersehen!{Colors.RESET}")
                        break
                    
                    if user_input.lower() == "reload":
                        count = self.load_skills()
                        print(f"{Colors.YELLOW}✓ {count} Skills{Colors.RESET}")
                        continue
                    
                    if user_input.lower() == "debug":
                        print(f"{Colors.MAGENTA}Debug:{Colors.RESET}")
                        print(f"  Provider: {self.provider_name}")
                        print(f"  State: {self.agent_state}")
                        print(f"  Skills: {len(self.manager.loaded_tools)}")
                        print(f"  History: {len(self.chat_history)}")
                        continue
                    
                    if user_input.lower() == "clear":
                        self.chat_history.clear()
                        self.recent_errors.clear()
                        print(f"{Colors.YELLOW}✓ Gelöscht{Colors.RESET}")
                        continue
                    
                    if user_input.lower() == "switch":
                        print(f"{Colors.CYAN}Verfügbare Provider: claude, gpt, gemini, ollama{Colors.RESET}")
                        new_provider = input("Wähle Provider: ").strip().lower()
                        if new_provider in ['claude', 'gpt', 'gemini', 'ollama']:
                            self.provider_name = new_provider
                            self._init_provider()
                            print(f"{Colors.GREEN}✓ Gewechselt zu {self.provider_name}{Colors.RESET}")
                        continue
                    
                    self.last_user_input = user_input
                    self.chat_history.append({'role': 'user', 'content': user_input})
                
                # Intent Detection
                if self.agent_state == AgentState.SKILL_MISSING:
                    intent = "TASK"
                else:
                    input_for_intent = user_input if self.agent_state == AgentState.IDLE else self.last_user_input
                    intent = self.intent_detector.get_intent(input_for_intent)
                
                logger.info(f"Intent: {intent}")
                
                # SELF_KNOWLEDGE: Direkt
                if intent == "SELF_KNOWLEDGE":
                    input_for_response = user_input if self.agent_state == AgentState.IDLE else self.last_user_input
                    answer = self.get_self_knowledge_response(input_for_response)
                    print(f"{Colors.BLUE}Ilija:{Colors.RESET} {answer}")
                    self.chat_history.append({'role': 'assistant', 'content': answer})
                    self.agent_state = AgentState.IDLE
                    continue
                
                # LLM nutzen
                system_prompt = self.get_system_prompt(intent)
                messages = [{'role': 'system', 'content': system_prompt}]
                messages.extend(self.chat_history[-self.max_history:])
                
                print(f"{Colors.YELLOW}🤔 Ilija denkt... ({intent}){Colors.RESET}")
                self.agent_state = AgentState.PLANNING
                
                try:
                    force_json = intent in ["TASK", "USER_QUESTION"]
                    content = self.provider.chat(messages, force_json=force_json)
                    
                except Exception as e:
                    logger.error(f"Provider Error: {e}")
                    print(f"{Colors.RED}❌ API Fehler: {e}{Colors.RESET}")
                    self.agent_state = AgentState.IDLE
                    continue
                
                # Parse
                if force_json or '{' in content:
                    decision = self.parse_response(content)
                    
                    if not decision:
                        print(f"{Colors.RED}❌ Ungültiges JSON{Colors.RESET}")
                        self.agent_state = AgentState.IDLE
                        continue
                    
                    if "antwort" in decision:
                        print(f"{Colors.BLUE}Ilija:{Colors.RESET} {decision['antwort']}")
                        self.chat_history.append({'role': 'assistant', 'content': decision['antwort']})
                        self.agent_state = AgentState.IDLE
                        continue
                    
                    skill_name, params = self.extract_skill_call(decision)
                    
                    if skill_name:
                        gedanke = decision.get("gedanke", "Ausführung")
                        needs_continuation = self.handle_skill_execution(skill_name, params, gedanke)
                        if needs_continuation:
                            continue
                    else:
                        print(f"{Colors.RED}⚠️ Unverständlich{Colors.RESET}")
                        self.agent_state = AgentState.IDLE
                else:
                    print(f"{Colors.BLUE}Ilija:{Colors.RESET} {content}")
                    self.chat_history.append({'role': 'assistant', 'content': content})
                    self.agent_state = AgentState.IDLE
                
            except KeyboardInterrupt:
                print(f"\n{Colors.YELLOW}Beendet{Colors.RESET}")
                break
            except Exception as e:
                logger.error(f"Fehler: {e}", exc_info=True)
                print(f"{Colors.RED}❌ {e}{Colors.RESET}")
                self.agent_state = AgentState.IDLE


def main():
    """Einstiegspunkt"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Offenes Leuchten v4.0 Cloud Edition')
    parser.add_argument('--provider', type=str, default='auto',
                       choices=['auto', 'claude', 'gpt', 'gemini', 'ollama'],
                       help='LLM Provider (default: auto)')
    
    args = parser.parse_args()
    
    kernel = CloudKernel(provider=args.provider)
    kernel.run()


if __name__ == "__main__":
    main()

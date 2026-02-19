#!/usr/bin/env python3
"""
Offenes Leuchten v5.0 - Web Edition
Flask Server für Web-Interface im lokalen Netzwerk
"""

from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
import os
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
import secrets

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Import Cloud Kernel
from main_v4_cloud import CloudKernel, IntentDetector

# Flask App Setup
app = Flask(__name__)
app.secret_key = secrets.token_hex(16)
CORS(app)

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global Kernel Instance (eine Instanz pro Session)
kernels = {}


def get_kernel(session_id: str, provider: str = "auto") -> CloudKernel:
    """Holt oder erstellt Kernel für Session"""
    if session_id not in kernels or kernels[session_id].provider_name != provider:
        kernel = CloudKernel(provider=provider)
        # WICHTIG: Skills laden!
        kernel.load_skills()
        logger.info(f"Kernel erstellt für Session {session_id}: {kernel.provider_name}, {len(kernel.manager.loaded_tools)} Skills")
        kernels[session_id] = kernel
    return kernels[session_id]


@app.route('/')
def index():
    """Haupt-Chat-Interface"""
    # Erstelle Session ID falls nicht vorhanden
    if 'session_id' not in session:
        session['session_id'] = secrets.token_hex(8)
    
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """Chat-Endpoint"""
    try:
        data = request.json
        message = data.get('message', '').strip()
        provider = data.get('provider', 'auto')
        
        if not message:
            return jsonify({'error': 'Keine Nachricht'}), 400
        
        # Session ID
        session_id = session.get('session_id', secrets.token_hex(8))
        session['session_id'] = session_id
        
        # Kernel holen
        kernel = get_kernel(session_id, provider)
        
        # User Input hinzufügen
        kernel.last_user_input = message
        kernel.chat_history.append({'role': 'user', 'content': message})
        
        # Import here to avoid circular issue at module level
        from agent_state import AgentState as _AgentState
        
        # Intent Detection
        if kernel.agent_state == _AgentState.SKILL_MISSING:
            intent = "TASK"
        else:
            intent = kernel.intent_detector.get_intent(message)
        
        # SELF_KNOWLEDGE: Direkte Antwort
        if intent == "SELF_KNOWLEDGE":
            answer = kernel.get_self_knowledge_response(message)
            kernel.chat_history.append({'role': 'assistant', 'content': answer})
            
            return jsonify({
                'response': answer,
                'intent': intent,
                'provider': kernel.provider_name,
                'thought': None,
                'skill': None
            })
        
        # LLM nutzen
        system_prompt = kernel.get_system_prompt(intent)
        messages = [{'role': 'system', 'content': system_prompt}]
        messages.extend(kernel.chat_history[-kernel.max_history:])
        
        # API Call
        force_json = intent in ["TASK", "USER_QUESTION"]
        content = kernel.provider.chat(messages, force_json=force_json)
        
        # Parse Response
        if force_json or '{' in content:
            decision = kernel.parse_response(content)
            
            if not decision:
                return jsonify({'error': 'Ungültiges JSON vom LLM'}), 500
            
            # Direkte Antwort
            if "antwort" in decision:
                answer = decision['antwort']
                kernel.chat_history.append({'role': 'assistant', 'content': answer})
                
                return jsonify({
                    'response': answer,
                    'intent': intent,
                    'provider': kernel.provider_name,
                    'thought': decision.get('gedanke'),
                    'skill': None
                })
            
            # Skill-Ausführung
            skill_name, params = kernel.extract_skill_call(decision)
            
            if skill_name:
                gedanke = decision.get('gedanke', 'Ausführung')
                
                # Check if skill exists
                from skill_registry import get_skill_status, SkillStatus
                status = get_skill_status(skill_name, kernel.manager.loaded_tools)
                
                if status == SkillStatus.NOT_PRESENT and skill_name != "skill_erstellen":
                    # Skill fehlt - gebe hilfreiche Fehlermeldung
                    available_skills = list(kernel.manager.loaded_tools.keys())
                    error_msg = f"❌ Skill '{skill_name}' nicht gefunden.\n\n✅ Verfügbare Skills ({len(available_skills)}):\n" + "\n".join(f"  • {s}" for s in sorted(available_skills)[:10])
                    logger.error(f"Skill not found: {skill_name}")
                    
                    return jsonify({
                        'response': error_msg,
                        'intent': intent,
                        'provider': kernel.provider_name,
                        'thought': gedanke,
                        'skill': skill_name,
                        'error': True
                    })
                
                # Skill ausführen
                try:
                    result = kernel.manager.execute_skill(skill_name, params)
                    
                    # Reload wenn nötig
                    if "SUCCESS_CREATED" in str(result):
                        count = kernel.load_skills()
                        logger.info(f"Skills reloaded: {count}")
                        result = f"{result}\n\n✨ {count} Skills jetzt verfügbar"
                    
                    kernel.chat_history.append({'role': 'assistant', 'content': f"Skill-Ergebnis: {result}"})
                    
                    return jsonify({
                        'response': str(result),
                        'intent': intent,
                        'provider': kernel.provider_name,
                        'thought': gedanke,
                        'skill': skill_name,
                        'skill_result': str(result)
                    })
                    
                except Exception as e:
                    logger.error(f"Skill execution error: {e}")
                    return jsonify({'error': f'Skill-Fehler: {str(e)}'}), 500
        
        # Freie Antwort (kein JSON)
        kernel.chat_history.append({'role': 'assistant', 'content': content})
        
        return jsonify({
            'response': content,
            'intent': intent,
            'provider': kernel.provider_name,
            'thought': None,
            'skill': None
        })
        
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


@app.route('/api/providers', methods=['GET'])
def get_providers():
    """Liste verfügbarer Provider"""
    from main_v4_cloud import ClaudeProvider, OpenAIProvider, GeminiProvider, OllamaProvider
    
    claude_key = os.getenv('ANTHROPIC_API_KEY')
    openai_key = os.getenv('OPENAI_API_KEY')
    google_key = os.getenv('GOOGLE_API_KEY')
    
    providers = {
        'claude': {
            'name': 'Claude (Anthropic)',
            'available': bool(claude_key),
            'model': 'claude-sonnet-4-20250514'
        },
        'gpt': {
            'name': 'ChatGPT (OpenAI)',
            'available': bool(openai_key),
            'model': 'gpt-4o'
        },
        'gemini': {
            'name': 'Gemini (Google)',
            'available': bool(google_key),
            'model': 'gemini-2.0-flash-exp'
        },
        'ollama': {
            'name': 'Ollama (Lokal)',
            'available': True,
            'model': 'qwen2.5:7b'
        }
    }
    
    return jsonify(providers)


@app.route('/api/clear', methods=['POST'])
def clear_history():
    """Lösche Chat-Historie"""
    try:
        session_id = session.get('session_id')
        if session_id and session_id in kernels:
            kernels[session_id].chat_history.clear()
            kernels[session_id].recent_errors.clear()
        
        return jsonify({'success': True})
    except Exception as e:
        logger.error(f"Clear error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Hole System-Statistiken"""
    try:
        session_id = session.get('session_id')
        kernel = kernels.get(session_id)
        
        if kernel:
            skills_list = list(kernel.manager.loaded_tools.keys())
            return jsonify({
                'provider': kernel.provider_name,
                'skills': len(kernel.manager.loaded_tools),
                'skills_list': sorted(skills_list),  # Liste aller Skills
                'history': len(kernel.chat_history),
                'state': kernel.agent_state.name  # .name gives 'IDLE' etc., .value gives int
            })
        
        return jsonify({
            'provider': 'none',
            'skills': 0,
            'skills_list': [],
            'history': 0,
            'state': 'idle'
        })
    except Exception as e:
        logger.error(f"Stats error: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/debug/skills', methods=['GET'])
def debug_skills():
    """Debug: Zeige alle geladenen Skills"""
    try:
        session_id = session.get('session_id')
        kernel = kernels.get(session_id)
        
        if kernel:
            skills = {}
            for name, func in kernel.manager.loaded_tools.items():
                skills[name] = {
                    'name': name,
                    'doc': func.__doc__ or 'Keine Beschreibung',
                    'file': func.__code__.co_filename if hasattr(func, '__code__') else 'unknown'
                }
            
            return jsonify({
                'total': len(skills),
                'skills': skills,
                'skills_directory': os.path.abspath('skills')
            })
        
        return jsonify({'error': 'Kein Kernel gefunden'}), 404
    except Exception as e:
        logger.error(f"Debug error: {e}", exc_info=True)
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("╔═══════════════════════════════════════════════════════╗")
    print("║   Offenes Leuchten v5.0 - Web Edition               ║")
    print("╚═══════════════════════════════════════════════════════╝")
    print()
    
    # Startup Checks
    print("🔍 Startup Checks...")
    
    # Check 1: Skills Verzeichnis
    skills_dir = os.path.abspath('skills')
    if os.path.exists(skills_dir):
        skill_count = len([f for f in os.listdir(skills_dir) if f.endswith('.py') and f != '__init__.py'])
        print(f"✅ Skills Verzeichnis: {skills_dir} ({skill_count} Skills)")
    else:
        print(f"⚠️  Skills Verzeichnis nicht gefunden: {skills_dir}")
        print(f"   Starte trotzdem, aber Skills werden fehlen!")
    
    # Check 2: Dependencies
    required_modules = ['skill_manager', 'agent_state', 'main_v4_cloud']
    missing_modules = []
    for module in required_modules:
        try:
            __import__(module)
            print(f"✅ Modul: {module}")
        except ImportError as e:
            print(f"❌ Modul fehlt: {module} - {e}")
            missing_modules.append(module)
    
    if missing_modules:
        print()
        print(f"⚠️  WARNUNG: {len(missing_modules)} Module fehlen!")
        print(f"   Stelle sicher dass du im richtigen Verzeichnis bist:")
        print(f"   cd ~/offenes_leuchten/offenes_leuchten2/")
        print()
    
    # Check 3: Working Directory
    cwd = os.getcwd()
    print(f"📁 Working Directory: {cwd}")
    
    print()
    print("🌐 Server startet...")
    print()
    
    # Finde lokale IP
    import socket
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
    except:
        local_ip = "unknown"
    
    print("Lokal:              http://localhost:5000")
    if local_ip != "unknown":
        print(f"Im Netzwerk:        http://{local_ip}:5000")
    print()
    print("Zum Beenden: Ctrl+C")
    print()
    
    # Starte Server (erreichbar im Netzwerk)
    app.run(
        host='0.0.0.0',  # Erreichbar im Netzwerk
        port=5000,
        debug=False,
        threaded=True
    )

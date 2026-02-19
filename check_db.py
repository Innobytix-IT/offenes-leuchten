import chromadb
from chromadb.utils import embedding_functions

# Gleiche Konfiguration wie in gedaechtnis.py
DB_PATH = "./memory/ilija_db"
EF = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
CLIENT = chromadb.PersistentClient(path=DB_PATH)
COLLECTION_NAME = "globales_wissen"

def inhalt_zeigen():
    try:
        col = CLIENT.get_collection(name=COLLECTION_NAME, embedding_function=EF)
        print(f"--- INHALT VON '{COLLECTION_NAME}' ---")
        count = col.count()
        print(f"Anzahl Einträge: {count}")
        
        if count > 0:
            data = col.get()
            for i, doc in enumerate(data['documents']):
                print(f"[{i}] {doc}")
        else:
            print("Datenbank ist leer.")
            
    except Exception as e:
        print(f"Fehler: {e}")

if __name__ == "__main__":
    inhalt_zeigen()

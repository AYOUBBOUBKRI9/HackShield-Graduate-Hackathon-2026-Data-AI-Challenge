
from pathlib import Path
from dotenv import load_dotenv
import os

load_dotenv()

# Racine du projet
BASE_DIR = Path(__file__).resolve().parent.parent

# Données officielles
DATA_DIR = BASE_DIR / "data"
SYNTHETIC_DIR = DATA_DIR / "synthetic-dataset"
SAMPLE_DIR = DATA_DIR / "sample-claim"

# Fichiers de données
CLAIMS_PATH = SYNTHETIC_DIR / "claims.json"
POLICIES_PATH = SYNTHETIC_DIR / "policies.json"

# Contrats
CONTRACT_PATH = (
    SYNTHETIC_DIR / "contracts" / "auto-policy-synthetic.md"
)

# Schéma officiel
SCHEMA_PATH = (
    BASE_DIR / "contracts" / "evidence-store.schema.json"
)

# Résultats
RESULTS_DIR = BASE_DIR / "results"
REPORTS_DIR = BASE_DIR / "reports"

# Configuration IA
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Seuils initiaux à évaluer
FRAUD_THRESHOLD = 0.70
REVIEW_THRESHOLD = 0.40
CONFIDENCE_THRESHOLD = 0.80

# Informations application
APP_NAME = "TwinAi"
APP_VERSION = "1.0.0"
TEAM_NAME = "TwinAi"

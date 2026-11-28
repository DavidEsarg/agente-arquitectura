import sys
from pathlib import Path

# Permite que las pruebas importen los módulos de src/ igual que los scripts.
sys.path.insert(0, str(Path(__file__).parent / "src"))
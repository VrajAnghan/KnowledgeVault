# run_ingestor.py
# ============================================================
# Drop this file in your knowledge_vault/ root directory.
# Run with: python run_ingestor.py core_ledger/
#           python run_ingestor.py core_ledger/my_notes.pdf
#           python run_ingestor.py core_ledger/ --force
# ============================================================

import sys
import argparse
from pathlib import Path

# Ensure the project root is always on sys.path, regardless of
# how Python was invoked or what the working directory is.
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from ingestion.ingestor import KnowledgeVaultIngestor

parser = argparse.ArgumentParser(description="Knowledge Vault — Ingestor")
parser.add_argument("path", type=Path, help="File or directory to ingest")
parser.add_argument("--force", action="store_true",
                    help="Re-ingest even if already indexed")
args = parser.parse_args()

ingestor = KnowledgeVaultIngestor()

if args.path.is_dir():
    results = ingestor.ingest_directory(args.path, force_reingest=args.force)
else:
    results = [ingestor.ingest_file(args.path, force_reingest=args.force)]

print("\n── Ingestion Summary ──────────────────")
for r in results:
    icon = {"success": "✅", "skipped": "⏭ ", "error": "❌"}.get(r["status"], "?")
    print(f"{icon}  {r['source']:40s}  chunks: {r.get('chunks_added', 0)}")

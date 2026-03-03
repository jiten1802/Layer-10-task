import json
from pathlib import Path
from tqdm import tqdm
from src.schema.models import BaseArtifact, ExtractionResult
from src.extraction.client import ExtractionClient

# Path Configurations
PROCESSED_FILE = Path("data/processed/parsed_artifacts.json")
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
EXTRACTION_OUTPUT = OUTPUT_DIR / "extracted_graph_raw.json"

def run_extraction():
    # 1. Load Artifacts
    if not PROCESSED_FILE.exists():
        print(f"File not found: {PROCESSED_FILE}. Run parser.py first.")
        return

    with open(PROCESSED_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        # Convert JSON list back to Pydantic objects
        artifacts = [BaseArtifact(**item) for item in data]

    # 2. Initialize Ollama Client
    client = ExtractionClient(model_name="qwen2.5:7b")

    all_extractions = []
    
    print(f"Starting local extraction on {len(artifacts)} artifacts using Ollama ({client.model})...")

    # 3. Iterate and Extract
    for artifact in tqdm(artifacts):
        
        # Skip very short content to save time
        if not artifact.content or len(artifact.content) < 15:
            continue

        prompt_context = f"""
        METADATA:
        - Source ID: {artifact.artifact_id}
        - Author: {artifact.author}
        - Type: {artifact.source_type}
        
        CONTENT:
        {artifact.content}
        """

        # Call the local Ollama instance
        # max_retries=3 is handled inside our client.py
        result = client.extract(prompt_context, ExtractionResult)
        
        if result:
            # --- Post-Processing / Grounding Injection ---
            # Layer10 Requirement: Every claim must point back to evidence.
            # We enforce the artifact_id linkage here in code.
            
            valid_claims = []
            for claim in result.claims:
                if not claim.evidence:
                    continue 
                
                # Tag every piece of evidence with the source ID for grounding
                for ev in claim.evidence:
                    ev.artifact_id = artifact.artifact_id 
                
                valid_claims.append(claim)
            
            result.claims = valid_claims

            # Save result with explicit source link
            record = {
                "source_artifact_id": artifact.artifact_id,
                "extracted_data": result.model_dump(mode='json')
            }
            all_extractions.append(record)
            
            # NOTE: We removed time.sleep(1.0) because local Ollama 
            # does not have API rate limits.

    # 4. Save Raw Graph to Disk
    with open(EXTRACTION_OUTPUT, "w", encoding="utf-8") as f:
        json.dump(all_extractions, f, indent=2)

    print(f"\n✅ Extraction complete!")
    print(f"Total artifacts processed: {len(artifacts)}")
    print(f"Successful extractions saved: {len(all_extractions)}")
    print(f"Output location: {EXTRACTION_OUTPUT}")

if __name__ == "__main__":
    run_extraction()
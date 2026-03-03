# Layer-10-task

## File Structure

layer10-memory-project/
│
├── data/                            # Local data storage 
│   ├── raw/                         
│   ├── processed/                   
│   └── output/                      
│       └── example_context_packs/   
│
├── src/                             # Core application code
│   ├── __init__.py
│   │
│   ├── api/                         # FastAPI Routers
│   │   ├── __init__.py
│   │   ├── dependencies.py          # DB connections, graph store instantiation
│   │   ├── routes_query.py          # GET / POST endpoints for querying the graph
│   │   ├── routes_graph.py          # Endpoints to fetch nodes/edges for visualization
│   │   └── routes_pipeline.py       # Endpoints to trigger ingest/extract/dedup jobs
│   │
│   ├── schema/                      
│   │   ├── __init__.py
│   │   ├── entities.py              # Pydantic models for Entity, Claim, Evidence, Artifact
│   │   └── api.py                   # Pydantic models for FastAPI Requests/Responses
│   │
│   ├── ingestion/                   # (Unchanged)
│   │   ├── __init__.py
│   │   ├── downloader.py            
│   │   └── parser.py                
│   │
│   ├── extraction/                  # (Unchanged)
│   │   ├── __init__.py
│   │   ├── client.py                
│   │   ├── prompts.py               
│   │   └── extractor.py             
│   │
│   ├── deduplication/               # (Unchanged)
│   │   ├── __init__.py
│   │   ├── entity_resolution.py     
│   │   ├── claim_dedup.py           
│   │   └── reversibility.py         
│   │
│   ├── graph_store/                 # (Unchanged)
│   │   ├── __init__.py
│   │   ├── base.py                  
│   │   └── sqlite_store.py          
│   │
│   └── retrieval/                   # (Unchanged)
│       ├── __init__.py
│       ├── search.py                
│       └── aggregator.py            
│
├── visualization/                   # Visualization Layer
│   ├── app.py                       # UI (Streamlit/React) that calls FastAPI endpoints
│   └── components.py                
│
├── notebooks/                       # (Unchanged)
├── tests/                           # (Unchanged)
├── docs/                            # (Unchanged)
│
├── main.py                          # FastAPI application entry point (run with Uvicorn)
├── run_pipeline.py                  # (Keep for local CLI debugging/cron jobs)
├── query_graph.py                   # (Keep for local CLI debugging)
├── requirements.txt                 # Added `fastapi` and `uvicorn`
├── .env.example                     
└── README.md

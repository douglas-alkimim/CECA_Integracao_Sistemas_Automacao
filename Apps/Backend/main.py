"""Inicializador Windows e Linux do backend FastAPI do TQ-100."""
import os

import uvicorn


if __name__ == "__main__":
    uvicorn.run("Boundaries.http:app", host=os.getenv("TQ_API_HOST", "127.0.0.1"),
                port=int(os.getenv("TQ_API_PORT", "8000")), workers=1)

# main.py
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import PyPDF2
import io
import os
from typing import Dict, Optional
import uuid

app = FastAPI(title="PDF Text-to-Speech API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # React app URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory storage for sessions (use database in production)
sessions: Dict[str, dict] = {}

@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    try:
        # Read PDF content
        contents = await file.read()
        pdf_file = io.BytesIO(contents)
        
        # Extract text from PDF
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        
        # Create session
        session_id = str(uuid.uuid4())
        sessions[session_id] = {
            "text": text,
            "current_position": 0,
            "total_length": len(text),
            "speech_rate": 1.0,  # Default speed
            "pitch": 1.0,  # Default pitch
        }
        
        return JSONResponse({
            "session_id": session_id,
            "text": text,
            "total_length": len(text),
            "speech_rate": 1.0,
            "pitch": 1.0
        })
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")

@app.get("/session/{session_id}")
async def get_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return sessions[session_id]

@app.post("/session/{session_id}/position")
async def update_position(session_id: str, position: int):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    sessions[session_id]["current_position"] = position
    return {"message": "Position updated", "position": position}

@app.post("/session/{session_id}/speech-settings")
async def update_speech_settings(
    session_id: str, 
    speech_rate: Optional[float] = None,
    pitch: Optional[float] = None
):
    if session_id not in sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if speech_rate is not None:
        sessions[session_id]["speech_rate"] = max(0.1, min(2.0, speech_rate))  # Clamp between 0.1 and 2.0
    
    if pitch is not None:
        sessions[session_id]["pitch"] = max(0.1, min(2.0, pitch))  # Clamp between 0.1 and 2.0
    
    return {
        "message": "Speech settings updated",
        "speech_rate": sessions[session_id]["speech_rate"],
        "pitch": sessions[session_id]["pitch"]
    }

@app.delete("/session/{session_id}")
async def delete_session(session_id: str):
    if session_id in sessions:
        del sessions[session_id]
    return {"message": "Session deleted"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
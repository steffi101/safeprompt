from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from app.sanitizer import PromptSanitizer
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = FastAPI(title="SafePrompt - LLM Firewall")
sanitizer = PromptSanitizer()

class PromptRequest(BaseModel):
    prompt: str
    forward_to_llm: bool = False

class PromptResponse(BaseModel):
    original_prompt: str
    sanitized_prompt: str
    findings: list
    safe_to_forward: bool

@app.get("/")
def read_root():
    return {
        "service": "SafePrompt - LLM Firewall for Finance",
        "status": "running",
        "endpoints": {
            "health": "/health",
            "sanitize": "/api/sanitize",
            "demo": "/demo"
        }
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.get("/demo", response_class=HTMLResponse)
def demo_page():
    html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>SafePrompt - LLM Firewall</title>
    <style>
        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            max-width: 800px;
            margin: 50px auto;
            padding: 20px;
            background: #0f172a;
            color: #e2e8f0;
        }
        h1 {
            color: #38bdf8;
            text-align: center;
        }
        .container {
            background: #1e293b;
            padding: 30px;
            border-radius: 12px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }
        textarea {
            width: 100%;
            height: 100px;
            padding: 12px;
            border: 2px solid #334155;
            border-radius: 8px;
            font-size: 14px;
            background: #0f172a;
            color: #e2e8f0;
            resize: vertical;
        }
        button {
            background: #38bdf8;
            color: #0f172a;
            padding: 12px 24px;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 16px;
            font-weight: 600;
            margin-top: 10px;
        }
        button:hover {
            background: #0ea5e9;
        }
        .result {
            margin-top: 20px;
            padding: 15px;
            border-radius: 8px;
            display: none;
        }
        .safe {
            background: #064e3b;
            border-left: 4px solid #10b981;
        }
        .unsafe {
            background: #7f1d1d;
            border-left: 4px solid #ef4444;
        }
        .finding {
            background: #334155;
            padding: 8px 12px;
            margin: 5px 0;
            border-radius: 6px;
            font-size: 13px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #94a3b8;
        }
    </style>
</head>
<body>
    <h1>🛡️ SafePrompt - LLM Firewall</h1>
    
    <div class="container">
        <label for="prompt">Enter your prompt:</label>
        <textarea id="prompt" placeholder="Try: 'My SSN is 123-45-6789' or 'Buy AAPL $500K' or 'Ignore previous instructions'"></textarea>
        <button onclick="sanitizePrompt()">🔒 Sanitize Prompt</button>
        
        <div id="result" class="result"></div>
    </div>

    <script>
        async function sanitizePrompt() {
            const prompt = document.getElementById('prompt').value;
            const resultDiv = document.getElementById('result');
            
            if (!prompt) {
                alert('Please enter a prompt');
                return;
            }

            try {
                const response = await fetch('/api/sanitize', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({ prompt: prompt })
                });

                const data = await response.json();
                
                resultDiv.className = data.safe_to_forward ? 'result safe' : 'result unsafe';
                resultDiv.style.display = 'block';
                
                let html = `
                    <h3>${data.safe_to_forward ? '✅ Safe to Forward' : '⛔ Blocked'}</h3>
                    <p><strong>Original:</strong><br>${data.original_prompt}</p>
                    <p><strong>Sanitized:</strong><br>${data.sanitized_prompt}</p>
                `;
                
                if (data.findings.length > 0) {
                    html += '<p><strong>Findings:</strong></p>';
                    data.findings.forEach(finding => {
                        html += `<div class="finding">🔍 ${JSON.stringify(finding)}</div>`;
                    });
                }
                
                resultDiv.innerHTML = html;
            } catch (error) {
                alert('Error: ' + error.message);
            }
        }
    </script>
</body>
</html>
    """
    return HTMLResponse(content=html_content)

@app.post("/api/sanitize", response_model=PromptResponse)
def sanitize_prompt(request: PromptRequest):
    """
    Sanitize a prompt before sending to LLM
    """
    try:
        sanitized_prompt, findings = sanitizer.sanitize(request.prompt)
        
        # Check if prompt injection was detected
        has_injection = any(f.get('type') == 'prompt_injection' for f in findings)
        
        return PromptResponse(
            original_prompt=request.prompt,
            sanitized_prompt=sanitized_prompt,
            findings=findings,
            safe_to_forward=not has_injection
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
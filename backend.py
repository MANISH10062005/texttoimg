from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import fitz  # PyMuPDF
import os, uuid, requests
from openai import OpenAI

# ==== CONFIG ====
UPLOAD_DIR = "uploads"
STATIC_DIR = "static"
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

client = OpenAI(api_key="YOUR_OPENAI_KEY")

app = FastAPI()
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # You can restrict to your frontend domain later
    allow_methods=["*"],
    allow_headers=["*"],
)

# === Helpers ===
def extract_page_texts(pdf_path):
    doc = fitz.open(pdf_path)
    return [page.get_text().strip() for page in doc]

def generate_prompt(text):
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "Summarize this scene in <100 words for an image generator. Be vivid and descriptive."},
            {"role": "user", "content": text}
        ]
    )
    return resp.choices[0].message.content.strip()

def generate_image(prompt, out_path):
    resp = client.images.generate(
        model="dall-e-3",
        prompt=prompt,
        size="1024x1024",
        quality="standard",
        n=1
    )
    img_url = resp.data[0].url
    img_data = requests.get(img_url).content
    with open(out_path, "wb") as f:
        f.write(img_data)

# === PDF to Image Endpoint ===
@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    job_id = str(uuid.uuid4())
    pdf_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    
    with open(pdf_path, "wb") as f:
        f.write(await file.read())

    pages = extract_page_texts(pdf_path)
    image_paths = []
    
    for i, text in enumerate(pages, start=1):
        if not text:
            continue
        prompt = generate_prompt(text)
        img_path = os.path.join(STATIC_DIR, f"{job_id}_page_{i}.png")
        generate_image(prompt, img_path)
        image_paths.append(f"/static/{job_id}_page_{i}.png")

    return {
        "job_id": job_id,
        "total_pages": len(pages),
        "images": image_paths
    }

# === Direct Text to Image Endpoint ===
class TextInput(BaseModel):
    text: str

@app.post("/generate-image")
async def generate_from_text(data: TextInput):
    job_id = str(uuid.uuid4())
    prompt = generate_prompt(data.text)
    img_path = os.path.join(STATIC_DIR, f"{job_id}.png")
    generate_image(prompt, img_path)
    return {
        "job_id": job_id,
        "image": f"/static/{job_id}.png",
        "prompt_used": prompt
    }

@app.get("/download-pdf/{job_id}")
def get_pdf(job_id: str):
    pdf_path = os.path.join(UPLOAD_DIR, f"{job_id}.pdf")
    if os.path.exists(pdf_path):
        return FileResponse(pdf_path, media_type="application/pdf")
    return {"error": "PDF not found"}


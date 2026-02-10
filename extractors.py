import os
import re
import tempfile
from pathlib import Path
from typing import Tuple
import pytesseract
from PIL import Image
import PyPDF2
import pdfplumber
from docx import Document
import magic

class FileExtractor:
    @staticmethod
    def detect_type(filepath: str) -> str:
        mime = magic.from_file(filepath, mime=True)
        ext = Path(filepath).suffix.lower()
        
        if mime.startswith("image/"):
            return "image"
        if mime == "application/pdf" or ext == ".pdf":
            return "pdf"
        if "wordprocessing" in mime or ext in [".docx", ".doc"]:
            return "docx"
        if mime.startswith("text/") or ext in [".txt", ".md", ".rtf"]:
            return "text"
        return "unknown"
    
    @staticmethod
    def extract(filepath: str) -> Tuple[str, str]:
        file_type = FileExtractor.detect_type(filepath)
        try:
            if file_type == "text":
                return FileExtractor._extract_txt(filepath), file_type
            
            elif file_type == "pdf":
                text = FileExtractor._extract_pdf(filepath)
                return (text, file_type) if text.strip() else ("[Пустой или сканированный PDF]", file_type)
            
            elif file_type == "docx":
                return FileExtractor._extract_docx(filepath), file_type
            
            elif file_type == "image":
                return FileExtractor._extract_image(filepath), file_type
            
            return f"[Необрабатываемый формат: {file_type}]", file_type
        
        except Exception as e:
            return f"[Ошибка извлечения: {str(e)}]", file_type
    
    @staticmethod
    def _extract_txt(filepath: str) -> str:
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    
    @staticmethod
    def _extract_pdf(filepath: str) -> str:
        text = ""
        try:
            with pdfplumber.open(filepath) as pdf:
                for page in pdf.pages:
                    if page_text := page.extract_text():
                        text += page_text + "\n\n"
        except Exception:
            with open(filepath, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page in reader.pages:
                    if page_text := page.extract_text():
                        text += page_text + "\n\n"
        return text
    
    @staticmethod
    def _extract_docx(filepath: str) -> str:
        doc = Document(filepath)
        return "\n\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    
    @staticmethod
    def _extract_image(filepath: str) -> str:
        img = Image.open(filepath)
        if img.mode != "RGB":
            img = img.convert("RGB")
        return pytesseract.image_to_string(img, lang="rus+eng")
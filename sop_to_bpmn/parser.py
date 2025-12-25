"""
DOCX Parser Module

Extracts structured steps from Word documents (.docx).
This module is designed to be swappable - you could replace it with
a PDF parser, Markdown parser, or any other document format.
"""

import re
from pathlib import Path
from typing import List, Optional
from dataclasses import dataclass

try:
    from docx import Document
except ImportError:
    raise ImportError(
        "python-docx is required. Install with: pip install python-docx"
    )


@dataclass
class RawStep:
    """
    A raw step extracted from the SOP document.
    
    This is an intermediate structure before decision detection
    processes it into the final ProcessModel.
    """
    number: Optional[int]  # Step number (1, 2, 3...)
    text: str              # The step text content
    level: int = 0         # Indentation level (for sub-steps)
    
    def __repr__(self) -> str:
        prefix = f"{self.number}." if self.number else "-"
        return f"RawStep({prefix} {self.text})"


class DocxParser:
    """
    Parser for .docx SOP documents.
    
    Extracts numbered steps and their text content from Word documents.
    Handles common formatting variations like different numbering styles.
    """
    
    # Patterns to match numbered steps
    STEP_PATTERNS = [
        r'^(\d+)\.\s*(.+)$',           # "1. Step text"
        r'^(\d+)\)\s*(.+)$',           # "1) Step text"
        r'^Step\s+(\d+)[:\.]?\s*(.+)$', # "Step 1: Step text"
        r'^(\d+)\s*[-–]\s*(.+)$',      # "1 - Step text"
    ]
    
    def __init__(self, file_path: str):
        """
        Initialize parser with path to DOCX file.
        
        Args:
            file_path: Path to the .docx file
        """
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        if not self.file_path.suffix.lower() == '.docx':
            raise ValueError(f"Expected .docx file, got: {self.file_path.suffix}")
    
    def parse(self) -> List[RawStep]:
        """
        Parse the document and extract all steps.
        
        Returns:
            List of RawStep objects in document order
        """
        doc = Document(self.file_path)
        steps = []
        
        for para in doc.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            
            step = self._parse_paragraph(text)
            if step:
                steps.append(step)
        
        return steps
    
    def _parse_paragraph(self, text: str) -> Optional[RawStep]:
        """
        Try to parse a paragraph as a step.
        
        Args:
            text: Paragraph text content
            
        Returns:
            RawStep if the paragraph matches a step pattern, None otherwise
        """
        # Try each pattern
        for pattern in self.STEP_PATTERNS:
            match = re.match(pattern, text, re.IGNORECASE)
            if match:
                number = int(match.group(1))
                step_text = match.group(2).strip()
                return RawStep(number=number, text=step_text)
        
        # Check for bullet points or unnumbered items
        if text.startswith(('•', '-', '*', '–')):
            step_text = text.lstrip('•-*– ').strip()
            return RawStep(number=None, text=step_text, level=1)
        
        return None
    
    def get_document_title(self) -> str:
        """
        Try to extract the document title.
        
        Returns:
            Title string or "Untitled Process"
        """
        doc = Document(self.file_path)
        
        # Check for a heading style
        for para in doc.paragraphs:
            if para.style and 'heading' in para.style.name.lower():
                if para.text.strip():
                    return para.text.strip()
        
        # Fall back to first non-empty paragraph
        for para in doc.paragraphs:
            text = para.text.strip()
            if text and not self._parse_paragraph(text):
                return text
        
        return "Untitled Process"


def parse_docx(file_path: str) -> List[RawStep]:
    """
    Convenience function to parse a DOCX file.
    
    Args:
        file_path: Path to the .docx file
        
    Returns:
        List of RawStep objects
    """
    parser = DocxParser(file_path)
    return parser.parse()

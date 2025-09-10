"""
Preview functionality for employee PDFs.
Handles thumbnail generation and preview display.
"""

import logging
from pathlib import Path
from typing import Optional, List
import io

try:
    from pdf2image import convert_from_path
    from PIL import Image
    PDF2IMAGE_AVAILABLE = True
except ImportError:
    PDF2IMAGE_AVAILABLE = False

from pypdf import PdfReader


class PreviewGenerator:
    """Generates preview images for PDF pages."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def generate_employee_preview(self, pdf_path: Path, start_page: int, 
                                 end_page: int, max_pages: int = 3) -> Optional[List[bytes]]:
        """Generate preview images for an employee's pages."""
        if not PDF2IMAGE_AVAILABLE:
            self.logger.warning("pdf2image not available for preview generation")
            return None
        
        try:
            # Limit preview to first few pages
            preview_end = min(end_page, start_page + max_pages - 1)
            
            # Convert specific pages to images
            images = convert_from_path(
                pdf_path,
                first_page=start_page + 1,  # pdf2image uses 1-based indexing
                last_page=preview_end + 1,
                dpi=150,
                fmt='PNG'
            )
            
            # Convert to bytes for Streamlit display
            preview_bytes = []
            for img in images:
                # Resize for preview
                img.thumbnail((400, 600), Image.Resampling.LANCZOS)
                
                img_bytes = io.BytesIO()
                img.save(img_bytes, format='PNG')
                preview_bytes.append(img_bytes.getvalue())
            
            return preview_bytes
            
        except Exception as e:
            self.logger.error(f"Failed to generate preview: {e}")
            return None
    
    def get_page_count(self, pdf_path: Path) -> int:
        """Get total page count of PDF."""
        try:
            reader = PdfReader(pdf_path)
            return len(reader.pages)
        except Exception as e:
            self.logger.error(f"Failed to get page count: {e}")
            return 0

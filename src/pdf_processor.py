"""
PDF processing module for payroll splitting.
Handles text extraction, employee detection, and PDF assembly.
"""

import re
import logging
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from pathlib import Path
import zipfile
from datetime import datetime

from pypdf import PdfReader, PdfWriter
from pdfminer.high_level import extract_text_to_fp
from pdfminer.layout import LAParams
import io


@dataclass
class Employee:
    """Represents a detected employee with their PDF page range."""
    employee_id: str
    full_name: str
    first_name: str
    last_name: str
    honorific: Optional[str]
    start_page: int
    end_page: int
    check_date: Optional[str]
    filename: str


class PayrollProcessor:
    """Main processor for splitting payroll PDFs."""
    
    def __init__(self, 
                 min_separator_length: int = 20,
                 allow_same_page_split: bool = False,
                 date_source: str = "chk"):
        self.min_separator_length = min_separator_length
        self.allow_same_page_split = allow_same_page_split
        self.date_source = date_source
        self.logger = logging.getLogger(__name__)
        
        # Regex patterns
        self.separator_pattern = re.compile(rf'^[=]{{{self.min_separator_length},}}\s*$', re.MULTILINE)
        self.employee_pattern = re.compile(
            r'^(?:(Mr|Ms|Mrs|Dr|Prof)\.\s+)?([A-Za-z][A-Za-z\.\-\' ]*[A-Za-z])\s+ID:\s*([0-9]{3,})\s*$',
            re.MULTILINE
        )
        self.check_date_pattern = re.compile(
            r'^Chk/Adv Date:\s*([0-9]{2}/[0-9]{2}/[0-9]{2,4})\b',
            re.MULTILINE
        )
    
    def extract_page_texts(self, pdf_path: Path) -> List[str]:
        """Extract text from each page of the PDF."""
        try:
            reader = PdfReader(pdf_path)
            page_texts = []
            
            for page_num, page in enumerate(reader.pages):
                try:
                    # Use pdfminer for more robust text extraction
                    page_text = self._extract_page_text_pdfminer(pdf_path, page_num)
                    page_texts.append(page_text)
                except Exception as e:
                    self.logger.warning(f"Failed to extract text from page {page_num + 1}: {e}")
                    # Fallback to pypdf
                    page_texts.append(page.extract_text())
            
            return page_texts
        except Exception as e:
            raise Exception(f"Failed to read PDF: {e}")
    
    def _extract_page_text_pdfminer(self, pdf_path: Path, page_num: int) -> str:
        """Extract text from a specific page using pdfminer."""
        with open(pdf_path, 'rb') as fp:
            output_string = io.StringIO()
            laparams = LAParams(
                boxes_flow=0.5,
                word_margin=0.1,
                char_margin=2.0,
                line_margin=0.5
            )
            
            # Extract only the specific page
            extract_text_to_fp(
                fp, 
                output_string, 
                laparams=laparams,
                pagenos=[page_num],
                maxpages=1
            )
            
            return output_string.getvalue()
    
    def detect_employees(self, page_texts: List[str]) -> List[Employee]:
        """Detect employee sections in the PDF pages."""
        employees = []
        employee_id_counts = {}
        
        for page_num, page_text in enumerate(page_texts):
            # Look for separator followed by employee header
            separators = list(self.separator_pattern.finditer(page_text))
            
            for separator in separators:
                # Look for employee pattern after separator
                text_after_separator = page_text[separator.end():]
                employee_match = self.employee_pattern.search(text_after_separator)
                
                if employee_match:
                    honorific = employee_match.group(1)
                    full_name = employee_match.group(2).strip()
                    employee_id = employee_match.group(3)
                    
                    # Parse name
                    name_parts = full_name.split()
                    first_name = name_parts[0] if name_parts else "Unknown"
                    last_name = name_parts[-1] if len(name_parts) > 1 else first_name
                    
                    # Find check date
                    check_date = self._find_check_date(page_text)
                    
                    # Handle duplicate IDs
                    if employee_id in employee_id_counts:
                        employee_id_counts[employee_id] += 1
                        unique_id = f"{employee_id}_part{employee_id_counts[employee_id]}"
                    else:
                        employee_id_counts[employee_id] = 1
                        unique_id = employee_id
                    
                    # Generate filename
                    filename = self._generate_filename(
                        unique_id, first_name, last_name, check_date
                    )
                    
                    employee = Employee(
                        employee_id=unique_id,
                        full_name=full_name,
                        first_name=first_name,
                        last_name=last_name,
                        honorific=honorific,
                        start_page=page_num,
                        end_page=page_num,  # Will be updated later
                        check_date=check_date,
                        filename=filename
                    )
                    
                    employees.append(employee)
                    self.logger.info(f"Detected employee: {full_name} (ID: {unique_id}) on page {page_num + 1}")
        
        # Set end pages for each employee
        for i, employee in enumerate(employees):
            if i < len(employees) - 1:
                employee.end_page = employees[i + 1].start_page - 1
            else:
                employee.end_page = len(page_texts) - 1
        
        return employees
    
    def _find_check_date(self, text: str) -> Optional[str]:
        """Find and normalize check date from text."""
        match = self.check_date_pattern.search(text)
        if match:
            date_str = match.group(1)
            try:
                # Parse and normalize date
                if len(date_str.split('/')[-1]) == 2:
                    # Assume 20xx for 2-digit years
                    parts = date_str.split('/')
                    date_str = f"{parts[0]}/{parts[1]}/20{parts[2]}"
                
                date_obj = datetime.strptime(date_str, '%m/%d/%Y')
                return date_obj.strftime('%Y-%m-%d')
            except ValueError:
                self.logger.warning(f"Could not parse date: {date_str}")
        
        return None
    
    def _generate_filename(self, employee_id: str, first_name: str, 
                          last_name: str, check_date: Optional[str]) -> str:
        """Generate a safe filename for the employee PDF."""
        # Sanitize names
        first_clean = re.sub(r'[^A-Za-z0-9\-_]', '', first_name)
        last_clean = re.sub(r'[^A-Za-z0-9\-_]', '', last_name)
        
        # Use check date or fallback
        if check_date:
            date_part = check_date
        elif self.date_source == "today":
            date_part = datetime.now().strftime('%Y-%m-%d')
        else:
            date_part = "unknown-date"
        
        return f"{employee_id}_{last_clean}_{first_clean}_{date_part}.pdf"
    
    def split_pdf(self, pdf_path: Path, employees: List[Employee], 
                  output_dir: Path) -> List[Path]:
        """Split the PDF into individual employee files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        reader = PdfReader(pdf_path)
        output_files = []
        
        for employee in employees:
            try:
                writer = PdfWriter()
                
                # Add pages for this employee
                for page_num in range(employee.start_page, employee.end_page + 1):
                    if page_num < len(reader.pages):
                        writer.add_page(reader.pages[page_num])
                
                # Write employee PDF
                output_path = output_dir / employee.filename
                with open(output_path, 'wb') as output_file:
                    writer.write(output_file)
                
                output_files.append(output_path)
                self.logger.info(f"Created: {output_path}")
                
            except Exception as e:
                self.logger.error(f"Failed to create PDF for {employee.full_name}: {e}")
        
        return output_files
    
    def create_zip(self, output_files: List[Path], zip_path: Path) -> Path:
        """Create a ZIP file containing all employee PDFs."""
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in output_files:
                zipf.write(file_path, file_path.name)
        
        self.logger.info(f"Created ZIP: {zip_path}")
        return zip_path

"""
Tests for the PDF processor module.
"""

import pytest
from pathlib import Path
import tempfile
from unittest.mock import Mock, patch

from src.pdf_processor import PayrollProcessor, Employee


class TestPayrollProcessor:
    
    def setup_method(self):
        """Set up test fixtures."""
        self.processor = PayrollProcessor()
    
    def test_employee_pattern_matching(self):
        """Test employee header pattern matching."""
        test_cases = [
            ("Ms. Angela N. Wicker               ID: 0167356", True),
            ("Mr. John Smith                     ID: 123456", True),
            ("Dr. Mary Jane Watson-Parker        ID: 789012", True),
            ("Prof. Robert O'Connor              ID: 345678", True),
            ("Sarah Johnson                      ID: 901234", True),
            ("Invalid line without ID", False),
            ("Name but wrong ID: ABC123", False),
        ]
        
        for text, should_match in test_cases:
            match = self.processor.employee_pattern.search(text)
            if should_match:
                assert match is not None, f"Should match: {text}"
                if match:
                    # Test captured groups
                    honorific, name, emp_id = match.groups()
                    assert emp_id.isdigit(), f"Employee ID should be digits: {emp_id}"
            else:
                assert match is None, f"Should not match: {text}"
    
    def test_separator_pattern_matching(self):
        """Test separator line pattern matching."""
        test_cases = [
            ("=" * 20, True),
            ("=" * 50, True),
            ("=" * 19, False),  # Too short
            ("==== some text ====", False),  # Contains other text
            ("    " + "=" * 25 + "    ", True),  # With whitespace
        ]
        
        for text, should_match in test_cases:
            match = self.processor.separator_pattern.search(text)
            if should_match:
                assert match is not None, f"Should match: {text}"
            else:
                assert match is None, f"Should not match: {text}"
    
    def test_check_date_extraction(self):
        """Test check date extraction and normalization."""
        test_text = """
        Some header text
        Chk/Adv Date: 05/10/24
        Other content
        """
        
        date = self.processor._find_check_date(test_text)
        assert date == "2024-05-10"
        
        # Test 4-digit year
        test_text_4digit = "Chk/Adv Date: 05/10/2024"
        date_4digit = self.processor._find_check_date(test_text_4digit)
        assert date_4digit == "2024-05-10"
        
        # Test no date
        test_text_no_date = "No date information here"
        date_none = self.processor._find_check_date(test_text_no_date)
        assert date_none is None
    
    def test_filename_generation(self):
        """Test filename generation with various inputs."""
        # Normal case
        filename = self.processor._generate_filename(
            "123456", "John", "Smith", "2024-05-10"
        )
        assert filename == "123456_Smith_John_2024-05-10.pdf"
        
        # Special characters in names
        filename_special = self.processor._generate_filename(
            "789012", "Mary-Jane", "O'Connor", "2024-05-15"
        )
        assert filename_special == "789012_OConnor_Mary-Jane_2024-05-15.pdf"
        
        # No date
        filename_no_date = self.processor._generate_filename(
            "345678", "Bob", "Wilson", None
        )
        assert "Wilson_Bob" in filename_no_date
        assert filename_no_date.endswith(".pdf")
    
    @patch('src.pdf_processor.PdfReader')
    def test_pdf_splitting(self, mock_pdf_reader):
        """Test PDF splitting functionality."""
        # Mock PDF reader
        mock_reader = Mock()
        mock_reader.pages = [Mock() for _ in range(10)]  # 10 pages
        mock_pdf_reader.return_value = mock_reader
        
        # Create test employees
        employees = [
            Employee(
                employee_id="123456",
                full_name="John Smith",
                first_name="John",
                last_name="Smith",
                honorific=None,
                start_page=0,
                end_page=2,
                check_date="2024-05-10",
                filename="123456_Smith_John_2024-05-10.pdf"
            ),
            Employee(
                employee_id="789012",
                full_name="Jane Doe",
                first_name="Jane",
                last_name="Doe",
                honorific="Ms",
                start_page=3,
                end_page=5,
                check_date="2024-05-10",
                filename="789012_Doe_Jane_2024-05-10.pdf"
            )
        ]
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir)
            pdf_path = Path(temp_dir) / "test.pdf"
            pdf_path.touch()  # Create empty file
            
            with patch('src.pdf_processor.PdfWriter') as mock_writer:
                mock_writer_instance = Mock()
                mock_writer.return_value = mock_writer_instance
                
                output_files = self.processor.split_pdf(pdf_path, employees, output_dir)
                
                # Verify correct number of files created
                assert len(output_files) == 2
                
                # Verify filenames
                expected_files = [
                    "123456_Smith_John_2024-05-10.pdf",
                    "789012_Doe_Jane_2024-05-10.pdf"
                ]
                
                for expected_file in expected_files:
                    assert any(f.name == expected_file for f in output_files)


if __name__ == "__main__":
    pytest.main([__file__])

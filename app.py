"""
Streamlit web interface for the OCCC Payroll Splitter.
"""

import streamlit as st
import logging
from pathlib import Path
import tempfile
import shutil
from typing import List, Optional
import pandas as pd

from src.pdf_processor import PayrollProcessor, Employee
from src.preview import PreviewGenerator

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Page config
st.set_page_config(
    page_title="OCCC Payroll Splitter",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'employees' not in st.session_state:
    st.session_state.employees = []
if 'pdf_path' not in st.session_state:
    st.session_state.pdf_path = None
if 'processor' not in st.session_state:
    st.session_state.processor = None

def main():
    st.title("📄 OCCC Payroll Splitter")
    st.markdown("*Privacy-preserving tool for splitting payroll PDFs by employee*")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("📁 File Upload")
        uploaded_file = st.file_uploader(
            "Choose a payroll PDF file",
            type=['pdf'],
            help="Upload a multi-employee payroll history PDF"
        )
        
        st.header("⚙️ Detection Settings")
        min_separator_length = st.slider(
            "Minimum separator length",
            min_value=10,
            max_value=50,
            value=20,
            help="Minimum number of '=' characters to detect employee separator"
        )
        
        allow_same_page_split = st.checkbox(
            "Allow same-page splits",
            value=False,
            help="Allow multiple employees to start on the same page"
        )
        
        date_source = st.selectbox(
            "Date source for filenames",
            options=["chk", "today"],
            index=0,
            help="Use check date from PDF or today's date"
        )
        
        enable_ocr = st.checkbox(
            "Enable OCR fallback",
            value=False,
            help="⚠️ Requires Tesseract installation. Use only if text extraction fails."
        )
        
        if enable_ocr:
            st.warning("OCR fallback requires Tesseract to be installed on your system.")
    
    # Main content area
    if uploaded_file is not None:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            pdf_path = Path(tmp_file.name)
            st.session_state.pdf_path = pdf_path
        
        # Initialize processor with current settings
        processor = PayrollProcessor(
            min_separator_length=min_separator_length,
            allow_same_page_split=allow_same_page_split,
            date_source=date_source
        )
        st.session_state.processor = processor
        
        # Process PDF button
        if st.button("🔍 Analyze PDF", type="primary"):
            with st.spinner("Analyzing PDF and detecting employees..."):
                try:
                    # Extract text and detect employees
                    page_texts = processor.extract_page_texts(pdf_path)
                    employees = processor.detect_employees(page_texts)
                    st.session_state.employees = employees
                    
                    st.success(f"✅ Analysis complete! Found {len(employees)} employees across {len(page_texts)} pages.")
                    
                except Exception as e:
                    st.error(f"❌ Error analyzing PDF: {str(e)}")
                    logger.error(f"PDF analysis failed: {e}")
        
        # Display results if employees detected
        if st.session_state.employees:
            display_results(st.session_state.employees, st.session_state.pdf_path, st.session_state.processor)
    
    else:
        st.info("👆 Please upload a payroll PDF file to get started.")
    
    # Footer
    st.markdown("---")
    st.markdown("🔒 **Local-only processing** • No data leaves your machine")

def display_results(employees: List[Employee], pdf_path: Path, processor: PayrollProcessor):
    """Display analysis results and export options."""
    
    # Summary card
    st.header("📊 Analysis Summary")
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Employees", len(employees))
    with col2:
        total_pages = max(emp.end_page for emp in employees) + 1 if employees else 0
        st.metric("Total Pages", total_pages)
    with col3:
        avg_pages = sum(emp.end_page - emp.start_page + 1 for emp in employees) / len(employees)
        st.metric("Avg Pages/Employee", f"{avg_pages:.1f}")
    with col4:
        with_dates = sum(1 for emp in employees if emp.check_date)
        st.metric("With Check Dates", f"{with_dates}/{len(employees)}")
    
    # Employee table
    st.header("👥 Detected Employees")
    
    # Create DataFrame for display
    df_data = []
    for i, emp in enumerate(employees):
        df_data.append({
            "Select": True,
            "Row": i + 1,
            "Employee ID": emp.employee_id,
            "Full Name": emp.full_name,
            "First Page": emp.start_page + 1,
            "Last Page": emp.end_page + 1,
            "Page Count": emp.end_page - emp.start_page + 1,
            "Check Date": emp.check_date or "Not found",
            "Filename": emp.filename
        })
    
    df = pd.DataFrame(df_data)
    
    # Editable table for selection
    edited_df = st.data_editor(
        df,
        column_config={
            "Select": st.column_config.CheckboxColumn(
                "Select",
                help="Select employees to export",
                default=True,
            )
        },
        disabled=["Row", "Employee ID", "Full Name", "First Page", "Last Page", "Page Count", "Check Date", "Filename"],
        hide_index=True,
        use_container_width=True
    )
    
    # Preview section
    st.header("👁️ Preview")
    selected_row = st.selectbox(
        "Select employee to preview:",
        options=range(len(employees)),
        format_func=lambda x: f"{employees[x].full_name} (ID: {employees[x].employee_id})"
    )
    
    if selected_row is not None:
        employee = employees[selected_row]
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.subheader("Employee Details")
            st.write(f"**Name:** {employee.full_name}")
            st.write(f"**ID:** {employee.employee_id}")
            st.write(f"**Pages:** {employee.start_page + 1} - {employee.end_page + 1}")
            st.write(f"**Check Date:** {employee.check_date or 'Not found'}")
            st.write(f"**Filename:** {employee.filename}")
        
        with col2:
            st.subheader("Page Preview")
            preview_gen = PreviewGenerator()
            preview_images = preview_gen.generate_employee_preview(
                pdf_path, employee.start_page, employee.end_page
            )
            
            if preview_images:
                for i, img_bytes in enumerate(preview_images):
                    st.image(
                        img_bytes,
                        caption=f"Page {employee.start_page + i + 1}",
                        width=300
                    )
            else:
                st.info("Preview not available. Install pdf2image and poppler-utils for preview functionality.")
    
    # Export section
    st.header("📤 Export Options")
    
    selected_employees = [
        employees[i] for i, selected in enumerate(edited_df["Select"]) if selected
    ]
    
    if not selected_employees:
        st.warning("Please select at least one employee to export.")
        return
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📁 Export Selected as ZIP", type="primary"):
            export_as_zip(selected_employees, pdf_path, processor)
    
    with col2:
        if st.button("📄 Export Individual Files"):
            export_individual(selected_employees, pdf_path, processor)

def export_as_zip(employees: List[Employee], pdf_path: Path, processor: PayrollProcessor):
    """Export selected employees as a ZIP file."""
    with st.spinner(f"Creating ZIP file with {len(employees)} employees..."):
        try:
            # Create temporary output directory
            with tempfile.TemporaryDirectory() as temp_dir:
                output_dir = Path(temp_dir) / "employee_pdfs"
                
                # Split PDFs
                output_files = processor.split_pdf(pdf_path, employees, output_dir)
                
                # Create ZIP
                zip_path = Path(temp_dir) / "payroll_split.zip"
                processor.create_zip(output_files, zip_path)
                
                # Offer download
                with open(zip_path, 'rb') as zip_file:
                    st.download_button(
                        label="⬇️ Download ZIP File",
                        data=zip_file.read(),
                        file_name="payroll_split.zip",
                        mime="application/zip"
                    )
                
                st.success(f"✅ ZIP file created with {len(output_files)} employee PDFs!")
                
        except Exception as e:
            st.error(f"❌ Error creating ZIP: {str(e)}")
            logger.error(f"ZIP creation failed: {e}")

def export_individual(employees: List[Employee], pdf_path: Path, processor: PayrollProcessor):
    """Export individual employee files."""
    with st.spinner(f"Creating {len(employees)} individual PDF files..."):
        try:
            # Create temporary output directory
            with tempfile.TemporaryDirectory() as temp_dir:
                output_dir = Path(temp_dir) / "employee_pdfs"
                
                # Split PDFs
                output_files = processor.split_pdf(pdf_path, employees, output_dir)
                
                # Create download buttons for each file
                st.success(f"✅ Created {len(output_files)} PDF files!")
                
                for output_file in output_files:
                    with open(output_file, 'rb') as pdf_file:
                        st.download_button(
                            label=f"⬇️ {output_file.name}",
                            data=pdf_file.read(),
                            file_name=output_file.name,
                            mime="application/pdf"
                        )
                
        except Exception as e:
            st.error(f"❌ Error creating individual files: {str(e)}")
            logger.error(f"Individual file creation failed: {e}")

if __name__ == "__main__":
    main()

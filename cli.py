"""
Command-line interface for the OCCC Payroll Splitter.
"""

import typer
import logging
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from typing import Optional

from src.pdf_processor import PayrollProcessor

app = typer.Typer(help="OCCC Payroll Splitter - Split payroll PDFs by employee")
console = Console()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

@app.command()
def split(
    input_pdf: Path = typer.Argument(..., help="Input payroll PDF file"),
    outdir: Path = typer.Option("./output", "--outdir", "-o", help="Output directory for split PDFs"),
    zip_output: bool = typer.Option(True, "--zip/--no-zip", help="Create ZIP file with all outputs"),
    date_source: str = typer.Option("chk", "--date-source", help="Date source: chk, period, or today"),
    allow_same_page_split: bool = typer.Option(False, "--allow-same-page-split", help="Allow multiple employees per page"),
    min_separator_length: int = typer.Option(20, "--min-sep-length", help="Minimum separator length"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose logging")
):
    """Split a payroll PDF into individual employee files."""
    
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Validate input file
    if not input_pdf.exists():
        console.print(f"[red]Error: Input file {input_pdf} does not exist[/red]")
        raise typer.Exit(1)
    
    if not input_pdf.suffix.lower() == '.pdf':
        console.print(f"[red]Error: Input file must be a PDF[/red]")
        raise typer.Exit(1)
    
    console.print(f"[blue]Processing:[/blue] {input_pdf}")
    console.print(f"[blue]Output directory:[/blue] {outdir}")
    
    try:
        # Initialize processor
        processor = PayrollProcessor(
            min_separator_length=min_separator_length,
            allow_same_page_split=allow_same_page_split,
            date_source=date_source
        )
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            # Extract text
            task1 = progress.add_task("Extracting text from PDF...", total=None)
            page_texts = processor.extract_page_texts(input_pdf)
            progress.update(task1, completed=True)
            
            # Detect employees
            task2 = progress.add_task("Detecting employees...", total=None)
            employees = processor.detect_employees(page_texts)
            progress.update(task2, completed=True)
            
            if not employees:
                console.print("[yellow]Warning: No employees detected in PDF[/yellow]")
                raise typer.Exit(0)
            
            # Display summary table
            table = Table(title=f"Detected Employees ({len(employees)} found)")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Pages", style="yellow")
            table.add_column("Check Date", style="blue")
            table.add_column("Filename", style="magenta")
            
            for emp in employees:
                table.add_row(
                    emp.employee_id,
                    emp.full_name,
                    f"{emp.start_page + 1}-{emp.end_page + 1}",
                    emp.check_date or "Not found",
                    emp.filename
                )
            
            console.print(table)
            
            # Split PDFs
            task3 = progress.add_task("Splitting PDF files...", total=len(employees))
            output_files = processor.split_pdf(input_pdf, employees, outdir)
            progress.update(task3, completed=len(employees))
            
            console.print(f"[green]✅ Created {len(output_files)} employee PDF files[/green]")
            
            # Create ZIP if requested
            if zip_output:
                task4 = progress.add_task("Creating ZIP file...", total=None)
                zip_path = outdir / "payroll_split.zip"
                processor.create_zip(output_files, zip_path)
                progress.update(task4, completed=True)
                console.print(f"[green]✅ Created ZIP file: {zip_path}[/green]")
        
        # Final summary
        console.print("\n[bold green]Processing Complete![/bold green]")
        console.print(f"Output directory: {outdir}")
        console.print(f"Individual PDFs: {len(output_files)}")
        if zip_output:
            console.print(f"ZIP file: {outdir / 'payroll_split.zip'}")
        
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        logging.error(f"CLI processing failed: {e}")
        raise typer.Exit(1)

@app.command()
def info(
    input_pdf: Path = typer.Argument(..., help="Input payroll PDF file"),
    verbose: bool = typer.Option(False, "--verbose", "-v", help="Enable verbose output")
):
    """Display information about a payroll PDF without splitting."""
    
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    if not input_pdf.exists():
        console.print(f"[red]Error: Input file {input_pdf} does not exist[/red]")
        raise typer.Exit(1)
    
    try:
        processor = PayrollProcessor()
        
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            
            task = progress.add_task("Analyzing PDF...", total=None)
            page_texts = processor.extract_page_texts(input_pdf)
            employees = processor.detect_employees(page_texts)
            progress.update(task, completed=True)
        
        # Display info
        console.print(f"[blue]File:[/blue] {input_pdf}")
        console.print(f"[blue]Total pages:[/blue] {len(page_texts)}")
        console.print(f"[blue]Detected employees:[/blue] {len(employees)}")
        
        if employees:
            table = Table(title="Employee Summary")
            table.add_column("ID", style="cyan")
            table.add_column("Name", style="green")
            table.add_column("Pages", style="yellow")
            table.add_column("Check Date", style="blue")
            
            for emp in employees:
                table.add_row(
                    emp.employee_id,
                    emp.full_name,
                    f"{emp.start_page + 1}-{emp.end_page + 1} ({emp.end_page - emp.start_page + 1})",
                    emp.check_date or "Not found"
                )
            
            console.print(table)
        
    except Exception as e:
        console.print(f"[red]Error: {str(e)}[/red]")
        raise typer.Exit(1)

if __name__ == "__main__":
    app()

# OCCC Payroll Splitter

A privacy-preserving tool for splitting multi-employee payroll PDFs into individual employee files. Designed for payroll managers who need to distribute payroll history reports while maintaining data privacy and security.

## Features

- **Privacy-First**: All processing happens locally - no data leaves your machine
- **Dual Interface**: Web UI for non-technical users, CLI for batch processing
- **Robust Detection**: Uses regex patterns to reliably identify employee sections
- **Flexible Output**: Individual PDFs or ZIP archives with consistent naming
- **Large Scale**: Handles up to 1,500+ employees efficiently
- **Preview Support**: Thumbnail previews of employee sections (optional)

## Quick Start

### Installation

\`\`\`bash
# Clone or download the project
git clone <repository-url>
cd payroll-splitter

# Install dependencies
make install

# Or manually:
pip install -r requirements.txt
\`\`\`

### Web Interface

\`\`\`bash
# Start the Streamlit web app
make run-web
# Or: streamlit run app.py

# Open http://localhost:8501 in your browser
\`\`\`

### Command Line

\`\`\`bash
# Split a payroll PDF
python cli.py split payroll.pdf --outdir ./output --zip

# Get PDF info without splitting
python cli.py info payroll.pdf

# See all options
python cli.py split --help
\`\`\`

## How It Works

### Employee Detection

The tool identifies employee sections using these patterns:

1. **Separator Line**: 20+ consecutive `=` characters
2. **Employee Header**: Line containing name and `ID: <digits>`
   - Supports honorifics: Mr., Ms., Mrs., Dr., Prof.
   - Handles complex names with hyphens, apostrophes, middle initials
3. **Check Date**: Extracts `Chk/Adv Date: MM/DD/YY` for filename dating

### File Naming

Generated filenames follow the pattern: `ID_Last_First_YYYY-MM-DD.pdf`

Examples:
- `0167356_Wicker_Angela_2024-05-10.pdf`
- `0123456_Smith_John_2024-05-15.pdf`

### Multi-Page Support

Employees spanning multiple pages are handled automatically. Each employee's section includes all pages from their separator line until the next employee's separator.

## Configuration Options

### Web Interface Settings

- **Minimum separator length**: Adjust sensitivity for `====` detection
- **Same-page splits**: Allow multiple employees starting on one page
- **Date source**: Use check date from PDF or today's date
- **OCR fallback**: Enable for PDFs with poor text extraction (requires Tesseract)

### CLI Options

\`\`\`bash
python cli.py split input.pdf \
  --outdir ./output \
  --zip \
  --date-source chk \
  --min-sep-length 20 \
  --allow-same-page-split false \
  --verbose
\`\`\`

## Dependencies

### Core Requirements
- Python 3.11+
- `streamlit` - Web interface
- `pypdf` - PDF manipulation
- `pdfminer.six` - Text extraction
- `typer` - CLI interface
- `rich` - CLI formatting

### Optional (for previews)
- `pdf2image` - Thumbnail generation
- `pytesseract` - OCR fallback
- `pillow` - Image processing

### System Dependencies (for previews/OCR)
\`\`\`bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr poppler-utils

# macOS
brew install tesseract poppler

# Windows
# Download and install Tesseract and Poppler binaries
\`\`\`

## Docker Usage

\`\`\`bash
# Build image
make docker-build

# Run with volume mount for data
make docker-run

# Or manually:
docker run -p 8501:8501 -v $(pwd)/data:/app/data payroll-splitter
\`\`\`

## Development

\`\`\`bash
# Install dev dependencies
make dev

# Format code
make format

# Run tests
make test

# Clean build artifacts
make clean
\`\`\`

## Troubleshooting

### Common Issues

1. **No employees detected**
   - Check separator pattern (adjust minimum length)
   - Verify PDF contains text (not scanned images)
   - Enable verbose logging to see detection attempts

2. **Preview not working**
   - Install optional dependencies: `pip install pdf2image pillow`
   - Install system dependencies (Tesseract, Poppler)

3. **Memory issues with large files**
   - Process in smaller batches
   - Disable preview generation
   - Increase system memory

### Logging

Enable verbose logging for debugging:

\`\`\`bash
# CLI
python cli.py split input.pdf --verbose

# Web interface
# Check browser console and terminal output
\`\`\`

## Security & Privacy

- **Local Processing**: No network calls, all data stays on your machine
- **Temporary Files**: Automatically cleaned up after processing
- **No Data Storage**: Tool doesn't save or cache any payroll data
- **PII Safe**: Designed specifically for handling sensitive payroll information

## License

[Add your license information here]

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review logs for error details
3. Open an issue with sample (anonymized) data if possible

---

**Note**: This tool is designed for legitimate payroll management use cases. Always ensure you have proper authorization before processing payroll documents.

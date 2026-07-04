from pypdf import PdfReader

def load_pdf():

    reader = PdfReader("brochure.pdf")

    text = ""

    for page in reader.pages:
        text += page.extract_text()

    return text
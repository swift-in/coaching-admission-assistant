from pdf_loader import load_pdf

brochure_text = load_pdf()

def search_brochure(question):

    words = question.lower().split()

    matches = []

    for line in brochure_text.split("\n"):

        line_lower = line.lower()

        if any(word in line_lower for word in words):
            matches.append(line)

    return "\n".join(matches[:20])
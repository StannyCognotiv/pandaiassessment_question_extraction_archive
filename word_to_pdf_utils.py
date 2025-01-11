import os
from subprocess import run


def word_to_pdf_linux(word_path: str, output_folder: str, pdf_name: str):
    """
    Convert a Word document to PDF using LibreOffice.

    Args:
        word_path (str): The path to the input Word document.
        output_folder (str): The folder where the output PDF will be saved.
        pdf_name (str): The desired name of the output PDF file.

    Returns:
        None
    """
    # Check output folder exist
    os.makedirs(output_folder, exist_ok=True)
    pdf_path = os.path.join(output_folder, pdf_name)
    output_dir = os.path.dirname(pdf_path)

    # Convert Word file
    command = [
        "libreoffice",
        "--headless",
        "--convert-to",
        "pdf",
        "--outdir",
        output_dir,
        word_path,
    ]
    run(command, check=True)


def rename_converted_word_file(word_path: str, output_folder: str, pdf_name: str):
    """
    Rename the converted PDF file to the desired filename.

    Args:
        word_path (str): The path to the input Word document.
        output_folder (str): The folder where the output PDF will be saved.
        pdf_name (str): The desired name of the output PDF file. If pdf_name = 'temp.pdf', the file will not be renamed.

    Returns:
        str: The path to the generated PDF file.
    """
    # Rename converted file
    base_name = os.path.splitext(os.path.basename(word_path))[0]
    generated_pdf_path = os.path.join(output_folder, f"{base_name}.pdf")
    if pdf_name != "temp.pdf":
        pdf_path = os.path.join(output_folder, pdf_name)
        os.rename(generated_pdf_path, pdf_path)
        generated_pdf_path = pdf_path

    return generated_pdf_path


def process_word_to_pdf(word_path: str, output_folder: str, pdf_name: str = "temp.pdf"):
    """
    Convert a Word document to PDF using LibreOffice and rename the converted PDF to the desired filename.

    Args:
        word_path (str): The path to the input Word document.
        output_folder (str): The folder where the output PDF will be saved.
        pdf_name (str, optional): The desired name of the output PDF file. Defaults to "temp.pdf", and the file will be renamed if not specified.

    Returns:
        str: The path to the generated PDF file.
    """
    # Convert Word document to PDF
    word_to_pdf_linux(word_path, output_folder, pdf_name)

    # Rename converted PDF document to desired name
    generated_pdf_path = rename_converted_word_file(word_path, output_folder, pdf_name)

    return generated_pdf_path

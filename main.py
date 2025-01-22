from fastapi import FastAPI
from pydantic import BaseModel
import boto3
from dotenv import load_dotenv
import logging
import os

from question_extraction_utils import (
    extract_questions_from_pdf,
    parse_questions_from_json,
)
from word_to_pdf_utils import process_word_to_pdf

load_dotenv()
logging.basicConfig(level=logging.INFO)

TMP_DOCX_PATH = "temp.docx"
TMP_PDF_PATH = "temp.pdf"


s3 = boto3.resource(
    service_name="s3",
    region_name="ap-southeast-1",
    aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY"),
)
bucket_name = os.getenv("S3_BUCKET_NAME_PA")

app = FastAPI()
log = logging.getLogger("PandaiAssessment")


class WordToPdfRequest(BaseModel):
    s3_word_url: str


class ExtractQuestionsRequest(BaseModel):
    pdf_name: str


def generate_pdf_object_key(original_filename: str) -> str:
    # Generate a key with a timestamp
    import datetime

    timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    base_name = original_filename.rsplit(".", 1)[0]
    return f"{base_name}_{timestamp}.pdf"


@app.post("/convert_from_word_to_pdf/")
def convert_from_word_to_pdf(request: WordToPdfRequest):
    log.info(f"Converting Word to PDF: {request.s3_word_url}")

    original_filename = request.s3_word_url.split("/")[-1]

    # Generate a unique PDF object key
    pdf_object_key = generate_pdf_object_key(original_filename)

    s3.Bucket(bucket_name).download_file(original_filename, TMP_DOCX_PATH)
    log.info("Downloaded Word file from S3")

    output_path = process_word_to_pdf(TMP_DOCX_PATH, "output", TMP_PDF_PATH)
    log.info("Word file successfully converted to PDF, uploading to S3.")

    s3.Bucket(bucket_name).upload_file(output_path, pdf_object_key)
    log.info("PDF successfully uploaded to S3.")

    presigned_url = s3.meta.client.generate_presigned_url(
        ClientMethod="get_object",
        Params={"Bucket": bucket_name, "Key": pdf_object_key},
        ExpiresIn=3600,  # URL expires in 1 hour
    )

    os.remove("temp.docx")  # Cleanup temp.docx

    return {"pdf_object_key": pdf_object_key, "presigned_url": presigned_url}


@app.post("/extract_questions_from_pdf/")
def extract_questions(request: ExtractQuestionsRequest):
    try:
        log.info(f"===> Extracting questions from PDF: {request.pdf_name}")

        pdf_filename = request.pdf_name.split("/")[-1]

        s3.Bucket(bucket_name).download_file(pdf_filename, TMP_PDF_PATH)
        log.info("===> Downloaded PDF file from S3. Converting...")

        questions = extract_questions_from_pdf(TMP_PDF_PATH)

        log.info("===> Questions extracted successfully.")

        os.remove(TMP_PDF_PATH)

        log.info("===> Parsing OpenAI response: " + questions)

        questions_parsed = parse_questions_from_json(questions)

        return {
            "message": "Questions extracted successfully.",
            "questions": questions_parsed,
        }
    except Exception as e:
        log.error(f"Error extracting questions: {e}")
        return {"message": "Error extracting questions."}

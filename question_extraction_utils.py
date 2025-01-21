from datetime import datetime
import os
from PIL import Image
from dotenv import load_dotenv

import openai
import pdf2image
import logging
import base64
import json
import io

load_dotenv()

log = logging.getLogger("PandaiAssessment")


def resize_image(image, new_width=794, new_height=1122):
    """
    Resize an image to the given width and height.

    Args:
        image: The image to be resized. Must be a PIL Image object.
        new_width: The desired width of the image. Defaults to 794.
        new_height: The desired height of the image. Defaults to 1122.

    Returns:
        The resized image, as a PIL Image object.
    """
    return image.resize((new_width, new_height), Image.LANCZOS)


def extract_and_resize_pages(file, resize_width=None, resize_height=None):
    """
    Extracts pages from a PDF file and resizes them to a specified width and height.

    Parameters:
        file (file): The PDF file to extract pages from.
        resize_width (int): The width to resize the pages to. If not specified or None, the pages will not be resized.
        resize_height (int): The height to resize the pages to. If not specified or None, the pages will not be resized.

    Returns:
        list: A list of resized page images.
    """
    resized_pages = []
    for image in file:
        # Resize and encode image
        if resize_width is None or resize_height is None:
            resized_image = resize_image(image)
        else:
            resized_image = resize_image(image, resize_width, resize_height)

        resized_pages.append(resized_image)

    return resized_pages


def pil_to_base64(pil_image, image_format="JPEG"):
    """
    Convert a PIL Image object to a base64-encoded string.

    Parameters:
    pil_image (PIL.Image): PIL Image object to encode
    image_format (str): Format of the image (default is JPEG)

    Returns:
    str: Base64 encoded string of the image
    """
    # Create a BytesIO object
    buffered = io.BytesIO()

    # Save the image to the buffer in the specified format
    pil_image.save(buffered, format=image_format)

    # Get the byte data from the buffer
    img_byte = buffered.getvalue()

    # Encode the bytes to base64
    base64_encoded = base64.b64encode(img_byte).decode("utf-8")

    return base64_encoded


def generate_question_extraction_message(all_pages, education_level):
    """
    Processes a PDF file to extract pages and figures. It then a message with instructions for figure attribution.

    Args:
        file (list): A list of images representing document pages.
        detection_model: A model used to detect layout elements like figures and tables in the images.
        question_list (list): A list of question identifiers used for associating figures with questions.

    Returns:
        tuple: A tuple containing:
            - full_message (list): A structured message containing encoded images and text instructions.
            - all_main_pages (list): A list of resized full-page images.
            - all_extracted_figures (list): A list of extracted figure images.
    """

    text_message = f"""You are an experienced teacher with 30 years experience in education. \
You have extensive knowledge in setting questions for students. \
Your job here is to extract question components from the images. Below are details for the task:

- "qn_id", "qn_body", "supp_info", "mcq_options", "option_answer", "text_answer": Do NOT paraphrase, \
ensure that wordings are exactly the same as provided in the text below, your job is to extract. This is very important!\
- "qn_id": Extract if provided (i.e. question number, letter, name, etc). Otherwise, leave blank.
- "supp_info": Provide additional information that are provided for the question. (i.e. quotations and citations). Note: Do NOT include table datas
- "option_answer": Answer for MCQ or True/False question.
- "text_answer": Answer for short or long answer question. Do not include comments that are not part of the correct answer.
- "qn_type": "MCQ", "True/False", "Short Answer", or "Long Answer".
- "qn_difficulty", "qn_testing", "subject", "topic": Provide your best evaluation as an experienced educator.
- "qn_difficulty": Low, Medium, High. Judged this base on {education_level} level.
- "qn_testing": Question Test type, choose from: Knowledge Recall -  Retrieving previously learned information, \
Knowledge Application - Using learnt information to solve real-world problems, \
Knowledge Generation - using learn information to creating new insights or information.
- "subject", "topic": Subject and topic of the question. Do not make it too specialized, \
think of how the question is classified in {education_level} syllabus. \
Provide your response in the same language as the question.
- Math Equations: For ALL math formulas (including equations, fractions, etc), rewrite them as inline LaTeX equations. \
It is important to format with $ signs at the start and end of the equation, this is VERY important. \
Examples: $13x + 8y \\\\geq 23$, $\\frac{{1}}{{8}}$, $20\\\\sqrt{{3}}N$ \
Remember to enclose LaTeX equations with (S) signs and do not use any other delimiters or additional characters.\
- Be extremely careful and meticulous when doing this task.


# Instruction
Format your response in JSON format. Do NOT include ANY other text.
[
    {{
        "qn_id": <Question ID>,
        "qn_body": <Question Body>,
        "supp_info": <Supplementary Info for Question>,
        "mcq_options": {{<Choice>: <Choice Description>,  ...}},
        "option_answer": <Letter for MCQ or "T" or "F" for True/False Question>,
        "text_answer": [<Possible Answer 1>, <Possible Answer 2>, ...],
        "qn_type": <MCQ or Short Answer>,
        "qn_difficulty": <Low, Medium, High>,
        "qn_testing": <Knowledge Recall, Knowledge Application, Knowledge Generation>,
        "subject": <Question Subject (in the same language as the questions)>,
        "topic": <Question Topic>
    }}
]

# Below are images of full pages
"""

    full_message = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": text_message,
                },
            ],
        },
    ]

    for page in all_pages:
        encoded_page = pil_to_base64(page)

        # Add new image to AI message
        full_message[0]["content"].append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{encoded_page}"},
            }
        )

    return full_message


def ask_openai(full_message, model="gpt-4o-2024-08-06"):
    """
    Asks the OpenAI chat model a question

    Parameters
    ----------
    full_message : list
        A list of messages to send to the AI model. The last message in the list
        should be the question.

    model : str, optional
        The name of the OpenAI model to use. Defaults to "gpt-4o-2024-08-06".

    Returns
    -------
    response : openai.ChatCompletionResponse
        The response from the AI model.
    """

    # Initialize the client
    client = openai.OpenAI()
    os.environ["OPENAI_API_KEY"] = os.environ.get("OPENAI_API_KEY")

    # Call AI Model
    response = client.chat.completions.create(
        model=model, messages=full_message, temperature=0
    )

    # Extract response message and token usage
    response_message = response.choices[0].message.content
    token_usage_dict = {}
    token_usage_dict["prompt_tokens"] = response.usage.prompt_tokens
    token_usage_dict["completion_tokens"] = response.usage.completion_tokens
    token_usage_dict["total_tokens"] = response.usage.total_tokens

    return response_message, token_usage_dict


def question_extraction(all_pages, education_level):
    """
    Extracts questions from a given set of pages based on the specified education level.

    Parameters:
    all_pages (list): A list of pages to extract questions from.
    education_level (str): The education level to tailor the questions to.

    Returns:
    tuple: A tuple containing the response message from the Open AI LLM and the token usage.
    """

    # Prepare message to send to Open AI LLM
    full_message = generate_question_extraction_message(all_pages, education_level)

    # Process information using Open AI LLM
    log.info("===> Promping OpenAI LLM for question extraction")
    response_message, token_usage = ask_openai(full_message)
    log.info("===> Question extraction completed")

    return response_message, token_usage


def extract_questions_from_pdf(filename: str):
    image_files = pdf2image.convert_from_path(filename)
    response_message, token_usage = question_extraction(image_files, "Secondary")
    return response_message


def parse_questions_from_json(question_dct):
    """
    Parse the extracted questions from JSON format to a list of dictionaries.

    Parameters:
        questions_json (str): The extracted questions in JSON format.

    Returns:
        list: A list of dictionaries representing the extracted questions.
    """
    question_dct = question_dct.lstrip("```json").rstrip("```")
    parsed_questions = json.loads(question_dct)

    return parsed_questions

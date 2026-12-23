import os
from dotenv import load_dotenv
load_dotenv()
import base64
import glob

import pymysql
from pydantic import BaseModel, Field
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableLambda

IMAGE_FOLDER = "./Invoice_Image"

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

TIDB_HOST = os.getenv("TIDB_HOST", "your-tidb-host")
TIDB_PORT = int(os.getenv("TIDB_PORT", "4000"))
TIDB_USER = os.getenv("TIDB_USER", "your-tidb-user")
TIDB_PASSWORD = os.getenv("TIDB_PASSWORD", "")
TIDB_DATABASE = os.getenv("TIDB_DATABASE", "Invoice_Data")
TIDB_TABLE = os.getenv("TIDB_TABLE", "Invoices")


class InvoiceData(BaseModel):
    invoice_number: str = Field(description="Invoice number as printed on the invoice")
    customer_name: str = Field(description="Name of the customer / bill to party")
    invoice_date: str = Field(description="Invoice date as printed on the invoice")
    customer_address: str = Field(description="Customer / bill to address")
    invoice_amount: str = Field(description="Total invoice amount, including currency symbol if shown")


# Runnable 1: turn a PDF or image path into a Gemini-ready message
def build_message(file_path: str):
    with open(file_path, "rb") as f:
        file_b64 = base64.b64encode(f.read()).decode("utf-8")

    ext = file_path.lower()
    if ext.endswith(".pdf"):
        mime_type = "application/pdf"
    elif ext.endswith(".png"):
        mime_type = "image/png"
    else:
        mime_type = "image/jpeg"

    return [HumanMessage(content=[
        {"type": "text", "text": "Extract the invoice details from this document."},
        {"type": "image_url", "image_url": f"data:{mime_type};base64,{file_b64}"},
    ])]


to_message = RunnableLambda(build_message)

# Runnable 2: Gemini model that returns a structured InvoiceData object
llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", google_api_key=GOOGLE_API_KEY)
extractor = llm.with_structured_output(InvoiceData)


# Runnable 3: insert extracted InvoiceData into TiDB Cloud
def save_to_tidb(data: InvoiceData, file_name: str):
    conn = pymysql.connect(
        host=TIDB_HOST,
        port=TIDB_PORT,
        user=TIDB_USER,
        password=TIDB_PASSWORD,
        database=TIDB_DATABASE,
        ssl_verify_cert=True,
        ssl_verify_identity=True,
        ssl_ca="/etc/ssl/cert.pem",
    )
    try:
        with conn.cursor() as cursor:
            sql = f"""
                INSERT INTO {TIDB_TABLE}
                (invoice_number, customer_name, invoice_date, customer_address, invoice_amount, source_file)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(sql, (
                data.invoice_number,
                data.customer_name,
                data.invoice_date,
                data.customer_address,
                data.invoice_amount,
                file_name,
            ))
        conn.commit()
    finally:
        conn.close()
    return data


# Chain Runnables 1 & 2, then loop over all files in ./Invoice_Image
invoice_chain = to_message | extractor

image_paths = (
    glob.glob(os.path.join(IMAGE_FOLDER, "*.jpg"))
    + glob.glob(os.path.join(IMAGE_FOLDER, "*.jpeg"))
    + glob.glob(os.path.join(IMAGE_FOLDER, "*.png"))
    + glob.glob(os.path.join(IMAGE_FOLDER, "*.pdf"))
)

print(f"Found {len(image_paths)} invoice file(s).")

for path in image_paths:
    file_name = os.path.basename(path)
    try:
        data = invoice_chain.invoke(path)  # file path -> InvoiceData
        save_to_tidb(data, file_name)
        print(f"Saved: {file_name} -> {data.invoice_number}")
    except Exception as e:
        print(f"Failed on {file_name}: {e}")

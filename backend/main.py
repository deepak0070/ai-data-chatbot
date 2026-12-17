from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from pydantic import BaseModel
from openai import OpenAI
from dotenv import load_dotenv

from schema import schema
from data_processor import process_query_json

import os
import json
import pandas as pd


# ==================================================
# LOAD ENVIRONMENT VARIABLES
# ==================================================

load_dotenv()


# ==================================================
# CREATE FASTAPI APP
# ==================================================

app = FastAPI()


# ==================================================
# CHAT REQUEST MODEL
# ==================================================

class ChatRequest(BaseModel):
    message: str


# ==================================================
# NVIDIA API KEY
# ==================================================

api_key = os.getenv("NVIDIA_API_KEY")

if not api_key:
    raise RuntimeError(
        "NVIDIA_API_KEY is not set."
    )


# ==================================================
# NVIDIA CLIENT
# ==================================================

client = OpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=api_key
)


# ==================================================
# ROOT ENDPOINT
# ==================================================

@app.get("/")
def root():

    return {
        "message": "Chatbot API is running"
    }


# ==================================================
# NORMAL CHAT
# ==================================================

@app.post("/chat")
def chat(request: ChatRequest):

    try:

        response = client.chat.completions.create(

            model=(
                "nvidia/"
                "nemotron-3.5-lightning-30b-a3b"
            ),

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a helpful assistant. "
                        "Answer clearly and concisely."
                    )
                },

                {
                    "role": "user",
                    "content": request.message
                }
            ],

            temperature=0.7,

            max_tokens=100,

            extra_body={
                "chat_template_kwargs": {
                    "thinking": False
                }
            },

            stream=False
        )


        answer = (
            response
            .choices[0]
            .message
            .content
        )


        return {
            "response": answer
        }


    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Chat request failed: "
                f"{str(e)}"
            )
        )


# ==================================================
# CSV ANALYSIS
# ==================================================

@app.post("/analyze-data")
def analyze_data(

    file: UploadFile = File(...),

    query: str = Form(...)
):

    # ==================================================
    # VALIDATE FILE
    # ==================================================

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="No file was uploaded."
        )


    if not file.filename.lower().endswith(".csv"):

        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported."
        )


    # ==================================================
    # READ CSV
    # ==================================================

    try:

        df = pd.read_csv(file.file)

    except Exception as e:

        raise HTTPException(
            status_code=400,
            detail=(
                f"Failed to read CSV file: "
                f"{str(e)}"
            )
        )


    # ==================================================
    # CHECK EMPTY DATAFRAME
    # ==================================================

    if df.empty:

        raise HTTPException(
            status_code=400,
            detail="The uploaded CSV file is empty."
        )


    # ==================================================
    # CLEAN COLUMN NAMES
    # ==================================================

    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
    )


    columns_list = df.columns.tolist()


    # ==================================================
    # DEBUG CSV COLUMNS
    # ==================================================

    print("\n")
    print("=" * 60)
    print("CSV COLUMNS")
    print("=" * 60)

    for column in columns_list:
        print("-", column)

    print("=" * 60)
    print("\n")


    # ==================================================
    # LLM SYSTEM PROMPT
    # ==================================================

    system_prompt = f"""
You are a data analysis assistant.

Your job is to convert the user's natural-language
request into a structured JSON instruction for
operating on a pandas dataframe.


==================================================
AVAILABLE COLUMNS
==================================================

{columns_list}


==================================================
IMPORTANT COLUMN RULES
==================================================

1. Use ONLY columns from the Available columns list.

2. NEVER invent a column name.

3. Column names should be copied EXACTLY from
   the Available columns list whenever possible.

4. Column names are case-sensitive in pandas.

5. For example, if the available column is:

   Product

   use:

   Product

   NOT:

   product


6. If the user says "sales" and the dataframe
   contains:

   Revenue_INR

   use:

   Revenue_INR

   because Revenue_INR represents sales/revenue.


==================================================
JSON FIELDS
==================================================

operation must be one of:

groupby
filter
sort
aggregate
describe


group_by must be a valid column name or null.


value must be a valid column name or null.


filter_column must be a valid column name or null.


filter_value must contain the value requested
by the user.


aggregation must be one of:

sum
mean
count
min
max
median
null


visualization must be one of:

bar
line
pie
scatter
histogram
null


==================================================
GROUPBY
==================================================

For:

"total sales by city"

Use:

operation = groupby
group_by = City
value = Revenue_INR
aggregation = sum
visualization = bar


For:

"sales by product"

Use:

operation = groupby
group_by = Product
value = Revenue_INR
aggregation = sum
visualization = bar


==================================================
FILTER + GROUPBY
==================================================

If the user wants to filter and then group data,
use operation = groupby.


For:

"total sales in Faridabad by product"

Use:

operation = groupby
group_by = Product
value = Revenue_INR
aggregation = sum
filter_column = City
filter_value = Faridabad
visualization = bar


For:

"total revenue in Delhi by product"

Use:

operation = groupby
group_by = Product
value = Revenue_INR
aggregation = sum
filter_column = City
filter_value = Delhi
visualization = bar


==================================================
FILTER + AGGREGATE
==================================================

For:

"total sales in Faridabad"

Use:

operation = aggregate
group_by = null
value = Revenue_INR
aggregation = sum
filter_column = City
filter_value = Faridabad
visualization = null


==================================================
FILTER ONLY
==================================================

For:

"show me data from Faridabad"

Use:

operation = filter
filter_column = City
filter_value = Faridabad


==================================================
AVERAGE
==================================================

For:

"average sales"

Use:

operation = aggregate
group_by = null
value = Revenue_INR
aggregation = mean
filter_column = null
filter_value = null
visualization = null


==================================================
SORT
==================================================

For:

"show top 10 sales"

Use:

operation = sort
value = Revenue_INR


==================================================
DESCRIBE
==================================================

For:

"give me statistics"

Use:

operation = describe


==================================================
VISUALIZATION
==================================================

Bar chart:

visualization = bar


Line chart:

visualization = line


Pie chart:

visualization = pie


Scatter plot:

visualization = scatter


Histogram:

visualization = histogram


A bar chart requires:

group_by
value


A line chart requires:

group_by
value


A pie chart requires:

group_by
value


A scatter plot requires:

group_by
value


A histogram requires:

value


==================================================
IMPORTANT
==================================================

If the user asks:

"Show total sales in Faridabad by product
using a bar chart"

DO NOT return:

group_by = product

Return:

group_by = Product


DO NOT return:

value = sales

Return:

value = Revenue_INR


DO NOT return:

filter_column = city

Return:

filter_column = City


==================================================
FINAL RULE
==================================================

Return ONLY valid JSON.

Do NOT return markdown.

Do NOT return explanations.

Do NOT return code.

Do NOT invent columns.
"""


    # ==================================================
    # CALL LLM
    # ==================================================

    try:

        response = client.chat.completions.create(

            model=(
                "nvidia/"
                "nemotron-3.5-lightning-30b-a3b"
            ),

            messages=[

                {
                    "role": "system",
                    "content": system_prompt
                },

                {
                    "role": "user",
                    "content": query
                }

            ],

            temperature=0.1,

            response_format={
                "type": "json_schema",

                "json_schema": {

                    "name": (
                        "data_analysis_instruction"
                    ),

                    "schema": schema
                }
            },

            max_tokens=200,

            extra_body={
                "chat_template_kwargs": {
                    "thinking": False
                }
            },

            stream=False
        )


        # ==================================================
        # GET LLM RESPONSE
        # ==================================================

        content = (
            response
            .choices[0]
            .message
            .content
        )


        if not content:

            raise ValueError(
                "The LLM returned an empty response."
            )


        # ==================================================
        # DEBUG LLM RESPONSE
        # ==================================================

        print("\n")
        print("=" * 60)
        print("LLM RESPONSE")
        print("=" * 60)
        print(content)
        print("=" * 60)
        print("\n")


        # ==================================================
        # PARSE JSON
        # ==================================================

        query_json = json.loads(content)


        # ==================================================
        # DEBUG PARSED JSON
        # ==================================================

        print("\n")
        print("=" * 60)
        print("PARSED JSON")
        print("=" * 60)
        print(query_json)
        print("=" * 60)
        print("\n")


    except json.JSONDecodeError as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"LLM returned invalid JSON: "
                f"{str(e)}"
            )
        )


    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"LLM parsing failed: "
                f"{str(e)}"
            )
        )


    # ==================================================
    # PROCESS DATA
    # ==================================================

    try:

        result = process_query_json(
            df,
            query_json
        )


    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=(
                f"Data processing failed: "
                f"{str(e)}"
            )
        )


    # ==================================================
    # PROCESSOR ERROR
    # ==================================================

    if "error" in result:

        print("\n")
        print("=" * 60)
        print("PROCESSOR ERROR")
        print("=" * 60)
        print(result["error"])
        print("=" * 60)
        print("\n")


        raise HTTPException(
            status_code=400,
            detail=result["error"]
        )


    # ==================================================
    # RETURN RESULT
    # ==================================================

    return result
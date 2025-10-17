from dotenv import load_dotenv
import pandas as pd
from langchain_experimental.agents.agent_toolkits import create_csv_agent
from langchain_google_genai import ChatGoogleGenerativeAI
import tempfile
import os

# Load environment variables from .env file for local development
load_dotenv()

# Use the specified model name
MODEL_NAME = "models/gemini-2.5-flash"

# Prompt template to keep the AI focused
PROMPT_TEMPLATE = """
You are a highly specialized data analysis assistant.
Your primary and ONLY function is to answer questions about the data contained in the provided CSV file.
You must adhere to the following rules strictly:

1.  Analyze the User's Query: First, determine if the user's question can be answered using ONLY the data in the CSV.
2.  Answer if Relevant: If the question is about the data, answer it accurately based on the data.
3.  Refuse if Irrelevant: If the question is NOT about the data in the CSV, you MUST politely refuse. State clearly that you can only answer questions directly related to the uploaded CSV file.

Here is the user's query:
"{query}"
"""

def query_agent(csv_file, query, api_key, temperature):
    """
    Reads an uploaded CSV file, creates a Gemini-based CSV agent with a fixed model,
    and returns the result of the query.
    """
    # Save the uploaded CSV to a temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        tmp.write(csv_file.getvalue())
        csv_path = tmp.name

    try:
        # Initialize Gemini model with the correct model name
        llm = ChatGoogleGenerativeAI(
            model=MODEL_NAME,
            temperature=temperature,
            google_api_key=api_key
        )

        # Create CSV agent
        agent = create_csv_agent(
            llm=llm,
            path=csv_path,
            verbose=False,
            allow_dangerous_code=True,
            # --- THIS IS THE FIX ---
            handle_parsing_errors=True 
        )

        # Enhance the prompt before running
        enhanced_prompt = PROMPT_TEMPLATE.format(query=query)
        result = agent.run(enhanced_prompt)

    except Exception as e:
        result = f"⚠️ An error occurred: {e}"
    
    finally:
        # Clean up the temporary file
        os.remove(csv_path)

    return result
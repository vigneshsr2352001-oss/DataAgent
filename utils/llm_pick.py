from langchain_groq import ChatGroq
from dotenv import load_dotenv

load_dotenv()


def pick_llm(level: str):
    level = level.lower()
    if level == "low":
        return ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    if level == "medium":
        return ChatGroq(model="qwen/qwen3.8-27b", temperature=0)
    if level == "high":
        return ChatGroq(model="openai/gpt-oss-120b", temperature=0)
    if level == "react":
        return ChatGroq(model="openai/gpt-oss-20b", temperature=0)
    raise ValueError("Invalid Level. Choose from 'low', 'medium', 'high', or 'reAct'.")


if __name__ == "__main__":
    llm_object = pick_llm("low")
    response = llm_object.invoke("What is the capital of France?")
    print(response)

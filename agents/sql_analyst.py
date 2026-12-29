
import os, sys, re

from langchain.messages import HumanMessage,AIMessage
from langgraph.graph import StateGraph, START, END
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/.."))
from utils.llm_pick import pick_llm
from Models.schema import AgentSchema , JudgeSchema
from utils.database import DatabaseUtil
from langchain.tools import tool


# AI AGENT CODE

def currate_question(state: AgentSchema) -> AgentSchema: # Entire state is returned in this architecture
    # Implement the logic to curate the question based on the state
    user_question = state.user_question  # Pydantic Model object
    print(f"[curate_ques] User question: {user_question}")
    llm = pick_llm("low")
    response = llm.invoke(f"Curate the following question: {user_question}").content
    print(f"[curate_ques] Curated question: {response}")
    state.curated_ques = response
    state.messages = state.messages + [HumanMessage(content = f"{response}")]
    return state


def prompt_query_context(state: AgentSchema) -> AgentSchema: 
    # Entire state is returned in this architecture
    curated_ques = state.curated_ques  # Pydantic Model object
    conn_details = {"host": os.environ.get("HOST", "localhost"),
        "port": int(os.environ.get("PORT", 3306)),
        "user": os.environ.get("USER"),
        "password": os.environ.get("PASSWORD"),
        "database": os.environ.get("DATABASE")}
    obj = DatabaseUtil(conn_details)
    schema_info = obj.schema_details(conn_details["database"])
    print(f"[prompt_query_context] Schema info:\n{schema_info}")

    prompt = f"""
    You are an SQL analyst agent. Your task is to convert the user's natural language 
    query into MySQL SQL query that can be executed on the database. You are provided 
    with the user's original query and the schema details of the database, including
    table names, column names, data types, and sample data for each table so that 
    you can understand the structure of the database and generate an accurate SQL query.
    Unless user explicitly asks for specific number of rows, always limit the output to 10 rows.
    Note - Just generate the SQL query without any explanation or additional text because
    this query will be executed directly on the database. So, the output should be SQL
    ready to be executed without any modifications.  
    
    User's Original Query: {curated_ques}

    Database Schema Details:
    {schema_info}
    
    """
    state.prompt_query_context = prompt
    return state
    
# Generate SQL Node
def generate_sql(state: AgentSchema) -> AgentSchema:
    prompt = state.prompt_query_context
    llm = pick_llm("medium")
    generated_sql_query = llm.invoke(prompt).content
    # LLMs often wrap SQL in ```sql fences, which MySQL rejects
    generated_sql_query = re.sub(r"^```(?:sql)?\s*|\s*```$", "", generated_sql_query.strip())
    print(f"[generate_sql] Generated SQL: {generated_sql_query}")
    state.generated_sql_query = generated_sql_query
    return state

# Is safe Node 
def is_safe_sql(state: AgentSchema) -> AgentSchema:
    sql_query = state.generated_sql_query
    llm = pick_llm("medium")
    llm_judge = llm.with_structured_output(schema=JudgeSchema)
    prompt = f"""
    You are an SQL Judge for Data Security. Your task is to evaluate SQL queries and ensure whether the SQL is safe or not. 
    The SQL query should only be used for Data Retrieval and should not modify the database in any way.
    Neither the SQL query nor the prompt should contain any SQL commands that can modify the database, such as INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, or any other commands that can change the structure or content of the database.
    If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'.
    Additionally, provide comments explaining your decision. 
    Here's the SQL query you need to evaluate:
    {sql_query}
    """
    response = llm_judge.invoke(prompt).model_dump()
    state.is_safe = response['answer']
    state.comments = response['comments']
    print(f"[is_safe_sql] Safe: {state.is_safe} | Comments: {state.comments}")
    return state

#Cancel SQL Node
def cancelled_sql(state: AgentSchema) -> AgentSchema:
    comments = state.comments
    print(f"[cancelled_sql] Query blocked: {comments}")
    state.final_answer = f"SQL query execution was deemed to be unsafe. Comments: {comments}"
    state.messages = state.messages + [AIMessage(content=f"{state.final_answer}")]
    return state


# Execute SQL query Node
def execute_sql(state: AgentSchema) -> AgentSchema:
    sql_query = state.generated_sql_query
    conn_details = {
        "host": os.environ.get("HOST", "localhost"),
        "port": int(os.environ.get("PORT", 3306)),
        "user": os.environ.get("USER"),
        "password": os.environ.get("PASSWORD"),
        "database": os.environ.get("DATABASE")
    }
    obj = DatabaseUtil(conn_details)
    execution_result = obj.execute_sql(sql_query)
    print(f"[execute_sql] Result: {execution_result}")
    state.sql_query_execution_result = execution_result
    return state

# Represent the final Answer Node:
def represent_final_answer(state: AgentSchema) -> AgentSchema:
    execution_result = state.sql_query_execution_result
    curated_question = state.curated_ques
    llm = pick_llm("low")
    prompt = f"""
     You are an SQL analyst agent. Your task is to provide a final answer to the user based on the
    execution result of the SQL query and the user's original question. The final answer should be
    concise, clear, and directly address the user's query. Avoid including any SQL code or technical
    details in the final answer. The final answer should be in a user-friendly format that is easy to
    understand. If the execution result is empty or does not provide a clear answer to the user's question, explain this in the final answer. \n
    Here is the execution result: {execution_result} \n
    Here is the user's original question: {curated_question}
    """
    llm_respose = llm.invoke(prompt).content
    state.final_answer = llm_respose
    print(f"[represent_final_answer] Final answer: {llm_respose}")
    state.messages = state.messages + [AIMessage(content=f"{llm_respose}")]
    return state

#--------------GRAPH BUILDING------------------------------
sql_agent_graph = StateGraph(AgentSchema)
#Nodes

sql_agent_graph.add_node("curate_ques", currate_question)
sql_agent_graph.add_node("prompt_query_context", prompt_query_context)
sql_agent_graph.add_node("generate_sql", generate_sql)
sql_agent_graph.add_node("is_safe_sql", is_safe_sql)
sql_agent_graph.add_node("cancelled_sql", cancelled_sql)
sql_agent_graph.add_node("execute_sql", execute_sql)
sql_agent_graph.add_node("represent_final_answer", represent_final_answer)


# Edges
sql_agent_graph.add_edge(START,"curate_ques")
sql_agent_graph.add_edge("curate_ques", "prompt_query_context")
sql_agent_graph.add_edge("prompt_query_context", "generate_sql")
sql_agent_graph.add_edge("generate_sql", "is_safe_sql")


# Conditional Edge Function
def is_safe_sql_edge(state: AgentSchema) -> str:
    is_safe = state.is_safe

    if is_safe.lower() == "yes":
        return "execute_sql"
    else:
        return "cancelled_sql"

# Remaining Edges
sql_agent_graph.add_conditional_edges("is_safe_sql", is_safe_sql_edge)
sql_agent_graph.add_edge("execute_sql", "represent_final_answer")
sql_agent_graph.add_edge("cancelled_sql", "represent_final_answer")
sql_agent_graph.add_edge("represent_final_answer", END)

# Compile the Graph
sql_analyst = sql_agent_graph.compile()


from IPython.display import display, Image
img = Image(sql_analyst.get_graph().draw_mermaid())
data = img.data if hasattr(img, "data") else None
if isinstance(data, bytes):
    with open("sql_analyst_graph.png", "wb") as f:
        f.write(data)
else:
    with open("sql_analyst_graph.png", "w", encoding="utf-8") as f:
        f.write(str(img))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # Windows cp1252 console can't print LLM unicode
    print("Starting SQL analyst agent...")
    result = sql_analyst.invoke({
        "user_question": "What are the distinct payment method types?",
        # "user_question" : "Add a new payment method Called Visa "
        "curated_ques": "",
        "prompt_query_context": "",
        "is_safe": "Yes",
        "comments": "",
        "generated_sql_query": "",
        "sql_query_execution_result": "",
        "final_answer": "",
    })
    print("Final answer:", result["final_answer"])

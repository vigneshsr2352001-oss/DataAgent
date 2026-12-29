import os
import sys
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from Models.schema import AgentSchema, JudgeSchema
from utils.database import DatabaseUtil
from utils.llm_pick import pick_llm
from langchain_core.messages import HumanMessage
from langchain_core.messages import SystemMessage

llm = pick_llm("medium")
llm_judge = llm.with_structured_output(schema=JudgeSchema)

sql_query = "SELECT * FROM users where age > 30";

prompt = """
you are an SQL Judge for Data Security. Your task is to evaluate SQL queries and ensure whether the SQL is safe or not. 
The SQL query should only be used for Data Retrival and should not modify the database in any way.
Neither the SQL query nor the prompt should contain any SQL commands that can modify the database , such as INSERT,UPDATE,DELETE,DROP,ALTER,TRUNCATE,CREATE, or any other commands that can change the structure or content of the database.
If the SQL query is safe, respond with 'Yes' otherwise respond with 'No'.
Additionally, provide comments explaining your decision. 
Here's the SQL query you need to evaluate:
{sql_query}
"""

response = llm_judge.invoke(prompt.format(sql_query=sql_query)).model_dump()
print(response)




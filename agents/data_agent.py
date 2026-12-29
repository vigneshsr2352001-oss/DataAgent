import os, sys, re

from langchain.messages import HumanMessage,AIMessage
from langgraph.graph import StateGraph, START, END
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/.."))
from utils.llm_pick import pick_llm
from Models.schema import AgentSchema, DataAgentSchema , JudgeSchema, RouterSchema 
from utils.database import DatabaseUtil
from agents.etl_analyst import etl_analyst
from agents.sql_analyst import sql_analyst
from langchain.tools import tool

llm = pick_llm("low")
llm_router = llm.with_structured_output(RouterSchema)

#----------------DATA AGENT GRAPH---------------------------

def router_node(state: DataAgentSchema):
    message = state.messages[-1].content
    router_response = llm_router.invoke(message)
    return {"router_response": router_response.answer}


def etl_node(state:DataAgentSchema):
    message = state.messages[-1].content
    response = etl_analyst.invoke(
        {
            "messages": [
                HumanMessage(content=message)
            ]
        }
    )
    return {"messages": [response['messages'][-1]]}

def sql_node(state: DataAgentSchema):
    message = state.messages[-1].content
    input_schema = {
              "messages": [],
              "user_question": message,
               "curated_ques": "",
               "prompt_query_context": "",
               "is_safe": "No",
               "comments": "",
               "generated_sql_query": "",
               "sql_query_execution_result": "",
               "final_answer": "",
               }
    response = sql_analyst.invoke(input_schema)
    return {"messages": [response['messages'][-1]]}

data_agent_graph = StateGraph(DataAgentSchema)
data_agent_graph.add_node("router", router_node)
data_agent_graph.add_node("etl", etl_node)
data_agent_graph.add_node("sql", sql_node)
data_agent_graph.add_edge(START, "router")

def route_edge(state: DataAgentSchema):
    return state.router_response.lower()

data_agent_graph.add_conditional_edges(
    "router",
    route_edge,
    {
        "sql": "sql",
        "etl": "etl"
    }
)
data_agent_graph.add_edge("sql", END)
data_agent_graph.add_edge("etl", END)

data_agent = data_agent_graph.compile()

from IPython.display import display, Image
img = Image(data_agent.get_graph().draw_mermaid_png())
with open("data_agent_graph.png", "wb") as f:
    f.write(img.data)


if __name__ == "__main__":
    # response = data_agent.invoke(
    #     {"messages":
    #         [
    #             HumanMessage(content="What are the different types of Payment methods we have in our database")
    #     ]})
    response = etl_analyst.invoke(
            {
                "messages": [
                    HumanMessage(content="I want to transform the data stored in the 'C:\\servers\\DataAgent\\data\\extract\\extracted_data.csv' and transform it into a cleaned format under 'C:/DataAgent/data/transform/' folder in the same structure. The transformation should filter the data to show bulbasaur pokemon only")
                ]
            }
        )
    print(response)
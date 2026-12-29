import os, sys, re

from langchain.messages import HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
sys.path.append(os.path.abspath(os.path.dirname(__file__) + "/.."))
from utils.llm_pick import pick_llm
from Models.schema import  ETLAgentSchema
from utils.database import DatabaseUtil
from utils.etl_tools import ETLTools
from langchain.tools import tool

#---------------------------------------ETL Agent--------------------------------------------------------#

@tool
def extract_load_tool(url:str, output_folder:str, output_format:str) -> str:
    """
    This tool extracts data from the given URL and loads it into the specified output folder in the desired format.
    Args:
        url (str): The URL to extract data from.
        output_folder (str): The folder where the extracted data will be loaded.
        output_format (str): The format in which to save the extracted data (e.g., 'csv', 'json', 'parquet').

    Returns:
        str : A message indicating the success or failure of the operation
    """
    etl_tools = ETLTools()
    return etl_tools.extract_load(url, output_folder, output_format)


@tool
def transform_load_tool(input_file_path:str, output_folder:str, output_format:str, user_question:str) -> str:
    """
    This tool transforms the data from the given file and loads it into the specified output folder in the desired format.
    Args:
        input_file_path (str): The path to the file to transform.
        output_folder (str): The folder where the transformed data will be loaded.
        output_format (str): The format in which to save the transformed data (e.g., 'csv', 'json', 'parquet').

    Returns:
        str : A message indicating the success or failure of the operation
    """
    etl_tools = ETLTools()
    top_3_rows = etl_tools.transform_load_context(input_file_path, output_folder, output_format)
    llm = pick_llm("reAct")

    prompt = f"""
            You are a Python Data Analyst who uses Pandas to analyze data. 
            You need to provide only the Pandas Code that will help to perform the right ETL operations on the data stored in the file : {input_file_path}
            as per the user's question. Do not provide any explanation or comments, only
            the code should be provided. The code should be in a format that can be executed 
            in a Python environment with Pandas installed. 
            Don't write anything else than Pandas Code. \n
            
            Create the Pandas Dataframe from the data stored in the file : {input_file_path} and then 
            write the code to transform and save the data at {output_folder}.
            Here's the user's question: {user_question}\n
            Here's the context of the data you will be analyzing: {top_3_rows}\n
    """
    response = llm.invoke(prompt).content
    # Strip a surrounding ```python ... ``` fence if the model added one
    fenced = re.search(r"```(?:python)?\s*(.*?)```", response, re.DOTALL)
    pandas_code = (fenced.group(1) if fenced else response).strip()
    results = etl_tools.execute_code(pandas_code)
    return f"The data is transformed and saved successfully at {output_folder} in {output_format} : \n\n Pandas code executed: {pandas_code} . \n\n Execution results: {results}"

tools = [extract_load_tool, transform_load_tool]
llm = pick_llm("reAct")
llm_bind = llm.bind_tools(tools)




#----------------------------------------------------------AGENT GRAPH-------------------------------------------------------------------

def llm_node(state : ETLAgentSchema):
    system_prompt = SystemMessage(content="""
            You are a Python Data Analyst who has access to tools that can extract and load, 
            transform and load data. You will be provided with a user's question 
            and you would need to perform the right ETL operations as per the user's question. 
            If the operation is performed then inform the user and end the coversation.
            """)

    # invoke() already returns an AIMessage (with tool_calls); the `add` reducer appends it
    response = llm_bind.invoke([system_prompt] + state.messages)
    return {"messages": [response]}



def tool_node(state:ETLAgentSchema):
    """
    This node handles the execution of tools based on the current state.
    It should determine which tool to invoke and update the state accordingly.
    """

    tools_results = []
    tools_by_name = {tool.name: tool for tool in tools}
    tool_calls = state.messages[-1].tool_calls

    for tool_call in tool_calls:
        tool = tools_by_name[tool_call['name']]
        observation = tool.invoke(tool_call['args'])
        tools_results.append(ToolMessage(content=observation, tool_call_id=tool_call['id']))
        print("Tool call:", tool_call)
        print("Tool:", tool)
        print("***")

    return {"messages": tools_results}
    

#NODES & EDGES

etl_analyst_graph = StateGraph(ETLAgentSchema)
etl_analyst_graph.add_node("llm_node", llm_node)
etl_analyst_graph.add_node("tool_node", tool_node)

etl_analyst_graph.add_edge(START, "llm_node")

def is_tool_call(state: ETLAgentSchema):
    tool_calls = state.messages[-1].tool_calls

    if tool_calls:
        return "tool_node"
    else:
        return "end"

etl_analyst_graph.add_conditional_edges(
        "llm_node",
        is_tool_call,
        {
            "tool_node":"tool_node",
            "end": END
        }
    )
etl_analyst_graph.add_edge("tool_node", "llm_node")
etl_analyst = etl_analyst_graph.compile()

if __name__ == "__main__":
    etl_analyst = etl_analyst_graph.compile()

    from IPython.display import display,Image
    img = Image(etl_analyst.get_graph().draw_mermaid_png())
    # with open("etl_analyst_graph.png", "wb") as f:
    #     f.write(img.data)
    # print("GRAPH DRAW COMPLETED")
    llm_bind = pick_llm("reAct").bind_tools(tools)
    #print(llm_bind.invoke("I want to extract and load data from https://api.example.com/data and save it as csv to output folder '/data/output' . "))
    response = etl_analyst.invoke(
        {
            "messages": [
                HumanMessage(content="I want to transform the data stored in the 'C:\\servers\\DataAgent\\data\\extract\\extracted_data.csv' and transform it into a cleaned format under 'C:/DataAgent/data/transform/' folder in the same structure. The transformation should filter the data to show bulbasaur pokemon only")
            ]
        }
    )

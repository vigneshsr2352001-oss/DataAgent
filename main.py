from agents.data_agent import data_agent
from langchain_core.messages import HumanMessage


if __name__ == "__main__":
    response = data_agent.invoke(
        {"messages":
            [
                HumanMessage(content="What are the different types of Payment methods we have in our database")
        ]})
    print(response)
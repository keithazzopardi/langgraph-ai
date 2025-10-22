import os
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import MessagesState, START, END
from langgraph.graph.state import  CompiledStateGraph, RunnableConfig, StateGraph


load_dotenv()

class NodesConstants:
  CALL_MODEL = "call_model"

llm = ChatOpenAI(
  api_key=os.getenv("OPENROUTER_API_KEY"),
  base_url="https://openrouter.ai/api/v1",
  model="google/gemini-2.5-flash-lite-preview-09-2025",
  temperature=0 # Controls the randomness. Between 0-2
)

def call_model(state: MessagesState) -> MessagesState:
    messages = state["messages"]
    if len(messages) == 1 and isinstance(messages[0], HumanMessage):
        # First message in conversation, add system message
        system_message = SystemMessage(content="""You are a professional assistant. Please follow these guidelines:
      1. Reply professionally but briefly
      2. Be helpful and informative
      3. Maintain context throughout the conversation
      4. If someone tells you their name, remember it and use it appropriately
      5. Avoid repetitive responses like 'Understood' - instead provide meaningful replies""")
        all_messages = [system_message] + messages
    else:
        # Continue with existing conversation context
        all_messages = messages

    response = llm.invoke(all_messages)
    return {"messages": [response]}

builder = StateGraph(state_schema=MessagesState)

builder.add_node(NodesConstants.CALL_MODEL, call_model)
builder.add_edge(START, NodesConstants.CALL_MODEL)

memory = InMemorySaver()
graph: CompiledStateGraph = builder.compile(checkpointer=memory)
config: RunnableConfig = {"configurable": { "thread_id": 1} }

with open('main_langgraph_memorable_chatbot.png', 'wb') as file:
   #print(graph.get_graph().draw_mermaid())
   file.write(graph.get_graph().draw_mermaid_png())

while True:
  user_input = input("Enter your question: ")

  if not user_input.strip():
      print("Please enter a valid question.")
      continue

  if user_input.lower() in ['quit', 'exit', 'q']:
      print("Goodbye!")
      break

  message = HumanMessage(content=user_input)

  result = graph.invoke({"messages": [message]}, config=config)
  if "messages" in result and len(result["messages"]) > 0:
      last_message = result["messages"][-1]
      print(f"Assistant: {last_message.content}")
  else:
      print("No response received.")
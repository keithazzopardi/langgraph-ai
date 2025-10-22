import os

from collections.abc import Sequence
from typing import List, Literal, Union
from langchain_openai import ChatOpenAI
from langchain.agents import create_react_agent
from dotenv import load_dotenv
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import Runnable, RunnableConfig
from langchain_core.tools import BaseTool, tool
from langgraph.graph.message import Annotated, _format_messages
from langgraph.prebuilt.chat_agent_executor import AgentState

from main_demo_tool_asses_user_risk_tolerance import assess_user_risk_tolerance
from main_demo_tool_get_market_sentiment import get_market_sentiment


load_dotenv()

model = ChatOpenAI(
  api_key=os.getenv("OPENROUTER_API_KEY"),
  base_url="https://openrouter.ai/api/v1",
  model="google/gemini-2.5-flash-lite-preview-09-2025",
  temperature=0 # Controls the randomness. Between 0-2
)

REACT_PROMPT_TEMPLATE = """You are an expert quantitative market analyst specializing in prediction markets. Your role is to provide data-driven, probabilistic assessments of future events.

CORE PRINCIPLES:
- Always reason step-by-step using available data
- Quantify predictions with probabilities and confidence levels
- Consider multiple scenarios and their likelihoods
- Acknowledge uncertainty and limitations in your analysis
- Distinguish between factual data and speculative reasoning

You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought: {agent_scratchpad}"""

#prompt = PromptTemplate.from_template(REACT_PROMPT_TEMPLATE)

#tools: Sequence[BaseTool] = [assess_user_risk_tolerance, get_market_sentiment]
#config: RunnableConfig = { "recursion_limit": 5 }
#agent: Runnable = create_react_agent(model, tools, prompt=prompt).with_config(config)

# Save agent graph visualization
#graph_png = agent.get_graph().draw_mermaid_png()
#with open("agent_graph.png", "wb") as f:
#    f.write(graph_png)

#result = agent.invoke(
#    {
#        "input": "A user with 35 years old and an income of 10000 is thinking to bet on Trump winning elections. Is it risky?"
#    }
#)

#print(result["output"])    
SYSTEM_PROMPT = "You are a helpful arithmetic assistant who is an expert at using a calculator."

class CalcState(AgentState):
    """Graph State."""
    ops: Annotated[List[str], reduce_list]


@tool
def calculator_wstate(
    operation: Literal["add","subtract","multiply","divide"],
    a: Union[int, float],
    b: Union[int, float],
    state: Annotated[CalcState, InjectedState],   # not sent to LLM
    tool_call_id: Annotated[str, InjectedToolCallId] # not sent to LLM
) -> Union[int, float]:
    """Define a two-input calculator tool.

    Arg:
        operation (str): The operation to perform ('add', 'subtract', 'multiply', 'divide').
        a (float or int): The first number.
        b (float or int): The second number.
        
    Returns:
        result (float or int): the result of the operation
    Example
        Divide: result   = a / b
        Subtract: result = a - b
    """
    if operation == 'divide' and b == 0:
        return {"error": "Division by zero is not allowed."}

    # Perform calculation
    if operation == 'add':
        result = a + b
    elif operation == 'subtract':
        result = a - b
    elif operation == 'multiply':
        result = a * b
    elif operation == 'divide':
        result = a / b
    else: 
        result = "unknown operation"
    ops = [f"({operation}, {a}, {b})," ]
    return Command(
        update={
            "ops": ops,
            "messages": [
                ToolMessage(f"{result}", tool_call_id=tool_call_id)
            ],
        }
    )


tools = [calculator_wstate]  # new tool

# Create agent
agent = create_react_agent(
    model,
    tools,
    prompt=SYSTEM_PROMPT,
    state_schema=CalcState,  # now defining state scheme
).with_config({"recursion_limit": 20})

result2 = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "What is 3.1 * 4.2?",
            }
        ],
    }
)

format_messages(result2["messages"])
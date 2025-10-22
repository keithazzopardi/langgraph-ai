import operator
from typing import List
from typing_extensions import Annotated, Literal, TypedDict

from langgraph.graph import START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph, RunnableConfig, StateGraph
from langgraph.types import Command, interrupt  

class State(TypedDict):
    messages: Annotated[List[str], operator.add]

def node_b(state: State) -> State:
    print(f"Node B is receiving {state}")
    note = "Adding note B"
    return State(messages=[note])

def node_bb(state: State) -> State:
    print(f"Node BB is receiving {state}")
    note = "Adding note BB"
    return State(messages=[note])

def node_c(state: State) -> State:
    print(f"Node C is receiving {state}")
    note = "Adding note C"
    return State(messages=[note])

def node_cc(state: State) -> State:
    print(f"Node CC is receiving {state}")
    note = "Adding note CC"
    return State(messages=[note])

def node_d(state: State) -> State:
    print(f"Node D is receiving {state}")
    note = "Adding note D"
    return State(messages=[note])

def node_a(state: State) -> Command[Literal["node_b", "node_c", END]]:
    selected = state["messages"][-1]
    next_node = "node_b"
    if "Keith" in selected:
        next_node = "node_b"
    elif "Poly" in selected:
        next_node = "node_c"
    elif "Exit" in selected:
        next_node = END
    else:
        admin = interrupt(f"Unexpected input: {selected}")
        if admin == "continue":
            next_node = "node_b"
        else:
            next_node = END
            selected = "Exit"

    return Command (
        update = State(messages=[selected]),
        goto = next_node
    )


builder = StateGraph(State)
builder.add_node("node_a", node_a)
builder.add_node("node_b", node_b)
builder.add_node("node_bb", node_bb)
builder.add_node("node_c", node_c)
builder.add_node("node_cc", node_cc)
builder.add_node("node_d", node_d)

builder.add_edge(START, "node_a")
builder.add_edge("node_b", "node_bb")
builder.add_edge("node_bb", "node_d")
builder.add_edge("node_c", "node_cc")
builder.add_edge("node_cc", "node_d")
builder.add_edge("node_d", END)

memory = InMemorySaver()
graph: CompiledStateGraph = builder.compile(checkpointer=memory)

with open('main_langgraph_HITL.png', 'wb') as file:
   #print(graph.get_graph().draw_mermaid())
   file.write(graph.get_graph().draw_mermaid_png())

# Ensure thread id to enable memory checkpointer.
config: RunnableConfig = {"configurable": { "thread_id": 1} }

while True:
    user = input("Enter Keith, Poly or Exit: ")
    initial_state = State(messages=[user])
    result = graph.invoke(initial_state, config=config)
    print(result)

    # Interrupt handler in which workflow stops and asks for input
    if "__interrupt__" in result:
        print("Interrupted")
        msg = result["__interrupt__"][-1].value
        human = input(f"{msg}:")

        human_response = Command(resume = human)
        result = graph.invoke(human_response, config=config)

    if result["messages"][-1] == "Exit":
        break
print("Bye")
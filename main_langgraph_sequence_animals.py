import operator
from typing import List
from typing_extensions import Annotated, Literal, TypedDict

from langgraph.graph import START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph, RunnableConfig, StateGraph


class State(TypedDict):
    messages: Annotated[List[str], operator.add]

def node_a(state: State):
    print(f"Node A is receiving {state}")
    return

def dog(state: State) -> State:
    print(f"Dog is receiving {state}")
    note = "Adding dog"
    return State(messages=[note])

def dog_husky(state: State) -> State:
    print(f"husky is receiving {state}")
    note = "Adding husky"
    return State(messages=[note])

def cat(state: State) -> State:
    print(f"Cat is receiving {state}")
    note = "Adding cat"
    return State(messages=[note])

def cat_tabby(state: State) -> State:
    print(f"Tabby Cat is receiving {state}")
    note = "Adding Tabby"
    return State(messages=[note])

def animal(state: State) -> State:
    print(f"Animal is receiving {state}")
    note = "Adding animal"
    return State(messages=[note])

def conditional_edge(state: State) -> Literal["husky", "tabby", END]:
    selected = state["messages"][-1]
    if "husky" in selected:
        return "husky"
    elif "tabby" in selected:
        return "tabby"
    elif "Exit" in selected:
        return END
    else:
        return END


builder = StateGraph(State)
builder.add_node("node_a", node_a)
builder.add_node("dog", dog)
builder.add_node("husky", dog_husky)
builder.add_node("cat", cat)
builder.add_node("tabby", cat_tabby)
builder.add_node("animal", animal)

builder.add_edge(START, "node_a")
builder.add_conditional_edges("node_a", conditional_edge)
builder.add_edge("husky", "dog")
builder.add_edge("dog", "animal")
builder.add_edge("tabby", "cat")
builder.add_edge("cat", "animal")
builder.add_edge("animal", END)

memory = InMemorySaver()
graph: CompiledStateGraph = builder.compile(checkpointer=memory)

with open('main_langgraph_sequence_animals.png', 'wb') as file:
   #print(graph.get_graph().draw_mermaid())
   file.write(graph.get_graph().draw_mermaid_png())

# Ensure thread id to enable memory checkpointer.
config: RunnableConfig = {"configurable": { "thread_id": 1} }

while True:
    user = input("Enter tabby, husky or exit: ")
    initial_state = State(messages=[user])
    result = graph.invoke(initial_state, config=config)
    print(result)
    if result["messages"][-1] == "exit":
        break
print("Bye")
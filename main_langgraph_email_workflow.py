import os
import uuid
import json

from dotenv import load_dotenv
from typing_extensions import Annotated, Literal, TypedDict

from langchain_openai import ChatOpenAI
from langgraph.graph import START, END
from langgraph.checkpoint.memory import InMemorySaver
from langchain_core.runnables.graph import MermaidDrawMethod
from langgraph.graph.state import CompiledStateGraph, RunnableConfig, StateGraph
from langgraph.types import Command, interrupt  

class EmailClassification(TypedDict):
    intent: Literal["question", "bug", "billing", "feature", "complex"]
    urgency: Literal["critical", "high", "medium", "low"]
    topic: str
    summary: str

class EmailAgentState(TypedDict):
    email_content: str
    sender_email: str
    email_id: str
    classification: EmailClassification | None
    ticket_id: str | None
    search_results: list[str] | None
    customer_history: dict | None
    draft_response: str | None

class NodesConstants:
    READ_EMAIL = "read_email"
    CLASSIFY_INTENT = "classify_intent"
    SEARCH_DOCUMENTATION = "search_documentation"
    CREATE_TICKET = "create_ticket"
    WRITE_RESPONSE = "write_response"
    HUMAN_REVIEW = "human_review"
    SEND_REPLY = "send_reply"

load_dotenv()

llm = ChatOpenAI(
  api_key=os.getenv("OPENROUTER_API_KEY"),
  base_url="https://openrouter.ai/api/v1",
  model="google/gemini-2.5-flash-lite-preview-09-2025",
  temperature=0 # Controls the randomness. Between 0-2
)

def read_email(state: EmailAgentState) -> EmailAgentState:
    """Read email and extract content"""
    pass

def classify_intent(state: EmailAgentState) -> EmailAgentState:
    """Use LLM to classify email, intent, urgency, topic and summary"""

    structured_llm = llm.with_structured_output(EmailClassification)
    classification_promt = f"""
    Analyze this customer email and classify it
    Email: {state["email_content"]}
    Sender: {state["sender_email"]}
    """
    classification = structured_llm.invoke(classification_promt)
    print(f"{state["email_content"][:7]} has intent {classification['intent']} and urgency {classification['urgency']}")

    return { 'classification': classification}

def search_documentation(state: EmailAgentState) -> EmailAgentState:
    """Search documentation for relevant information"""

    classification = state.get('classification', {})
    query = f"{classification.get('topic', '')} {classification.get('summary', '')}"

    try:
        search_results= [
            "Search_Result_1",
            "Search_Result_2",
            "Search_Result_3",
        ]
    except Exception as e:
        search_results = ["Search temporarily unavailable"+ str[e]]

    return { 'search_results': search_results}

def create_ticket(state: EmailAgentState) -> EmailAgentState:
    """Create a ticket in the ticketing system"""
    ticket_id = "Ticket_"+str(uuid.uuid4())
    return { 'ticket_id': ticket_id}

def write_response(state: EmailAgentState) -> Command[Literal[NodesConstants.HUMAN_REVIEW, NodesConstants.SEND_REPLY]]:
    """Write a response to the customer and ask for human input"""

    context_sections = []
    if state.get('search_results'):
        context_sections.append("Relevant documentation: " + "\n".join(state['search_results']))
    if state.get('customer_history'):
        context_sections.append("Customer History: " + "\n".join(state['customer_history']))

    classification = state.get('classification',{})
    draft_prompt = f"""
    You are a customer support agent. Draft a response to this user {state['email_content']} 
    Email intent: {classification.get('intent','unknown')}
    Urgency Level: {classification.get('urgency','medium')}

    {context_sections[:10]}

    Guidelines:
    - be professional and helpful
    - Address the specific concern
    - use the provided documentation for relevance
    - be brief and do not add subject
    """

    response = llm.invoke(draft_prompt)
    
    needs_review = classification.get('urgency') == 'critical' or classification.get('urgency') == 'high'

    if needs_review:
        goto = NodesConstants.HUMAN_REVIEW
    else:
        goto = NodesConstants.SEND_REPLY

    return Command(
        update={
            "draft_response": response.content,
            "classification": classification,
            "ticket_id": state.get('ticket_id'),
            "search_results": state.get('search_results'),
            "customer_history": state.get('customer_history'),
        },
        goto=goto
    )

def human_review(state: EmailAgentState) -> Command[Literal[NodesConstants.SEND_REPLY, END]]:
    """Human reviews the response and either approves or rejects"""
    
    classification = state.get('classification',{})

    human_decision = interrupt({
        "email_id": state.get('email_id'), 
        "original_email": state.get('email_content'), 
        "draft_response": state.get('draft_response'),
        "urgency": classification.get('urgency'),
        "intent": classification.get('intent'),
        "action": "Please review and approve/edit this response"
    })

    try:
        if isinstance(human_decision, str):
            human_decision_json = json.loads(human_decision)
    except Exception as e:
        return Command(
            update = {},
            goto = END
        )

    print(f"Human decision: {human_decision}")

    if (human_decision_json.get('action') == "approved"):
        return Command(
            update={
                "draft_response": human_decision_json.get("editted_response", state.get('draft_response')),
            },
            goto=NodesConstants.SEND_REPLY
        )
    else:
        return Command(
            update = {},
            goto = END
        )
def send_reply(state: EmailAgentState) -> EmailAgentState:
    """Send the response to the customer"""

    # Send email
    print(f"Sending email reply to customer: {state.get('email_content')[:7]} with content: {state.get('draft_response')[:10]}")

    return {} # Always setting it to empty when state is END

builder = StateGraph(EmailAgentState)
builder.add_node(NodesConstants.READ_EMAIL, read_email)
builder.add_node(NodesConstants.CLASSIFY_INTENT, classify_intent)
builder.add_node(NodesConstants.SEARCH_DOCUMENTATION, search_documentation)
builder.add_node(NodesConstants.CREATE_TICKET, create_ticket)
builder.add_node(NodesConstants.WRITE_RESPONSE, write_response)
builder.add_node(NodesConstants.HUMAN_REVIEW, human_review)
builder.add_node(NodesConstants.SEND_REPLY, send_reply)

# Connect Edges
builder.add_edge(START, NodesConstants.READ_EMAIL)
builder.add_edge(NodesConstants.READ_EMAIL, NodesConstants.CLASSIFY_INTENT)
builder.add_edge(NodesConstants.CLASSIFY_INTENT, NodesConstants.SEARCH_DOCUMENTATION)
builder.add_edge(NodesConstants.CLASSIFY_INTENT, NodesConstants.CREATE_TICKET)
builder.add_edge(NodesConstants.SEARCH_DOCUMENTATION, NodesConstants.WRITE_RESPONSE)
builder.add_edge(NodesConstants.CREATE_TICKET, NodesConstants.WRITE_RESPONSE)
builder.add_edge(NodesConstants.SEND_REPLY, END)
# No need to mention the steps that are returning a Command.

memory = InMemorySaver()
graph: CompiledStateGraph = builder.compile(checkpointer=memory)

#with open("main_langgraph_email_workflow.png", "wb") as file:
#    file.write(graph.get_graph().draw_mermaid_png())
    #file.write(graph.get_graph().print_ascii())

# Ensure thread id to enable memory checkpointer.
config: RunnableConfig = {"configurable": { "thread_id": 1} }

email_contents: list[str] = [
    "Email 1: I was charged two times for my subscription! This is urgent!",
    "Email 2: I was wondering if this was available in blue?",
    "Email 3: Can you tell me how long the sale is on?",
    "Email 4: The tire won't stay on the car!",
    "Email 5: My subscription is going to end in a few months, what is the new rate?"
]

needs_approval = []

for i, content in enumerate(email_contents):
    initialContent:EmailAgentState = {
        "email_content": content,
        "sender_email": "test@test.com",
        "email_id": "email_id"+str(i),
        "classification": None,
        "ticket_id": None,
        "search_results": None,
        "customer_history": None,
        "draft_response": None
    }

    thread_id = uuid.uuid4()
    config: RunnableConfig = {"configurable": { "thread_id": thread_id} }
    result = graph.invoke(initialContent, config=config)

    if "__interrupt__" in result.keys():
        # Expected input: {"action": "approved", "editted_response": "Some new content"}
        result['thread_id'] = thread_id
        needs_approval.append(result)
        msg = result["__interrupt__"][-1].value
        human = input(f"{msg}:")
        human_response = Command(resume = human)
        result = graph.invoke(human_response, config=config)
    
print("Bye")
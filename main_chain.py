import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import PromptTemplate
from langchain.memory import ConversationBufferMemory


load_dotenv()

llm = ChatOpenAI(
  api_key=os.getenv("OPENROUTER_API_KEY"),
  base_url="https://openrouter.ai/api/v1",
  model="google/gemini-2.5-flash-lite-preview-09-2025",
  temperature=0 # Controls the randomness. Between 0-2
)

# A PromptTemplate is needed to guide the LLM on the outputs required.
# Imagine we retrieved this from a database based on the user's question
retrieved_context = "Superbowl is most famous sports in America. It attracts 1 million customers to the stadium."

template = """
Use the following pieces of context to answer the question at the end.
If you don't know the answer, just say that you don't know, don't try to make up an answer.

Context: {context}

Conversation History: {chat_history}

Question: {question}
Answer in a friendly tone.
"""

memory = ConversationBufferMemory(memory_key="chat_history", return_messages=True)
prompt = PromptTemplate(template=template, input_variables=["question", "context"])


# NOTE: A sequence can also be made of several RunnableLambda
# e.g. sequence = runnable_1  | runnable_2 
#chain = RunnableSequence(prompt, llm)
chain = {
    "question": lambda x: x["question"],
    "context": lambda x: x["context"],
    "chat_history": lambda x: memory.load_memory_variables({})["chat_history"]
} | prompt | llm

while True:
  question = input("Enter your question: ")

  if question.lower() in ['quit', 'exit', 'q']:
      print("Goodbye!")
      break
  
  if not question.strip():
      print("Please enter a valid question.")
      continue

  response = chain.invoke({"question": question, "context": retrieved_context})
  memory.save_context({"input": question}, {"output": response.content})
  #print(f"Memory Count {len(memory.chat_memory.messages)}")
  print("\n" + "=" * 50)
  print(response.content)
import os
from pathlib import Path

from langchain import hub
from langchain_community.document_loaders import TextLoader
from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings

RULES_PATH = Path(__file__).parent / "rules.txt"

# Chroma warns and truncates when k exceeds the number of indexed chunks.
MAX_RETRIEVED_CHUNKS = 4


def get_chain():
    llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=os.environ["GOOGLE_API_KEY"],
    )

    loader = TextLoader(str(RULES_PATH))

    docs = loader.load()
    docs[0].metadata = {}

    splitter = RecursiveCharacterTextSplitter(chunk_size=256, chunk_overlap=32)
    chunks = splitter.split_documents(docs)

    embedding_model = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    vectorstore = Chroma.from_documents(documents=chunks, embedding=embedding_model)

    retriever = vectorstore.as_retriever(
        search_kwargs={"k": min(MAX_RETRIEVED_CHUNKS, len(chunks))}
    )
    prompt = hub.pull("rlm/rag-prompt")

    def format_docs(docs):
        return "\n\n".join(doc.page_content for doc in docs)

    rag_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | prompt
        | llm
        | StrOutputParser()
    )
    return rag_chain

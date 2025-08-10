import os
import streamlit as st
from langchain.embeddings import OpenAIEmbeddings
from langchain.vectorstores import FAISS
from langchain.chat_models import ChatOpenAI
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferMemory
from xbrlparser import write_financial_data

# Initialize OpenAI API key
openai_api_key = os.environ.get("OPENAI_API_KEY")
if not openai_api_key:
    raise ValueError("Please set the OPENAI_API_KEY environment variable")

def update_document_store():
    """Update the FAISS vector store with content from reader.txt in chunks."""
    embeddings = OpenAIEmbeddings()
    chunks = []

    # Read and process chunks from reader.txt
    with open("reader.txt", "r") as file:
        chunk = ""
        for line in file:
            if line.startswith("---CHUNK-END---"):
                if chunk.strip():  # Avoid empty chunks
                    chunks.append(chunk.strip())
                chunk = ""  # Reset for the next chunk
            else:
                chunk += line  # Accumulate lines for the current chunk

        # Add the last chunk if there's no trailing delimiter
        if chunk.strip():
            chunks.append(chunk.strip())

    # Create the FAISS vector store from the chunks
    vector_store = FAISS.from_texts(chunks, embeddings)
    return vector_store

def get_conversation_chain(vector_store):
    """Create a conversational chain with the vector store."""
    llm = ChatOpenAI(temperature=0, model_name="gpt-3.5-turbo")
    memory = ConversationBufferMemory(
        memory_key="chat_history",
        return_messages=True
    )
    chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=vector_store.as_retriever(search_type="similarity", search_kwargs={"k": 5}),
        memory=memory,
    )
    return chain

# Streamlit UI
st.title("XBRL Document Analysis")

# Initialize session state
if 'conversation' not in st.session_state:
    st.session_state.conversation = None
if 'vector_store' not in st.session_state:
    st.session_state.vector_store = None
if 'document_processed' not in st.session_state:
    st.session_state.document_processed = False

# URL input when the document is not yet processed
if not st.session_state.document_processed:
    url = st.text_input("Enter XBRL document URL (must end with .htm):")
    if st.button("Process Document") and url:
        if url.endswith('.htm'):
            try:
                # Process the XBRL document
                write_financial_data(url=url)
                
                # Update vector store with chunks from reader.txt
                st.session_state.vector_store = update_document_store()
                
                # Initialize conversation chain
                st.session_state.conversation = get_conversation_chain(st.session_state.vector_store)
                st.session_state.document_processed = True
                st.success("Document processed successfully! You can now ask questions.")
            except Exception as e:
                st.error(f"Error processing document: {str(e)}")
        else:
            st.error("Invalid URL. Please ensure it ends with '.htm'.")

# Chat interface when the document is processed
if st.session_state.document_processed:
    user_question = st.text_input("Ask a question about the financial document:")
    if st.button("Submit Question") and user_question:
        try:
            # Retrieve the response from the conversational chain
            response = st.session_state.conversation({"question": user_question})
            st.write("Answer:", response["answer"])
        except Exception as e:
            st.error(f"Error: {str(e)}")

    # Add a reset button
    if st.button("Process New Document"):
        # Reset session state variables
        st.session_state.document_processed = False
        st.session_state.conversation = None
        st.session_state.vector_store = None
        st.warning("Please refresh the page to process a new document.")



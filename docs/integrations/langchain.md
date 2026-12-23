# LangChain Integration

Chunkr converts its `Document` objects to `langchain_core.documents.Document`, so chunks
from any Chunkr chunker go into LangChain vector stores, retrievers, and tools.

---

## Converters

Two conversion paths:

### 1. Batch conversion with `chunkr.to_langchain`
Converts a list of Chunkr `Document` objects to a list of `langchain_core.documents.Document` instances:

```python
import chunkr

chunks = chunkr.RecursiveChunker(chunk_size=500, overlap=50).chunk("Document content...")

# Convert entire list to LangChain format
langchain_docs = chunkr.to_langchain(chunks)
```

### 2. Instance methods on `Document`
Each Chunkr `Document` converts in both directions:

```python
import chunkr
from langchain_core.documents import Document as LCDocument

# Chunkr -> LangChain
chunk = chunkr.Document("Text snippet", {"page": 1})
lc_doc = chunk.to_langchain()

# LangChain -> Chunkr
back_to_chunkr = chunkr.Document.from_langchain(lc_doc)
```

---

## End-to-end recipe: PDF to Chroma vector store

Load a PDF, chunk it, and index the chunks in Chroma:

```python
import chunkr
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings

# 1. Native PDF loading (2,940 pages/s on the 2,066-page benchmark)
loader = chunkr.PDFLoader()
pages = loader.load_pages("quarterly_report.pdf")

# 2. Parallel recursive chunking across threads
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)

# 3. Convert to LangChain Document objects
langchain_docs = chunkr.to_langchain(chunks)

# 4. Ingest into Chroma vector database
vectorstore = Chroma.from_documents(
    documents=langchain_docs,
    embedding=OpenAIEmbeddings(model="text-embedding-3-small"),
    persist_directory="./chroma_db"
)

# 5. Query the vector store
retriever = vectorstore.as_retriever(search_kwargs={"k": 3})
relevant_docs = retriever.invoke("What was the annual recurring revenue?")
for d in relevant_docs:
    print(d.page_content, d.metadata)
```

# LangChain Integration

Chunkr provides zero-copy ecosystem bridges to [LangChain](https://www.langchain.com/), allowing you to replace LangChain's slower pure-Python splitters while maintaining full compatibility with all LangChain vector stores, retrievers, and agent tools.

---

## Zero-Copy Adapters

Chunkr provides two convenient conversion methods:

### 1. Batch Conversion via `chunkr.to_langchain`
Converts a list of Chunkr `Document` objects to a list of `langchain_core.documents.Document` instances:

```python
import chunkr

chunks = chunkr.RecursiveChunker(chunk_size=500, overlap=50).chunk("Document content...")

# Convert entire list to LangChain format
langchain_docs = chunkr.to_langchain(chunks)
```

### 2. Instance Methods on `Document`
Each individual Chunkr `Document` also supports round-trip conversion:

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

## End-to-End Recipe: PDF to Chroma Vector Database

Below is a complete recipe combining Chunkr's high-speed native PDF parser, Rayon-accelerated chunking, and ChromaDB ingestion:

```python
import chunkr
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings

# 1. Native high-speed PDF loading (13.2x faster than pypdf)
loader = chunkr.PDFLoader()
pages = loader.load_pages("quarterly_report.pdf")

# 2. Multi-threaded parallel recursive chunking across all CPU cores
chunker = chunkr.RecursiveChunker(chunk_size=800, overlap=100)
chunks = chunker.par_chunk_documents(pages)

# 3. Convert to LangChain Document format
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
